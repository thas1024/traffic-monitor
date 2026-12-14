#!/usr/bin/env python3
"""Generate the complete Traffic Monitor icon suite (PNG, ICO, ICNS, tray icons, DMG background, SVGs)."""

import io
import json
import shutil
import struct
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter


def make_squircle_mask(size: int, margin_ratio: float = 0.095, power: float = 4.6) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    cx = cy = (size - 1) / 2.0
    radius = size * (0.5 - margin_ratio)
    px = mask.load()
    for y in range(size):
        dy = abs(y - cy) / radius
        dy_p = dy ** power
        for x in range(size):
            dx = abs(x - cx) / radius
            val = dx ** power + dy_p
            if val <= 0.96:
                px[x, y] = 255
            elif val < 1.05:
                d = val ** (1.0 / power)
                edge = (1.0 - d) * radius
                px[x, y] = int(max(0.0, min(1.0, edge + 0.5)) * 255)
    return mask


def render_app_icon(size: int = 1024) -> Image.Image:
    bg = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw_bg = ImageDraw.Draw(bg)
    top_col, bot_col = (14, 24, 44), (7, 13, 25)
    for y in range(size):
        t = y / (size - 1)
        r = int(top_col[0] * (1 - t) + bot_col[0] * t)
        g = int(top_col[1] * (1 - t) + bot_col[1] * t)
        b = int(top_col[2] * (1 - t) + bot_col[2] * t)
        draw_bg.line([(0, y), (size, y)], fill=(r, g, b, 255))

    glow_bg = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow_bg)
    dg.ellipse([int(size * 0.16), int(size * 0.18), int(size * 0.72), int(size * 0.74)], fill=(14, 165, 233, 52))
    dg.ellipse([int(size * 0.34), int(size * 0.28), int(size * 0.86), int(size * 0.82)], fill=(16, 185, 129, 44))
    glow_bg = glow_bg.filter(ImageFilter.GaussianBlur(radius=size * 0.11))
    bg = Image.alpha_composite(bg, glow_bg)

    grid = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dgrid = ImageDraw.Draw(grid)
    step = size // 10
    for i in range(2, 9):
        pos = i * step
        dgrid.line([(int(size * 0.14), pos), (int(size * 0.86), pos)], fill=(148, 163, 184, 20), width=max(1, size // 512))
        dgrid.line([(pos, int(size * 0.14)), (pos, int(size * 0.86))], fill=(148, 163, 184, 20), width=max(1, size // 512))
    bg = Image.alpha_composite(bg, grid)

    pts = [(x * size, y * size) for x, y in [
        (0.16, 0.57), (0.29, 0.57), (0.36, 0.43), (0.43, 0.68),
        (0.52, 0.29), (0.61, 0.65), (0.69, 0.47), (0.75, 0.57), (0.84, 0.57),
    ]]
    pts2 = [(x * size, y * size) for x, y in [
        (0.16, 0.66), (0.28, 0.64), (0.38, 0.55), (0.49, 0.62),
        (0.60, 0.44), (0.71, 0.59), (0.84, 0.64),
    ]]

    area_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    da = ImageDraw.Draw(area_layer)
    da.polygon(pts2 + [(pts2[-1][0], size * 0.84), (pts2[0][0], size * 0.84)], fill=(16, 185, 129, 42))
    da.line(pts2, fill=(16, 185, 129, 150), width=max(3, int(size * 0.014)), joint="curve")
    bg = Image.alpha_composite(bg, area_layer)

    pulse_glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(pulse_glow).line(pts, fill=(34, 211, 238, 175), width=int(size * 0.052), joint="curve")
    bg = Image.alpha_composite(bg, pulse_glow.filter(ImageFilter.GaussianBlur(radius=size * 0.028)))

    pulse_fg = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dpf = ImageDraw.Draw(pulse_fg)
    stroke_w = int(size * 0.036)
    r = stroke_w / 2.0
    for i in range(len(pts) - 1):
        t = i / max(1, len(pts) - 2)
        c = (int(56 * (1 - t) + 52 * t), int(189 * (1 - t) + 211 * t), int(248 * (1 - t) + 153 * t), 255)
        dpf.line([pts[i], pts[i + 1]], fill=c, width=stroke_w)
        for px_c, py_c in (pts[i], pts[i + 1]):
            dpf.ellipse([px_c - r, py_c - r, px_c + r, py_c + r], fill=c)

    peak = pts[4]
    pr = size * 0.032
    dpf.ellipse([peak[0] - pr * 1.6, peak[1] - pr * 1.6, peak[0] + pr * 1.6, peak[1] + pr * 1.6], fill=(34, 211, 238, 95))
    dpf.ellipse([peak[0] - pr, peak[1] - pr, peak[0] + pr, peak[1] + pr], fill=(240, 253, 255, 255))

    bar_x0, bar_y_base = int(size * 0.68), int(size * 0.28)
    bar_w, bar_gap = int(size * 0.022), int(size * 0.016)
    for idx, bh in enumerate([0.045, 0.075, 0.105, 0.065]):
        bx = bar_x0 + idx * (bar_w + bar_gap)
        col = (52, 211, 153, 220) if idx >= 2 else (56, 189, 248, 200)
        dpf.rounded_rectangle([bx, bar_y_base - int(size * bh), bx + bar_w, bar_y_base], radius=bar_w // 2, fill=col)

    bg = Image.alpha_composite(bg, pulse_fg)
    mask = make_squircle_mask(size, margin_ratio=0.095, power=4.6)
    inner_mask = make_squircle_mask(size, margin_ratio=0.103, power=4.6)

    rim = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    rim_px, m_px, im_px = rim.load(), mask.load(), inner_mask.load()
    for y in range(size):
        alpha_scale = int(115 * (1 - y / (size - 1)) + 35 * (y / (size - 1)))
        for x in range(size):
            diff = m_px[x, y] - im_px[x, y]
            if diff > 0:
                rim_px[x, y] = (186, 230, 253, int(diff * alpha_scale / 255))

    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(bg, (0, 0), mask)
    return Image.alpha_composite(out, rim)


def render_tray_icon(mode: str, mono: bool, size: int = 256) -> Image.Image:
    s = size * 4
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if not mono:
        pad = int(s * 0.06)
        d.rounded_rectangle([pad, pad, s - pad, s - pad], radius=int(s * 0.24), fill=(15, 23, 42, 255), outline=(56, 189, 248, 170), width=int(s * 0.03))
        stroke_col, stroke_w = (56, 224, 242, 255), int(s * 0.095)
    else:
        stroke_col, stroke_w = (0, 0, 0, 255), int(s * 0.115)

    pts = [(x * s, y * s) for x, y in [(0.14, 0.54), (0.28, 0.54), (0.39, 0.25), (0.54, 0.77), (0.67, 0.40), (0.76, 0.54), (0.86, 0.54)]]
    r = stroke_w / 2.0
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=stroke_col, width=stroke_w)
    for px_c, py_c in pts:
        d.ellipse([px_c - r, py_c - r, px_c + r, py_c + r], fill=stroke_col)

    bx, by = int(s * 0.78), int(s * 0.78)
    if mode == "sys":
        br = int(s * 0.16)
        if mono:
            d.ellipse([bx - br - int(s * 0.04), by - br - int(s * 0.04), bx + br + int(s * 0.04), by + br + int(s * 0.04)], fill=(0, 0, 0, 0))
            d.ellipse([bx - br, by - br, bx + br, by + br], fill=(0, 0, 0, 255))
        else:
            d.ellipse([bx - br - int(s * 0.03), by - br - int(s * 0.03), bx + br + int(s * 0.03), by + br + int(s * 0.03)], fill=(15, 23, 42, 255))
            d.ellipse([bx - br, by - br, bx + br, by + br], fill=(16, 185, 129, 255))
    elif mode == "tun":
        br = int(s * 0.17)
        if mono:
            d.ellipse([bx - br - int(s * 0.04), by - br - int(s * 0.04), bx + br + int(s * 0.04), by + br + int(s * 0.04)], fill=(0, 0, 0, 0))
            d.ellipse([bx - br, by - br, bx + br, by + br], outline=(0, 0, 0, 255), width=int(s * 0.065))
            ir = int(s * 0.055)
            d.ellipse([bx - ir, by - ir, bx + ir, by + ir], fill=(0, 0, 0, 255))
        else:
            d.ellipse([bx - br - int(s * 0.03), by - br - int(s * 0.03), bx + br + int(s * 0.03), by + br + int(s * 0.03)], fill=(15, 23, 42, 255))
            d.ellipse([bx - br, by - br, bx + br, by + br], fill=(245, 158, 11, 255))
            ir = int(s * 0.07)
            d.ellipse([bx - ir, by - ir, bx + ir, by + ir], fill=(255, 251, 235, 255))

    return img.resize((size, size), Image.Resampling.LANCZOS)


def save_ico(master: Image.Image, path: Path, sizes=(16, 24, 32, 48, 64, 128, 256)):
    master.save(path, format="ICO", sizes=[(s, s) for s in sizes])


def save_icns(master_1024: Image.Image, path: Path):
    entries = [
        (b"icp4", 16), (b"icp5", 32), (b"icp6", 64), (b"ic07", 128),
        (b"ic08", 256), (b"ic09", 512), (b"ic10", 1024),
        (b"ic11", 32), (b"ic12", 64), (b"ic13", 256), (b"ic14", 512),
    ]
    chunks = []
    for ostype, dim in entries:
        buf = io.BytesIO()
        master_1024.resize((dim, dim), Image.Resampling.LANCZOS).save(buf, format="PNG", optimize=True)
        data = buf.getvalue()
        chunks.append(ostype + struct.pack(">I", len(data) + 8) + data)
    body = b"".join(chunks)
    path.write_bytes(b"icns" + struct.pack(">I", len(body) + 8) + body)


def render_dmg_background(path: Path):
    w, h = 660, 400
    img = Image.new("RGB", (w, h), (245, 247, 251))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (w, y)], fill=(int(248 * (1 - t) + 235 * t), int(250 * (1 - t) + 241 * t), int(253 * (1 - t) + 248 * t)))
    for gx in range(30, w, 30):
        for gy in range(30, h, 30):
            d.ellipse([gx - 1, gy - 1, gx + 1, gy + 1], fill=(203, 213, 225))
    cy, x1, x2, col = 170, 278, 382, (14, 165, 233)
    d.line([(x1, cy), (x2 - 8, cy)], fill=col, width=5)
    d.polygon([(x2, cy), (x2 - 18, cy - 12), (x2 - 18, cy + 12)], fill=col)
    d.rectangle([0, 0, w, 4], fill=col)
    img.save(path, format="PNG", optimize=True)


def write_frontend_svgs(fe_dir: Path):
    (fe_dir / "icon_light.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">'
        '<defs><linearGradient id="bg" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#0F172A"/><stop offset="100%" stop-color="#1E293B"/></linearGradient>'
        '<linearGradient id="w" x1="10" y1="32" x2="54" y2="32" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#38BDF8"/><stop offset="100%" stop-color="#34D399"/></linearGradient></defs>'
        '<rect x="4" y="4" width="56" height="56" rx="14" fill="url(#bg)"/>'
        '<path d="M11 36 H19 L24 27 L29 44 L34 19 L40 42 L45 30 L49 36 H53" stroke="url(#w)" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="34" cy="19" r="2.8" fill="#F0FDFF"/></svg>\n',
        encoding="utf-8",
    )
    (fe_dir / "icon_dark.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">'
        '<defs><linearGradient id="bg" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#16243D"/><stop offset="100%" stop-color="#0B1220"/></linearGradient>'
        '<linearGradient id="w" x1="10" y1="32" x2="54" y2="32" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#22D3EE"/><stop offset="100%" stop-color="#10B981"/></linearGradient></defs>'
        '<rect x="4" y="4" width="56" height="56" rx="14" fill="url(#bg)" stroke="#38BDF8" stroke-opacity="0.35" stroke-width="1.5"/>'
        '<path d="M11 36 H19 L24 27 L29 44 L34 19 L40 42 L45 30 L49 36 H53" stroke="url(#w)" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="34" cy="19" r="2.8" fill="#F0FDFF"/></svg>\n',
        encoding="utf-8",
    )
    (fe_dir / "logo.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 42" fill="none">'
        '<defs><linearGradient id="g" x1="4" y1="6" x2="36" y2="36" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#0EA5E9"/><stop offset="100%" stop-color="#10B981"/></linearGradient></defs>'
        '<rect x="4" y="5" width="32" height="32" rx="8" fill="#0F172A"/>'
        '<path d="M9 23 H14 L17 17 L20 28 L23 13 L26 26 L29 20 L31 23 H33" stroke="url(#g)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
        '<text x="46" y="27" font-family="-apple-system, BlinkMacSystemFont, \'PingFang SC\', \'Segoe UI\', sans-serif" font-size="18" font-weight="650" letter-spacing="-0.2" fill="currentColor">Traffic Monitor</text></svg>\n',
        encoding="utf-8",
    )


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Usage: build_icons.py <clash-verge-rev-dir>")
    repo = Path(sys.argv[1]).resolve()
    icons_dir = repo / "src-tauri/icons"
    images_dir = repo / "src-tauri/images"
    fe_dir = repo / "src/assets/image"

    master = render_app_icon(1024)
    for fname, dim in {
        "icon.png": 512, "32x32.png": 32, "128x128.png": 128, "128x128@2x.png": 256,
        "StoreLogo.png": 50, "Square30x30Logo.png": 30, "Square44x44Logo.png": 44,
        "Square71x71Logo.png": 71, "Square89x89Logo.png": 89, "Square107x107Logo.png": 107,
        "Square142x142Logo.png": 142, "Square150x150Logo.png": 150,
        "Square284x284Logo.png": 284, "Square310x310Logo.png": 310,
    }.items():
        master.resize((dim, dim), Image.Resampling.LANCZOS).save(icons_dir / fname, format="PNG", optimize=True)

    save_ico(master, icons_dir / "icon.ico")
    save_ico(master, fe_dir / "logo.ico")
    save_icns(master, icons_dir / "icon.icns")

    if (icons_dir / "Assets.car").exists():
        (icons_dir / "Assets.car").unlink()
    if (icons_dir / "clash-verge.icon").exists():
        shutil.rmtree(icons_dir / "clash-verge.icon")

    tauri_conf = repo / "src-tauri/tauri.conf.json"
    cfg = json.loads(tauri_conf.read_text(encoding="utf-8"))
    cfg["bundle"]["icon"] = [i for i in cfg["bundle"]["icon"] if i != "icons/Assets.car"]
    tauri_conf.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    save_ico(render_tray_icon("normal", False), icons_dir / "tray-icon.ico")
    save_ico(render_tray_icon("normal", True), icons_dir / "tray-icon-mono.ico")
    save_ico(render_tray_icon("sys", False), icons_dir / "tray-icon-sys.ico")
    tray_sys_m = render_tray_icon("sys", True)
    save_ico(tray_sys_m, icons_dir / "tray-icon-sys-mono.ico")
    save_ico(tray_sys_m, icons_dir / "tray-icon-sys-mono-new.ico")
    save_ico(render_tray_icon("tun", False), icons_dir / "tray-icon-tun.ico")
    tray_tun_m = render_tray_icon("tun", True)
    save_ico(tray_tun_m, icons_dir / "tray-icon-tun-mono.ico")
    save_ico(tray_tun_m, icons_dir / "tray-icon-tun-mono-new.ico")

    render_dmg_background(images_dir / "background.png")
    write_frontend_svgs(fe_dir)
    print("Icon suite generated successfully!")


if __name__ == "__main__":
    main()
