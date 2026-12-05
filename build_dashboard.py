#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""平台之下 · 东南亚六国观察站 —— V5 Tropical Light Glass 看板生成器。
读取 SQLite（events/materials/articles/source_registry/runs）+ assets 资源，
输出单文件 docs/index.html（地图 SVG 与背景图内联，可直接双击打开）。
"""
from pathlib import Path
import base64, json, sqlite3
from datetime import datetime, timezone
from monitor import DB, connect

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs" / "index.html"

con = connect(DB)
con.row_factory = sqlite3.Row

def q(sql):
    try:
        rows = [dict(x) for x in con.execute(sql)]
        for r in rows:
            if isinstance(r.get("url"), str):
                r["url"] = r["url"].replace("\\/", "/")  # 清洗 CSV 导入时的转义反斜杠
        return rows
    except Exception:
        return []

events = q("SELECT * FROM events ORDER BY event_date DESC")
articles = q("SELECT * FROM articles ORDER BY published_utc DESC")
materials = q("SELECT * FROM materials ORDER BY published_date DESC")
sources = q("SELECT * FROM source_registry WHERE active=1 ORDER BY country, priority DESC") or \
          q("SELECT * FROM source_registry ORDER BY country")
runs = q("SELECT * FROM runs ORDER BY id DESC LIMIT 30")
last_collect = None
for _r in runs:
    if _r.get("finished_utc"):
        last_collect = _r["finished_utc"]
        break
con.close()

map_path = ROOT / "assets" / "sea-map-full.svg"
map_svg = map_path.read_text(encoding="utf-8") if map_path.exists() else ""
bg_path = ROOT / "assets" / "bg-sea.jpg"
bg_uri = ("data:image/jpeg;base64," + base64.b64encode(bg_path.read_bytes()).decode()) if bg_path.exists() else ""

payload = {
    "events": events, "articles": articles, "materials": materials,
    "sources": sources, "runs": [],
    "built": datetime.now(timezone.utc).isoformat(),
    "last_collect": last_collect,
}
data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
map_json = json.dumps(map_svg, ensure_ascii=False)

template = r'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#f6e7cf"><meta name="description" content="东南亚六国平台经济与劳动治理观察站">
<title>平台之下 · 东南亚观察站</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&family=Noto+Sans+SC:wght@400;500;700;900&display=swap" rel="stylesheet">
<style>
:root{
 --cream:#fbf3e4;--paper:#fffaf1;--ink:#3d2b22;--ink2:#6f5a4c;--muted:#9a8474;
 --glass:rgba(255,255,255,.60);--glass2:rgba(255,255,255,.74);--glass-bd:rgba(255,255,255,.88);
 --warm-shadow:0 18px 48px rgba(122,72,30,.16);--soft-shadow:0 10px 28px rgba(122,72,30,.12);
 --th:#f0932b;--vn:#e8453c;--ph:#4f9fe0;--kh:#d9a414;--la:#8b7fd6;--mm:#c0604f;
 --coral:#ff7a45;--mango:#ffb020;--rose:#ff4d8d;--sky:#38bdf8;--violet:#8b5cf6;--gold:#e0a92e;
 --line:rgba(122,72,30,.12);
}
*{box-sizing:border-box}
html,body{margin:0;min-height:100%}
body{font-family:'Noto Sans SC','DM Sans',system-ui,sans-serif;color:var(--ink);
 background-color:#fbf3e4;
 background-image:linear-gradient(160deg,rgba(253,248,239,.80),rgba(250,240,224,.72) 46%,rgba(255,244,232,.84)),url("__BG_URI__");
 background-size:cover,cover;background-position:center center;background-attachment:fixed;overflow-x:hidden}
.app{position:relative;z-index:1;display:grid;grid-template-columns:308px minmax(0,1fr);min-height:100vh}

/* ---------- 侧边栏 ---------- */
.sidebar{position:sticky;top:0;height:100vh;overflow-y:auto;padding:20px 15px 16px;display:flex;flex-direction:column;gap:13px;
 background:linear-gradient(180deg,rgba(255,252,246,.82),rgba(255,246,235,.68));backdrop-filter:blur(24px) saturate(1.3);-webkit-backdrop-filter:blur(24px) saturate(1.3);
 border-right:1px solid var(--glass-bd);color:var(--ink)}
.brand{display:flex;gap:11px;align-items:center;padding:2px 5px 2px}
.brandmark{width:44px;height:44px;border-radius:14px;display:grid;place-items:center;color:#fff;
 background:linear-gradient(135deg,#f0932b,#ff7a45);box-shadow:0 8px 20px rgba(240,147,43,.42)}
.brandmark svg{width:24px;height:24px}
.brand strong{font-family:'Fredoka','Noto Sans SC',sans-serif;font-size:18px;letter-spacing:.5px;display:block}
.brand small{display:block;color:var(--muted);font-size:9.5px;letter-spacing:1.5px;margin-top:2px}
.searchbox{position:relative}
.searchbox .s-ico{position:absolute;left:12px;top:50%;transform:translateY(-50%);width:16px;height:16px;color:var(--muted);pointer-events:none}
.searchbox input{width:100%;border:1px solid var(--line);background:rgba(255,255,255,.78);border-radius:13px;padding:11px 12px 11px 36px;font-size:12.5px;color:var(--ink);font-family:inherit;outline:none;transition:.18s}
.searchbox input:focus{border-color:var(--th);box-shadow:0 0 0 3px rgba(240,147,43,.16);background:#fff}
.searchbox input::placeholder{color:#b6a494}
.global-dd{position:absolute;top:calc(100% + 7px);left:0;right:0;z-index:60;background:rgba(255,253,248,.96);backdrop-filter:blur(18px);
 border:1px solid var(--glass-bd);border-radius:15px;box-shadow:var(--warm-shadow);padding:6px;max-height:340px;overflow-y:auto;display:none}
.global-dd.show{display:block}
.gitem{display:flex;gap:9px;align-items:flex-start;padding:9px 10px;border-radius:11px;cursor:pointer}
.gitem:hover{background:rgba(240,147,43,.12)}
.gitem .g-ico{flex:none;width:26px;height:26px;border-radius:9px;display:grid;place-items:center;background:rgba(240,147,43,.14);color:var(--th)}
.gitem .g-ico svg{width:14px;height:14px}
.gitem .g-t{font-size:12px;font-weight:700;line-height:1.45;color:var(--ink);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.gitem .g-m{font-size:10.5px;color:var(--muted);margin-top:2px}
.gempty{padding:14px;text-align:center;font-size:11.5px;color:var(--muted)}
.map-card{background:rgba(255,255,255,.55);border:1px solid var(--glass-bd);border-radius:18px;padding:9px 9px 5px}
.map-card .map-title{font-size:11px;letter-spacing:1.2px;color:var(--ink2);padding:2px 6px 6px;display:flex;justify-content:space-between;align-items:center;font-weight:700}
.map-card .map-title span{color:var(--muted);font-size:10px;letter-spacing:0;font-weight:500}
.map-host svg{width:100%;height:auto;display:block}
.nav{display:flex;flex-direction:column;gap:3px}
.nav button{width:100%;border:0;background:transparent;color:var(--ink2);text-align:left;padding:10px 12px;border-radius:12px;margin:1px 0;
 font-size:13.5px;font-weight:600;display:flex;gap:11px;align-items:center;transition:.18s;cursor:pointer;font-family:inherit}
.nav button .ico{width:20px;height:20px;display:grid;place-items:center;flex:none}
.nav button .ico svg{width:18px;height:18px}
.nav button:hover{background:rgba(255,255,255,.6);color:var(--ink);transform:translateX(2px)}
.nav button.active{background:linear-gradient(135deg,#f0932b,#ff7a45);color:#fff;box-shadow:0 9px 20px rgba(240,147,43,.38)}
.sidefoot{margin-top:auto;border-top:1px solid var(--line);padding:13px 8px 0;color:var(--muted);font-size:10.5px;line-height:1.8}
.live{display:inline-block;width:7px;height:7px;background:#ff9d5c;border-radius:50%;margin-right:7px;box-shadow:0 0 0 4px rgba(255,157,92,.20)}

/* ---------- 主区 ---------- */
.main{padding:28px clamp(18px,3.2vw,46px) 64px;min-width:0}
.topbar{display:flex;justify-content:space-between;gap:18px;align-items:flex-start;margin-bottom:20px}
.eyebrow{font-size:10.5px;letter-spacing:2.4px;color:var(--coral);font-weight:800}
.topbar h1{font-family:'Fredoka','Noto Sans SC',sans-serif;font-size:clamp(23px,2.8vw,32px);margin:7px 0 6px;color:var(--ink);letter-spacing:-.4px}
.lead{font-size:13px;line-height:1.85;color:var(--ink2);max-width:780px}
.datestamp{background:var(--glass2);backdrop-filter:blur(14px);border:1px solid var(--glass-bd);border-radius:15px;padding:11px 16px;text-align:right;white-space:nowrap;color:var(--ink);box-shadow:var(--soft-shadow)}
.datestamp strong{display:block;font-size:15px;font-weight:800;letter-spacing:.3px;font-variant-numeric:tabular-nums;white-space:nowrap}
.page{display:none;animation:fade .45s ease}.page.active{display:block}
@keyframes fade{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}

.panel{background:var(--glass);backdrop-filter:blur(20px) saturate(1.35);-webkit-backdrop-filter:blur(20px) saturate(1.35);
 border:1px solid var(--glass-bd);border-radius:22px;box-shadow:var(--warm-shadow);padding:21px 23px}
.sectionhead{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;margin:24px 0 14px}
.sectionhead h2{font-size:17px;margin:0;color:var(--ink);font-weight:900;display:flex;align-items:center;gap:9px}
.sectionhead h2::before{content:"";width:9px;height:20px;border-radius:6px;background:linear-gradient(180deg,#ffb020,#ff7a45)}
.sectionhead p{font-size:11.5px;color:var(--muted);margin:5px 0 0}
.page > .sectionhead h2{color:var(--ink)}
.page > .sectionhead p{color:var(--ink2)}

/* KPI */
.metric-row{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin:4px 0 6px}
.metric{position:relative;overflow:hidden;border-radius:24px;padding:24px 26px;color:#fff;box-shadow:var(--warm-shadow);border:1px solid rgba(255,255,255,.5)}
.metric.m1{background:linear-gradient(135deg,#f0932b,#ff9d3c 55%,#ffb020)}
.metric.m2{background:linear-gradient(135deg,#e8453c,#ff6b57 55%,#ff8a5c)}
.metric .m-ico{position:absolute;right:20px;top:18px;width:64px;height:64px;opacity:.22}
.metric label{font-size:12.5px;font-weight:700;letter-spacing:1px;opacity:.95;display:flex;align-items:center;gap:8px}
.metric label svg{width:15px;height:15px}
.metric strong{font-family:'Fredoka',sans-serif;display:block;font-size:52px;line-height:1.05;margin:8px 0 4px;letter-spacing:-1px}
.metric small{font-size:11.5px;opacity:.92}

/* 六国卡片 */
.country-grid{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:13px}
.country-card{position:relative;border:0;cursor:pointer;text-align:left;border-radius:20px;padding:16px 15px 14px;color:#fff;overflow:hidden;
 background:linear-gradient(160deg,var(--cc),color-mix(in srgb,var(--cc) 60%,#5a2f1c));box-shadow:0 12px 26px rgba(122,72,30,.20);transition:.22s;font-family:inherit}
.country-card:hover{transform:translateY(-5px);box-shadow:0 20px 38px rgba(122,72,30,.30)}
.cc-top{display:flex;align-items:center;justify-content:space-between}
.cc-badge{width:38px;height:38px;border-radius:12px;background:rgba(255,255,255,.22);border:1px solid rgba(255,255,255,.45);display:grid;place-items:center;font-family:'Fredoka';font-weight:700;font-size:13px;letter-spacing:.5px}
.cc-ico{width:20px;height:20px;opacity:.85}
.country-card h3{margin:11px 0 2px;font-size:16px;font-weight:900}
.country-card .cc-num{font-family:'Fredoka',sans-serif;font-size:30px;font-weight:700;line-height:1}
.country-card .cc-sub{font-size:10.5px;opacity:.92;margin-top:6px;line-height:1.5;font-weight:700;white-space:normal}
.country-card .cc-bar{height:6px;border-radius:6px;background:rgba(255,255,255,.28);margin-top:11px;overflow:hidden}
.country-card .cc-bar i{display:block;height:100%;background:#fff;border-radius:6px;width:0;transition:width .9s cubic-bezier(.2,.8,.2,1)}
.country-card .cc-go{font-size:10.5px;opacity:.92;margin-top:9px;display:flex;align-items:center;gap:4px}
.country-card .cc-go svg{width:12px;height:12px}

.two-col{display:grid;grid-template-columns:1.22fr .78fr;gap:18px;margin-top:18px;align-items:stretch}
.two-col-2{display:grid;grid-template-columns:1.18fr .82fr;gap:18px;margin-top:18px;align-items:stretch}
.two-col>.panel,.two-col-2>.panel{min-width:0;height:100%;align-self:stretch;display:flex;flex-direction:column}
.two-col .panel .donut-wrap{flex:1}
.donut-wrap{display:flex;gap:18px;align-items:center;flex-wrap:wrap}
.donut-legend{display:grid;gap:8px;font-size:11.5px;flex:1;min-width:170px}
.donut-legend div{display:flex;align-items:center;gap:8px}
.donut-legend i{width:11px;height:11px;border-radius:4px;flex:none}
.donut-legend b{margin-left:auto;font-family:'Fredoka';color:var(--ink)}
.donut-note{margin-top:12px;font-size:11px;color:var(--muted);line-height:1.6;border-top:1px dashed var(--line);padding-top:9px}
.chart-note{font-size:10.5px;color:var(--muted);margin-top:10px;line-height:1.6}
.chart-scroll{overflow-x:auto;overflow-y:hidden;padding-bottom:6px;-webkit-overflow-scrolling:touch}
.chart-scroll::-webkit-scrollbar{height:8px}
.chart-scroll::-webkit-scrollbar-thumb{background:#e3d3bd;border-radius:8px}
.chart-scroll::-webkit-scrollbar-track{background:transparent}
#trend-chart{width:max-content;min-width:100%}
#trend-chart svg{display:block;flex:none;height:auto}
.trend-bar{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-top:6px}
.trend-legend{display:flex;gap:16px;font-size:11px;color:var(--ink2)}
.trend-legend span{display:inline-flex;align-items:center;gap:6px}
.trend-legend i{width:10px;height:10px;border-radius:3px;display:inline-block}
.seg{display:inline-flex;background:#f6ead8;border:1px solid var(--line);border-radius:11px;padding:3px;gap:2px}
.seg button{border:0;background:transparent;padding:6px 13px;border-radius:8px;font-size:11.5px;font-weight:800;color:var(--ink2);cursor:pointer;font-family:inherit;transition:.15s}
.seg button.on{background:#fff;color:#c2610c;box-shadow:0 2px 8px rgba(122,72,30,.16)}
.donut-wrap{position:relative}
#topic-donut{position:relative}
.donut-seg{transition:stroke-width .18s ease,opacity .18s ease;cursor:pointer}
.donut-legend div{cursor:pointer;border-radius:8px;padding:3px 7px;margin:-3px -7px;transition:background .15s}
.donut-legend div:hover{background:rgba(240,147,43,.12)}
#donut-tip{position:absolute;pointer-events:none;background:rgba(61,43,34,.93);color:#fff;font-size:11px;line-height:1.5;padding:7px 11px;border-radius:10px;z-index:30;display:none;white-space:nowrap;box-shadow:0 8px 22px rgba(0,0,0,.22)}
.cc-stats{display:flex;gap:12px;margin-top:7px;font-size:10.5px;opacity:.94}
.cc-stats b{font-family:'Fredoka';font-size:12.5px;font-weight:700;margin-left:2px}

/* 记录卡片 */
.records{display:grid;gap:12px}
.record{border:1px solid var(--line);background:rgba(255,255,255,.66);backdrop-filter:blur(10px);border-radius:17px;padding:16px 19px;transition:.18s;position:relative;overflow:hidden}
.record:hover{background:rgba(255,255,255,.92);box-shadow:var(--soft-shadow);transform:translateY(-2px)}
.record::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--rc,var(--th))}
.record h3{font-size:14.5px;line-height:1.65;margin:0 0 6px;color:var(--ink);font-weight:800}
.record .orig{font-size:11.5px;color:var(--muted);margin:0 0 8px;font-style:italic;line-height:1.5}
.meta{display:flex;gap:7px;flex-wrap:wrap;color:var(--muted);font-size:10.5px;margin-bottom:9px;align-items:center}
.chip{display:inline-flex;align-items:center;gap:4px;border-radius:20px;padding:3px 10px;font-size:10px;font-weight:700;background:#f6ead8;color:#9a5a1e}
.chip svg{width:11px;height:11px}
.chip.c-country{background:color-mix(in srgb,var(--rc) 15%,#fff);color:var(--rc)}
.chip.c-type{background:#fdecd9;color:#c2610c}
.chip.c-kind{background:#efe9fb;color:#6d54c4}
.record p{font-size:12.5px;line-height:1.85;color:#5c4a3e;margin:0 0 10px}
.record a{color:#d9731f;font-size:11.5px;text-decoration:none;font-weight:700;display:inline-flex;align-items:center;gap:4px}
.record a svg{width:12px;height:12px}
.record a:hover{text-decoration:underline}
.empty{padding:38px;text-align:center;color:var(--muted);background:rgba(255,255,255,.55);border:1px dashed #e3d3bd;border-radius:17px;font-size:12.5px}
.empty svg{width:34px;height:34px;color:#d8c3a8;margin-bottom:8px}

/* 精选 / 最近 紧凑行 */
.feat-list{display:grid;gap:10px}
.feat{display:flex;gap:12px;align-items:flex-start;padding:12px 14px;border-radius:15px;background:rgba(255,255,255,.6);border:1px solid var(--line);transition:.16s}
.feat:hover{background:#fff;box-shadow:var(--soft-shadow)}
.feat .f-dot{flex:none;width:9px;height:9px;border-radius:50%;margin-top:7px;background:var(--rc)}
.feat .f-body{min-width:0;flex:1}
.feat .f-t{font-size:12.8px;font-weight:700;line-height:1.55;color:var(--ink);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.feat .f-m{font-size:10.5px;color:var(--muted);margin-top:4px;display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.feat .f-m .tag{color:var(--rc);font-weight:700}
.feat a{flex:none;color:#d9731f}
.feat a svg{width:15px;height:15px}
.recent-list{display:grid;gap:0}
.rc-item{display:grid;grid-template-columns:64px 1fr;gap:12px;padding:11px 4px;border-bottom:1px dashed var(--line)}
.rc-item:last-child{border-bottom:0}
.rc-date{font-family:'Fredoka';font-size:12px;font-weight:700;color:var(--th);line-height:1.3}
.rc-date small{display:block;font-size:9.5px;color:var(--muted);font-weight:500;font-family:inherit}
.rc-t{font-size:12.3px;font-weight:700;line-height:1.55;color:var(--ink)}
.rc-m{font-size:10.5px;color:var(--muted);margin-top:3px;display:flex;gap:7px;flex-wrap:wrap}

/* 最新动态（自动采集新闻） */
.news-panel .sectionhead{margin-bottom:6px}
.news-live{display:inline-flex;align-items:center;gap:6px;font-size:10.5px;font-weight:800;color:#d9731f;background:rgba(255,176,32,.16);border:1px solid rgba(224,169,46,.35);padding:3px 10px;border-radius:999px;letter-spacing:.04em}
.news-live i{width:7px;height:7px;border-radius:50%;background:#ff7a45;box-shadow:0 0 0 0 rgba(255,122,69,.5);animation:pulse 1.8s infinite}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(255,122,69,.45)}70%{box-shadow:0 0 0 7px rgba(255,122,69,0)}100%{box-shadow:0 0 0 0 rgba(255,122,69,0)}}
.news-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:12px}
.news-card{position:relative;display:flex;flex-direction:column;gap:7px;padding:14px 15px 13px;border-radius:16px;background:linear-gradient(155deg,rgba(255,255,255,.78),rgba(255,250,241,.58));border:1px solid var(--line);overflow:hidden;transition:.18s}
.news-card::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--rc)}
.news-card:hover{transform:translateY(-2px);background:#fff;box-shadow:var(--soft-shadow)}
.news-top{display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:10.5px;color:var(--muted)}
.news-badge{flex:none;font-family:'Fredoka';font-weight:700;font-size:10px;letter-spacing:.05em;color:var(--rc);background:color-mix(in srgb,var(--rc) 13%,#fff);border:1px solid color-mix(in srgb,var(--rc) 30%,#fff);padding:2px 8px;border-radius:999px}
.news-date{font-family:'Fredoka';font-weight:600}
.news-src{margin-left:auto;max-width:46%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.news-title{font-size:13px;font-weight:800;line-height:1.55;color:var(--ink);text-decoration:none;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
a.news-title:hover{color:#d9731f}
.news-orig{display:block;font-size:10.5px;font-weight:500;font-style:italic;color:var(--muted);margin-top:3px;-webkit-line-clamp:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.news-sum{font-size:11.3px;line-height:1.62;color:var(--ink2);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.news-foot{display:flex;align-items:center;gap:8px;margin-top:auto;padding-top:2px}
.news-topic{font-size:10px;font-weight:700;color:var(--ink2);background:rgba(122,72,30,.07);padding:2px 8px;border-radius:999px}
.news-link{margin-left:auto;display:inline-flex;align-items:center;gap:4px;font-size:10.5px;font-weight:800;color:#d9731f;text-decoration:none}
.news-link svg{width:13px;height:13px}
.news-more{margin-top:14px;display:flex;justify-content:center}
@media(max-width:900px){.news-grid{grid-template-columns:1fr}}

/* 覆盖矩阵 */
.cover-table{width:100%;border-collapse:collapse;font-size:12.5px}
.cover-table th{font-size:11px;color:var(--muted);font-weight:800;text-align:right;padding:8px 10px;border-bottom:1px solid var(--line)}
.cover-table th:first-child{text-align:left}
.cover-table td{padding:10px;border-bottom:1px solid var(--line);text-align:right;font-family:'Fredoka';font-weight:600;color:var(--ink)}
.cover-table td:first-child{text-align:left;font-family:'Noto Sans SC';font-weight:800}
.cover-table .cname{display:flex;align-items:center;gap:8px}
.cover-table .cname i{width:9px;height:9px;border-radius:50%;background:var(--rc)}
.mini-track{display:inline-block;width:74px;height:6px;border-radius:6px;background:#f1e6d4;overflow:hidden;vertical-align:middle;margin-left:9px}
.mini-track i{display:block;height:100%;border-radius:6px;background:var(--rc)}

/* 工具栏 */
.toolbar{display:flex;gap:10px;flex-wrap:wrap;background:var(--glass2);backdrop-filter:blur(14px);border:1px solid var(--glass-bd);border-radius:17px;padding:13px;margin:14px 0;box-shadow:var(--soft-shadow)}
.toolbar input,.toolbar select,.field{border:1px solid #e7d8c3;background:rgba(255,253,248,.9);border-radius:11px;padding:10px 13px;font-size:12.5px;color:#4a382c;min-width:130px;font-family:inherit;outline:none}
.toolbar input:focus,.toolbar select:focus{border-color:var(--th)}
.toolbar input{flex:1;min-width:200px}
.btn{border:0;background:linear-gradient(135deg,#f0932b,#ff7a45);color:#fff;border-radius:11px;padding:10px 17px;font-size:12.5px;font-weight:800;cursor:pointer;box-shadow:0 8px 18px rgba(240,147,43,.32);transition:.18s;font-family:inherit;display:inline-flex;align-items:center;gap:6px}
.btn svg{width:14px;height:14px}
.btn:hover{transform:translateY(-1px);filter:brightness(1.04)}
.btn.light{background:rgba(255,255,255,.85);color:#c2610c;box-shadow:none;border:1px solid #ecd9bf}
.smallmuted{font-size:11px;color:var(--muted);line-height:1.7}

/* 时间轴 */
.timeline{border-left:3px solid transparent;border-image:linear-gradient(180deg,#ffb020,#ff7a45,#ff4d8d) 1;padding:6px 0 6px 26px;margin:18px 0 0 10px}
.year{font-family:'Fredoka';font-size:20px;font-weight:700;color:var(--ink);margin:24px 0 13px;position:relative}
.year::before{content:"";position:absolute;width:13px;height:13px;border-radius:50%;background:var(--th);left:-34px;top:5px;box-shadow:0 0 0 5px rgba(240,147,43,.20)}
.tlitem{position:relative;margin:0 0 13px}
.tlitem::before{content:"";position:absolute;width:9px;height:9px;border-radius:50%;background:#fff;border:3px solid var(--coral);left:-31px;top:20px}

/* 比较矩阵 */
.matrixwrap{overflow:auto;border:1px solid var(--line);border-radius:18px;background:rgba(255,255,255,.62);margin-top:14px;backdrop-filter:blur(12px)}
.matrix{width:100%;border-collapse:collapse;min-width:820px;font-size:12.5px}
.matrix th,.matrix td{padding:14px 12px;border-bottom:1px solid var(--line);text-align:center}
.matrix th{background:linear-gradient(180deg,#fdf3e3,#f9e9d2);color:var(--ink);font-size:11.5px;font-weight:900}
.matrix th:first-child,.matrix td:first-child{text-align:left;min-width:200px;font-weight:800;color:var(--ink)}
.matrix td button{border:0;border-radius:9px;background:linear-gradient(135deg,#fdeed9,#fbe0c2);color:#b85c12;padding:7px 12px;font-size:11.5px;font-weight:800;cursor:pointer;transition:.15s;font-family:inherit}
.matrix td button:hover{background:linear-gradient(135deg,#f0932b,#ff7a45);color:#fff}
.legendline{display:flex;gap:14px;flex-wrap:wrap;font-size:10.5px;color:var(--muted);margin:13px 0 0}

/* 覆盖矩阵可点击 */
.cover-table .cname{cursor:pointer;transition:color .15s}
.cover-table .cname:hover{color:#d9731f}
.cover-table .legal-num{cursor:pointer;font-weight:800;color:#8a5410}
.cover-table .legal-num:hover{color:#d9731f;text-decoration:underline}
.cover-entry{margin-top:14px;display:flex;justify-content:flex-end}

/* 相关法律专页 */
.legal-tabs{display:flex;gap:9px;flex-wrap:wrap;margin:16px 0 16px}
.legal-tab{border:1px solid var(--line);background:rgba(255,255,255,.66);backdrop-filter:blur(10px);border-radius:999px;padding:8px 15px;font-size:12px;font-weight:800;color:var(--ink2);cursor:pointer;font-family:inherit;display:inline-flex;align-items:center;gap:7px;transition:.16s}
.legal-tab .lt-dot{width:8px;height:8px;border-radius:50%;background:var(--rc)}
.legal-tab .lt-n{font-family:'Fredoka';font-size:11px;background:rgba(122,72,30,.09);border-radius:999px;padding:1px 7px}
.legal-tab:hover{transform:translateY(-1px);background:#fff}
.legal-tab.on{background:linear-gradient(135deg,var(--th),#ff7a45);color:#fff;border-color:transparent;box-shadow:0 8px 18px rgba(240,147,43,.32)}
.legal-tab.on .lt-n{background:rgba(255,255,255,.25);color:#fff}
.legal-list{display:grid;gap:12px}
.legal-item{position:relative;display:grid;grid-template-columns:124px minmax(0,1fr) auto;gap:16px;padding:17px 20px;border-radius:18px;background:linear-gradient(155deg,rgba(255,255,255,.82),rgba(255,250,241,.6));border:1px solid var(--line);overflow:hidden;transition:.18s}
.legal-item::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--rc)}
.legal-item:hover{background:#fff;box-shadow:var(--soft-shadow);transform:translateY(-2px)}
.legal-date{font-family:'Fredoka';font-size:12.5px;font-weight:700;color:var(--rc);line-height:1.45}
.legal-date small{display:block;font-size:10px;color:var(--muted);font-weight:500;font-family:inherit;margin-top:3px}
.legal-body{min-width:0;max-width:100%;overflow-wrap:anywhere;word-break:break-word}
.legal-title{font-size:14px;font-weight:800;line-height:1.6;color:var(--ink);margin:0 0 5px;overflow-wrap:anywhere;word-break:break-word}
.legal-orig{font-size:11px;color:var(--muted);font-style:italic;line-height:1.5;margin:0 0 7px;overflow-wrap:anywhere;word-break:break-word}
.legal-sum{font-size:12px;line-height:1.8;color:#5c4a3e;margin:0 0 9px;display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere;word-break:break-word}
.legal-meta{display:flex;gap:7px;flex-wrap:wrap;align-items:center}
.legal-badge{display:inline-flex;align-items:center;border-radius:999px;padding:3px 10px;font-size:10px;font-weight:800;background:color-mix(in srgb,var(--rc) 14%,#fff);color:var(--rc);border:1px solid color-mix(in srgb,var(--rc) 28%,#fff)}
.legal-src{font-size:10.5px;color:var(--muted)}
.legal-go{flex:none;align-self:center;display:inline-flex;align-items:center;gap:5px;font-size:11.5px;font-weight:800;color:#d9731f;text-decoration:none;border:1px solid #ecd9bf;background:rgba(255,255,255,.85);border-radius:11px;padding:9px 13px;white-space:nowrap;transition:.16s}
.legal-go:hover{background:#fff3e2;transform:translateY(-1px)}
.legal-go svg{width:13px;height:13px}
.legal-go.nolink{color:var(--muted);border-style:dashed;background:transparent;cursor:default}
.legal-hist{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:baseline;margin:2px 0 9px;padding:8px 12px;border-radius:10px;background:color-mix(in srgb,var(--rc) 7%,#fff);border:1px solid color-mix(in srgb,var(--rc) 16%,#fff);min-width:0;max-width:100%}
.lh-item{font-size:11px;color:#6b5747;white-space:normal;overflow-wrap:anywhere;word-break:break-word;min-width:0;max-width:100%;line-height:1.65}.lh-item b{color:var(--rc);font-weight:800;margin-right:5px;font-size:10px;letter-spacing:.5px}
.legal-rev{margin:3px 0 0;flex-basis:100%;min-width:0;max-width:100%;font-size:11px;line-height:1.7;color:#7a6656;overflow-wrap:anywhere;word-break:break-word}
.legal-note{margin-top:9px;font-size:11px;color:var(--muted);line-height:1.8}
.legal-note summary{cursor:pointer;font-weight:700;color:#9a7b5c;list-style:none;display:inline-flex;align-items:center;gap:5px}
.legal-note summary::before{content:'▸';font-size:9px;transition:transform .15s}
.legal-note[open] summary::before{transform:rotate(90deg)}
.legal-note p{margin:7px 0 0;padding:9px 12px;background:rgba(255,255,255,.6);border:1px dashed #e3d3bd;border-radius:10px;white-space:pre-wrap}
@media(max-width:900px){.legal-item{grid-template-columns:1fr;gap:9px}.legal-go{justify-self:start}}

/* 比较矩阵原地展开 */
.matrix td button.sel{background:linear-gradient(135deg,#f0932b,#ff7a45);color:#fff}
.compare-detail{margin-top:16px;border:1px solid var(--line);border-radius:18px;background:rgba(255,255,255,.68);backdrop-filter:blur(12px);padding:16px 18px;display:none}
.compare-detail.show{display:block;animation:fade .3s ease}
.compare-detail h3{margin:0 0 4px;font-size:14px;color:var(--ink);font-weight:900}
.compare-detail .cd-sub{font-size:11px;color:var(--muted);margin:0 0 12px}
.compare-detail .records{gap:10px}
.compare-placeholder{padding:24px 20px;text-align:center;color:var(--muted);font-size:12px;line-height:1.8;border:1px dashed #e3d3bd;border-radius:14px;background:rgba(255,255,255,.5)}

/* 监测 */
.mon-stats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:16px 0}
.mon-stat{background:var(--glass2);backdrop-filter:blur(14px);border:1px solid var(--glass-bd);border-radius:18px;padding:17px 20px;box-shadow:var(--soft-shadow)}
.mon-stat label{font-size:11px;color:var(--muted);font-weight:700;display:flex;align-items:center;gap:7px}
.mon-stat label svg{width:14px;height:14px;color:var(--th)}
.mon-stat strong{font-family:'Fredoka';font-size:30px;color:var(--ink);display:block;margin-top:5px}
.mon-updated{display:flex;align-items:center;gap:8px;margin:-4px 2px 14px;font-size:12px;color:var(--muted);font-weight:600}
.mon-updated .dot{width:7px;height:7px;border-radius:50%;background:#3aa76d;box-shadow:0 0 0 3px rgba(58,167,109,.16);flex:none}
.mon-updated b{color:var(--ink);font-weight:800;font-variant-numeric:tabular-nums}
.source-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(252px,1fr));gap:13px}
.source-card{background:rgba(255,255,255,.68);border:1px solid var(--line);border-radius:16px;padding:15px 17px;transition:.18s}
.source-card:hover{background:#fff;transform:translateY(-3px);box-shadow:var(--soft-shadow)}
.source-card h3{font-size:13.5px;margin:0 0 7px;color:var(--ink);display:flex;gap:8px;align-items:center}
.source-card h3 .s-ico{flex:none;width:26px;height:26px;border-radius:9px;background:rgba(240,147,43,.14);color:var(--th);display:grid;place-items:center}
.source-card h3 .s-ico svg{width:14px;height:14px}
.source-card .meta{margin-bottom:7px}
.source-card p{font-size:11.5px;color:#6a5749;line-height:1.7;margin:0 0 9px}

/* 简报 */
.formgrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.formgroup{display:grid;gap:7px}
.formgroup label{font-size:11.5px;color:var(--ink);font-weight:800}
.formgroup select,.formgroup input,.formgroup textarea{width:100%;border:1px solid #e7d8c3;background:rgba(255,253,248,.92);border-radius:11px;padding:11px 13px;font-size:12.5px;color:#4a382c;font-family:inherit;outline:none}
.formgroup textarea{min-height:96px;resize:vertical}
.briefout{white-space:pre-wrap;background:linear-gradient(180deg,#fffdf8,#fbf2e3);border:1px solid var(--line);border-radius:16px;padding:20px;line-height:1.95;font-size:12.5px;color:#4d3c30;margin-top:16px;min-height:120px}
.brief-host{margin-top:16px}
.brief-host .bd-empty{background:linear-gradient(180deg,#fffdf8,#fbf2e3);border:1px solid var(--line);border-radius:16px;padding:30px 24px;color:#9a8468;font-size:12.5px;text-align:center;line-height:1.9}
.brief-doc{background:#fffdf8;border:1px solid var(--line);border-radius:16px;padding:26px 30px;color:#3d2f24;font-size:13px;line-height:1.85;max-height:74vh;overflow:auto}
.brief-doc .bd-head{border-bottom:2px solid #e8d5b8;padding-bottom:16px;margin-bottom:14px}
.brief-doc .bd-kicker{font-size:10.5px;letter-spacing:.16em;color:#b07a2e;font-weight:800}
.brief-doc h1{font-size:20px;margin:6px 0 8px;color:#2f2117;line-height:1.45}
.brief-doc .bd-meta{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px 18px;font-size:11.5px;color:#6f5b49;margin-top:8px}
.brief-doc .bd-note{background:#fbf2e3;border-left:3px solid #e0a94e;border-radius:8px;padding:10px 14px;font-size:11.5px;color:#6a543d;margin:14px 0}
.brief-doc h2{font-size:15px;color:#2f2117;margin:22px 0 10px;padding-left:10px;border-left:4px solid #e0a94e}
.brief-doc h3{font-size:13.5px;margin:14px 0 6px;color:#8a5410}
.brief-doc .bd-stat{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 4px}
.brief-doc .bd-stat span{background:#f6ecdb;border:1px solid #e7d8c3;border-radius:999px;padding:3px 12px;font-size:11.5px;color:#5d4632}
.brief-doc .bd-item{padding:9px 0;border-bottom:1px dashed #ecdfcb}
.brief-doc .bd-item:last-child{border-bottom:none}
.brief-doc .bd-item .bd-t{font-weight:700;color:#33241a;font-size:12.8px}
.brief-doc .bd-item .bd-d{font-size:11px;color:#9a8468;margin:2px 0 3px}
.brief-doc .bd-item .bd-s{font-size:12px;color:#574433}
.brief-doc .bd-item .bd-src{font-size:10.8px;color:#8a7358;margin-top:3px}
.brief-doc .bd-item .bd-src a{color:#b07a2e;text-decoration:none;word-break:break-all}
.brief-doc .bd-tag{display:inline-block;font-size:10px;background:#efe2cc;color:#8a5410;border-radius:6px;padding:1px 7px;margin-right:6px;font-weight:700}
.brief-doc table{width:100%;border-collapse:collapse;font-size:11.5px;margin:6px 0}
.brief-doc th,.brief-doc td{border-bottom:1px solid #ecdfcb;padding:7px 8px;text-align:left;vertical-align:top}
.brief-doc th{background:#f8eedd;color:#6b4a22;font-weight:800}
.brief-doc .bd-ref{font-size:11px;color:#6f5b49;padding:5px 0;border-bottom:1px dotted #ecdfcb}
.brief-doc .bd-ref a{color:#b07a2e;text-decoration:none;word-break:break-all}
.brief-doc .bd-empty{color:#9a8468;font-size:12px;padding:14px 0}
.brief-actions-note{font-size:11px;color:var(--ink2);margin-top:9px;line-height:1.8}
.brief-actions-note code{background:#f3e9d8;border-radius:5px;padding:1px 6px;font-size:10.5px}
.ai-box{margin-top:18px;border:1px solid #e7d8c3;border-radius:18px;background:linear-gradient(180deg,#fffdf8,#fdf6ea);padding:18px 20px}
.ai-box-head{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px}
.ai-box-title{display:flex;align-items:center;gap:8px;font-weight:800;color:#2f2117;font-size:14.5px}
.ai-box-title svg{width:18px;height:18px;color:#d98a2b}
.btn.sm{padding:7px 14px;font-size:12px;border-radius:10px}
.ai-settings{background:#fbf2e3;border:1px solid #ecdcc2;border-radius:14px;padding:14px 16px;margin-bottom:14px}
.ai-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 16px}
.ai-grid .formgroup label{font-size:11.5px}
.ai-grid input[type=text],.ai-grid input[type=password]{width:100%;padding:9px 12px;border:1px solid #e0d0b8;border-radius:10px;background:#fffdf8;font-size:12.5px;color:#3d2f24;box-sizing:border-box}
.ai-grid input[type=range]{accent-color:#d98a2b;width:100%}
.ai-test-status{font-size:11.5px;margin-top:8px;min-height:16px}
.ai-test-status.ok{color:#3a7d44}.ai-test-status.err{color:#c0392b}
.ai-key-note{font-size:10.8px;color:#8a7358;margin-top:10px;line-height:1.7}
.ai-key-note code{background:#f3e9d8;border-radius:5px;padding:1px 6px;font-size:10.5px}
.ai-opts{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin:4px 0 12px}
.ai-opts label{display:inline-flex;align-items:center;gap:6px;font-size:12px;color:#5d4632;cursor:pointer}
.ai-opts input[type=checkbox]{accent-color:#d98a2b;width:15px;height:15px}
.ai-evidence-n{margin-left:auto;display:inline-flex;align-items:center;gap:6px}
.ai-evidence-n select{padding:5px 8px;border:1px solid #e0d0b8;border-radius:8px;background:#fffdf8;font-size:12px}
.ai-actions{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.ai-status{font-size:12px;color:#8a5410}
.ai-status.err{color:#c0392b}.ai-status.ok{color:#3a7d44}
.ai-host{margin-top:14px}
.ai-host .bd-empty{background:linear-gradient(180deg,#fffdf8,#fbf2e3);border:1px solid var(--line);border-radius:16px;padding:30px 24px;color:#9a8468;font-size:12.5px;text-align:center;line-height:1.9}
.ai-result-actions{display:flex;gap:10px;margin-top:12px;flex-wrap:wrap}
.brief-evidence{margin-top:16px;border-top:1px dashed #e0d0b8;padding-top:14px}
.brief-evidence summary{cursor:pointer;font-weight:700;color:#6b4a22;font-size:13px;padding:6px 0;user-select:none}
.brief-evidence[open] summary{margin-bottom:8px}
.md-body{background:#fffdf8;border:1px solid var(--line);border-radius:16px;padding:28px 34px;color:#33241a;font-size:13px;line-height:1.9;max-height:76vh;overflow:auto}
.md-body h1{font-size:21px;color:#2f2117;margin:0 0 12px;line-height:1.4;border-bottom:2px solid #e8d5b8;padding-bottom:12px}
.md-body h2{font-size:15.5px;color:#2f2117;margin:22px 0 10px;padding-left:10px;border-left:4px solid #e0a94e}
.md-body h3{font-size:13.5px;color:#8a5410;margin:16px 0 6px}
.md-body p{margin:8px 0}
.md-body ul,.md-body ol{margin:8px 0 8px 22px;padding:0}
.md-body li{margin:5px 0}
.md-body blockquote{border-left:3px solid #e0a94e;background:#fbf2e3;margin:10px 0;padding:8px 14px;color:#6a543d;font-size:12px;border-radius:0 8px 8px 0}
.md-body code{background:#f3e9d8;border-radius:5px;padding:1px 6px;font-size:11.5px}
.md-body pre{background:#2f2117;color:#f6ecdb;padding:14px;border-radius:10px;overflow:auto;font-size:11.5px}
.md-body pre code{background:none;color:inherit;padding:0}
.md-body table{width:100%;border-collapse:collapse;font-size:11.8px;margin:12px 0;display:block;overflow-x:auto}
.md-body th,.md-body td{border:1px solid #ecdfcb;padding:7px 10px;text-align:left;vertical-align:top}
.md-body th{background:#f8eedd;color:#6b4a22;font-weight:800}
.md-body tr:nth-child(even) td{background:#fdf8ef}
.md-body a{color:#b07a2e;word-break:break-all}
.md-body strong{color:#2f2117}
.ai-loading{display:inline-flex;align-items:center;gap:8px;color:#8a5410;font-size:12.5px}
.ai-spinner{width:15px;height:15px;border:2px solid #e7d8c3;border-top-color:#d98a2b;border-radius:50%;animation:ai-spin .8s linear infinite}
@keyframes ai-spin{to{transform:rotate(360deg)}}
.ai-src-index{margin-top:14px;border:1px solid #ecdfcb;border-radius:14px;background:#fffdf8;padding:12px 18px}
.ai-src-index summary{cursor:pointer;font-weight:700;color:#6b4a22;font-size:12.5px;user-select:none}
.ai-src-index .bd-ref{font-size:11px;color:#6f5b49;padding:5px 0;border-bottom:1px dotted #ecdfcb;line-height:1.7}
.ai-src-index .bd-ref:last-child{border-bottom:none}
.ai-src-index .bd-ref a{color:#b07a2e;text-decoration:none;word-break:break-all}
@media(max-width:760px){.ai-grid{grid-template-columns:1fr}.md-body{padding:20px 18px}}
/* 简洁版 AI 简报：Key 模态 + 离屏 PDF 渲染 */
.ai-modal-mask{position:fixed;inset:0;background:rgba(47,33,23,.42);backdrop-filter:blur(3px);z-index:9999;display:flex;align-items:center;justify-content:center;padding:20px}
.ai-modal-mask[hidden]{display:none}
.ai-modal{width:min(520px,94vw);background:#fffdf8;border:1px solid #e7d8c3;border-radius:18px;padding:22px 24px;box-shadow:0 24px 70px rgba(80,50,20,.28)}
.ai-modal-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:6px}
.ai-modal-head h3{margin:0;font-size:16px;color:#2f2117}
.ai-modal-x{border:none;background:none;font-size:22px;line-height:1;color:#9a8468;cursor:pointer;padding:2px 8px}
.ai-modal-tip{font-size:11.5px;color:#7a6550;line-height:1.7;margin:6px 0 14px}
.ai-modal-label{display:block;font-size:12px;font-weight:700;color:#5d4632;margin:10px 0}
.ai-modal-label select,.ai-modal-label input{display:block;width:100%;margin-top:5px;padding:9px 12px;border:1px solid #e0d0b8;border-radius:10px;background:#fff;font-size:12.5px;color:#3d2f24;box-sizing:border-box}
.ai-modal-actions{display:flex;gap:10px;justify-content:flex-end;margin-top:16px;flex-wrap:wrap}
#ai-key-modal .ai-test-status{min-height:16px;font-size:11.5px;margin-top:8px}
#pdf-render{position:absolute;left:-10000px;top:0;width:794px;background:#ffffff}
#pdf-overlay{position:fixed;inset:0;z-index:10000;background:rgba(255,253,248,.97);display:block}
#pdf-overlay[hidden]{display:none}
.pdf-overlay-card{position:fixed;top:50%;left:50%;transform:translate(-50%,-50%);background:#fffdf8;border:1px solid #e7d8c3;border-radius:16px;padding:20px 28px;box-shadow:0 20px 60px rgba(80,50,20,.25);font-size:13px;color:#5d4632;display:flex;gap:12px;align-items:center;white-space:nowrap}
.pdf-overlay-spinner{width:18px;height:18px;border:3px solid #f0d9b8;border-top-color:#d9731f;border-radius:50%;animation:pdfspin .8s linear infinite;flex:none}
@keyframes pdfspin{to{transform:rotate(360deg)}}
#pdf-render .md-body{max-height:none;overflow:visible;border:none;border-radius:0;padding:30px 36px;font-size:12px;line-height:1.85;color:#222}
#pdf-render .md-body h1{font-size:20px}
#pdf-render .md-body h2{font-size:15px}
#pdf-render .ai-src-index{margin-top:16px;border:1px solid #e3d6c2;border-radius:10px;padding:10px 14px;background:#fdfaf4}
#pdf-render .ai-src-index summary{font-size:11.5px}
#pdf-render .ai-src-index .bd-ref{font-size:10px}
.briefout.brief-err{color:#c0392b}
/* 法律卡片：原文 + 英文译本双链接 */
.legal-go-group{flex:none;align-self:center;display:flex;flex-direction:column;gap:7px;align-items:stretch;min-width:132px;max-width:240px}
.legal-go-en{background:#f6ecdb;border-color:#e3d2b8;color:#8a5410}
.legal-url-line{display:block;font-size:10px;color:var(--muted);text-decoration:none;word-break:break-all;overflow-wrap:anywhere;max-width:230px;line-height:1.5;margin-top:1px}
.legal-url-line:hover{color:#d9731f;text-decoration:underline}
@media(max-width:900px){.legal-item{grid-template-columns:1fr;gap:9px}.legal-go{justify-self:start}.legal-go-group{flex-direction:row;flex-wrap:wrap;min-width:0;max-width:100%}.legal-url-line{max-width:none;flex:1 1 100%}}
/* AI 简报结果区 */
.brief-result{padding:14px 16px}
.brief-ok{font-size:12.5px;color:#5d4632;line-height:1.75;margin-bottom:10px}
.brief-result-actions{display:flex;gap:10px;flex-wrap:wrap}
/* 打印专用报告：屏幕隐藏，打印时仅显示它（矢量中文、自动分页） */
#print-report{display:none}
@media print{
  #landing,.app,#pdf-overlay,#ai-key-modal,#pdf-render{display:none!important}
  #print-report{display:block!important}
  @page{size:A4;margin:15mm 14mm}
  html,body{background:#fff!important}
  #print-report{font-family:"Songti SC","SimSun","Times New Roman",serif;color:#111;font-size:10.5pt;line-height:1.75}
  #print-report .md-body{max-height:none;overflow:visible;border:none;border-radius:0;padding:0;color:#111;font-size:10.5pt;line-height:1.75}
  #print-report .md-body h1{font-size:18pt;margin:0 0 10pt;color:#111}
  #print-report .md-body h2{font-size:13.5pt;margin:14pt 0 7pt;border-left:4px solid #b07a2e;padding-left:8px;color:#111;break-after:avoid}
  #print-report .md-body h3{font-size:11.5pt;margin:10pt 0 5pt;color:#111;break-after:avoid}
  #print-report .md-body p{margin:5pt 0}
  #print-report .md-body ul,#print-report .md-body ol{margin:5pt 0 5pt 20pt;padding:0}
  #print-report .md-body li{margin:2.5pt 0}
  #print-report .md-body blockquote{background:#f6f0e6;border-left:3px solid #c9a05a;padding:6pt 10pt;margin:8pt 0;color:#333}
  #print-report .md-body table{width:100%;border-collapse:collapse;margin:8pt 0;font-size:9pt;table-layout:auto}
  #print-report .md-body th,#print-report .md-body td{border:1px solid #999;padding:4pt 6pt;text-align:left;vertical-align:top;word-break:break-word;overflow-wrap:anywhere}
  #print-report .md-body th{background:#f0e6d6}
  #print-report .md-body a{color:#111;text-decoration:underline;word-break:break-all}
  #print-report .md-body code{background:#f3eee4;padding:1pt 3pt;font-size:9pt}
  #print-report .ai-src-index{border:1px solid #ccc;border-radius:0;padding:8pt 10pt;margin-top:12pt;background:#fff}
  #print-report .ai-src-index>summary{display:none}
  #print-report .ai-src-index>*:not(summary){display:block!important}
  #print-report .bd-ref{font-size:8.8pt;color:#333;padding:3pt 0;border-bottom:1px dotted #ccc;break-inside:avoid;word-break:break-all}
  #print-report tr{break-inside:avoid}
}
.footer{margin-top:38px;color:var(--ink2);font-size:10.5px;line-height:1.9;text-align:center}

/* 进入页 */
#landing{position:fixed;inset:0;z-index:100;display:flex;align-items:center;justify-content:center;padding:34px;
 background:linear-gradient(150deg,rgba(253,248,239,.62),rgba(255,240,224,.52)),url("__BG_URI__");background-size:cover;background-position:center;transition:opacity .6s ease,visibility .6s}
#landing.leave{opacity:0;visibility:hidden;pointer-events:none}
.landing-inner{display:grid;grid-template-columns:minmax(0,1.04fr) minmax(0,.96fr);gap:34px;align-items:center;max-width:1220px;width:100%}
.hero-glass{background:rgba(255,255,255,.55);backdrop-filter:blur(26px) saturate(1.35);-webkit-backdrop-filter:blur(26px) saturate(1.35);border:1px solid var(--glass-bd);border-radius:30px;padding:42px 40px;color:var(--ink);box-shadow:var(--warm-shadow)}
.hero-glass .eyebrow{color:#d9731f}
.hero-glass h1{font-family:'Fredoka','Noto Sans SC',sans-serif;font-size:clamp(30px,4.3vw,47px);line-height:1.18;margin:14px 0 16px;letter-spacing:-.5px;color:var(--ink)}
.hero-glass p{font-size:14px;line-height:1.95;color:var(--ink2);margin:0 0 22px}
.hero-chips{display:flex;gap:9px;flex-wrap:wrap;margin-bottom:26px}
.hero-chips span{font-size:11.5px;font-weight:700;padding:7px 13px;border-radius:20px;background:rgba(255,255,255,.66);border:1px solid var(--glass-bd);color:var(--ink2);display:inline-flex;align-items:center;gap:6px}
.hero-chips svg{width:13px;height:13px;color:var(--th)}
.cta{position:relative;display:inline-flex;align-items:center;gap:11px;border:0;cursor:pointer;font-family:inherit;font-size:16px;font-weight:900;color:#fff;
 padding:17px 34px;border-radius:18px;background:linear-gradient(135deg,#ff8a3c,#ff6b57 55%,#ff4d8d);box-shadow:0 16px 34px rgba(255,107,87,.42);transition:.2s}
.cta:hover{transform:translateY(-3px) scale(1.02)}
.cta .arrow{transition:transform .2s}.cta:hover .arrow{transform:translateX(5px)}
.cta svg{width:18px;height:18px}
.cta::after{content:"";position:absolute;inset:0;border-radius:18px;border:2px solid rgba(255,255,255,.75);animation:ctapulse 2.2s ease-out infinite}
@keyframes ctapulse{0%{transform:scale(1);opacity:.8}70%{transform:scale(1.12);opacity:0}100%{opacity:0}}
.hero-map{background:rgba(255,255,255,.5);backdrop-filter:blur(22px);-webkit-backdrop-filter:blur(22px);border:1px solid var(--glass-bd);border-radius:30px;padding:18px;box-shadow:var(--warm-shadow)}
.hero-map .map-cap{display:flex;justify-content:space-between;align-items:center;color:var(--ink);font-size:12px;font-weight:800;padding:2px 8px 10px}
.hero-map .map-cap span{font-size:10.5px;font-weight:500;color:var(--muted)}
.hero-map .map-host svg{width:100%;height:auto}

.map-pin{cursor:pointer}
.map-pin .pin-dot{transition:r .2s}
.map-pin:hover .pin-dot{r:6.8}
.pin-pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-out infinite}
@keyframes pulse{0%{transform:scale(.6);opacity:.7}70%{transform:scale(2);opacity:0}100%{opacity:0}}
.map-label{font-size:15px;font-weight:800;fill:#43302a;paint-order:stroke;stroke:rgba(255,255,255,.94);stroke-width:3.6px;stroke-linejoin:round}
.sea-country{transition:fill-opacity .2s,filter .2s}
.sea-country.hi:hover{fill-opacity:1;filter:brightness(1.08)}

@media(max-width:1100px){
 .app{grid-template-columns:1fr}
 .sidebar{position:relative;height:auto;flex-direction:row;flex-wrap:wrap;align-items:center;padding:12px 14px;gap:10px}
 .brand{flex:1;min-width:170px}.map-card{display:none}.searchbox{order:5;flex-basis:100%}.nav{flex-direction:row;flex-wrap:wrap;flex:2;min-width:260px}.nav button{padding:9px 12px}.sidefoot{display:none}
 .country-grid{grid-template-columns:repeat(3,minmax(0,1fr))}
 .two-col,.two-col-2,.formgrid,.mon-stats{grid-template-columns:1fr}
 .landing-inner{grid-template-columns:1fr;gap:22px}
 #landing{overflow-y:auto;align-items:flex-start;padding:26px 18px}
 .hero-glass{padding:30px 24px}
}
@media(max-width:620px){
 .metric-row,.country-grid{grid-template-columns:1fr 1fr}
 .metric strong{font-size:42px}
 .topbar{flex-direction:column}.datestamp{text-align:left}
}
</style>
<script src="https://cdn.jsdelivr.net/npm/html2pdf.js@0.10.2/dist/html2pdf.bundle.min.js"></script>
</head><body>

<div id="landing">
  <div class="landing-inner">
    <div class="hero-glass">
      <div class="eyebrow">SOUTHEAST ASIA · PLATFORM ECONOMY &amp; LABOUR GOVERNANCE</div>
      <h1>平台之下<br>东南亚六国观察站</h1>
      <p>以地图为入口，串联泰国、越南、菲律宾、柬埔寨、老挝、缅甸的平台经济、劳动身份、社会保障与集体协商资料。点击地图点位或下方按钮，进入研究看板。</p>
      <div class="hero-chips">
        <span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>六国覆盖</span>
        <span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>地图点位</span>
        <span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"/><path d="M7 14l4-4 3 3 5-6"/></svg>多维看板</span>
        <span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>每日采集</span>
      </div>
      <button class="cta" id="enter-btn">点击了解 <svg class="arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg></button>
    </div>
    <div class="hero-map">
      <div class="map-cap">东南亚 · 平台劳动治理 <span>点击点位进入对应国家</span></div>
      <div class="map-host" id="hero-map"></div>
    </div>
  </div>
</div>

<div class="app">
  <aside class="sidebar">
    <div class="brand">
      <div class="brandmark"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg></div>
      <div><strong>平台之下</strong><small>SEA PLATFORM MONITOR</small></div>
    </div>
    <div class="searchbox">
      <svg class="s-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
      <input id="global-q" type="text" placeholder="搜索资料、事件、来源…" autocomplete="off">
      <div class="global-dd" id="global-dd"></div>
    </div>
    <div class="map-card">
      <div class="map-title">东南亚分布</div>
      <div class="map-host" id="side-map"></div>
    </div>
    <nav class="nav">
      <button class="active" data-page="overview"><span class="ico" data-ic="home"></span>研究总览</button>
      <button data-page="library"><span class="ico" data-ic="book"></span>研究资料库</button>
      <button data-page="legal"><span class="ico" data-ic="scale"></span>相关法律</button>
      <button data-page="timeline"><span class="ico" data-ic="clock"></span>政策事件时间轴</button>
      <button data-page="monitor"><span class="ico" data-ic="radar"></span>动态监测</button>
      <button data-page="brief"><span class="ico" data-ic="spark"></span>政策简报</button>
    </nav>
    <div class="sidefoot"><span class="live"></span>公开研究展示端<br>公开来源整理 · 持续更新<br>V5.5 · Tropical Light Glass</div>
  </aside>

  <main class="main">
    <header class="topbar">
      <div>
        <div class="eyebrow">SOUTHEAST ASIA · PLATFORM ECONOMY</div>
        <h1>东南亚六国平台经济与劳动治理观察站</h1>
        <div class="lead">围绕平台市场、劳动关系与权益保障，持续整理泰国、越南、菲律宾、柬埔寨、老挝和缅甸的政策资料、研究成果与市场动态。</div>
      </div>
      <div class="datestamp"><strong id="today" title="当前本地时间（实时）">—</strong></div>
    </header>

    <section class="page active" id="page-overview">
      <div class="metric-row">
        <div class="metric m1"><span class="m-ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg></span>
          <label><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>覆盖国家</label>
          <strong id="m-countries">0</strong><small>泰国 · 越南 · 菲律宾 · 柬埔寨 · 老挝 · 缅甸</small></div>
        <div class="metric m2"><span class="m-ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="13" y2="17"/></svg></span>
          <label><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg>收录条目总量</label>
          <strong id="m-materials">0</strong><small>论文 · 报告 · 法律 · 新闻 · 政策事件</small></div>
      </div>

      <div class="sectionhead"><div><h2>六国概览</h2><p>按六国收录条目总量统计（研究资料 · 新闻动态 · 政策事件，不含区域层面条目），点击卡片进入该国时间轴</p></div></div>
      <div class="country-grid" id="country-grid"></div>

      <div class="two-col">
        <div class="panel">
          <div class="sectionhead" style="margin-top:0"><div><h2>研究与事件时间趋势</h2><p>按年份统计历史事件与研究资料收录量，可切换区间粒度</p></div></div>
          <div class="chart-scroll"><div id="trend-chart"></div></div>
          <div class="trend-bar">
            <div id="trend-legend" class="trend-legend"></div>
            <div class="seg" id="trend-seg">
              <button type="button" data-g="year" class="on">按年</button>
              <button type="button" data-g="5">5年区间</button>
              <button type="button" data-g="10">10年区间</button>
            </div>
          </div>
          <div class="chart-note" id="trend-note"></div>
        </div>
        <div class="panel">
          <div class="sectionhead" style="margin-top:0"><div><h2>研究议题分布</h2><p>研究资料 · 新闻动态 · 政策事件按议题归并</p></div></div>
          <div class="donut-wrap"><div id="topic-donut"></div><div class="donut-legend" id="topic-legend"></div></div>
          <div class="donut-note" id="topic-note"></div>
        </div>
      </div>

      <div class="panel news-panel" style="margin-top:18px">
        <div class="sectionhead" style="margin-top:0">
          <div><h2>最新平台动态</h2><p>自动采集的六国新闻与行业报道，按发布时间倒序，点击标题查看原文</p></div>
          <span class="news-live"><i></i>每日自动更新</span>
        </div>
        <div class="news-grid" id="news-grid"></div>
        <div class="news-more"><button class="btn light" onclick="go('monitor')">查看全部动态资讯<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg></button></div>
      </div>

      <div class="two-col-2">
        <div class="panel">
          <div class="sectionhead" style="margin-top:0"><div><h2>最新研究资料</h2><p>研究资料库中按发布日期倒序</p></div><button class="btn light" onclick="go('library')">进入资料库<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg></button></div>
          <div class="feat-list" id="featured-materials"></div>
        </div>
        <div class="panel">
          <div class="sectionhead" style="margin-top:0"><div><h2>最近政策事件</h2><p>按事件日期倒序</p></div></div>
          <div class="recent-list" id="recent-events"></div>
        </div>
      </div>

      <div class="panel" style="margin-top:18px">
        <div class="sectionhead" style="margin-top:0"><div><h2>六国覆盖与相关法律</h2><p>收录总量为研究资料 · 新闻动态 · 政策事件之和；其后为各分类规模与相关法律条目，点击国家或法律数查看该国法律原文</p></div>
          <button class="btn light" onclick="go('legal')">相关法律<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg></button></div>
        <div style="overflow-x:auto"><table class="cover-table" id="cover-table"></table></div>
      </div>
    </section>

    <section class="page" id="page-library">
      <div class="sectionhead"><div><h2>研究资料库</h2><p>统一检索历史事件、研究资料与动态候选，保留原始来源链接</p></div></div>
      <div class="toolbar">
        <input id="lib-q" placeholder="搜索标题、摘要、来源或关键词…">
        <select id="lib-country"><option value="">全部国家</option></select>
        <select id="lib-topic"><option value="">全部议题</option></select>
        <select id="lib-type"><option value="">全部类型</option></select>
        <button class="btn" onclick="renderLibrary()"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>检索</button>
        <button class="btn light" onclick="exportCSV()"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>导出 CSV</button>
      </div>
      <div class="smallmuted" id="lib-count"></div>
      <div class="records" id="library-results" style="margin-top:12px"></div>
    </section>

    <section class="page" id="page-timeline">
      <div class="sectionhead"><div><h2>政策与事件时间轴</h2><p>平台经济发展、劳动治理制度及相关社会事件</p></div></div>
      <div class="toolbar">
        <select id="tl-country"><option value="">全部国家</option></select>
        <select id="tl-topic"><option value="">全部议题</option></select>
        <input id="tl-q" placeholder="输入关键词筛选…">
        <button class="btn" onclick="renderTimeline()"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/></svg>筛选</button>
      </div>
      <div class="timeline" id="timeline-list"></div>
    </section>

    <section class="page" id="page-legal">
      <div class="sectionhead"><div><h2>相关法律</h2><p>仅收录各国及区域层面已通过法律、立法草案、行政法规与规章、司法裁判文书、政府劳动咨询及国际劳工标准（公约、建议书）等官方或权威法律文本；新闻报道、律所解读、研究报告、企业材料与第三方转载不在本页。</p></div></div>
      <div class="legal-tabs" id="legal-tabs"></div>
      <div class="toolbar">
        <input id="legal-q" placeholder="搜索法律名称、发布机构或关键词…">
        <select id="legal-type"><option value="">全部类型</option></select>
      </div>
      <div class="legal-list" id="legal-list"></div>
      <div class="legal-note">说明：本页仅整理官方或权威法律文本，供学术研究与比较参考，不构成法律意见；具体适用以各国官方公报与现行有效文本为准。草案与已生效法律分别标注。</div>
    </section>

    <section class="page" id="page-monitor">
      <div class="sectionhead"><div><h2>政策动态监测</h2><p>自动发现的公开新闻线索与信息源目录</p></div><span class="chip c-kind"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11a9 9 0 0 1 9 9M4 4a16 16 0 0 1 16 16"/><circle cx="5" cy="19" r="1"/></svg>公开来源 · 持续更新</span></div>
      <div class="mon-stats">
        <div class="mon-stat"><label><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>登记信息源</label><strong id="mon-sources">0</strong></div>
        <div class="mon-stat"><label><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 22h16a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v16a2 2 0 0 1-4 0V6a2 2 0 0 1 2-2"/></svg>候选资讯</label><strong id="mon-count">0</strong></div>
      </div>
      <div class="mon-updated" id="mon-updated"></div>
      <div class="sectionhead"><div><h2>监测信息源目录</h2><p>当前登记的官方机构、国际组织、研究机构与本土媒体</p></div></div>
      <div class="source-grid" id="source-list"></div>
      <div class="sectionhead"><div><h2>最新动态候选</h2><p>自动采集的公开新闻线索</p></div></div>
      <div class="records" id="monitor-results"></div>
    </section>

    <section class="page" id="page-brief">
      <div class="sectionhead"><div><h2>政策简报工作台</h2><p>依次选择国家、议题、报告类型与时间范围，点击生成，AI 基于库内证据撰写中文简报并自动下载 PDF</p></div><span class="chip c-kind"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/></svg>AI 生成 · 来源可追溯</span></div>
      <div class="panel">
        <div class="formgrid">
          <div class="formgroup"><label>国家</label><select id="brief-country"></select></div>
          <div class="formgroup"><label>研究议题</label><select id="brief-topic"><option value="">全部议题</option></select></div>
          <div class="formgroup"><label>报告类型</label><select id="brief-kind"><option>国别政策简报</option><option>专题政策简报</option><option>企业出海风险提示</option><option>六国比较报告</option></select></div>
          <div class="formgroup"><label>资料时间范围</label><select id="brief-range"><option value="all">全部已收录资料</option><option value="365">最近一年</option><option value="90">最近90天</option><option value="30">最近30天</option></select></div>
          <div class="formgroup" style="grid-column:1/-1"><label>补充关注重点（可选）</label><textarea id="brief-focus" placeholder="例如：重点关注劳动者身份认定、职业伤害保障及政策执行情况。"></textarea></div>
        </div>
        <div style="display:flex;gap:10px;margin-top:16px;flex-wrap:wrap;align-items:center">
          <button class="btn" id="brief-generate" type="button" onclick="generateBriefPdf()">生成简报并下载 PDF</button>
          <button class="btn light" type="button" onclick="copyBrief()">复制文本</button>
          <button class="btn light" type="button" onclick="downloadBrief()">下载 TXT</button>
        </div>
        <div id="brief-output" class="briefout">选择国家与议题后，点击「生成简报并下载 PDF」。首次使用会弹出一次 API 配置（Key 仅保存在本浏览器），生成约需 20–90 秒，完成后自动下载 PDF。</div>
      </div>

      <div id="pdf-render" aria-hidden="true"></div>

      <div id="ai-key-modal" class="ai-modal-mask" hidden>
        <div class="ai-modal">
          <div class="ai-modal-head"><h3>配置 AI 接口（仅首次）</h3><button class="ai-modal-x" type="button" onclick="closeAiKeyModal()" aria-label="关闭">×</button></div>
          <p class="ai-modal-tip">填写一个 OpenAI 兼容的 API Key，仅保存在本浏览器 localStorage，不会写入页面或仓库。推荐 DeepSeek（中文稳定、成本低）或豆包 / 火山方舟。</p>
          <label class="ai-modal-label">服务商
            <select id="ai-vendor" onchange="onAiVendorChange()">
              <option value="deepseek" selected>DeepSeek</option>
              <option value="doubao">豆包 / 火山方舟</option>
              <option value="openai">OpenAI</option>
              <option value="custom">自定义端点</option>
            </select>
          </label>
          <label class="ai-modal-label">Base URL<input id="ai-base" type="text" placeholder="https://api.deepseek.com" autocomplete="off"></label>
          <label class="ai-modal-label">模型 / 接入点 ID<input id="ai-model" type="text" placeholder="deepseek-chat" autocomplete="off"></label>
          <label class="ai-modal-label">API Key<input id="ai-key" type="password" placeholder="sk-..." autocomplete="off"></label>
          <div id="ai-test-status" class="ai-test-status"></div>
          <div class="ai-modal-actions">
            <button class="btn light sm" type="button" onclick="testAiConnection()">测试连接</button>
            <button class="btn" type="button" onclick="saveAiKeyAndGenerate()">保存并生成简报</button>
          </div>
        </div>
      </div>
    </section>

    <div class="footer">平台之下 · 东南亚六国平台经济与劳动治理观察站 · V5.5 Tropical Light Glass<br>数据由研究团队整理及公开来源发现构成，仅供研究参考。</div>
  </main>
</div>

<div id="print-report" aria-hidden="true"></div>

<script>
const DATA=__DATA__;
const MAP_SVG=__MAP_JSON__;
const countries=['泰国','越南','菲律宾','柬埔寨','老挝','缅甸'];
const countryFilters=[...countries,'区域'];
const CC={'泰国':'#f0932b','越南':'#e8453c','菲律宾':'#4f9fe0','柬埔寨':'#d9a414','老挝':'#8b7fd6','缅甸':'#c0604f'};
const CODE={'泰国':'TH','越南':'VN','菲律宾':'PH','柬埔寨':'KH','老挝':'LA','缅甸':'MM'};
const ev=DATA.events||[],arts=DATA.articles||[],materials=DATA.materials||[],sources=DATA.sources||[],runs=DATA.runs||[];

const ICONS={
 home:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>',
 book:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg>',
 clock:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
 grid:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/></svg>',
 radar:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>',
 spark:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/></svg>',
 search:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>',
 pin:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>',
 arrow:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>',
 ext:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>',
 file:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>',
 news:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 22h16a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v16a2 2 0 0 1-4 0V6a2 2 0 0 1 2-2"/></svg>',
 book2:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>',
 source:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>',
 empty:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>',
 scale:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v18"/><path d="M7 21h10"/><path d="M5 7h14"/><path d="M7 7l-3 6a3 3 0 0 0 6 0L7 7z"/><path d="M17 7l-3 6a3 3 0 0 0 6 0l-3-6z"/></svg>'
};
function ic(n,cls){return ICONS[n]?ICONS[n].replace('<svg','<svg class="'+(cls||'')+'"'):''}

function topicGroup(t){
 t=String(t||'');
 if(/社保|职业安全|社会保障|工伤|职业伤害|高温/.test(t))return '社会保障与职业安全';
 if(/集体|协商|争议|罢工|诉求|工会/.test(t))return '集体协商与劳动争议';
 if(/身份|立法|法律|法规|政策|劳动咨询|劳动关系|合同|公共治理/.test(t))return '劳动身份与相关法律';
 if(/收入|工资|薪酬|工作条件|劳动条件|工时|算法|平台管理|利益分配/.test(t))return '收入、算法与工作条件';
 if(/市场|平台|行业|规模|结构|发展|进入|经济/.test(t))return '平台市场与行业发展';
 return '研究与其他';
}
function mtypeGroup(m){
 m=String(m||'');
 if(/法|条例|政策|政府|劳动咨询|国际公约|行政法规|法律解读/.test(m))return '法律法规与政策';
 if(/报告|研究|论文|期刊|学位|调查|简报|数据库|工作/.test(m))return '研究报告与学术';
 if(/新闻|公告|官网|网络文章|访谈|公开信|企业公开|劳动者公开/.test(m))return '新闻与公告';
 return '其他';
}

const all=[
 ...ev.map(x=>({...x,_type:'历史事件',group:'历史事件',date:x.event_date,title:x.title,summary:x.summary||x.notes,source:x.source,url:x.url,country:x.country,topic:x.topic})),
 ...arts.map(x=>({...x,_type:'动态候选',group:'动态候选',date:(x.published_utc||x.discovered_utc||'').slice(0,10),title:x.title_zh||x.title,origTitle:x.title_zh?x.title:'',summary:x.summary_zh||x.summary,source:x.source,url:x.url,country:x.country,topic:x.topic})),
 ...materials.map(x=>({...x,_type:'研究资料',group:mtypeGroup(x.material_type),date:x.published_date,title:x.title_zh,origTitle:x.title_original,summary:x.summary,source:x.publisher,url:x.url,country:x.country,topic:x.topic,mtype:x.material_type}))
];
const $=id=>document.getElementById(id);
function esc(s){return String(s??'').replace(/&nbsp;/g,' ').replace(/&amp;/g,'&').replace(/&quot;/g,'"').replace(/&#39;|&apos;/g,"'").replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function initSelect(id,vals){vals.forEach(v=>$(id).insertAdjacentHTML('beforeend',`<option>${esc(v)}</option>`))}
function go(name){document.querySelectorAll('.page').forEach(x=>x.classList.toggle('active',x.id==='page-'+name));document.querySelectorAll('.nav button').forEach(x=>x.classList.toggle('active',x.dataset.page===name));window.scrollTo({top:0,behavior:'smooth'});if(name==='library')renderLibrary();if(name==='timeline')renderTimeline();if(name==='monitor')renderMonitor();if(name==='legal')renderLegal()}
document.querySelectorAll('.nav button').forEach(b=>b.addEventListener('click',()=>go(b.dataset.page)));
document.querySelectorAll('.nav button .ico').forEach(el=>{el.innerHTML=ic(el.dataset.ic)});
function tickClock(){
 const d=new Date(),p=n=>String(n).padStart(2,'0');
 $('today').textContent=`${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
}
tickClock();setInterval(tickClock,1000);

document.querySelectorAll('.map-host').forEach(h=>{h.innerHTML=MAP_SVG});
function enterApp(){const l=$('landing');if(l&&!l.classList.contains('leave')){l.classList.add('leave');setTimeout(()=>{l.style.display='none'},650)}}
$('enter-btn').addEventListener('click',enterApp);
document.addEventListener('click',e=>{const p=e.target.closest('.map-pin');if(!p)return;const c=p.dataset.country;enterApp();setTimeout(()=>{setTlCountry(c);go('timeline')},320)});
function setTlCountry(c){$('tl-country').value=c;renderTimeline()}
function filterCountry(c){enterApp();$('tl-country').value=c;go('timeline')}

/* 侧栏全局搜索 */
const gq=$('global-q'),gdd=$('global-dd');
function renderGlobal(){
 const q=gq.value.trim().toLowerCase();
 if(!q){gdd.classList.remove('show');gdd.innerHTML='';return}
 const hits=all.filter(x=>[x.title,x.origTitle,x.summary,x.source,x.topic,x.country].join(' ').toLowerCase().includes(q)).slice(0,8);
 if(!hits.length){gdd.innerHTML='<div class="gempty">没有匹配的资料，回车可在资料库中检索。</div>';gdd.classList.add('show');return}
 gdd.innerHTML=hits.map(x=>{const icn=x._type==='研究资料'?'book2':(x._type==='动态候选'?'news':'file');
  return `<div class="gitem" data-q="${esc(q)}"><span class="g-ico">${ic(icn)}</span><div><div class="g-t">${esc(x.title)}</div><div class="g-m">${esc(x.country||'区域')} · ${esc(x.date||'日期未标注')} · ${esc(x._type)}</div></div></div>`}).join('');
 gdd.classList.add('show');
 gdd.querySelectorAll('.gitem').forEach(it=>it.addEventListener('click',()=>{const kw=it.dataset.q;gq.value=kw;gdd.classList.remove('show');go('library');$('lib-q').value=kw;renderLibrary()}));
}
gq.addEventListener('input',renderGlobal);
gq.addEventListener('focus',()=>{if(gq.value.trim())renderGlobal()});
gq.addEventListener('keydown',e=>{if(e.key==='Enter'){const q=gq.value.trim();gdd.classList.remove('show');go('library');$('lib-q').value=q;renderLibrary()}});
document.addEventListener('mousedown',e=>{if(!e.target.closest('.searchbox'))gdd.classList.remove('show')});

function countUp(el,target){const t0=performance.now(),dur=950;function step(t){const p=Math.min(1,(t-t0)/dur),e=1-Math.pow(1-p,3);el.textContent=Math.round(target*e);if(p<1)requestAnimationFrame(step)}requestAnimationFrame(step)}

function renderOverview(){
 countUp($('m-countries'),6);countUp($('m-materials'),all.length);
 const countryAll=c=>all.filter(x=>x.country===c).length;
 const max=Math.max(...countries.map(countryAll),1);
 $('country-grid').innerHTML=countries.map(c=>{const m=materials.filter(x=>x.country===c).length;const a=arts.filter(x=>x.country===c).length;const e=ev.filter(x=>x.country===c).length;const t=m+a+e;const s=sources.filter(x=>x.country===c).length;
  return `<button class="country-card" style="--cc:${CC[c]}" onclick="filterCountry('${c}')">
   <div class="cc-top"><span class="cc-badge">${CODE[c]}</span><span class="cc-ico">${ic('pin')}</span></div>
   <h3>${c}</h3><div class="cc-num">${t}</div><div class="cc-sub">研究${m} · 新闻${a} · 事件${e}</div>
   <div class="cc-stats"><span>信息源 <b>${s}</b></span><span>历史事件 <b>${e}</b></span></div>
   <div class="cc-bar"><i data-w="${100*t/max}"></i></div><span class="cc-go">进入时间轴 ${ic('arrow')}</span></button>`}).join('');
 requestAnimationFrame(()=>document.querySelectorAll('.country-card .cc-bar i').forEach(i=>i.style.width=i.dataset.w+'%'));
 renderTrend();renderTopicDonut();renderNews();renderFeatured();renderRecent();renderCoverage();
}

function renderNews(){
 const box=$('news-grid');if(!box)return;
 const list=arts.slice(0,8);
 if(!list.length){box.innerHTML='<div class="empty" style="grid-column:1/-1">暂无自动采集新闻；每日采集任务运行后将在此展示。</div>';return}
 box.innerHTML=list.map(x=>{const rc=CC[x.country]||'#f0932b';const d=(x.published_utc||x.discovered_utc||'').slice(0,10);
  const title=x.title_zh||x.title||'未命名资讯';const orig=x.title_zh?x.title:'';const sum=(x.summary_zh||x.summary||'').replace(/\s+/g,' ').trim();
  const titleHtml=`${esc(title)}${orig?`<small class="news-orig">${esc(orig)}</small>`:''}`;
  return `<article class="news-card" style="--rc:${rc}">
   <div class="news-top"><span class="news-badge">${esc(CODE[x.country]||'REG')}</span><span class="news-date">${esc(d||'日期未标注')}</span><span class="news-src">${esc(x.source||'')}</span></div>
   ${x.url?`<a class="news-title" href="${esc(x.url)}" target="_blank" rel="noopener">${titleHtml}</a>`:`<div class="news-title">${titleHtml}</div>`}
   ${sum?`<p class="news-sum">${esc(sum)}</p>`:''}
   <div class="news-foot"><span class="news-topic">${esc(topicGroup(x.topic))}</span>
   ${x.url?`<a class="news-link" href="${esc(x.url)}" target="_blank" rel="noopener">阅读原文 ${ic('ext')}</a>`:''}</div>
  </article>`}).join('');
}

let trendGrain='year';
function renderTrend(){
 const yOf=d=>{const m=String(d||'').match(/^(20\d{2})/);return m?+m[1]:null};
 const raw={};
 ev.forEach(x=>{const y=yOf(x.event_date);if(y){raw[y]=raw[y]||{e:0,m:0};raw[y].e++}});
 materials.forEach(x=>{const y=yOf(x.published_date);if(y){raw[y]=raw[y]||{e:0,m:0};raw[y].m++}});
 let buckets=[];
 const ys=Object.keys(raw).map(Number);
 if(!ys.length){$('trend-chart').innerHTML='<div class="empty">暂无带年份的记录。</div>';return}
 if(trendGrain==='year'){
   const lo=Math.min(...ys),hi=Math.max(...ys);
   for(let y=lo;y<=hi;y++)buckets.push({label:String(y),e:(raw[y]||{}).e||0,m:(raw[y]||{}).m||0});
 }else{
   const w=trendGrain==='5'?5:10;
   const lo=Math.floor(Math.min(...ys)/w)*w,hi=Math.max(...ys);
   for(let s=lo;s<=hi;s+=w){let e=0,m=0;for(let y=s;y<s+w;y++){e+=(raw[y]||{}).e||0;m+=(raw[y]||{}).m||0}buckets.push({label:`${s}–${s+w-1}`,e,m})}
 }
 const H=272,L=38,R=16,T=18,B=30;const maxV=Math.max(1,...buckets.flatMap(b=>[b.e,b.m]));
 const avail=(document.querySelector('.chart-scroll')||{}).clientWidth||680;
 const colW=trendGrain==='year'?60:132;
 const W=Math.max(avail,L+R+buckets.length*colW);
 const iw=(W-L-R)/buckets.length;const bw=Math.min(15,iw*0.32);
 let grid='';for(let g=0;g<=4;g++){const v=maxV*g/4,yy=T+(H-T-B)-(H-T-B)*g/4;grid+=`<line x1="${L}" y1="${yy}" x2="${W-R}" y2="${yy}" stroke="#eadcc7" stroke-width="1"/><text x="${L-7}" y="${yy+3.5}" text-anchor="end" font-size="9.5" fill="#9a8474">${Math.round(v)}</text>`}
 let bars='';buckets.forEach((b,i)=>{const cx=L+iw*i+iw/2;const he=(H-T-B)*b.e/maxV,hm=(H-T-B)*b.m/maxV;
  bars+=`<rect x="${cx-bw-1}" y="${H-B-he}" width="${bw}" height="${he}" rx="3" fill="#f0932b"><title>${b.label} 事件 ${b.e}</title></rect>`;
  bars+=`<rect x="${cx+1}" y="${H-B-hm}" width="${bw}" height="${hm}" rx="3" fill="#4f9fe0"><title>${b.label} 资料 ${b.m}</title></rect>`;
  bars+=`<text x="${cx}" y="${H-B+15}" text-anchor="middle" font-size="9.5" fill="#9a8474">${b.label}</text>`});
 $('trend-chart').innerHTML=`<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img">${grid}${bars}</svg>`;
 $('trend-legend').innerHTML=`<span><i style="background:#f0932b"></i>历史事件</span><span><i style="background:#4f9fe0"></i>研究资料</span>`;
 const noDate=materials.filter(x=>!yOf(x.published_date)).length;
 $('trend-note').textContent=noDate?`另有 ${noDate} 条研究资料未标注发布年份，未计入上方趋势；可在资料库中检索查看。`:'';
}

function renderTopicDonut(){
 const tc={};all.forEach(x=>{const g=topicGroup(x.topic);tc[g]=(tc[g]||0)+1});
 const entries=Object.entries(tc).sort((a,b)=>b[1]-a[1]);const total=all.length||1;const R=52,C=2*Math.PI*R;
 const cols=['#f0932b','#e8453c','#4f9fe0','#8b7fd6','#d9a414','#c0604f','#ff4d8d'];
 let off=0,circles='';entries.forEach(([k,v],i)=>{const len=v/total*C;circles+=`<circle class="donut-seg" data-i="${i}" cx="70" cy="70" r="${R}" fill="none" stroke="${cols[i%cols.length]}" stroke-width="16" stroke-dasharray="${len} ${C-len}" stroke-dashoffset="${-off}" transform="rotate(-90 70 70)"/>`;off+=len});
 $('topic-donut').innerHTML=`<svg width="140" height="140" viewBox="0 0 140 140" style="overflow:visible">${circles}<text x="70" y="66" text-anchor="middle" font-family="Fredoka" font-size="26" font-weight="700" fill="#3d2b22">${all.length}</text><text x="70" y="86" text-anchor="middle" font-size="10" fill="#9a8474">条目</text></svg><div id="donut-tip"></div>`;
 $('topic-legend').innerHTML=entries.map(([k,v],i)=>`<div data-i="${i}"><i style="background:${cols[i%cols.length]}"></i><span>${esc(k)}</span><b>${v}</b></div>`).join('');
 const __tn=$('topic-note');if(__tn)__tn.textContent=`全部条目 ${all.length} = 研究资料 ${materials.length} + 新闻动态 ${arts.length} + 政策事件 ${ev.length}`;
 const tip=$('donut-tip'),segs=$('topic-donut').querySelectorAll('.donut-seg');
 function hl(i,on){const c=segs[i];if(c)c.setAttribute('stroke-width',on?20:16)}
 function jump(k){go('library');$('lib-topic').value=k;renderLibrary()}
 segs.forEach((c,i)=>{
  c.addEventListener('mouseenter',()=>{hl(i,true);const e=entries[i];tip.innerHTML=`${esc(e[0])} · ${e[1]} 条（${Math.round(e[1]/total*100)}%）`;tip.style.display='block'});
  c.addEventListener('mousemove',ev=>{const r=$('topic-donut').getBoundingClientRect();tip.style.left=(ev.clientX-r.left+14)+'px';tip.style.top=(ev.clientY-r.top-12)+'px'});
  c.addEventListener('mouseleave',()=>{hl(i,false);tip.style.display='none'});
  c.addEventListener('click',()=>jump(entries[i][0]));
 });
 $('topic-legend').querySelectorAll('div').forEach((d,i)=>{
  d.addEventListener('mouseenter',()=>hl(i,true));d.addEventListener('mouseleave',()=>hl(i,false));
  d.addEventListener('click',()=>jump(entries[i][0]));
 });
}

function renderFeatured(){
 const list=materials.slice(0,7);
 $('featured-materials').innerHTML=list.length?list.map(x=>{const rc=CC[x.country]||'#f0932b';
  const fp=(x.publisher&&!/用户汇总|用户资料|汇总资料表/.test(x.publisher))?x.publisher:'';
  return `<div class="feat" style="--rc:${rc}"><span class="f-dot"></span><div class="f-body"><div class="f-t">${esc(x.title_zh||x.title_original||'未命名资料')}</div>
  <div class="f-m"><span class="tag">${esc(x.country||'区域')}</span><span>${esc(mtypeGroup(x.material_type))}</span><span>${esc(x.published_date||'日期未标注')}</span>${fp?`<span>${esc(fp)}</span>`:''}</div></div>
  ${x.url?`<a href="${esc(x.url)}" target="_blank" rel="noopener" title="查看来源">${ic('ext')}</a>`:''}</div>`}).join(''):'<div class="empty">暂无研究资料。</div>';
}
function renderRecent(){
 const list=ev.slice(0,6);
 $('recent-events').innerHTML=list.length?list.map(x=>{const rc=CC[x.country]||'#f0932b';const d=(x.event_date||'').slice(0,10);
  return `<div class="rc-item"><div class="rc-date">${esc(d.slice(5)||'—')}<small>${esc(d.slice(0,4))}</small></div>
  <div><div class="rc-t">${esc(x.title)}</div><div class="rc-m"><span style="color:${rc};font-weight:700">${esc(x.country||'区域')}</span><span>${esc(topicGroup(x.topic))}</span><span>${esc(x.kind||'事件')}</span></div></div></div>`}).join(''):'<div class="empty">暂无历史事件。</div>';
}
function isLegalMaterial(x){
 const mt=String(x.material_type||'');
 const t=mt+' '+String(x.title_zh||'')+' '+String(x.title_original||'');
 // 非规范文本类型直接排除：新闻、研究、企业材料、访谈、官网、统计、数据库等
 if(/新闻|新闻报道|新闻稿|公告|法律解读|学术论文|学位论文|研究报告|研究简报|研究\/评论|调查研究|行业报告|机构.*研究|政策简报|政策分析|工作报告|网络文章|数据库|企业公开材料|官网页面|访谈|公开信|劳动者公开材料|区域行业报告|官方统计/.test(mt))return false;
 // 标题为事件报道/评论研究/企业市场/培训目录等非法律文本的排除
 if(/报道|解读|评析|评论|研究|调查|报告|论文|培训材料|培训|目录|诊断性审查|诊断|请愿|批评|访谈|公开信|企业|市场结构|消费者|满意度|罢工|抗议|抵制|联名函|庆祝|周年|招聘|招募|骑手中心|业务页面|午餐|断网|生计|减薪|停工|维权|抗争|世界银行|世行/.test(String(x.title_zh||'')))return false;
 // 正向：法律/法规/规章/公约/建议书/咨询/判例/草案/法令/条例/编号等规范特征
 return /法律|法规|法条|法令|法案|条例|规章|公约|建议书|立法|劳动咨询|社会保障法|社会保险法|工会法|最低工资|工资支付|劳动组织|劳动争议|就业与技能|草案|司法判例|判例|判决|裁决|仲裁|法院|G\.R\.|NLRC|劳动法|Law\b|Act\b|Decree|Prakas|Convention|Recommendation|Regulation|Advisory|NĐ-CP|NA\/|PO\//i.test(t);
}
function legalKind(x){
 const mt=String(x.material_type||'');
 const t=mt+' '+String(x.title_zh||'')+' '+String(x.title_original||'');
 const researchMT=/学术论文|学位论文|期刊|研究报告|研究简报|调查研究|研究\/评论|行业报告|机构\/研究报告|工作报告|网络文章|数据库|法律解读|政策简报|政策分析/.test(mt);
 if(/国际公约|公约|建议书|Convention|Recommendation/i.test(t))return '国际劳工标准';
 if(/草案|法案|draft|bill/i.test(t)&&!researchMT)return '立法草案';
 if(/劳动咨询|Advisory/i.test(t))return '劳动咨询';
 if(/行政法规|次级法令|部级规章|条例|法令|Decree|Prakas|Regulation|NĐ-CP/i.test(t)||/行政法规|法令|规章/.test(mt))return '行政法规与规章';
 if(/司法判例|裁判文书|法院判决|G\.R\.|NLRC/.test(mt)||/司法判例|G\.R\.|NLRC/.test(t))return '司法判例';
 if(/法律法规|法律生效|^法律$|法律$/.test(mt)||(/劳动法|社会保险|社会保障|工会|最低工资|工资支付|劳动组织|劳动争议|就业与技能|商店与营业|Law|Act/i.test(t)&&!researchMT))return '现行法律';
 if(researchMT||/解读|分析|简报|报告|研究|评论|论文|期刊/.test(t))return '研究与解读';
 if(/新闻|政府动态|政策文件|新闻稿|公告/.test(mt)||/政策|监管|动态/.test(t))return '政策动态';
 return '其他';
}
const LEGAL_W={'现行法律':0,'行政法规与规章':1,'司法判例':2,'劳动咨询':3,'国际劳工标准':4,'立法草案':5,'政策动态':6,'研究与解读':7,'其他':8};
let legalCountry='全部',legalQ='',legalType='';
const LEGAL_KEEP=new Set(['现行法律','立法草案','行政法规与规章','司法判例','劳动咨询','国际劳工标准']);
function legalItems(){
 return materials.filter(isLegalMaterial).map(x=>({...x,_kind:legalKind(x)})).filter(x=>LEGAL_KEEP.has(x._kind)).sort((a,b)=>{
  const ci=countryFilters.indexOf(a.country)-countryFilters.indexOf(b.country);if(ci)return ci;
  const w=(LEGAL_W[a._kind]??9)-(LEGAL_W[b._kind]??9);if(w)return w;
  return (b.published_date||'').localeCompare(a.published_date||'');
 });
}
function fmtYM(d){const m=String(d||'').match(/^(20\d{2})-(\d{1,2})/);if(!m)return d?String(d).slice(0,10):'日期未标注';return m[1]+'-'+String(+m[2]).padStart(2,'0')}
function legalHost(u){try{return new URL(u).hostname.replace(/^www\./,'')}catch(e){return ''}}
function legalCard(x){
 const rc=CC[x.country]||'#8a5410';const d=fmtYM(x.published_date||x.enact_date);const yr=String(x.published_date||x.enact_date||'').slice(0,4);
 const pub=(x.publisher&&!/用户汇总|用户资料|汇总资料表/.test(x.publisher))?x.publisher:'';
 const hist=(x.enact_date||x.effective_date||x.revision_status)?`<div class="legal-hist">
   ${x.enact_date?`<span class="lh-item"><b>颁布</b>${esc(x.enact_date)}</span>`:''}
   ${x.effective_date?`<span class="lh-item"><b>生效</b>${esc(x.effective_date)}</span>`:''}
   ${x.revision_status?`<p class="legal-rev">${esc(x.revision_status)}</p>`:''}
 </div>`:'';
 const note=(x.original_comment&&x.original_comment.trim()&&x.original_comment!==x.summary)?`<details class="legal-note"><summary>备注与核查说明</summary><p>${esc(x.original_comment)}</p></details>`:'';
 const cat=(x.original_category&&x.original_category!==x.material_type)?`<span class="legal-src">${esc(x.original_category)}</span>`:'';
 const srcLine=x.source_url
   ?`<a class="legal-url-line" href="${esc(x.source_url)}" target="_blank" rel="noopener" title="${esc(x.source_url)}">原始来源 · ${esc(legalHost(x.source_url))}</a>`
   :(x.url&&/^https?:\/\//i.test(x.url)
       ?`<a class="legal-url-line" href="${esc(x.url)}" target="_blank" rel="noopener" title="${esc(x.url)}">${esc(legalHost(x.url))}</a>`
       :(x.url?`<a class="legal-url-line" href="${esc(x.url)}" target="_blank" rel="noopener" title="${esc(x.url)}">站内托管 · 原文 PDF</a>`:''));
 return `<article class="legal-item" style="--rc:${rc}">
  <div class="legal-date">${esc(d)}<small>${esc(/^\d{4}-\d{2}$/.test(d)?yr:'')}</small></div>
  <div class="legal-body">
    <h3 class="legal-title">${esc(x.title_zh||x.title_original||'未命名法规')}</h3>
    ${x.title_zh&&x.title_original&&x.title_original!==x.title_zh?`<p class="legal-orig">${esc(x.title_original)}</p>`:''}
    ${x.summary?`<p class="legal-sum">${esc(x.summary)}</p>`:''}
    ${hist}
    <div class="legal-meta"><span class="legal-badge">${esc(x._kind)}</span><span class="legal-badge">${esc(x.country||'区域')}</span>${pub?`<span class="legal-src">${esc(pub)}</span>`:''}<span class="legal-src">${esc(x.material_type||'')}</span>${cat}</div>
    ${note}
  </div>
  <div class="legal-go-group">
    ${x.url?`<a class="legal-go" href="${esc(x.url)}" target="_blank" rel="noopener">原文 ${ic('ext')}</a>`:'<span class="legal-go nolink">暂无原文</span>'}
    ${x.url_en?`<a class="legal-go legal-go-en" href="${esc(x.url_en)}" target="_blank" rel="noopener">英文译本 ${ic('ext')}</a>`:''}
    ${srcLine}
    ${x.url_en?`<a class="legal-url-line" href="${esc(x.url_en)}" target="_blank" rel="noopener" title="${esc(x.url_en)}">${esc(legalHost(x.url_en))}（英）</a>`:''}
  </div>
 </article>`;
}
function renderLegal(){
 const allL=legalItems();
 $('legal-tabs').innerHTML=`<button class="legal-tab ${legalCountry==='全部'?'on':''}" onclick="setLegalCountry('全部')">全部<span class="lt-n">${allL.length}</span></button>`+
  countryFilters.map(c=>{const n=allL.filter(x=>x.country===c).length;return `<button class="legal-tab ${legalCountry===c?'on':''}" style="--rc:${CC[c]||'#8a5410'}" onclick="setLegalCountry('${c}')"><span class="lt-dot"></span>${c}<span class="lt-n">${n}</span></button>`}).join('');
 const ts=$('legal-type');
 if(!ts.dataset.filled){const kinds=[...new Set(allL.map(x=>x._kind))];ts.innerHTML='<option value="">全部类型</option>'+kinds.map(k=>`<option ${k===legalType?'selected':''}>${k}</option>`).join('');ts.dataset.filled='1';}
 const q=legalQ.trim().toLowerCase();
 const rows=allL.filter(x=>(legalCountry==='全部'||x.country===legalCountry)&&(!legalType||x._kind===legalType)&&(!q||[x.title_zh,x.title_original,x.summary,x.publisher,x.material_type,x.original_category,x.original_comment,x.enact_date,x.effective_date,x.revision_status].join(' ').toLowerCase().includes(q)));
 $('legal-list').innerHTML=rows.length?rows.map(legalCard).join(''):empty('当前筛选下暂无相关法律条目。');
}
function setLegalCountry(c){legalCountry=c;renderLegal()}
function goLegal(c){legalCountry=c||'全部';go('legal');renderLegal()}

function renderCoverage(){
 const legalN=c=>legalItems().filter(x=>x.country===c).length;
 const rows=countries.map(c=>{const e=ev.filter(x=>x.country===c).length,m=materials.filter(x=>x.country===c).length,a=arts.filter(x=>x.country===c).length,s=sources.filter(x=>x.country===c).length,l=legalN(c);return{c,e,m,a,s,l,t:m+a+e}});
 const maxT=Math.max(1,...rows.map(r=>r.t)),maxE=Math.max(1,...rows.map(r=>r.e)),maxM=Math.max(1,...rows.map(r=>r.m)),maxS=Math.max(1,...rows.map(r=>r.s)),maxL=Math.max(1,...rows.map(r=>r.l));
 $('cover-table').innerHTML=`<thead><tr><th>国家</th><th>收录总量</th><th>研究资料</th><th>新闻动态</th><th>历史事件</th><th>信息源</th><th>相关法律</th></tr></thead><tbody>`+
 rows.map(r=>`<tr>
  <td><span class="cname" style="--rc:${CC[r.c]}" onclick="goLegal('${r.c}')" title="查看${r.c}相关法律"><i></i>${r.c}</span></td>
  <td><b>${r.t}</b><span class="mini-track" style="--rc:${CC[r.c]}"><i style="width:${100*r.t/maxT}%"></i></span></td>
  <td>${r.m}<span class="mini-track" style="--rc:${CC[r.c]}"><i style="width:${100*r.m/maxM}%"></i></span></td>
  <td>${r.a}</td>
  <td>${r.e}<span class="mini-track" style="--rc:${CC[r.c]}"><i style="width:${100*r.e/maxE}%"></i></span></td>
  <td>${r.s}<span class="mini-track" style="--rc:${CC[r.c]}"><i style="width:${100*r.s/maxS}%"></i></span></td>
  <td><span class="legal-num" onclick="goLegal('${r.c}')" title="查看${r.c}相关法律">${r.l}</span><span class="mini-track" style="--rc:${CC[r.c]}"><i style="width:${100*r.l/maxL}%"></i></span></td>
 </tr>`).join('')+`</tbody>`;
}

function record(x){
 const rc=CC[x.country]||'#f0932b';
 const typeLabel=x._type==='研究资料'?mtypeGroup(x.mtype):(x.kind||x._type||'资料');
 const title=x.title_zh||x.title||'未命名资料';
 const orig=x.origTitle||(x.title_zh&&x.title?x.title:'');
 const src=(x.source&&!/用户汇总|用户资料|汇总资料表/.test(x.source))?x.source:'';
 return `<article class="record" style="--rc:${rc}"><h3>${esc(title)}</h3>
 ${orig&&orig!==title?`<p class="orig">${esc(orig)}</p>`:''}
 <div class="meta"><span class="chip c-country" style="--rc:${rc}">${esc(x.country||'区域')}</span><span class="chip">${esc(topicGroup(x.topic))}</span><span class="chip c-type">${esc(typeLabel)}</span><span>${esc(x.date||'日期未标注')}</span>${src?`<span>· ${esc(src)}</span>`:''}</div>
 <p>${esc(x.summary_zh||x.summary||x.notes||'暂无摘要')}</p>
 ${x.url?`<a href="${esc(x.url)}" target="_blank" rel="noopener">查看原始来源 ${ic('ext')}</a>`:'<span class="smallmuted">暂无原始链接</span>'}</article>`;
}
function empty(m){return `<div class="empty">${ic('empty')}<div>${esc(m)}</div></div>`}

function renderLibrary(){
 const q=$('lib-q').value.toLowerCase(),c=$('lib-country').value,t=$('lib-topic').value,ty=$('lib-type').value;
 const rows=all.filter(x=>(!q||[x.title,x.origTitle,x.summary,x.source,x.notes].join(' ').toLowerCase().includes(q))&&(!c||x.country===c)&&(!t||topicGroup(x.topic)===t)&&(!ty||x.group===ty));
 $('lib-count').textContent=`找到 ${rows.length} 条资料 · 历史事件 ${rows.filter(x=>x._type==='历史事件').length} 条，研究资料 ${rows.filter(x=>x._type==='研究资料').length} 条，动态候选 ${rows.filter(x=>x._type==='动态候选').length} 条`;
 $('library-results').innerHTML=rows.map(record).join('')||empty('没有符合条件的资料，可调整筛选条件。');
}

function renderTimeline(){
 const q=$('tl-q').value.toLowerCase(),c=$('tl-country').value,t=$('tl-topic').value;
 const rows=ev.filter(x=>(!q||[x.title,x.summary,x.notes].join(' ').toLowerCase().includes(q))&&(!c||x.country===c)&&(!t||topicGroup(x.topic)===t));
 const years={};rows.forEach(x=>{const y=(x.event_date||'').slice(0,4)||'日期未明';(years[y]=years[y]||[]).push(x)});
 $('timeline-list').innerHTML=Object.keys(years).sort().reverse().map(y=>`<div class="year">${esc(y)}</div>${years[y].sort((a,b)=>(b.event_date||'').localeCompare(a.event_date||'')).map(x=>`<div class="tlitem">${record({...x,_type:x.kind,date:x.event_date})}</div>`).join('')}`).join('')||empty('当前筛选条件下没有事件记录。');
}

/* 六国比较矩阵独立页已按需求移除；总览页保留六国覆盖统计表 */

function renderMonitor(){
 $('mon-sources').textContent=sources.length;$('mon-count').textContent=arts.length;
 const __lc=DATA.last_collect||DATA.built;
 const __lu=$('mon-updated');
 if(__lu){
   if(__lc){const __d=new Date(__lc),__p=n=>String(n).padStart(2,'0');
     const __ts=`${__d.getFullYear()}-${__p(__d.getMonth()+1)}-${__p(__d.getDate())} ${__p(__d.getHours())}:${__p(__d.getMinutes())}`;
     __lu.innerHTML=`<span class="dot"></span>最近自动采集更新：<b>${__ts}</b><span>· 每日云端自动抓取，时间为你所在时区</span>`;
   }else{__lu.innerHTML=`<span class="dot"></span>每日云端自动采集`;}
 }
 $('source-list').innerHTML=sources.map(x=>{const rc=CC[x.country]||'#f0932b';
  return `<article class="source-card"><h3><span class="s-ico">${ic('source')}</span>${esc(x.source_name)}</h3>
  <div class="meta"><span class="chip c-country" style="--rc:${rc}">${esc(x.country)}</span><span class="chip">${esc(x.source_type)}</span>${(x.priority&&x.priority!=='待评估')?`<span class="chip c-kind">${esc(x.priority)}</span>`:''}</div>
  <p>${esc(x.notes||'')}</p><a href="${esc(x.url)}" target="_blank" rel="noopener" style="color:#d9731f;font-size:11.5px;font-weight:700;text-decoration:none;display:inline-flex;gap:4px;align-items:center">访问信息源 ${ic('ext')}</a></article>`}).join('')||empty('暂无信息源目录');
 $('monitor-results').innerHTML=arts.map(x=>record({...x,_type:'动态候选',date:(x.published_utc||'').slice(0,10)})).join('')||empty('数据库中暂无自动采集的新闻候选。');
}

function briefNormDate(d){const m=String(d||'').match(/^(\d{4})-(\d{1,2})-(\d{1,2})/);return m?`${m[1]}-${m[2].padStart(2,'0')}-${m[3].padStart(2,'0')}`:String(d||'')}
function briefRows(){const c=$('brief-country').value,t=$('brief-topic').value,range=$('brief-range').value,cut=range==='all'?null:new Date(Date.now()-Number(range)*864e5).toISOString().slice(0,10);return all.filter(x=>(c==='全部国家'||x.country===c)&&(!t||topicGroup(x.topic)===t)&&(!cut||!x.date||briefNormDate(x.date)>=cut))}
function briefTypeLabel(x){return x.group||x._type||'资料'}
function briefModel(){
 const c=$('brief-country').value,t=$('brief-topic').value,range=$('brief-range').value,kind=$('brief-kind').value,focus=$('brief-focus').value;
 const cut=range==='all'?null:new Date(Date.now()-Number(range)*864e5).toISOString().slice(0,10);
 const rows=all.filter(x=>(c==='全部国家'||x.country===c)&&(!t||topicGroup(x.topic)===t)&&(!cut||!x.date||briefNormDate(x.date)>=cut));
 const groups={};rows.forEach(x=>{(groups[x.country]??=[]).push(x)});
 const sections=countryFilters.filter(k=>groups[k]&&groups[k].length).map(k=>({country:k,items:groups[k].slice().sort((a,b)=>briefNormDate(b.date).localeCompare(briefNormDate(a.date)))}));
 let n=0;const sources=[];
 sections.forEach(s=>s.items.forEach(x=>{n++;x._srcNo=n;sources.push({n,title:x.title,source:x.source,date:x.date,url:x.url,country:x.country})}));
 const byCountry={},byType={};
 rows.forEach(x=>{byCountry[x.country]=(byCountry[x.country]||0)+1;const g=briefTypeLabel(x);byType[g]=(byType[g]||0)+1});
 const dates=rows.map(x=>briefNormDate(x.date)).filter(Boolean).sort();
 const span=dates.length?`${dates[0]} 至 ${dates[dates.length-1]}`:'日期未标注';
 const legal=legalItems().filter(x=>(c==='全部国家'||x.country===c)&&(!t||topicGroup(x.topic)===t)&&(!cut||!x.published_date||briefNormDate(x.published_date)>=cut));
 return {c,t,range,kind,focus,cut,rows,sections,sources,byCountry,byType,span,legal,generated:new Date().toLocaleDateString('zh-CN')};
}
function briefDocHTML(m){
 let h=`<div class="bd-head"><div class="bd-kicker">SOUTHEAST ASIA PLATFORM ECONOMY MONITOR · 政策简报证据底稿</div><h1>${esc(m.kind)}</h1>
 <div class="bd-meta"><span>覆盖范围：<b>${esc(m.c)}</b></span><span>研究议题：<b>${esc(m.t||'全部议题')}</b></span><span>资料时间：<b>${esc(m.span)}</b></span><span>生成日期：<b>${esc(m.generated)}</b></span><span>条目数量：<b>${m.rows.length}</b> 条</span><span>法律文本：<b>${m.legal.length}</b> 件</span></div></div>
 <div class="bd-note">本报告为<b>证据整理底稿</b>：按当前筛选条件汇编观察站数据库内已核验资料，每条均附来源编号与原文链接，供研究引用与改写；报告不自动生成分析性结论，政策判断与建议需结合研究判断，或在阶段二使用 AI 综合功能。</div>
 <h2>一、资料概览</h2><div class="bd-stat">${Object.entries(m.byCountry).sort((a,b)=>b[1]-a[1]).map(([k,v])=>`<span>${esc(k)} ${v}</span>`).join('')}</div>
 <div class="bd-stat">${Object.entries(m.byType).sort((a,b)=>b[1]-a[1]).map(([k,v])=>`<span>${esc(k)} ${v}</span>`).join('')}</div>
 <h2>二、分国别与区域政策动态</h2>`;
 if(!m.sections.length)h+='<div class="bd-empty">无匹配动态条目。</div>';
 m.sections.forEach(s=>{h+=`<h3>${esc(s.country)} <span style="font-weight:400;color:#9a8468;font-size:11px">（${s.items.length} 条）</span></h3>`;
  s.items.forEach(x=>{h+=`<div class="bd-item"><div class="bd-t"><span class="bd-tag">${esc(briefTypeLabel(x))}</span>${esc(x.title)} <sup>[${x._srcNo}]</sup></div>
   <div class="bd-d">${esc(x.date||'日期未标注')}${x.topic?` · ${esc(topicGroup(x.topic))}`:''}</div>
   ${x.summary?`<div class="bd-s">${esc(x.summary)}</div>`:''}
   <div class="bd-src">来源：${esc(x.source||'未注明')}${x.url?` · <a href="${esc(x.url)}" target="_blank" rel="noopener">原文链接</a>`:''}</div></div>`})});
 h+=`<h2>三、相关法律与政策时间线</h2>`;
 if(!m.legal.length)h+='<div class="bd-empty">当前筛选下无符合官方文本白名单的法律文件。</div>';
 else{h+=`<table><thead><tr><th>名称</th><th>类型</th><th>颁布 / 生效</th><th>来源</th></tr></thead><tbody>`;
  m.legal.forEach(x=>{const d=[x.enact_date?`颁布 ${x.enact_date}`:'',x.effective_date?`生效 ${x.effective_date}`:''].filter(Boolean).join('；')||(x.published_date||'日期未标注');
   h+=`<tr><td>${esc(x.title_zh||x.title_original||'未命名')}${x.title_zh&&x.title_original&&x.title_original!==x.title_zh?`<div style="color:#9a8468;font-size:10.5px">${esc(x.title_original)}</div>`:''}</td><td>${esc(x._kind)}</td><td style="white-space:nowrap">${esc(d)}</td><td>${x.url?`<a href="${esc(x.url)}" target="_blank" rel="noopener">原文</a>`:'—'}</td></tr>`});
  h+=`</tbody></table>`}
 h+=`<h2>四、来源清单</h2>`;
 m.sources.forEach(s=>{h+=`<div class="bd-ref">[${s.n}] ${esc(s.title)} — ${esc(s.source||'未注明')}，${esc(s.date||'日期未标注')}${s.url?` · <a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.url)}</a>`:''}</div>`});
 h+=`<h2>五、待分析重点（用户补充）</h2><div class="bd-s">${esc(m.focus||'未填写。建议围绕劳动者身份认定、薪酬与劳动条件、社会保障、集体协商与争议解决、平台监管执行等维度展开比较分析。')}</div>`;
 return h;
}
function renderBrief(){
 const m=briefModel();window.briefModel=m;const el=$('brief-output');
 if(!m.rows.length){el.innerHTML='<div class="bd-empty">当前筛选条件下没有可用记录，请放宽国家、议题或时间范围。</div>';window.briefMD='';return}
 el.innerHTML=`<div class="brief-doc">${briefDocHTML(m)}</div>`;
 window.briefMD=briefMarkdown(m);
}
function briefMarkdown(m){
 const L=[];
 L.push(`# ${m.kind}`);
 L.push(`**东南亚六国平台经济与劳动治理观察站 · 政策简报证据底稿**`);
 L.push(`- 覆盖范围：${m.c}　研究议题：${m.t||'全部议题'}　资料时间：${m.span}　生成日期：${m.generated}`);
 L.push(`- 条目数量：${m.rows.length} 条；法律文本：${m.legal.length} 件`);
 L.push(`> 本报告为证据整理底稿，每条附来源编号与原文链接；分析性结论需结合研究判断。`);
 L.push(`## 一、资料概览`);
 L.push(`- 国别分布：${Object.entries(m.byCountry).sort((a,b)=>b[1]-a[1]).map(([k,v])=>`${k} ${v}`).join('；')}`);
 L.push(`- 类型分布：${Object.entries(m.byType).sort((a,b)=>b[1]-a[1]).map(([k,v])=>`${k} ${v}`).join('；')}`);
 L.push(`## 二、分国别与区域政策动态`);
 m.sections.forEach(s=>{L.push(`### ${s.country}（${s.items.length}）`);s.items.forEach(x=>{L.push(`- **${x.title}** [${x._srcNo}]（${x.date||'日期未标注'}；${briefTypeLabel(x)}）`);if(x.summary)L.push(`  - ${x.summary}`);L.push(`  - 来源：${x.source||'未注明'}${x.url?` ${x.url}`:''}`)})});
 L.push(`## 三、相关法律与政策时间线`);
 if(!m.legal.length)L.push(`当前筛选下无符合官方文本白名单的法律文件。`);
 else m.legal.forEach(x=>{const d=[x.enact_date?`颁布${x.enact_date}`:'',x.effective_date?`生效${x.effective_date}`:''].filter(Boolean).join('；')||x.published_date||'日期未标注';L.push(`- **${x.title_zh||x.title_original||'未命名'}**（${x._kind}；${d}）${x.url?` ${x.url}`:''}`)});
 L.push(`## 四、来源清单`);
 m.sources.forEach(s=>{L.push(`[${s.n}] ${s.title} — ${s.source||'未注明'}，${s.date||'日期未标注'}${s.url?` ${s.url}`:''}`)});
 L.push(`## 五、待分析重点`);L.push(m.focus||'未填写。');
 return L.join('\n');
}
function makeBrief(){renderBrief()}
function copyBrief(){const txt=window.aiMD||window.briefMD;if(!txt){alert('请先点击「生成简报并下载 PDF」。');return}navigator.clipboard?.writeText(txt).then(()=>alert('已复制简报文本（Markdown）')).catch(()=>alert('浏览器未授予剪贴板权限'))}
function downloadBrief(){const txt=window.aiMD||window.briefMD;if(!txt){alert('请先点击「生成简报并下载 PDF」。');return}const c=(window.aiModel&&window.aiModel.c)||(window.briefModel&&window.briefModel.c)||'全部国家';const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([txt],{type:'text/plain;charset=utf-8'}));a.download=`政策简报_${c}_${new Date().toISOString().slice(0,10)}.txt`;a.click();URL.revokeObjectURL(a.href)}
function downloadBriefWord(){
 if(!window.briefModel)makeBrief();if(!window.briefModel)return;
 const body=$('brief-output').innerHTML;
 const css=`@page{size:A4;margin:2.2cm}body{font-family:"Songti SC","SimSun","Times New Roman",serif;font-size:11pt;line-height:1.75;color:#222}h1{font-size:19pt;margin:0 0 8pt}h2{font-size:14pt;border-left:4px solid #b07a2e;padding-left:8px;margin:16pt 0 8pt}h3{font-size:12pt;color:#8a5410;margin:10pt 0 4pt}.bd-kicker{font-size:8pt;letter-spacing:1px;color:#b07a2e;font-weight:bold}.bd-meta{font-size:9.5pt;color:#555;margin:6pt 0}.bd-meta span{display:inline-block;margin-right:16pt}.bd-note{background:#fbf2e3;border-left:3px solid #e0a94e;padding:8pt 10pt;font-size:9.5pt;color:#6a543d;margin:10pt 0}.bd-stat span{display:inline-block;background:#f6ecdb;border:1px solid #e7d8c3;border-radius:999px;padding:2pt 10pt;font-size:9.5pt;margin:2pt 6pt 2pt 0}.bd-item{padding:6pt 0;border-bottom:1px dashed #ddd}.bd-t{font-weight:bold;font-size:10.5pt}.bd-d{font-size:9pt;color:#888;margin:2pt 0}.bd-s{font-size:10pt}.bd-src{font-size:8.5pt;color:#777;margin-top:2pt}.bd-tag{font-size:8.5pt;background:#efe2cc;color:#8a5410;border-radius:4px;padding:1pt 6pt;margin-right:5pt}.bd-ref{font-size:9pt;color:#555;padding:3pt 0;border-bottom:1px dotted #ddd}.bd-ref a,.bd-src a{color:#b07a2e;text-decoration:none;word-break:break-all}table{width:100%;border-collapse:collapse;font-size:9.5pt}th,td{border-bottom:1px solid #ddd;padding:5pt 6pt;text-align:left;vertical-align:top}th{background:#f8eedd}.bd-empty{color:#888;font-size:10pt;padding:10pt 0}`;
 const html=`<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" xmlns="http://www.w3.org/TR/REC-html40"><head><meta charset="utf-8"><title>政策简报</title><!--[if gte mso 9]><xml><w:WordDocument><w:View>Print</w:View><w:Zoom>100</w:Zoom></w:WordDocument></xml><![endif]--><style>${css}</style></head><body>${body}</body></html>`;
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff',html],{type:'application/msword;charset=utf-8'}));a.download=`政策简报_${window.briefModel.c}_${window.briefModel.generated}.doc`;a.click();URL.revokeObjectURL(a.href);
}

/* ================= AI 政策简报生成（OpenAI 兼容；Key 仅存本地浏览器） ================= */
const AI_VENDORS={
 doubao:{base:'https://ark.cn-beijing.volces.com/api/v3',model:'doubao-seed-1-6-250615'},
 deepseek:{base:'https://api.deepseek.com',model:'deepseek-chat'},
 openai:{base:'https://api.openai.com/v1',model:'gpt-4o-mini'},
 custom:{base:'',model:''}
};
const AI_CFG_KEY='pm_ai_cfg_v1';
let aiAbort=null;
function aiLoadCfg(){try{return JSON.parse(localStorage.getItem(AI_CFG_KEY)||'{}')}catch(e){return {}}}
function aiSaveCfg(){const tv=$('ai-temp');const cfg={vendor:$('ai-vendor').value,base:$('ai-base').value.trim(),model:$('ai-model').value.trim(),key:$('ai-key').value.trim(),temp:tv?parseFloat(tv.value||'0.3'):0.3};try{localStorage.setItem(AI_CFG_KEY,JSON.stringify(cfg))}catch(e){}}
function initAiSettings(){
 const cfg=aiLoadCfg();const v=$('ai-vendor');if(!v)return;
 v.value=cfg.vendor||'deepseek';
 $('ai-base').value=cfg.base||AI_VENDORS[v.value].base;
 $('ai-model').value=cfg.model||AI_VENDORS[v.value].model;
 $('ai-key').value=cfg.key||'';
 ['ai-vendor','ai-base','ai-model','ai-key'].forEach(id=>{const el=$(id);if(el)el.addEventListener('change',aiSaveCfg)});
}
function onAiVendorChange(){const v=$('ai-vendor').value;const p=AI_VENDORS[v];if(p&&v!=='custom'){$('ai-base').value=p.base;$('ai-model').value=p.model}aiSaveCfg()}
function openAiKeyModal(){initAiSettings();$('ai-key-modal').hidden=false;setTimeout(()=>$('ai-key').focus(),60)}
function closeAiKeyModal(){$('ai-key-modal').hidden=true}
function aiCollectCfg(){aiSaveCfg();return {vendor:$('ai-vendor').value,base:$('ai-base').value.trim(),model:$('ai-model').value.trim(),key:$('ai-key').value.trim(),temp:0.3}}
function aiSetTest(msg,kind){const s=$('ai-test-status');if(!s)return;s.textContent=msg||'';s.className='ai-test-status'+(kind?' '+kind:'')}
async function testAiConnection(){
 const cfg=aiCollectCfg();
 if(!cfg.key||!cfg.base||!cfg.model){aiSetTest('请先填写 Base URL、模型与 API Key。','err');return}
 aiSetTest('正在测试连接…');
 try{
  const ctrl=new AbortController();const to=setTimeout(()=>ctrl.abort(),20000);
  const r=await fetch(cfg.base.replace(/\/+$/,'')+'/chat/completions',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+cfg.key},body:JSON.stringify({model:cfg.model,messages:[{role:'user',content:'ping'}],max_tokens:5,temperature:0}),signal:ctrl.signal});
  clearTimeout(to);
  if(!r.ok){const t=await r.text().catch(()=> '');aiSetTest('连接失败 HTTP '+r.status+'：'+t.slice(0,220),'err');return}
  const j=await r.json();aiSetTest('连接成功，模型返回：'+(j.choices?.[0]?.message?.content||'ok'),'ok');
 }catch(e){aiSetTest('连接异常：'+(e.name==='AbortError'?'超时（20s）':e.message)+'。若为 CORS/网络错误，可改用本地脚本 generate_brief.py --ai。','err')}
}
function saveAiKeyAndGenerate(){aiSaveCfg();closeAiKeyModal();generateBriefPdf()}
function aiEvidenceKey(x){return x.material_id||x.url||x.title_zh||x.title||''}
function aiBuildEvidence(m,limit){
 const legal=m.legal||[];const rows=m.rows||[];
 const lawKeys=new Set(legal.map(aiEvidenceKey));
 const weight=x=>{const g=briefTypeLabel(x);if(g==='研究资料')return 2;if(g==='动态候选')return 3;return 4};
 const rest=rows.filter(x=>!lawKeys.has(aiEvidenceKey(x))).slice().sort((a,b)=>{const w=weight(a)-weight(b);if(w)return w;return briefNormDate(b.date).localeCompare(briefNormDate(a.date))});
 const picked=[...legal,...rest].slice(0,limit);
 const sources=[];const lines=[];
 picked.forEach((x,i)=>{const n=i+1;const isLaw=legal.includes(x);
  const title=x.title_zh||x.title||x.title_original||'未命名';
  const summ=String(x.summary||'').replace(/\s+/g,' ').slice(0,320);
  const src=x.source||x.publisher||(isLaw?'官方法律文本':'');
  const meta=[x.country,x.date||x.published_date||'',isLaw?('法律文本·'+(x._kind||'')):briefTypeLabel(x),src].filter(Boolean).join(' / ');
  lines.push(`[${n}] ${title}\n    元数据：${meta}\n    摘要：${summ||'（无摘要，见原文）'}\n    来源URL：${x.url||'无'}`);
  sources.push({n,title,source:src,date:x.date||x.published_date||'',url:x.url||'',country:x.country});
 });
 return {text:lines.join('\n\n'),sources};
}
function aiBuildMessages(m,ev,opts){
 const sys=`你是「平台之下·东南亚六国平台经济与劳动治理观察站」的政策研究助手，服务于学术与政策研究。请严格依据用户提供的【证据包】撰写中文政策简报。
硬性要求：
1. 只使用证据包中的事实、数据、法条与日期；不得编造证据中没有的数字、法律名称、生效日期或案例；证据不足处明确写「（待核实）」。
2. 正文关键事实、数据、法条后用方括号编号引用，如 [3]，编号必须对应证据包；不得引用证据包之外的来源。
3. 文风：克制、准确、去 AI 味的智库政策报告体，中文为主，专业术语可附英文原文；不使用 emoji、不堆砌套话、不写空泛口号。
4. 区分「证据支持的事实」与「基于证据的分析/建议」；建议须可操作并明确标注为建议。
5. 输出 Markdown；横向比较用 Markdown 表格，列名清晰；文末必须附「## 来源清单」，逐条列出正文引用到的编号、标题、机构、日期与 URL（照抄证据包）。`;
 const scope=`报告类型：${m.kind}\n覆盖范围：${m.c}\n研究议题：${m.t||'全部议题'}\n资料时间：${m.span}\n用户补充关注重点：${m.focus||'无'}\n证据条目数：${ev.sources.length}（其中法律文本 ${m.legal.length} 件）`;
 const sec=[];
 if(opts.summary)sec.push('执行摘要（300-500字，给出核心判断与最关键建议，不堆砌条目）');
 if(opts.country)sec.push('分国别/区域政策要点（按覆盖范围内的国家/区域分节；每节归纳立法与监管、平台劳动治理、典型判例/执法、待核实点，事实带[n]）');
 if(opts.compare&&(m.c==='全部国家'||m.sections.length>1))sec.push('六国横向比较（按劳动者身份认定、社会保障与职业伤害、集体协商与争议解决、平台监管与算法治理等维度，用 Markdown 表格对比，单元格带[n]；若范围仅一国则跳过本板块）');
 if(opts.advice)sec.push('政策建议与风险提示（基于证据提炼可借鉴做法与研究/出海风险，明确标注为建议，克制不夸大）');
 sec.push('证据缺口与后续核查建议（列出证据不足、日期/口径存疑、需补官方原文的点）');
 const user=`【报告元信息】\n${scope}\n\n【请输出的板块】\n${sec.map((s,i)=>(i+1)+'. '+s).join('\n')}\n\n【证据包】\n${ev.text}\n\n请直接输出 Markdown 报告正文（不要输出额外说明），标题用一级标题，来源清单放最后。`;
 return [{role:'system',content:sys},{role:'user',content:user}];
}
async function callAi(cfg,messages){
 const ctrl=new AbortController();aiAbort=ctrl;
 const to=setTimeout(()=>ctrl.abort(),120000);
 let r;
 try{r=await fetch(cfg.base.replace(/\/+$/,'')+'/chat/completions',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+cfg.key},body:JSON.stringify({model:cfg.model,messages,temperature:cfg.temp,stream:false}),signal:ctrl.signal})}
 finally{clearTimeout(to)}
 if(!r.ok){const t=await r.text().catch(()=> '');let msg='HTTP '+r.status;try{const j=JSON.parse(t);msg+='：'+(j.error?.message||j.message||t.slice(0,300))}catch(e){msg+='：'+t.slice(0,300)}throw new Error(msg)}
 const j=await r.json();const content=j.choices?.[0]?.message?.content;
 if(!content)throw new Error('模型返回为空：'+JSON.stringify(j).slice(0,300));
 return content;
}
function setBriefStatus(msg,kind){const el=$('brief-output');if(!el)return;el.textContent=msg||'';el.className='briefout'+(kind==='err'?' brief-err':'')}
async function generateBriefPdf(){
 const cfg=aiCollectCfg();
 if(!cfg.key||!cfg.base||!cfg.model){openAiKeyModal();return}
 const m=briefModel();window.aiModel=m;
 if(!m.rows.length){setBriefStatus('当前筛选条件下没有可用证据，请放宽国家、议题或时间范围。','err');return}
 const opts={summary:true,country:true,compare:true,advice:true};
 const ev=aiBuildEvidence(m,60);window.aiEvidence=ev;
 const messages=aiBuildMessages(m,ev,opts);
 const btn=$('brief-generate');if(btn)btn.disabled=true;
 setBriefStatus('正在组装 '+ev.sources.length+' 条证据并调用模型，约需 20–90 秒，请勿关闭页面…');
 let md;
 try{ md=await callAi(cfg,messages); }
 catch(e){
  if(e.name==='AbortError')setBriefStatus('已停止生成。');
  else setBriefStatus('生成失败：'+e.message+'。可在弹窗中检查 Key / 网络，或改用本地脚本 generate_brief.py --ai。','err');
  if(btn)btn.disabled=false;return;
 }
 window.aiMD=md;
 window.aiReportHTML=`<div class="md-body">${renderMarkdown(md)}</div>${aiSourcesIndexHTML(ev)}`;
 const pr=$('print-report');if(pr)pr.innerHTML=window.aiReportHTML;
 renderBriefResult(ev);
 printAiBrief();
 if(btn)btn.disabled=false;
}
function renderBriefResult(ev){
 const el=$('brief-output');if(!el)return;
 el.className='briefout brief-result';
 el.innerHTML=`<div class="brief-ok">已生成简报（${ev.sources.length} 条证据，含来源索引）。已打开打印窗口：目标打印机选择「<b>另存为 PDF</b>」即可保存为矢量中文 PDF（自动分页、文字可复制、链接可点击）。若打印窗口未弹出，可点下方按钮。</div>
 <div class="brief-result-actions">
  <button class="btn" type="button" onclick="printAiBrief()">打印 / 另存为 PDF（推荐）</button>
  <button class="btn light" type="button" onclick="downloadAiPdf()">直接下载位图 PDF</button>
 </div>`;
}
function printAiBrief(){
 if(!window.aiMD){alert('请先点击「生成简报并下载 PDF」。');return}
 const pr=$('print-report');
 if(pr)pr.innerHTML=window.aiReportHTML||'';
 setTimeout(()=>{try{window.print()}catch(e){alert('打印窗口被浏览器拦截，请点「打印 / 另存为 PDF」按钮。')}},250);
}
async function downloadAiPdf(){
 if(!window.aiMD){alert('请先生成简报。');return}
 const host=$('pdf-render');
 if(host.parentElement!==document.body)document.body.appendChild(host);
 host.style.cssText='position:static!important;left:auto!important;top:auto!important;width:794px!important;max-width:794px!important;background:#ffffff!important;visibility:visible!important;opacity:1!important;z-index:auto!important;';
 host.innerHTML=window.aiReportHTML||'';
 const ov=ensurePdfOverlay();ov.hidden=false;
 try{
  await exportPdf(host,`AI政策简报_${window.aiModel?.c||'全部国家'}_${window.aiModel?.generated||''}.pdf`);
  setBriefStatus('已直接下载位图 PDF。若排版不理想，推荐用「打印 / 另存为 PDF」获得矢量中文 PDF。');
 }catch(e){
  setBriefStatus('位图 PDF 生成失败：'+e.message+'，请改用「打印 / 另存为 PDF」。','err');
 }finally{
  ov.hidden=true;host.style.cssText='';
 }
}
function ensurePdfOverlay(){
 let ov=$('pdf-overlay');
 if(!ov){ov=document.createElement('div');ov.id='pdf-overlay';ov.hidden=true;ov.innerHTML='<div class="pdf-overlay-card"><span class="pdf-overlay-spinner"></span><span>正在排版并生成 PDF，请勿关闭页面…</span></div>';document.body.appendChild(ov);}
 return ov;
}
function renderMarkdown(src){
 if(!src)return '';
 const lines=String(src).replace(/\r\n/g,'\n').split('\n');
 const inline=s=>{s=esc(s);s=s.replace(/`([^`]+)`/g,'<code>$1</code>');s=s.replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g,'<img alt="$1" src="$2" style="max-width:100%">');s=s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g,'<a href="$2" target="_blank" rel="noopener">$1</a>');s=s.replace(/\*\*([^*]+)\*\*/g,'<strong>$1</strong>');s=s.replace(/(^|[^*])\*([^*\n]+)\*/g,'$1<em>$2</em>');return s};
 let html='',i=0;
 while(i<lines.length){
  const ln=lines[i];
  if(/^\s*```/.test(ln)){const buf=[];i++;while(i<lines.length&&!/^\s*```/.test(lines[i])){buf.push(lines[i]);i++}i++;html+=`<pre><code>${esc(buf.join('\n'))}</code></pre>`;continue}
  if(!ln.trim()){i++;continue}
  if(ln.includes('|')&&i+1<lines.length&&/^\s*\|?[\s:|-]+\|?\s*$/.test(lines[i+1])&&lines[i+1].includes('-')){
   const splitRow=r=>r.split('|').map(c=>c.trim()).filter((c,idx,arr)=>!(idx===0&&c==='')&&!(idx===arr.length-1&&c===''));
   const head=splitRow(ln);i+=2;const rows=[];
   while(i<lines.length&&lines[i].includes('|')&&lines[i].trim()){rows.push(splitRow(lines[i]));i++}
   html+='<table><thead><tr>'+head.map(h=>`<th>${inline(h)}</th>`).join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+head.map((_,k)=>`<td>${inline(r[k]||'')}</td>`).join('')+'</tr>').join('')+'</tbody></table>';continue}
  const h=ln.match(/^(#{1,6})\s+(.*)$/);
  if(h){html+=`<h${h[1].length}>${inline(h[2])}</h${h[1].length}>`;i++;continue}
  if(/^\s*>\s?/.test(ln)){const buf=[];while(i<lines.length&&/^\s*>\s?/.test(lines[i])){buf.push(lines[i].replace(/^\s*>\s?/,''));i++}html+=`<blockquote>${buf.map(inline).join('<br>')}</blockquote>`;continue}
  if(/^\s*[-*]\s+/.test(ln)){const items=[];while(i<lines.length&&/^\s*[-*]\s+/.test(lines[i])){items.push(lines[i].replace(/^\s*[-*]\s+/,''));i++}html+='<ul>'+items.map(t=>`<li>${inline(t)}</li>`).join('')+'</ul>';continue}
  if(/^\s*\d+[.)]\s+/.test(ln)){const items=[];while(i<lines.length&&/^\s*\d+[.)]\s+/.test(lines[i])){items.push(lines[i].replace(/^\s*\d+[.)]\s+/,''));i++}html+='<ol>'+items.map(t=>`<li>${inline(t)}</li>`).join('')+'</ol>';continue}
  const buf=[ln];i++;
  while(i<lines.length&&lines[i].trim()&&!/^(#{1,6})\s/.test(lines[i])&&!/^\s*[-*]\s/.test(lines[i])&&!/^\s*\d+[.)]\s/.test(lines[i])&&!/^\s*>\s?/.test(lines[i])&&!/^\s*```/.test(lines[i])&&!(lines[i].includes('|')&&i+1<lines.length&&/^\s*\|?[\s:|-]+\|?\s*$/.test(lines[i+1]||''))){buf.push(lines[i]);i++}
  html+=`<p>${buf.map(inline).join('<br>')}</p>`;
 }
 return html;
}
function aiSourcesIndexHTML(ev){
 if(!ev||!ev.sources||!ev.sources.length)return '';
 const rows=ev.sources.map(s=>`<div class="bd-ref">[${s.n}] ${esc(s.title||'')} — ${esc(s.source||'')}，${esc(s.date||'')}${s.url?` · <a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.url)}</a>`:''}</div>`).join('');
 return `<details class="ai-src-index" open><summary>附：本次证据来源索引（${ev.sources.length} 条，系统按编号生成，可追溯）</summary>${rows}</details>`;
}
async function exportPdf(el,filename){
 const h2p=window.html2pdf;
 if(!h2p)throw new Error('html2pdf 未加载');
 const opt={
  margin:[10,10,12,10],filename:filename,
  image:{type:'jpeg',quality:0.97},
  html2canvas:{scale:2,useCORS:true,backgroundColor:'#ffffff',windowWidth:820,
   onclone:(doc)=>{const c=doc.getElementById('pdf-render');if(c){c.style.cssText='position:static!important;left:0!important;top:0!important;width:794px!important;max-width:794px!important;background:#ffffff!important;visibility:visible!important;opacity:1!important;z-index:auto!important;pointer-events:auto!important;';}}},
  jsPDF:{unit:'mm',format:'a4'},
  pagebreak:{mode:['css','legacy'],avoid:['tr','.bd-ref','.ai-src-index']}
 };
 const worker=h2p().set(opt).from(el);
 const blob=await worker.outputPdf('blob');
 if(!blob||blob.size<8000)throw new Error('PDF 渲染为空（'+(blob?blob.size:0)+' bytes）');
 const url=URL.createObjectURL(blob);
 const a=document.createElement('a');a.href=url;a.download=filename;document.body.appendChild(a);a.click();a.remove();
 setTimeout(()=>URL.revokeObjectURL(url),5000);
}
function printReportPdf(html){
 const w=window.open('','_blank');
 if(!w){alert('浏览器拦截了打印窗口，请允许弹窗后重试。');return}
 w.document.write('<!doctype html><html><head><meta charset="utf-8"><title>AI政策简报</title><style>@page{size:A4;margin:18mm}body{font-family:"Songti SC","SimSun","Times New Roman",serif;font-size:11pt;line-height:1.8;color:#222}h1{font-size:20pt}h2{font-size:14pt;border-left:4px solid #b07a2e;padding-left:8px}h3{font-size:12pt}table{width:100%;border-collapse:collapse;font-size:9.5pt}th,td{border:1px solid #ddd;padding:5pt 6pt;text-align:left;vertical-align:top}th{background:#f8eedd}blockquote{background:#fbf2e3;border-left:3px solid #e0a94e;padding:6pt 10pt}a{color:#b07a2e;word-break:break-all}.bd-ref{font-size:9pt;color:#555;padding:3pt 0;border-bottom:1px dotted #ddd}</style></head><body>'+html+'</body></html>');
 w.document.close();w.focus();setTimeout(()=>{try{w.print()}catch(e){}},600);
}

function exportCSV(){const keys=['_type','date','country','title','topic','summary','source','url'];const csv=[keys.join(','),...all.map(r=>keys.map(k=>'"'+String(r[k]??'').replace(/"/g,'""')+'"').join(','))].join('\r\n');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));a.download='southeast-asia-platform-monitor.csv';a.click();URL.revokeObjectURL(a.href)}

initSelect('lib-country',countryFilters);initSelect('tl-country',countryFilters);
$('brief-country').insertAdjacentHTML('beforeend','<option value="全部国家">全部国家</option>'+countryFilters.map(c=>`<option>${c}</option>`).join(''));
initAiSettings();
const topicSet=[...new Set(all.map(x=>topicGroup(x.topic)).filter(Boolean))];
initSelect('lib-topic',topicSet);initSelect('tl-topic',topicSet);initSelect('brief-topic',topicSet);
initSelect('lib-type',['历史事件','研究资料','动态候选','法律法规与政策','研究报告与学术','新闻与公告','其他']);
document.querySelectorAll('#trend-seg button').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('#trend-seg button').forEach(x=>x.classList.remove('on'));b.classList.add('on');trendGrain=b.dataset.g;renderTrend()}));
$('legal-q').addEventListener('input',e=>{legalQ=e.target.value;renderLegal()});
$('legal-type').addEventListener('change',e=>{legalType=e.target.value;renderLegal()});
let __rz;window.addEventListener('resize',()=>{clearTimeout(__rz);__rz=setTimeout(()=>{if($('page-overview').classList.contains('active'))renderTrend()},180)});
renderOverview();renderLibrary();renderTimeline();renderMonitor();renderLegal();
</script></body></html>'''

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(template.replace("__DATA__", data_json).replace("__MAP_JSON__", map_json).replace("__BG_URI__", bg_uri), encoding="utf-8")
print(f"Built {OUT} ({OUT.stat().st_size:,} bytes); events={len(events)}, articles={len(articles)}, materials={len(materials)}, sources={len(sources)}, runs={len(runs)}")
