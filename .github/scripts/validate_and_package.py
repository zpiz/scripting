#!/usr/bin/env python3
"""Validate scripting-repo.json and package each registered script as a .scripting archive.

Only uses the Python standard library so it can run unchanged in GitHub Actions.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from hashlib import sha256
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TAG_RE = re.compile(r"^[a-z0-9-]{1,24}$")
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
MAX_SCRIPT_BYTES = 20 * 1024 * 1024
LFS_PREFIX = b"version https://git-lfs.github.com/spec/v1\n"


def fail(message: str) -> None:
    raise ValueError(message)


def load_json(path: Path):
    def unique_pairs(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                fail(f"{path}: duplicate JSON key {key!r}")
            obj[key] = value
        return obj

    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs)
    except json.JSONDecodeError as exc:
        fail(f"{path}: invalid JSON: {exc}")


def validate_manifest(root: Path) -> list[dict]:
    manifest_path = root / "scripting-repo.json"
    if not manifest_path.is_file():
        fail("Missing scripting-repo.json at repository root")
    manifest = load_json(manifest_path)
    if not isinstance(manifest, dict):
        fail("scripting-repo.json must be a JSON object")
    if manifest.get("schemaVersion") != 1:
        fail("scripting-repo.json: schemaVersion must be 1")
    scripts = manifest.get("scripts")
    if not isinstance(scripts, list) or not scripts:
        fail("scripting-repo.json: scripts must be a non-empty array")

    seen_slugs: set[str] = set()
    seen_paths: set[str] = set()
    entries: list[dict] = []
    for index, item in enumerate(scripts):
        where = f"scripting-repo.json: scripts[{index}]"
        if not isinstance(item, dict):
            fail(f"{where} must be an object")
        slug = item.get("slug")
        if not isinstance(slug, str) or not SLUG_RE.fullmatch(slug):
            fail(f"{where}: invalid slug {slug!r}")
        if slug in seen_slugs:
            fail(f"{where}: duplicate slug {slug!r}")
        seen_slugs.add(slug)

        raw_path = item.get("path")
        if not isinstance(raw_path, str) or not raw_path.strip():
            fail(f"{where}: path must be a non-empty string")
        if any(ord(ch) < 32 for ch in raw_path) or "\\" in raw_path:
            fail(f"{where}: path contains invalid characters")
        rel_path = PurePosixPath(raw_path)
        if rel_path.is_absolute() or any(part in ("", ".", "..") for part in rel_path.parts):
            fail(f"{where}: path must be a clean relative path, got {raw_path!r}")
        normalized = rel_path.as_posix()
        if normalized in seen_paths:
            fail(f"{where}: duplicate path {normalized!r}")
        seen_paths.add(normalized)

        tags = item.get("tags", [])
        if tags is not None:
            if not isinstance(tags, list) or len(tags) > 8:
                fail(f"{where}: tags must be an array of at most 8 strings")
            for tag in tags:
                if not isinstance(tag, str) or not TAG_RE.fullmatch(tag):
                    fail(f"{where}: invalid tag {tag!r}")
        entries.append({"slug": slug, "path": normalized})
    return entries


def collect_files(project: Path) -> dict[str, bytes]:
    if project.is_symlink() or not project.is_dir():
        fail(f"Script directory is missing or a symlink: {project}")
    root_resolved = project.resolve()
    files: dict[str, bytes] = {}
    seen: set[str] = set()
    total = 0
    for path in sorted(project.rglob("*")):
        rel = path.relative_to(project).as_posix()
        key = unicodedata.normalize("NFC", rel).casefold()
        if path.is_symlink():
            fail(f"Symlink not allowed in script directory: {rel}")
        if key in seen:
            fail(f"Conflicting path in script directory: {rel}")
        seen.add(key)
        if path.is_dir():
            continue
        if root_resolved not in path.resolve().parents:
            fail(f"Path escapes script directory: {rel}")
        data = path.read_bytes()
        if data.startswith(LFS_PREFIX):
            fail(f"Unresolved Git LFS pointer: {rel}")
        total += len(data)
        files[rel] = data
    if total > MAX_SCRIPT_BYTES:
        fail(f"Script directory exceeds 20 MiB: {project}")
    return files


def validate_script(entry: dict, root: Path) -> tuple[dict, dict[str, bytes]]:
    slug, rel_path = entry["slug"], entry["path"]
    project = (root / rel_path).resolve()
    if root.resolve() not in project.parents:
        fail(f"{slug}: path escapes repository root")
    files = collect_files(project)
    if "script.json" not in files:
        fail(f"{slug}: missing script.json")
    try:
        metadata = json.loads(files["script.json"].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"{slug}: invalid script.json: {exc}")
    if not isinstance(metadata, dict):
        fail(f"{slug}: script.json must be an object")
    for field in ("name", "icon", "color", "version"):
        value = metadata.get(field)
        if not isinstance(value, str) or not value.strip():
            fail(f"{slug}: script.json requires non-empty {field}")
    if not VERSION_RE.fullmatch(metadata["version"]):
        fail(f"{slug}: version is not SemVer X.Y.Z: {metadata['version']!r}")
    entry_file = metadata.get("entry") or "index.tsx"
    if not isinstance(entry_file, str) or entry_file not in files:
        fail(f"{slug}: entry file not found: {entry_file!r}")
    if entry_file.startswith("/") or ".." in PurePosixPath(entry_file).parts:
        fail(f"{slug}: invalid entry path: {entry_file!r}")
    return metadata, files


def write_archive(archive: Path, files: dict[str, bytes]) -> str:
    archive.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive, "w") as zf:
        for name, data in files.items():
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            zf.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(archive) as zf:
        if zf.namelist() != list(files) or any(zf.read(k) != v for k, v in files.items()):
            fail(f"Archive verification failed: {archive}")
    return sha256(archive.read_bytes()).hexdigest()


def main() -> int:
    output = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
    if not output.is_absolute():
        output = ROOT / output
    entries = validate_manifest(ROOT)
    for entry in entries:
        metadata, files = validate_script(entry, ROOT)
        archive = output / f"{entry['slug']}.scripting"
        digest = write_archive(archive, files)
        print(f"{digest}  {archive.name}  ({metadata['name']} {metadata['version']}, {len(files)} files)")
    print(f"Validated {len(entries)} script(s); archives written to {output}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1)
