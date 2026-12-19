# 流量监控 (Traffic Monitor)

跨平台网络流量实时监控、连接分析与路由管理工具。

## 自动构建与发布

工作流位于 `.github/workflows/release.yml`。三个源码仓库的提交固定在 `scripts/prepare.sh` 中，升级时需要同时验证品牌替换脚本。
1. 拉取基础工程、内核 (`vendor/mihomo`) 与系统服务 (`vendor/clash-verge-service-ipc`) 源码
2. 执行 `scripts/apply_rebrand.py` 完成全量品牌替换（应用名、Bundle ID、进程/服务名、内核标识、15 套多语言文案）
3. 执行 `scripts/build_icons.py` 生成整套「流量监控」应用图标（`.icns` / `.ico` / PNG / 8 套托盘图标 / macOS DMG 背景 / 前端 SVG）
4. 本地编译定制版 `traffic-monitor-core` 内核与 `traffic-monitor-service` 系统服务
5. GitHub Actions 仅构建 macOS Apple Silicon（ARM64）的 DMG 安装包。

### 触发方式

仓库转为公开时自动构建一次。公开后，推送到 `main` 或手动运行工作流可在 Artifacts 中下载 `traffic-monitor-macos-arm64`。推送 `v*.*.*` 标签时同时发布到 GitHub Release。私有仓库跳过构建以避免消耗付费额度。

## 安装与验证

从对应构建的 Artifacts 下载 ZIP 并解压，测试版包含 DMG 和同名的 `.sha256` 文件。在解压目录打开终端，运行以下命令核对文件完整性。

```bash
shasum -a 256 -c ./*.dmg.sha256
```

校验通过后，打开 DMG，把“流量监控”拖到“应用程序”，然后从“应用程序”启动。默认构建使用临时签名（ad hoc），没有 Developer ID 签名和 Apple 公证。临时签名只能校验内容是否被改动，无法证明开发者身份。macOS 首次打开时仍可能阻止运行。

如果提示“已损坏”，请停止运行，检查是否装入了当前版本并验证应用签名。

```bash
codesign --verify --deep --strict --verbose=2 "/Applications/流量监控.app"
```

如果签名验证失败，请勿继续打开。签名验证通过后若系统提示无法验证开发者，请参考 [Apple 的 Mac 应用安全提示](https://support.apple.com/zh-cn/102445)。

## macOS Apple Silicon 本地验证

安装 Xcode 命令行工具、Python 3.12 和 Pillow、Go 1.26.3、Rust 1.100.1、Node.js 26.15.0、pnpm 12.29.0。在仓库根目录执行以下命令，确保 `build/app` 尚不存在。

```bash
export HUSKY=0
bash scripts/prepare.sh build/app
cd build/app
target=aarch64-apple-darwin
pnpm install --frozen-lockfile
pnpm run prebuild "$target"
cd ../..
bash scripts/build_macos.sh
```
