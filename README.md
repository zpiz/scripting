# Scripting 脚本合集

基于 [Scripting](https://scriptingapp.github.io/zh/guide/Quick%20Start) 的 iOS 脚本合集，全部为 TypeScript / TSX 源码，无需构建步骤。仓库遵循 [Scripting 第三方自发发布规范](https://github.com/ScriptingApp/scripting-app-development/blob/main/references/publishing-and-discovery.md)：根目录提供 `scripting-repo.json`，每个脚本独立存放在 `scripts/<slug>/` 目录，并已添加 `scripting-script` topic。

## 脚本列表

| 脚本 | Slug | 版本 | 目录 | 能力 | 标签 |
| --- | --- | --- | --- | --- | --- |
| [家庭设备看板](./scripts/family-device-dashboard) | `family-device-dashboard` | 2.5.2 | `scripts/family-device-dashboard` | App 内页面、桌面小组件、App Intents | `dashboard` `homelab` `network` `widget` |
| [A股指数看板](./scripts/a-share-index-dashboard) | `a-share-index-dashboard` | 2.9.3 | `scripts/a-share-index-dashboard` | App 内页面、桌面小组件、App Intents | `finance` `stocks` `dashboard` `widget` |

### 家庭设备看板 2.5

纯净渐变 + 液态玻璃风格局域网设备看板。支持常规 NAS 多端口探活、健康 JSON 接口、HTTP 可达探针、自定义设备管理、渐变主题切换、防遮挡紧凑布局、小组件内手动刷新，以及应用内 GitHub 远程版本检查与更新跳转。2.4 优化了 Storage 复杂结构的 JSON 持久化，并通过 App Group 文件在 App 与小组件之间同步探活历史；2.5 新增版本检测与 GitHub 远程更新入口。首次运行需在 App 内配置设备地址（默认示例为 `192.168.1.x` 局域网地址）。

文件：`index.tsx`、`widget.tsx`、`app_intents.tsx`、`shared.ts`、`script.json`。

### A股指数看板 2.9

原生分组风格 A 股指数看板（小组件保留液态玻璃风格）：上证指数、深证成指、创业板指、沪深300、上证50、中证500 六大指数，展示近 5/10/20/30/60 日走势、涨跌幅、成交额与智能刷新；支持在小组件内刷新、切换周期、切换主指数，并内置 GitHub 更新检查（远程源为本仓库 `scripts/a-share-index-dashboard`）。行情数据来自新浪财经公开接口。

文件：`index.tsx`、`widget.tsx`、`app_intents.tsx`、`data.ts`、`ui.tsx`、`script.json`。

## 安装

- **Scripting 脚本市场 / 索引**：仓库已添加 `scripting-script` topic，官方发现工作流（每 30 分钟扫描一次）收录后，可直接在 Scripting 中按名称或 slug 搜索安装。第三方收录条目信任级别为 `unverified`，属于社区第三方脚本。
- **从 GitHub 源安装**：在 Scripting 脚本设置中配置远程源，仓库填写 `https://github.com/zpiz/scripting`，分支 `main`，子目录分别填写 `scripts/family-device-dashboard` 或 `scripts/a-share-index-dashboard`。
- **手动安装**：将对应目录下的 `script.json` 及全部 `.ts` / `.tsx` 文件复制到同一个 Scripting 脚本项目根目录，保持文件名不变；`index.tsx` 与 `widget.tsx` 通过相对路径引用公共模块，不能拆到不同目录。

## 仓库结构

```text
.
├── scripting-repo.json          # 多脚本清单（schemaVersion 1）
├── scripts/
│   ├── family-device-dashboard/ # 家庭设备看板 2.5.2
│   └── a-share-index-dashboard/ # A股指数看板 2.9.3
├── .github/workflows/validate.yml
├── LICENSE
└── README.md
```

## 校验与打包

每天北京时间 08:00（UTC 00:00）定时触发，也可在 Actions 页面手动触发 `Validate and package scripts`：

1. 严格校验 `scripting-repo.json`（slug 格式、路径、标签、唯一性）与各脚本的 `script.json`（必填字段、SemVer 版本、入口文件）。
2. 按官方格式生成确定性的 `.scripting` 归档。
3. 将生成的 `.scripting` 文件上传为工作流产物。

本地校验：

```bash
python3 .github/scripts/validate_and_package.py dist
```

## 说明

- 仓库中不包含任何 API Key、Token、Cookie 或账号凭据。
- 家庭设备看板会在局域网内发起 HTTP 探活请求，A股指数看板会访问新浪财经公开接口，均需在 Scripting 中允许相应网络访问。
- 小组件刷新时机由 iOS WidgetKit 决定。

## License

[MIT](./LICENSE)
