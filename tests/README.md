# macOS ARM64 内核验证

测试分支 `test/core-arm64` 只运行内核测试，不打包或发布应用。工作流从 [原始构建](https://github.com/thas1024/traffic-monitor/actions/runs/50489646519) 取回安装包，核对 DMG 的 SHA-256、签名和架构。测试对象是安装包里两个独立的可执行文件。切换版本时需一起更新工作流中的运行编号、文件名和校验值。若构建产物已过期，可以在本机对留存的应用运行下列测试。

```bash
bin=/Applications/流量监控.app/Contents/MacOS
python3 tests/core.py "$bin/traffic-monitor-core" "$bin/traffic-monitor-core-alpha"
python3 tests/pair.py "$bin/traffic-monitor-core" "$bin/traffic-monitor-core-alpha"
```

测试使用 Python 标准库和 OpenSSL，临时配置与本地回环流量不会读取用户订阅。控制接口和代理监听端口有可能先于转发服务就绪，启动阶段以拿到完整响应为准，记录每次预检失败。就绪后的功能测试不重试失败的传输。

- `core.py` 检查启动、配置校验、Unix 套接字、鉴权、HTTP、SOCKS、DNS、WebSocket、规则切换、重载、流量统计、64 次并发分批下载和重启。
- `pair.py` 在两个进程间测试 HTTP、SOCKS5、Shadowsocks、VMess、VLESS 和 Trojan 出站。验证 HTTPS 响应内容和上游流量计数。除 HTTP 外还测试 UDP 回显。
- `core_tun.py` 仅在临时 macOS 构建机上验证主内核创建及释放 utun。关闭自动路由和 DNS 接管，不验证整机流量转发。
- `upstream` 作业对固定版本应用相同的品牌替换，在 macOS ARM64 运行带 `with_gvisor` 的 Go 主模块测试。独立的旧版 Docker 测试模块不在 `go test ./...` 范围内。提交消息带有 `[packaged-only]` 时只验证安装包。
