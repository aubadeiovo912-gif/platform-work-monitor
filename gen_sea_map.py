#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成整个东南亚矢量地图 assets/sea-map-full.svg。
六国（泰越菲柬老缅）主题色高亮 + 首都脉冲点位；其余东南亚国家淡色。
纯标准库，读取 assets/world.geo.json（johan/world.geo.json, countries.geo.json）。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GEO = ROOT / "assets" / "world.geo.json"
OUT = ROOT / "assets" / "sea-map-full.svg"

# 等距圆柱投影范围（覆盖整个东南亚 + 东帝汶）
LON_MIN, LON_MAX = 91.5, 141.5
LAT_MIN, LAT_MAX = -11.5, 28.8
W, H = 980, 800
PAD = 14

HIGHLIGHT = {
    "Thailand":   ("泰国", "#f0932b", 13.756, 100.502),
    "Vietnam":    ("越南", "#e8453c", 21.028, 105.854),
    "Philippines": ("菲律宾", "#4f9fe0", 14.599, 120.984),
    "Cambodia":   ("柬埔寨", "#d9a414", 11.556, 104.928),
    "Laos":       ("老挝", "#8b7fd6", 17.975, 102.633),
    "Myanmar":    ("缅甸", "#c0604f", 19.763, 96.078),
}
# 其余东南亚国家（淡色）
OTHERS = {"Indonesia", "Malaysia", "Singapore", "Brunei", "East Timor"}

def project(lon, lat):
    x = PAD + (lon - LON_MIN) / (LON_MAX - LON_MIN) * (W - 2 * PAD)
    y = PAD + (LAT_MAX - lat) / (LAT_MAX - LAT_MIN) * (H - 2 * PAD)
    return round(x, 2), round(y, 2)

def ring_path(ring):
    pts = [project(lon, lat) for lon, lat in ring]
    return "M" + "L".join(f"{x},{y}" for x, y in pts) + "Z"

def geom_path(geom):
    t = geom["type"]
    coords = geom["coordinates"]
    rings = []
    if t == "Polygon":
        rings = coords
    elif t == "MultiPolygon":
        for poly in coords:
            rings.extend(poly)
    return " ".join(ring_path(r) for r in rings)

def main():
    data = json.loads(GEO.read_text(encoding="utf-8"))
    paths_other, paths_hi = [], []
    pins = []
    for f in data["features"]:
        name = f["properties"].get("name", "")
        if name in HIGHLIGHT:
            zh, color, clat, clon = HIGHLIGHT[name]
            d = geom_path(f["geometry"])
            paths_hi.append(
                f'<path class="sea-country hi" data-country="{zh}" d="{d}" '
                f'fill="{color}" fill-opacity="0.92" stroke="#ffffff" stroke-width="1.4" stroke-linejoin="round"/>')
            px, py = project(clon, clat)
            pins.append((zh, color, px, py))
        elif name in OTHERS:
            d = geom_path(f["geometry"])
            paths_other.append(
                f'<path class="sea-country other" d="{d}" fill="#e7dcc7" fill-opacity="0.85" '
                f'stroke="#ffffff" stroke-width="1.1" stroke-linejoin="round"/>')

    pin_svg = []
    for zh, color, x, y in pins:
        pin_svg.append(f'''<g class="map-pin" data-country="{zh}" transform="translate({x},{y})">
  <circle class="pin-pulse" r="9" fill="{color}" opacity="0.55"/>
  <circle class="pin-dot" r="4.6" fill="#ffffff" stroke="{color}" stroke-width="2.4"/>
  <text class="map-label" x="9" y="4.5" font-size="15" font-weight="800" fill="#43302a"
        paint-order="stroke" stroke="rgba(255,255,255,.92)" stroke-width="3.4" stroke-linejoin="round">{zh}</text>
</g>''')

    svg = f'''<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="东南亚六国地图">
<defs>
  <linearGradient id="seaBg" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#eaf4fb"/><stop offset="1" stop-color="#f7efe0"/>
  </linearGradient>
</defs>
<rect x="0" y="0" width="{W}" height="{H}" rx="18" fill="url(#seaBg)"/>
<g>{''.join(paths_other)}</g>
<g>{''.join(paths_hi)}</g>
<g>{''.join(pin_svg)}</g>
</svg>'''
    OUT.write_text(svg, encoding="utf-8")
    print(f"Built {OUT} ({OUT.stat().st_size:,} bytes); highlighted={len(paths_hi)}, others={len(paths_other)}, pins={len(pins)}")

if __name__ == "__main__":
    main()
