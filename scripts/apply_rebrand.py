#!/usr/bin/env python3
"""Apply full Traffic Monitor rebranding across clash-verge-rev, mihomo, and clash-verge-service-ipc."""

import json
import re
import sys
from pathlib import Path


def replace_exact(path: Path, replacements, optional: bool = False):
    text = path.read_text(encoding="utf-8")
    orig = text
    for old, new in replacements:
        if not optional and old not in text:
            raise AssertionError(f"Pattern not found in {path}: {old!r}")
        text = text.replace(old, new)
    if text != orig:
        path.write_text(text, encoding="utf-8")
        print(f"Updated {path}")


def rebrand_mihomo(mihomo_dir: Path):
    replace_exact(mihomo_dir / "constant/version.go", [
        ('MihomoName = "mihomo"', 'MihomoName = "traffic-monitor-core"'),
    ])
    replace_exact(mihomo_dir / "constant/path.go", [
        ('const Name = "mihomo"', 'const Name = "traffic-monitor-core"'),
        ('// on Unix systems, `$HOME/.config/mihomo`.', '// on Unix systems, `$HOME/.config/traffic-monitor-core`.'),
        ('// on Windows, `%USERPROFILE%/.config/mihomo`.', '// on Windows, `%USERPROFILE%/.config/traffic-monitor-core`.'),
        ('return "mihomo"', 'return "traffic-monitor-core"'),
    ])
    replace_exact(mihomo_dir / "main.go", [
        ('flag.BoolVar(&version, "v", false, "show current version of mihomo")',
         'flag.BoolVar(&version, "v", false, "show current version of traffic-monitor-core")'),
        ('fmt.Printf("Mihomo Meta %s %s %s with %s %s\\n",',
         'fmt.Printf("Traffic Monitor Core %s %s %s with %s %s\\n",'),
    ])
    replace_exact(mihomo_dir / "hub/route/server.go", [
        ('render.JSON(w, r, render.M{"hello": "mihomo"})',
         'render.JSON(w, r, render.M{"hello": "traffic-monitor-core"})'),
    ])
    replace_exact(mihomo_dir / "hub/route/ctxkeys.go", [
        ('return "mihomo context key " + string(c)',
         'return "traffic-monitor-core context key " + string(c)'),
    ])
    replace_exact(mihomo_dir / "config/config.go", [
        ('// Config is mihomo config manager', '// Config is traffic-monitor-core config manager'),
        ('GlobalUA:          "clash.meta/" + C.Version,', 'GlobalUA:          "TrafficMonitor/" + C.Version,'),
    ])
    replace_exact(mihomo_dir / "listener/sing_tun/server.go", [
        ('TableName:              "mihomo",', 'TableName:              "traffic_monitor",'),
    ], optional=True)
    replace_exact(mihomo_dir / "Makefile", [
        ('NAME=mihomo', 'NAME=traffic-monitor-core'),
    ])
    (mihomo_dir / "README.md").write_text(
        "# Traffic Monitor Core\n\nNetwork traffic routing and monitoring core engine.\n",
        encoding="utf-8",
    )


def rebrand_service(svc_dir: Path):
    replace_exact(svc_dir / "Cargo.toml", [
        ('name = "clash-verge-service"', 'name = "traffic-monitor-service"'),
        ('name = "clash-verge-service-install"', 'name = "traffic-monitor-service-install"'),
        ('name = "clash-verge-service-uninstall"', 'name = "traffic-monitor-service-uninstall"'),
    ])
    replace_exact(svc_dir / "src/channel.rs", [
        ('service_slug: "clash-verge-service"', 'service_slug: "traffic-monitor-service"'),
        ('windows_service_name: "clash_verge_service"', 'windows_service_name: "traffic_monitor_service"'),
        ('service_display_name: "Clash Verge Service"', 'service_display_name: "Traffic Monitor Service"'),
        ('macos_app_bundle_id: "io.github.clash-verge-rev.clash-verge-rev"', 'macos_app_bundle_id: "com.trafficmonitor.app"'),
        ('macos_service_id: "io.github.clash-verge-rev.clash-verge-rev.service"', 'macos_service_id: "com.trafficmonitor.app.service"'),
        ('starts_with("clash-verge-service")', 'starts_with("traffic-monitor-service")'),
        ('starts_with("clash_verge_service")', 'starts_with("traffic_monitor_service")'),
    ])
    replace_exact(svc_dir / "src/lib.rs", [
        ('"/var/run/clash-verge-service/service.sock"', '"/var/run/traffic-monitor-service/service.sock"'),
        ('"/run/clash-verge-service/service.sock"', '"/run/traffic-monitor-service/service.sock"'),
        (r'r"\\.\pipe\clash-verge-service"', r'r"\\.\pipe\traffic-monitor-service"'),
        ('"/tmp/clash-verge-service-ipc-test/service.sock"', '"/tmp/traffic-monitor-service-ipc-test/service.sock"'),
        (r'r"\\.\pipe\clash-verge-service-test"', r'r"\\.\pipe\traffic-monitor-service-test"'),
    ])
    replace_exact(svc_dir / "src/core/paths.rs", [
        ('"/run/clash-verge-service"', '"/run/traffic-monitor-service"'),
        ('"clash-verge-service-ipc-test-state"', '"traffic-monitor-service-ipc-test-state"'),
        ('"verge-mihomo.sock"', '"traffic-monitor-core.sock"'),
        (r'r"\\.\pipe\verge-mihomo-{}-{}"', r'r"\\.\pipe\traffic-monitor-core-{}-{}"'),
        ('"/tmp/clash-verge-service-ipc-test"', '"/tmp/traffic-monitor-service-ipc-test"'),
        ('"/var/run/clash-verge-service"', '"/var/run/traffic-monitor-service"'),
        ('"/var/run/clash-verge-service/users/501/verge-mihomo.sock"', '"/var/run/traffic-monitor-service/users/501/traffic-monitor-core.sock"'),
        (r'r"\\.\pipe\verge-mihomo-test-"', r'r"\\.\pipe\traffic-monitor-core-test-"'),
        ('"verge-mihomo-production"', '"traffic-monitor-core-production"'),
    ])
    replace_exact(svc_dir / "src/core/paths/windows.rs", [
        ('"clash-verge-service.exe"', '"traffic-monitor-service.exe"'),
    ])
    replace_exact(svc_dir / "src/core/installation.rs", [
        ('format!("verge-mihomo{}"', 'format!("traffic-monitor-core{}"'),
        ('format!("verge-mihomo-alpha{}"', 'format!("traffic-monitor-core-alpha{}"'),
    ])
    replace_exact(svc_dir / "src/core/manager.rs", [
        ('"verge-mihomo.sock"', '"traffic-monitor-core.sock"'),
    ])
    replace_exact(svc_dir / "src/bin/install_service.rs", [
        ('"clash-verge-service.exe"', '"traffic-monitor-service.exe"'),
        ('"clash-verge-service"', '"traffic-monitor-service"'),
        ('["verge-mihomo", "verge-mihomo-alpha"]', '["traffic-monitor-core", "traffic-monitor-core-alpha"]'),
        ('"Clash Verge Service helps to launch Clash Core"', '"Traffic Monitor Service manages the network traffic monitoring core"'),
    ])
    replace_exact(svc_dir / "src/bin/uninstall_service.rs", [
        ('"clash-verge-service"', '"traffic-monitor-service"'),
        ('"clash-verge-service.exe"', '"traffic-monitor-service.exe"'),
    ])
    replace_exact(svc_dir / "src/bin/service.rs", [
        ('"Clash Verge Service - Standalone Mode"', '"Traffic Monitor Service - Standalone Mode"'),
    ])
    replace_exact(svc_dir / "resources/info.plist.tmpl", [
        ('<string>clash-verge-service</string>', '<string>traffic-monitor-service</string>'),
    ])
    replace_exact(svc_dir / "resources/installer.nsi", [
        ('ClashVergeServiceInstaller.exe', 'TrafficMonitorServiceInstaller.exe'),
        ('ClashVergeService', 'TrafficMonitorService'),
        ('clash-verge-service-install.exe', 'traffic-monitor-service-install.exe'),
    ])
    replace_exact(svc_dir / "resources/openrc_service.tmpl", [
        ('description="Clash Verge Service helps to launch Clash Core."',
         'description="Traffic Monitor Service manages the network traffic monitoring core."'),
    ])
    replace_exact(svc_dir / "resources/systemd_service_unit.tmpl", [
        ('Description=Clash Verge Service helps to launch Clash Core.',
         'Description=Traffic Monitor Service manages the network traffic monitoring core.'),
    ])


def rebrand_app(repo: Path):
    p = repo / "src-tauri/tauri.conf.json"
    cfg = json.loads(p.read_text(encoding="utf-8"))
    cfg["productName"] = "流量监控"
    cfg["identifier"] = "com.trafficmonitor.app"
    cfg["bundle"]["longDescription"] = "网络流量实时监控与连接分析工具"
    cfg["bundle"]["shortDescription"] = "流量监控"
    cfg["bundle"]["publisher"] = "Traffic Monitor"
    cfg["bundle"]["externalBin"] = ["sidecar/traffic-monitor-core", "sidecar/traffic-monitor-core-alpha"]
    cfg["bundle"]["createUpdaterArtifacts"] = False
    cfg["plugins"]["updater"]["endpoints"] = []
    cfg["plugins"]["deep-link"]["desktop"]["schemes"] = ["traffic-monitor"]
    p.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    p = repo / "src-tauri/tauri.macos.conf.json"
    cfg = json.loads(p.read_text(encoding="utf-8"))
    cfg["identifier"] = "com.trafficmonitor.app"
    cfg["productName"] = "流量监控"
    # Tauri signs the embedded cores and seals the app before creating the DMG.
    # The upstream sandbox inheritance and app group do not belong to this app.
    macos = cfg["bundle"]["macOS"]
    macos["signingIdentity"] = "-"
    macos.pop("entitlements", None)
    p.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    p = repo / "src-tauri/tauri.macos.debug.conf.json"
    if p.exists():
        replace_exact(p, [
            ("io.github.clash-verge-rev.clash-verge-rev", "com.trafficmonitor.app"),
            ("Clash Verge", "流量监控"),
        ], optional=True)

    p = repo / "src-tauri/tauri.windows.conf.json"
    cfg = json.loads(p.read_text(encoding="utf-8"))
    cfg["identifier"] = "com.trafficmonitor.app"
    p.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    p = repo / "src-tauri/tauri.linux.conf.json"
    cfg = json.loads(p.read_text(encoding="utf-8"))
    cfg["identifier"] = "com.trafficmonitor.app"
    # RPM and Debian require an ASCII package name. Keep the desktop label localized.
    cfg["productName"] = "traffic-monitor"
    for fmt in ("deb", "rpm"):
        package = cfg["bundle"]["linux"][fmt]
        package["desktopTemplate"] = "./packages/linux/traffic-monitor.desktop"
        # Upstream migration rules must not make the package conflict with itself.
        for key in ("provides", "conflicts", "replaces", "obsoletes"):
            package.pop(key, None)
    cfg["bundle"]["externalBin"] = [
        "./sidecar/traffic-monitor-service",
        "./sidecar/traffic-monitor-service-install",
        "./sidecar/traffic-monitor-service-uninstall",
        "./sidecar/traffic-monitor-core",
        "./sidecar/traffic-monitor-core-alpha",
    ]
    p.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    root_cargo = repo / "Cargo.toml"
    t = root_cargo.read_text(encoding="utf-8")
    if "exclude = [" not in t:
        t = t.replace('resolver = "2"', 'exclude = ["vendor/clash-verge-service-ipc"]\nresolver = "2"', 1)
        root_cargo.write_text(t, encoding="utf-8")

    replace_exact(repo / "package.json", [('"name": "clash-verge"', '"name": "traffic-monitor"')])
    replace_exact(repo / "src/index.html", [('<title>Clash Verge</title>', '<title>流量监控</title>')])

    tauri_cargo = repo / "src-tauri/Cargo.toml"
    tc = tauri_cargo.read_text(encoding="utf-8")
    tc = tc.replace('name = "clash-verge"', 'name = "traffic-monitor"', 1)
    tc = tc.replace('description = "clash verge"', 'description = "Traffic Monitor"', 1)
    tc = tc.replace('repository = "https://github.com/clash-verge-rev/clash-verge-rev.git"', 'repository = ""', 1)
    tc = tc.replace('default-run = "clash-verge"', 'default-run = "traffic-monitor"', 1)
    tc = re.sub(
        r'clash_verge_service_ipc\s*=\s*\{[^\n]+\}',
        'clash_verge_service_ipc = { path = "../vendor/clash-verge-service-ipc", version = "2.8.2", default-features = false, features = ["client"] }',
        tc,
        count=1,
    )
    tauri_cargo.write_text(tc, encoding="utf-8")

    replace_exact(repo / "src-tauri/packages/macos/info_merge.plist", [
        ("io.github.clash-verge-rev.clash-verge-rev.service", "com.trafficmonitor.app.service"),
    ])

    desktop_src = repo / "src-tauri/packages/linux/clash-verge.desktop"
    desktop_dst = repo / "src-tauri/packages/linux/traffic-monitor.desktop"
    if desktop_src.exists():
        desktop_dst.write_text(
            desktop_src.read_text(encoding="utf-8")
            .replace("x-scheme-handler/clash;", "x-scheme-handler/traffic-monitor;")
            .replace("Name={{{name}}}", "Name=流量监控"),
            encoding="utf-8",
        )
        desktop_src.unlink()

    for sh in [
        "src-tauri/packages/linux/post-install.sh",
        "src-tauri/packages/linux/post-install-rpm.sh",
        "src-tauri/packages/linux/pre-remove.sh",
    ]:
        replace_exact(repo / sh, [
            ("clash-verge-service", "traffic-monitor-service"),
            ("Clash Verge.desktop", "流量监控.desktop"),
            ("clash-verge.desktop", "traffic-monitor.desktop"),
        ], optional=True)

    replace_exact(repo / "src-tauri/packages/windows/installer.nsi", [
        ("clash_verge_service", "traffic_monitor_service"),
        ("clash-verge-service.exe", "traffic-monitor-service.exe"),
        ("clash-verge-service-install.exe", "traffic-monitor-service-install.exe"),
        ("verge-mihomo-alpha.exe", "traffic-monitor-core-alpha.exe"),
        ("verge-mihomo.exe", "traffic-monitor-core.exe"),
        ("clash-meta-alpha.exe", "traffic-monitor-core-alpha.exe"),
        ("clash-meta.exe", "traffic-monitor-core.exe"),
    ])

    prebuild = repo / "scripts/prebuild.mjs"
    replace_exact(prebuild, [
        ("'verge-mihomo-alpha'", "'traffic-monitor-core-alpha'"),
        ("verge-mihomo-alpha-${SIDECAR_HOST}", "traffic-monitor-core-alpha-${SIDECAR_HOST}"),
        ("'verge-mihomo'", "'traffic-monitor-core'"),
        ("verge-mihomo-${SIDECAR_HOST}", "traffic-monitor-core-${SIDECAR_HOST}"),
        ("'clash-verge-service*'", "'traffic-monitor-service*'"),
        ("'clash-verge-service-install*'", "'traffic-monitor-service-install*'"),
        ("'clash-verge-service-uninstall*'", "'traffic-monitor-service-uninstall*'"),
        ("'clash-verge-service'", "'traffic-monitor-service'"),
        ("'clash-verge-service-install'", "'traffic-monitor-service-install'"),
        ("'clash-verge-service-uninstall'", "'traffic-monitor-service-uninstall'"),
    ])
    pb = prebuild.read_text(encoding="utf-8")
    go_builder = """
async function buildLocalCore(binInfo) {
  const { targetFile } = binInfo
  const sidecarPath = path.join(SIDECAR_DIR, targetFile)
  await fsp.mkdir(SIDECAR_DIR, { recursive: true })
  if (!FORCE && fs.existsSync(sidecarPath)) {
    log_info(`Local core already exists: ${targetFile}`)
    return
  }
  const vendorCoreDir = path.join(cwd, 'vendor', 'mihomo')
  if (!fs.existsSync(vendorCoreDir)) {
    throw new Error(`Missing vendor/mihomo directory at ${vendorCoreDir}`)
  }
  const goosMap = { win32: 'windows', darwin: 'darwin', linux: 'linux' }
  const goarchMap = { x64: 'amd64', arm64: 'arm64', ia32: '386', arm: 'arm', riscv64: 'riscv64', loong64: 'loong64' }
  const goos = goosMap[platform]
  const goarch = goarchMap[arch]
  if (!goos || !goarch) {
    throw new Error(`Unsupported Go target for ${platform}-${arch}`)
  }
  const version = '1.0.0'
  const buildTime = new Date().toUTCString()
  const ldflags = `-X "github.com/metacubex/mihomo/constant.Version=${version}" -X "github.com/metacubex/mihomo/constant.BuildTime=${buildTime}" -w -s -buildid=`
  log_info(`Building local core ${targetFile} (GOOS=${goos} GOARCH=${goarch})...`)
  execFileSync(
    'go',
    ['build', '-buildvcs=false', '-tags', 'with_gvisor', '-trimpath', '-ldflags', ldflags, '-o', sidecarPath, '.'],
    {
      cwd: vendorCoreDir,
      stdio: 'inherit',
      env: { ...process.env, CGO_ENABLED: '0', GOOS: goos, GOARCH: goarch },
    },
  )
  if (platform !== 'win32') await fsp.chmod(sidecarPath, 0o755)
  log_success(`Built local core: ${targetFile}`)
}
"""
    anchor = "async function resolveSidecar(binInfo) {"
    assert anchor in pb
    pb = pb.replace(anchor, go_builder + "\n" + anchor, 1)
    old_tasks = """  {
    name: 'traffic-monitor-core-alpha',
    func: () =>
      getLatestAlphaVersion().then(() => resolveSidecar(mihomoAlpha())),
    retry: 5,
  },
  {
    name: 'traffic-monitor-core',
    func: () => getLatestReleaseVersion().then(() => resolveSidecar(mihomo())),
    retry: 5,
  },"""
    new_tasks = """  {
    name: 'traffic-monitor-core-alpha',
    func: () => buildLocalCore(mihomoAlpha()),
    retry: 2,
  },
  {
    name: 'traffic-monitor-core',
    func: () => buildLocalCore(mihomo()),
    retry: 2,
  },"""
    assert old_tasks in pb
    pb = pb.replace(old_tasks, new_tasks, 1)
    prebuild.write_text(pb, encoding="utf-8")

    rust_replacements = {
        "src-tauri/src/cmd/service.rs": [
            ('"verge-mihomo.exe"', '"traffic-monitor-core.exe"'),
            ("verge-mihomo.exe:", "traffic-monitor-core.exe:"),
        ],
        "src-tauri/src/config/clash.rs": [("# Generated by Clash Verge", "# Generated by Traffic Monitor")],
        "src-tauri/src/config/config.rs": [("# Generated by Clash Verge", "# Generated by Traffic Monitor")],
        "src-tauri/src/config/profiles.rs": [("# Profiles Config for Clash Verge", "# Profiles Config for Traffic Monitor")],
        "src-tauri/src/config/verge.rs": [
            ('&["verge-mihomo", "verge-mihomo-alpha"]', '&["traffic-monitor-core", "traffic-monitor-core-alpha"]'),
            ("'verge-mihomo'", "'traffic-monitor-core'"),
            ('"verge-mihomo"', '"traffic-monitor-core"'),
            ("# Clash Verge Config", "# Traffic Monitor Config"),
        ],
        "src-tauri/src/core/manager/config.rs": [("# Clash Verge Runtime", "# Traffic Monitor Runtime")],
        "src-tauri/src/core/manager/lifecycle.rs": [('"verge-mihomo.exe"', '"traffic-monitor-core.exe"')],
        "src-tauri/src/core/manager/state.rs": [("process verge-mihomo", "process traffic-monitor-core")],
        "src-tauri/src/core/service.rs": [
            ("clash-verge-service-uninstall", "traffic-monitor-service-uninstall"),
            ("clash-verge-service-install", "traffic-monitor-service-install"),
            ("Clash Verge Service", "流量监控服务"),
            ("verge-mihomo", "traffic-monitor-core"),
            ("clash-verge-service.sock", "traffic-monitor-service.sock"),
        ],
        "src-tauri/src/core/tray/mod.rs": [('"Clash Verge {}\\n{}: {}\\n{}: {}\\n{}: {}"', '"流量监控 {}\\n{}: {}\\n{}: {}\\n{}: {}"')],
        "src-tauri/src/lib.rs": [('window.set_title("Clash Verge")', 'window.set_title("流量监控")')],
        "src-tauri/src/utils/dirs.rs": [
            ("io.github.clash-verge-rev.clash-verge-rev", "com.trafficmonitor.app"),
            ("clash-verge-service", "traffic-monitor-service"),
            ("verge-mihomo", "traffic-monitor-core"),
        ],
        "src-tauri/src/utils/init.rs": [
            ("# Clash Verge DNS Config", "# Traffic Monitor DNS Config"),
            ("# Clash Verge", "# Traffic Monitor"),
            ("Software\\\\Classes\\\\Clash", "Software\\\\Classes\\\\TrafficMonitor"),
            ('&"Clash Verge"', '&"流量监控"'),
            ('&"Clash Verge URL Scheme Protocol"', '&"Traffic Monitor URL Scheme Protocol"'),
            ('"clash-verge.desktop"', '"traffic-monitor.desktop"'),
            ('&["clash", "clash-verge"]', '&["traffic-monitor"]'),
        ],
        "src-tauri/src/utils/macos_launch_guard.rs": [
            ("Clash Verge.app", "流量监控.app"),
            ("/Contents/MacOS/clash-verge", "/Contents/MacOS/traffic-monitor"),
        ],
        "src-tauri/src/utils/resolve/window.rs": [('.title("Clash Verge")', '.title("流量监控")')],
        "src-tauri/src/utils/schtasks.rs": [
            ("Clash Verge Auto Launch", "Traffic Monitor Auto Launch"),
            ("Clash Verge (Admin)", "流量监控 (管理员)"),
            ("Clash Verge.lnk", "流量监控.lnk"),
            ('"Clash Verge"', '"流量监控"'),
            ("run Clash Verge as administrator", "run Traffic Monitor as administrator"),
        ],
        "src-tauri/src/utils/startup.rs": [("Clash Verge could not start.", "流量监控启动失败。")],
    }
    for rel, reps in rust_replacements.items():
        replace_exact(repo / rel, reps)

    for yml in sorted((repo / "crates/clash-verge-i18n/locales").glob("*.yml")):
        t = yml.read_text(encoding="utf-8")
        if yml.name == "zh.yml":
            rules = [
                ("Clash Verge 服务", "流量监控服务"), ("Clash Verge", "流量监控"),
                ("系统代理守卫", "系统接管守卫"), ("系统代理", "系统接管"),
                ("订阅", "配置源"), ("代理", "流量通道"),
            ]
        elif yml.name == "zhtw.yml":
            rules = [
                ("Clash Verge 服務", "流量監控服務"), ("Clash Verge", "流量監控"),
                ("系統代理守衛", "系統接管守衛"), ("系統代理", "系統接管"),
                ("訂閱", "配置源"), ("代理", "流量通道"),
            ]
        else:
            rules = [
                ("Clash Verge Rev", "Traffic Monitor"), ("Clash Verge", "Traffic Monitor"),
                ("Clash Core", "Monitor Core"), ("System Proxy", "System Routing"),
                ("System proxy", "System routing"), ("system proxy", "system routing"),
                ("Proxy", "Channel"), ("proxy", "channel"), ("Clash", "Monitor"),
            ]
        for old, new in rules:
            t = t.replace(old, new)
        yml.write_text(t, encoding="utf-8")

    replace_exact(repo / "src/components/setting/mods/clash-core-viewer.tsx", [
        ("name: 'Mihomo',", "name: 'Monitor Core',"),
        ("core: 'verge-mihomo',", "core: 'traffic-monitor-core',"),
        ("name: 'Mihomo Alpha',", "name: 'Monitor Core Alpha',"),
        ("core: 'verge-mihomo-alpha',", "core: 'traffic-monitor-core-alpha',"),
        ("const { clash_core = 'verge-mihomo' } = verge ?? {}", "const { clash_core = 'traffic-monitor-core' } = verge ?? {}"),
    ])
    replace_exact(repo / "src/components/setting/mods/tun-viewer.tsx", [
        ("device: OS === 'macos' ? 'utun1024' : 'Mihomo',", "device: OS === 'macos' ? 'utun1024' : 'TrafficMonitor',"),
        ("device: clash?.tun.device ?? (OS === 'macos' ? 'utun1024' : 'Mihomo'),", "device: clash?.tun.device ?? (OS === 'macos' ? 'utun1024' : 'TrafficMonitor'),"),
        (": 'Mihomo'", ": 'TrafficMonitor'"),
        ('placeholder="Mihomo"', 'placeholder="TrafficMonitor"'),
    ], optional=True)
    replace_exact(repo / "src/hooks/use-clash.ts", [("`${versionData.version} Mihomo`", "`${versionData.version} Core`")])
    replace_exact(repo / "src/components/layout/notice-manager.tsx", [
        ("'https://clash-verge-rev.github.io/faq/windows.html#service-core-permissions'", "''"),
        ("process verge-mihomo(?:-alpha|-al)?", "process traffic-monitor-core(?:-alpha|-al)?"),
    ])
    replace_exact(repo / "src/components/layout/notice-manager.test.ts", [("process verge-mihomo", "process traffic-monitor-core")])
    replace_exact(repo / "src/components/profile/rules-editor-viewer.tsx", [("example: 'mihomo',", "example: 'traffic-monitor-core',")])
    replace_exact(repo / "src/services/api.ts", [("return 'clash-verge-rev'", "return 'traffic-monitor'")])
    replace_exact(repo / "src/pages/settings.tsx", [
        ("openExternalUrl('https://github.com/clash-verge-rev/clash-verge-rev').catch(\n      onError,\n    )", "Promise.resolve()"),
        ("openExternalUrl('https://clash-verge-rev.github.io/index.html').catch(\n      onError,\n    )", "Promise.resolve()"),
        ("openExternalUrl('https://t.me/clash_verge_re').catch(onError)", "Promise.resolve()"),
    ], optional=True)
    replace_exact(repo / "src/pages/home.tsx", [
        ("openExternalUrl('https://clash-verge-rev.github.io/index.html').catch(", "Promise.resolve().catch("),
    ], optional=True)
    replace_exact(repo / "src/components/setting/mods/update-viewer.tsx", [
        ("`https://github.com/clash-verge-rev/clash-verge-rev/releases/tag/v${updateInfo?.version}`", "''"),
    ], optional=True)

    placeholder_re = re.compile(r"(\{\{[^}]+\}\})")
    zh_rules = [
        ("Clash Verge Rev", "流量监控"), ("Clash Verge 服务", "流量监控服务"), ("Clash Verge", "流量监控"),
        ("Clash Meta", "监控内核"), ("Clash 内核", "监控内核"), ("Clash 配置", "核心配置"),
        ("Clash 字段", "核心字段"), ("Clash 端口", "监听端口"), ("Clash 信息", "内核信息"),
        ("Clash 日志", "运行日志"), ("Clash ", "监控内核 "), ("Clash", "流量监控"),
        ("Mihomo Alpha", "监控内核 Alpha"), ("Mihomo", "监控内核"), ("mihomo", "监控内核"),
        ("Verge 设置", "基础设置"), ("Verge 配置", "应用配置"), ("Verge", "流量监控"),
        ("系统代理守卫", "系统接管守卫"), ("系统代理", "系统接管"), ("代理模式", "路由模式"),
        ("代理组", "通道组"), ("代理节点", "流量通道"), ("代理链", "通道链"),
        ("代理设置", "通道设置"), ("代理规则", "路由规则"), ("代理端口", "监听端口"),
        ("绕过代理", "直连绕过"), ("全局代理", "全局接管"), ("代理", "流量通道"),
        ("订阅链接", "配置源链接"), ("订阅", "配置源"),
    ]
    zhtw_rules = [
        ("Clash Verge Rev", "流量監控"), ("Clash Verge 服務", "流量監控服務"), ("Clash Verge", "流量監控"),
        ("Clash Meta", "監控核心"), ("Clash 核心", "監控核心"), ("Clash 內核", "監控核心"),
        ("Clash", "流量監控"), ("Mihomo", "監控核心"), ("mihomo", "監控核心"), ("Verge", "流量監控"),
        ("系統代理", "系統接管"), ("代理模式", "路由模式"), ("代理組", "通道組"),
        ("代理節點", "流量通道"), ("代理", "流量通道"), ("訂閱", "配置源"),
    ]
    en_rules = [
        ("Clash Verge Rev", "Traffic Monitor"), ("Clash Verge Service", "Traffic Monitor Service"),
        ("Clash Verge", "Traffic Monitor"), ("Clash Meta", "Monitor Core"), ("Clash Core", "Monitor Core"),
        ("Clash core", "Monitor core"), ("Clash Info", "Core Info"), ("Clash Field", "Core Field"),
        ("Clash Port", "Listen Port"), ("Clash Config", "Core Config"), ("Clash Mode", "Routing Mode"),
        ("Clash", "Traffic Monitor"), ("Mihomo Alpha", "Monitor Core Alpha"), ("Mihomo", "Monitor Core"),
        ("mihomo", "monitor-core"), ("Verge", "Traffic Monitor"),
        ("System Proxy", "System Routing"), ("System proxy", "System routing"), ("system proxy", "system routing"),
        ("Proxy Groups", "Channel Groups"), ("Proxy Group", "Channel Group"), ("Proxy Mode", "Routing Mode"),
        ("Proxy Chain", "Channel Chain"), ("Proxies", "Channels"), ("proxies", "channels"),
        ("Proxy", "Channel"), ("proxy", "channel"),
    ]

    def apply_rules(text: str, rules):
        parts = placeholder_re.split(text)
        for i in range(0, len(parts), 2):
            for old, new in rules:
                parts[i] = parts[i].replace(old, new)
        return "".join(parts)

    def transform(obj, rules):
        if isinstance(obj, dict):
            return {k: transform(v, rules) for k, v in obj.items()}
        if isinstance(obj, list):
            return [transform(x, rules) for x in obj]
        if isinstance(obj, str):
            return apply_rules(obj, rules)
        return obj

    for ldir in sorted((repo / "src/locales").iterdir()):
        if not ldir.is_dir():
            continue
        rules = zh_rules if ldir.name == "zh" else (zhtw_rules if ldir.name == "zhtw" else en_rules)
        for jf in sorted(ldir.glob("*.json")):
            data = json.loads(jf.read_text(encoding="utf-8"))
            jf.write_text(json.dumps(transform(data, rules), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Usage: apply_rebrand.py <clash-verge-rev-dir>")
    repo = Path(sys.argv[1]).resolve()
    rebrand_mihomo(repo / "vendor/mihomo")
    rebrand_service(repo / "vendor/clash-verge-service-ipc")
    rebrand_app(repo)
    print("Rebrand completed successfully!")


if __name__ == "__main__":
    main()
