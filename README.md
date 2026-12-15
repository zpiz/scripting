# YYB 账号面板（Scripting for iOS）

基于 [Scripting](https://scriptingapp.github.io/zh/guide/Quick%20Start) 的 yyb-server 账号管理面板 + 桌面小组件。全部代码为 TypeScript / TSX，无需构建步骤，复制到 Scripting 脚本项目即可运行。

## 功能

- **App 内面板（`index.tsx`）**
  - 账号列表与状态概览：有效 / 需重扫 / 已过期 / 3 天内到期提醒
  - 下拉刷新；左滑单个账号续期、删除（删除有二次确认）
  - 「全部续期」批量续期并显示进度与失败原因
  - 扫码添加账号：应用宝 / 手游助手 / 电脑管家（`qr/start → qr/poll → qr/finish`）、小程序 WMPF（`wmpf/qrcode → wmpf/poll`，登录成功自动保存）
  - 连接设置：yyb 服务地址 + API Key，保存在本机 `Storage`，可测试连接（`/yyb/api/health`）
- **桌面小组件（`widget.tsx`）**
  - 小号：有效账号数、重扫 / 过期数、3 天内到期提醒
  - 中号 / 大号：四项统计 + 账号列表（状态色点、剩余天数）
  - 锁屏（accessory）：极简摘要
  - 断网或服务不可达时显示最近一次成功的缓存并标注「缓存」

## 文件结构

三个文件必须放在**同一个脚本项目根目录**，文件名不要改：

| 文件           | 说明                                                        |
| ------------ | --------------------------------------------------------- |
| `core.ts`    | 公共模块：类型、常量、配置读写、格式化、yyb API 封装（无 UI、无副作用）                 |
| `index.tsx`  | App 内面板入口：`Navigation.present(<App />)`                   |
| `widget.tsx` | 桌面小组件入口：顶层 `await` 拉取数据后 `Widget.present(<WidgetView />)` |

`index.tsx` 与 `widget.tsx` 通过相对路径 `./core` 引入公共模块，所以三者不能拆到不同目录。

## 使用

1. 在 Scripting 中新建脚本项目，把 `index.tsx`、`widget.tsx`、`core.ts` 粘贴到项目根目录（与项目已有文件同名则替换）。
2. 运行 `index.tsx`，在「设置」中填写：
   - **服务地址**：你的 yyb-server 地址，例如 `http://192.168.x.x:7766`（代码里的默认值是示例内网地址，按需修改 `core.ts` 的 `DEFAULT_HOST`）
   - **API Key**：yyb-server 的 `X-API-Key`
3. 桌面长按 → 添加小组件 → Scripting → 编辑小组件 → 选择本脚本。若列表里没有，把 Scripting 从后台划掉重开或重新添加小组件。

> 小组件与面板共用同一份 `Storage` 配置，所以要先在 App 内运行一次面板并保存配置。

## 依赖的 yyb-server 接口

服务端要求 openapi 1.2.0 及以上，所有 `/yyb/api/*` 请求带请求头 `X-API-Key`：

| 方法     | 路径                                | 用途                               |
| ------ | --------------------------------- | -------------------------------- |
| GET    | `/yyb/api/health`                 | 测试连接                             |
| GET    | `/yyb/api/accounts`               | 账号列表                             |
| POST   | `/yyb/api/accounts/refresh?name=` | 续期                               |
| DELETE | `/yyb/api/accounts?name=`         | 删除账号                             |
| POST   | `/yyb/api/qr/start?loginSource=`  | 生成扫码二维码（1 应用宝 / 2 手游助手 / 4 电脑管家） |
| GET    | `/yyb/api/qr/poll?uuid=`          | 轮询扫码状态                           |
| POST   | `/yyb/api/qr/finish`              | 保存扫码账号                           |
| POST   | `/yyb/api/wmpf/qrcode`            | 生成小程序（WMPF）二维码                   |
| GET    | `/yyb/api/wmpf/poll?uuid=`        | 轮询 WMPF 扫码状态                     |

## 说明与限制

- 服务地址为 HTTP 明文时依赖 Scripting `fetch` 的 `allowInsecureRequest: true`（已设置）。
- 小程序（`login_source=3`）与 `needs_rescan` 的账号不支持手动续期，面板中不显示续期按钮。
- 小组件只渲染一次，不支持交互（续期、扫码、删除请回 App 内面板操作）；刷新时机由 iOS WidgetKit 决定。
- 仓库中不包含任何 API Key、token 或账号凭据；配置仅保存在设备本地 `Storage`。

## 打包为 `.scripting` 单文件（推荐用于 GitHub 发布）

`.scripting` 是 Scripting 的脚本包格式：本质是一个 ZIP，扩展名改为 `.scripting`，里面是一个以脚本名命名的顶层目录，包含 `script.json` 和全部入口 / 源码文件：

```text
YYB 账号面板.scripting (zip)
└── YYB 账号面板/
    ├── script.json
    ├── index.tsx
    ├── widget.tsx
    └── core.ts
```

- 仓库里只提交这个 `.scripting` 文件即可（如 `YYB 账号面板.scripting`）。
- **一键导入**：在 iPhone 上点击下面的链接，Scripting 会自动下载并导入脚本包（原样复制整行到 Safari 地址栏打开）：
  ```text
  scripting://import_scripts?urls=%5B%22https%3A%2F%2Fraw.githubusercontent.com%2Fzpiz%2Fscripting%2Fmain%2FYYB%2520%25E8%25B4%25A6%25E5%258F%25B7%25E9%259D%25A2%25E6%259D%25BF.scripting%22%5D
  ```
  脚本包直链：`https://raw.githubusercontent.com/zpiz/scripting/main/YYB%20%E8%B4%A6%E5%8F%B7%E9%9D%A2%E6%9D%BF.scripting`
- 也可以直接下载仓库根目录的 `YYB 账号面板.scripting`，在 Scripting 里通过文件导入。
- `script.json` 的字段参考官方 `Script.metadata` 与公开脚本包：`name`、`localizedNames`、`description`、`localizedDescriptions`、`version`、`color`、`icon`、`entry: "index.tsx"`、`runInApp: true`、`author` 等。小组件入口不需要额外字段，同目录放 `widget.tsx` 即可被识别。
- `remoteResource` 是脚本包直链字符串（同上）。App 会在脚本设置里维护 hash，**不要手写或伪造 hash**；「检查更新」会原地更新（不要用一键导入链接重装，会清掉本地配置）。
- 也可在 Scripting 的脚本设置里直接配置远程源：仓库地址 `https://github.com/zpiz/scripting`、分支/标签、仓库子目录，或 ZIP 直链；最小自动更新间隔 1800 秒。
- 如果 GitHub raw 访问慢，可以用 GitHub 文件代理镜像（如 `https://www.imarkr.com/api/github/download/zpiz/scripting/main/YYB%20%E8%B4%A6%E5%8F%B7%E9%9D%A2%E6%9D%BF.scripting`）作为脚本包 URL。

手动打包（在 `yyb账号面板/` 的上一级目录执行）：

```bash
python - <<'PY'
import zipfile
files = ["script.json", "index.tsx", "widget.tsx", "core.ts"]
with zipfile.ZipFile("YYB 账号面板.scripting", "w", zipfile.ZIP_DEFLATED) as z:
    for f in files:
        z.write("yyb账号面板/" + f, arcname="YYB 账号面板/" + f)
PY
```

## License

MIT
