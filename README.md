# 流量监控 (Traffic Monitor)

跨平台网络流量实时监控、连接分析与路由管理工具。

## 自动构建与发布

工作流位于 `.github/workflows/release.yml`。三个源码仓库的提交固定在 `scripts/prepare.sh` 中，升级时需要同时验证品牌替换脚本。
1. 拉取基础工程、内核 (`vendor/mihomo`) 与系统服务 (`vendor/clash-verge-service-ipc`) 源码
2. 执行 `scripts/apply_rebrand.py` 完成全量品牌替换（应用名、Bundle ID、进程/服务名、内核标识、15 套多语言文案）
3. 执行 `scripts/build_icons.py` 生成整套「流量监控」应用图标（`.icns` / `.ico` / PNG / 8 套托盘图标 / macOS DMG 背景 / 前端 SVG）
4. 本地编译定制版 `traffic-monitor-core` 内核与 `traffic-monitor-service` 系统服务
5. 打包产出与原仓库一致的安装包：
   - **macOS**：Apple Silicon (`aarch64`) & Intel (`x86_64`) `.dmg`
   - **Windows**：x64 & ARM64 NSIS `-setup.exe`
   - **Linux**：x64 `.deb` & `.rpm`

### 触发方式
- 推送代码到 `main` 或在 **Actions** 页面点击 **Run workflow**：产出物可在对应 Run 的 **Artifacts** 下载。
- 推送 `v*.*.*` 标签（如 `git tag v1.0.0 && git push origin v1.0.0`）：自动创建 GitHub Release 并上传全平台安装包。

## Linux x64 本地验证

使用 Python 3.12 和 Pillow、Go 1.26.3、Rust 1.100.1、Node.js 26.15.0、pnpm 12.29.0。系统开发依赖见工作流的 Install Linux Dependencies 步骤。以下命令从仓库根目录执行，准备脚本会新建源码目录，若目录已存在则停止。

```bash
export HUSKY=0
bash scripts/prepare.sh build/app
cd build/app
target=x86_64-unknown-linux-gnu
pnpm install --frozen-lockfile
pnpm run prebuild "$target"
pnpm exec tauri build --target "$target"
ls target/"$target"/release/bundle/{deb/*.deb,rpm/*.rpm}
```

将 `--target` 直接传给 Tauri。额外的 `--` 会将后面的参数转交给 Cargo，导致 Tauri 无法按指定架构查找构建产物。
