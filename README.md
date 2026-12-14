# 流量监控 (Traffic Monitor)

跨平台网络流量实时监控、连接分析与路由管理工具。

## 自动构建与发布

将根目录的 `release.workflow.yml` 移动到 `.github/workflows/release.yml` 后，GitHub Actions 会自动完成以下流程并产出全平台安装包：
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
