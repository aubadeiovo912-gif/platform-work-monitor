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
        return [dict(x) for x in con.execute(sql)]
    except Exception:
        return []

events = q("SELECT * FROM events ORDER BY event_date DESC")
articles = q("SELECT * FROM articles ORDER BY published_utc DESC")
materials = q("SELECT * FROM materials ORDER BY published_date DESC")
sources = q("SELECT * FROM source_registry WHERE active=1 ORDER BY country, priority DESC") or \
          q("SELECT * FROM source_registry ORDER BY country")
runs = q("SELECT * FROM runs ORDER BY id DESC LIMIT 30")
con.close()

map_path = ROOT / "assets" / "sea-map-full.svg"
map_svg = map_path.read_text(encoding="utf-8") if map_path.exists() else ""
bg_path = ROOT / "assets" / "bg-sea.jpg"
bg_uri = ("data:image/jpeg;base64," + base64.b64encode(bg_path.read_bytes()).decode()) if bg_path.exists() else ""

payload = {
    "events": events, "articles": articles, "materials": materials,
    "sources": sources, "runs": runs,
    "built": datetime.now(timezone.utc).isoformat(),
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
.datestamp strong{display:block;font-size:13px}.datestamp span{color:var(--muted);font-size:10px}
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
.country-card .cc-sub{font-size:10.5px;opacity:.9;margin-top:5px}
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
.news-title{font-size:13px;font-weight:800;line-height:1.55;color:var(--ink);text-decoration:none;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
a.news-title:hover{color:#d9731f}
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

/* 监测 */
.mon-stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:16px 0}
.mon-stat{background:var(--glass2);backdrop-filter:blur(14px);border:1px solid var(--glass-bd);border-radius:18px;padding:17px 20px;box-shadow:var(--soft-shadow)}
.mon-stat label{font-size:11px;color:var(--muted);font-weight:700;display:flex;align-items:center;gap:7px}
.mon-stat label svg{width:14px;height:14px;color:var(--th)}
.mon-stat strong{font-family:'Fredoka';font-size:30px;color:var(--ink);display:block;margin-top:5px}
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
</style></head><body>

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
      <button data-page="timeline"><span class="ico" data-ic="clock"></span>政策事件时间轴</button>
      <button data-page="compare"><span class="ico" data-ic="grid"></span>六国比较矩阵</button>
      <button data-page="monitor"><span class="ico" data-ic="radar"></span>动态监测</button>
      <button data-page="brief"><span class="ico" data-ic="spark"></span>政策简报</button>
    </nav>
    <div class="sidefoot"><span class="live"></span>公开研究展示端<br>数据快照 · 来源可追溯<br>V5.0 · Tropical Light Glass</div>
  </aside>

  <main class="main">
    <header class="topbar">
      <div>
        <div class="eyebrow">SOUTHEAST ASIA · PLATFORM ECONOMY</div>
        <h1>东南亚六国平台经济与劳动治理观察站</h1>
        <div class="lead">围绕平台市场、劳动关系与权益保障，持续整理泰国、越南、菲律宾、柬埔寨、老挝和缅甸的政策资料、研究成果与市场动态。</div>
      </div>
      <div class="datestamp"><strong id="today">—</strong><span>数据构建时间 · 本地展示</span></div>
    </header>

    <section class="page active" id="page-overview">
      <div class="metric-row">
        <div class="metric m1"><span class="m-ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg></span>
          <label><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>覆盖国家</label>
          <strong id="m-countries">0</strong><small>泰国 · 越南 · 菲律宾 · 柬埔寨 · 老挝 · 缅甸</small></div>
        <div class="metric m2"><span class="m-ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="13" y2="17"/></svg></span>
          <label><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>历史事件记录</label>
          <strong id="m-events">0</strong><small>研究资料库中的事件条目</small></div>
      </div>

      <div class="sectionhead"><div><h2>六国概览</h2><p>按已收录历史事件数量统计，点击卡片进入该国时间轴</p></div></div>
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
          <div class="sectionhead" style="margin-top:0"><div><h2>研究议题分布</h2><p>事件与研究资料按议题归并</p></div></div>
          <div class="donut-wrap"><div id="topic-donut"></div><div class="donut-legend" id="topic-legend"></div></div>
        </div>
      </div>

      <div class="panel news-panel" style="margin-top:18px">
        <div class="sectionhead" style="margin-top:0">
          <div><h2>最新平台动态</h2><p>自动采集的六国新闻与行业报道，按发布时间倒序，点击标题查看原文</p></div>
          <span class="news-live"><i></i>每日自动更新</span>
        </div>
        <div class="news-grid" id="news-grid"></div>
        <div class="news-more"><button class="btn light" onclick="go('monitor')">查看全部采集资讯与运行日志<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg></button></div>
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
        <div class="sectionhead" style="margin-top:0"><div><h2>六国研究覆盖</h2><p>历史事件、研究资料与登记信息源的收录规模</p></div></div>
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

    <section class="page" id="page-compare">
      <div class="sectionhead"><div><h2>六国治理比较矩阵</h2><p>单元格数字为当前数据库已收录的相关事件条数，点击可查看对应证据</p></div></div>
      <div class="matrixwrap"><table class="matrix" id="matrix"></table></div>
      <div class="legendline">比较维度：平台市场与行业发展 · 劳动身份与法律政策 · 收入算法与工作条件 · 社会保障与职业安全 · 集体协商与争议解决</div>
    </section>

    <section class="page" id="page-monitor">
      <div class="sectionhead"><div><h2>政策动态监测</h2><p>自动发现的新闻候选、信息源目录与采集运行情况</p></div><span class="chip c-kind"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11a9 9 0 0 1 9 9M4 4a16 16 0 0 1 16 16"/><circle cx="5" cy="19" r="1"/></svg>RSS / 定时任务</span></div>
      <div class="mon-stats">
        <div class="mon-stat"><label><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>登记信息源</label><strong id="mon-sources">0</strong></div>
        <div class="mon-stat"><label><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 22h16a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v16a2 2 0 0 1-4 0V6a2 2 0 0 1 2-2"/></svg>候选资讯</label><strong id="mon-count">0</strong></div>
        <div class="mon-stat"><label><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>采集运行</label><strong id="mon-runs">0</strong></div>
      </div>
      <div class="sectionhead"><div><h2>监测信息源目录</h2><p>当前登记的官方机构、国际组织、研究机构与本土媒体</p></div></div>
      <div class="source-grid" id="source-list"></div>
      <div class="sectionhead"><div><h2>采集运行记录</h2><p>任务执行状态与错误信息</p></div></div>
      <div class="records" id="run-list"></div>
      <div class="sectionhead"><div><h2>最新动态候选</h2><p>自动采集的公开新闻线索</p></div></div>
      <div class="records" id="monitor-results"></div>
    </section>

    <section class="page" id="page-brief">
      <div class="sectionhead"><div><h2>政策简报工作台</h2><p>从现有数据库提取证据，生成带来源的研究简报草稿</p></div><span class="chip c-kind"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/></svg>本地证据整理</span></div>
      <div class="panel">
        <div class="formgrid">
          <div class="formgroup"><label>国家</label><select id="brief-country"></select></div>
          <div class="formgroup"><label>研究议题</label><select id="brief-topic"><option value="">全部议题</option></select></div>
          <div class="formgroup"><label>报告类型</label><select id="brief-kind"><option>国别政策简报</option><option>专题政策简报</option><option>企业出海风险提示</option><option>六国比较报告</option></select></div>
          <div class="formgroup"><label>资料时间范围</label><select id="brief-range"><option value="all">全部已收录资料</option><option value="365">最近一年</option><option value="90">最近90天</option><option value="30">最近30天</option></select></div>
          <div class="formgroup" style="grid-column:1/-1"><label>补充关注重点（可选）</label><textarea id="brief-focus" placeholder="例如：重点关注劳动者身份认定、职业伤害保障及政策执行情况。"></textarea></div>
        </div>
        <div style="display:flex;gap:10px;margin-top:16px;flex-wrap:wrap">
          <button class="btn" onclick="makeBrief()">生成资料型简报草稿</button>
          <button class="btn light" onclick="copyBrief()">复制文本</button>
          <button class="btn light" onclick="downloadBrief()">下载 TXT</button>
        </div>
        <div id="brief-output" class="briefout">选择国家与议题后，点击「生成资料型简报草稿」。输出将标明资料覆盖范围并附来源链接。</div>
      </div>
    </section>

    <div class="footer">平台之下 · 东南亚六国平台经济与劳动治理观察站 · V5.0 Tropical Light Glass<br>数据由研究团队整理及公开来源发现构成，仅供研究参考。</div>
  </main>
</div>

<script>
const DATA=__DATA__;
const MAP_SVG=__MAP_JSON__;
const countries=['泰国','越南','菲律宾','柬埔寨','老挝','缅甸'];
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
 empty:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>'
};
function ic(n,cls){return ICONS[n]?ICONS[n].replace('<svg','<svg class="'+(cls||'')+'"'):''}

function topicGroup(t){
 t=String(t||'');
 if(/社保|职业安全|社会保障|工伤|职业伤害|高温/.test(t))return '社会保障与职业安全';
 if(/集体|协商|争议|罢工|诉求|工会/.test(t))return '集体协商与劳动争议';
 if(/身份|立法|法律|法规|政策|劳动咨询|劳动关系|合同|公共治理/.test(t))return '劳动身份与法律政策';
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
 ...arts.map(x=>({...x,_type:'动态候选',group:'动态候选',date:(x.published_utc||x.discovered_utc||'').slice(0,10),title:x.title,summary:x.summary,source:x.source,url:x.url,country:x.country,topic:x.topic})),
 ...materials.map(x=>({...x,_type:'研究资料',group:mtypeGroup(x.material_type),date:x.published_date,title:x.title_zh,origTitle:x.title_original,summary:x.summary,source:x.publisher,url:x.url,country:x.country,topic:x.topic,mtype:x.material_type}))
];
const $=id=>document.getElementById(id);
function esc(s){return String(s??'').replace(/&nbsp;/g,' ').replace(/&amp;/g,'&').replace(/&quot;/g,'"').replace(/&#39;|&apos;/g,"'").replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function initSelect(id,vals){vals.forEach(v=>$(id).insertAdjacentHTML('beforeend',`<option>${esc(v)}</option>`))}
function go(name){document.querySelectorAll('.page').forEach(x=>x.classList.toggle('active',x.id==='page-'+name));document.querySelectorAll('.nav button').forEach(x=>x.classList.toggle('active',x.dataset.page===name));window.scrollTo({top:0,behavior:'smooth'});if(name==='library')renderLibrary();if(name==='timeline')renderTimeline();if(name==='monitor')renderMonitor();if(name==='compare')renderCompare()}
document.querySelectorAll('.nav button').forEach(b=>b.addEventListener('click',()=>go(b.dataset.page)));
document.querySelectorAll('.nav button .ico').forEach(el=>{el.innerHTML=ic(el.dataset.ic)});
$('today').textContent=new Intl.DateTimeFormat('zh-CN',{dateStyle:'long'}).format(new Date());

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
 countUp($('m-countries'),6);countUp($('m-events'),ev.length);
 const max=Math.max(...countries.map(c=>ev.filter(x=>x.country===c).length),1);
 $('country-grid').innerHTML=countries.map(c=>{const n=ev.filter(x=>x.country===c).length;const m=materials.filter(x=>x.country===c).length;const s=sources.filter(x=>x.country===c).length;
  return `<button class="country-card" style="--cc:${CC[c]}" onclick="filterCountry('${c}')">
   <div class="cc-top"><span class="cc-badge">${CODE[c]}</span><span class="cc-ico">${ic('pin')}</span></div>
   <h3>${c}</h3><div class="cc-num">${n}</div><div class="cc-stats"><span>研究资料 <b>${m}</b></span><span>信息源 <b>${s}</b></span></div>
   <div class="cc-bar"><i data-w="${100*n/max}"></i></div><span class="cc-go">进入时间轴 ${ic('arrow')}</span></button>`}).join('');
 requestAnimationFrame(()=>document.querySelectorAll('.country-card .cc-bar i').forEach(i=>i.style.width=i.dataset.w+'%'));
 renderTrend();renderTopicDonut();renderNews();renderFeatured();renderRecent();renderCoverage();
}

function renderNews(){
 const box=$('news-grid');if(!box)return;
 const list=arts.slice(0,8);
 if(!list.length){box.innerHTML='<div class="empty" style="grid-column:1/-1">暂无自动采集新闻；每日采集任务运行后将在此展示。</div>';return}
 box.innerHTML=list.map(x=>{const rc=CC[x.country]||'#f0932b';const d=(x.published_utc||x.discovered_utc||'').slice(0,10);
  const title=x.title||'未命名资讯';const sum=(x.summary||'').replace(/\s+/g,' ').trim();
  return `<article class="news-card" style="--rc:${rc}">
   <div class="news-top"><span class="news-badge">${esc(CODE[x.country]||'REG')}</span><span class="news-date">${esc(d||'日期未标注')}</span><span class="news-src">${esc(x.source||'')}</span></div>
   ${x.url?`<a class="news-title" href="${esc(x.url)}" target="_blank" rel="noopener">${esc(title)}</a>`:`<div class="news-title">${esc(title)}</div>`}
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
  return `<div class="feat" style="--rc:${rc}"><span class="f-dot"></span><div class="f-body"><div class="f-t">${esc(x.title_zh||x.title_original||'未命名资料')}</div>
  <div class="f-m"><span class="tag">${esc(x.country||'区域')}</span><span>${esc(mtypeGroup(x.material_type))}</span><span>${esc(x.published_date||'日期未标注')}</span><span>${esc(x.publisher||'')}</span></div></div>
  ${x.url?`<a href="${esc(x.url)}" target="_blank" rel="noopener" title="查看来源">${ic('ext')}</a>`:''}</div>`}).join(''):'<div class="empty">暂无研究资料。</div>';
}
function renderRecent(){
 const list=ev.slice(0,6);
 $('recent-events').innerHTML=list.length?list.map(x=>{const rc=CC[x.country]||'#f0932b';const d=(x.event_date||'').slice(0,10);
  return `<div class="rc-item"><div class="rc-date">${esc(d.slice(5)||'—')}<small>${esc(d.slice(0,4))}</small></div>
  <div><div class="rc-t">${esc(x.title)}</div><div class="rc-m"><span style="color:${rc};font-weight:700">${esc(x.country||'区域')}</span><span>${esc(topicGroup(x.topic))}</span><span>${esc(x.kind||'事件')}</span></div></div></div>`}).join(''):'<div class="empty">暂无历史事件。</div>';
}
function renderCoverage(){
 const rows=countries.map(c=>{const e=ev.filter(x=>x.country===c).length,m=materials.filter(x=>x.country===c).length,s=sources.filter(x=>x.country===c).length;return{c,e,m,s}});
 const maxE=Math.max(1,...rows.map(r=>r.e)),maxM=Math.max(1,...rows.map(r=>r.m)),maxS=Math.max(1,...rows.map(r=>r.s));
 $('cover-table').innerHTML=`<thead><tr><th>国家</th><th>历史事件</th><th>研究资料</th><th>信息源</th></tr></thead><tbody>`+
 rows.map(r=>`<tr><td><span class="cname" style="--rc:${CC[r.c]}"><i></i>${r.c}</span></td>
  <td>${r.e}<span class="mini-track" style="--rc:${CC[r.c]}"><i style="width:${100*r.e/maxE}%"></i></span></td>
  <td>${r.m}<span class="mini-track" style="--rc:${CC[r.c]}"><i style="width:${100*r.m/maxM}%"></i></span></td>
  <td>${r.s}<span class="mini-track" style="--rc:${CC[r.c]}"><i style="width:${100*r.s/maxS}%"></i></span></td></tr>`).join('')+`</tbody>`;
}

function record(x){
 const rc=CC[x.country]||'#f0932b';
 const typeLabel=x._type==='研究资料'?mtypeGroup(x.mtype):(x.kind||x._type||'资料');
 return `<article class="record" style="--rc:${rc}"><h3>${esc(x.title)}</h3>
 ${x.origTitle&&x.origTitle!==x.title?`<p class="orig">${esc(x.origTitle)}</p>`:''}
 <div class="meta"><span class="chip c-country" style="--rc:${rc}">${esc(x.country||'区域')}</span><span class="chip">${esc(topicGroup(x.topic))}</span><span class="chip c-type">${esc(typeLabel)}</span><span>${esc(x.date||'日期未标注')}</span>${x.source?`<span>· ${esc(x.source)}</span>`:''}</div>
 <p>${esc(x.summary||x.notes||'暂无摘要')}</p>
 ${x.url?`<a href="${esc(x.url)}" target="_blank" rel="noopener">查看原始来源 ${ic('ext')}</a>`:'<span class="smallmuted">暂无可核验原始链接</span>'}</article>`;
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

function renderCompare(){
 const dims=[['平台市场与行业发展',['平台市场与行业发展']],['劳动身份与法律政策',['劳动身份与法律政策']],['收入算法与工作条件',['收入、算法与工作条件']],['社会保障与职业安全',['社会保障与职业安全']],['集体协商与争议解决',['集体协商与劳动争议']]];
 let html='<thead><tr><th>研究维度</th>'+countries.map(c=>`<th>${c}</th>`).join('')+'</tr></thead><tbody>';
 dims.forEach(([d,aliases])=>{html+=`<tr><td>${d}</td>`+countries.map(c=>{const n=ev.filter(x=>x.country===c&&aliases.includes(topicGroup(x.topic))).length;return `<td><button onclick="compareDrill('${c}','${aliases[0]}')">${n} 条</button></td>`}).join('')+'</tr>'});
 $('matrix').innerHTML=html+'</tbody>';
}
function compareDrill(c,t){$('lib-country').value=c;$('lib-topic').value=t;go('library');renderLibrary()}

function renderMonitor(){
 $('mon-sources').textContent=sources.length;$('mon-count').textContent=arts.length;$('mon-runs').textContent=runs.length;
 $('source-list').innerHTML=sources.map(x=>{const rc=CC[x.country]||'#f0932b';
  return `<article class="source-card"><h3><span class="s-ico">${ic('source')}</span>${esc(x.source_name)}</h3>
  <div class="meta"><span class="chip c-country" style="--rc:${rc}">${esc(x.country)}</span><span class="chip">${esc(x.source_type)}</span>${(x.priority&&x.priority!=='待评估')?`<span class="chip c-kind">${esc(x.priority)}</span>`:''}</div>
  <p>${esc(x.notes||'')}</p><a href="${esc(x.url)}" target="_blank" rel="noopener" style="color:#d9731f;font-size:11.5px;font-weight:700;text-decoration:none;display:inline-flex;gap:4px;align-items:center">访问信息源 ${ic('ext')}</a></article>`}).join('')||empty('暂无信息源目录');
 $('run-list').innerHTML=runs.map(r=>`<article class="record" style="--rc:#4f9fe0"><h3>采集任务 #${r.id}</h3><div class="meta"><span>开始 ${esc(r.started_utc||'—')}</span><span>结束 ${esc(r.finished_utc||'—')}</span></div><p>检查信息源 ${r.sources_checked||0} · 扫描 ${r.items_scanned||0} · 接受候选 ${r.items_accepted||0} · 新增 ${r.items_inserted||0}</p>${r.errors&&r.errors!=='[]'?`<p class="smallmuted">${esc(r.errors)}</p>`:'<span class="chip">无记录错误</span>'}</article>`).join('')||empty('暂无采集运行日志。部署环境运行 monitor.py 后将在此显示。');
 $('monitor-results').innerHTML=arts.map(x=>record({...x,_type:'动态候选',date:(x.published_utc||'').slice(0,10)})).join('')||empty('数据库中暂无自动采集的新闻候选。');
}

function briefRows(){const c=$('brief-country').value,t=$('brief-topic').value,range=$('brief-range').value,cut=range==='all'?null:new Date(Date.now()-Number(range)*864e5).toISOString().slice(0,10);return all.filter(x=>(c==='全部国家'||x.country===c)&&(!t||topicGroup(x.topic)===t)&&(!cut||!x.date||x.date>=cut))}
function makeBrief(){
 const rows=briefRows(),country=$('brief-country').value,kind=$('brief-kind').value,focus=$('brief-focus').value,grouped={};
 rows.forEach(x=>(grouped[x.country]??=[]).push(x));
 let out=`${kind}\n东南亚六国平台经济与劳动治理观察站\n生成日期：${new Date().toLocaleDateString('zh-CN')}\n资料范围：${country}；议题：${$('brief-topic').value||'全部议题'}\n\n一、资料覆盖说明\n本草稿根据当前数据库中 ${rows.length} 条记录整理，历史事件、研究资料与动态候选分别保留，条目均附原始来源链接。\n\n二、已收录资料梳理\n`;
 if(!rows.length)out+='当前筛选条件下没有可用记录，暂不能形成实质性国别判断。\n';
 Object.entries(grouped).forEach(([c,items])=>{out+=`\n【${c}】\n`;items.sort((a,b)=>(b.date||'').localeCompare(a.date||'')).forEach((x,i)=>{out+=`${i+1}. ${x.title}（${x.date||'日期未标注'}；${topicGroup(x.topic)}）\n   ${x.summary||x.notes||'暂无摘要'}\n   来源：${x.source||'未注明'} ${x.url||''}\n`})});
 out+=`\n三、研究关注点\n${focus||'建议结合各国劳动身份认定、薪酬与劳动条件、社会保障及争议解决制度，对上述资料进行比较与分析。'}\n\n四、资料来源\n以上条目均附原始链接，可点击追溯；本文件为数据库证据整理草稿。`;
 window.briefText=out;$('brief-output').textContent=out;
}
function copyBrief(){if(window.briefText)navigator.clipboard?.writeText(window.briefText).then(()=>alert('已复制简报文本')).catch(()=>alert('浏览器未授予剪贴板权限'))}
function downloadBrief(){if(!window.briefText)makeBrief();const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([window.briefText],{type:'text/plain;charset=utf-8'}));a.download='政策简报草稿.txt';a.click();URL.revokeObjectURL(a.href)}

function exportCSV(){const keys=['_type','date','country','title','topic','summary','source','url'];const csv=[keys.join(','),...all.map(r=>keys.map(k=>'"'+String(r[k]??'').replace(/"/g,'""')+'"').join(','))].join('\r\n');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));a.download='southeast-asia-platform-monitor.csv';a.click();URL.revokeObjectURL(a.href)}

initSelect('lib-country',countries);initSelect('tl-country',countries);
$('brief-country').insertAdjacentHTML('beforeend',countries.map(c=>`<option>${c}</option>`).join(''));
const topicSet=[...new Set(all.map(x=>topicGroup(x.topic)).filter(Boolean))];
initSelect('lib-topic',topicSet);initSelect('tl-topic',topicSet);initSelect('brief-topic',topicSet);
initSelect('lib-type',['历史事件','研究资料','动态候选','法律法规与政策','研究报告与学术','新闻与公告','其他']);
document.querySelectorAll('#trend-seg button').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('#trend-seg button').forEach(x=>x.classList.remove('on'));b.classList.add('on');trendGrain=b.dataset.g;renderTrend()}));
let __rz;window.addEventListener('resize',()=>{clearTimeout(__rz);__rz=setTimeout(()=>{if($('page-overview').classList.contains('active'))renderTrend()},180)});
renderOverview();renderLibrary();renderCompare();renderTimeline();renderMonitor();
</script></body></html>'''

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(template.replace("__DATA__", data_json).replace("__MAP_JSON__", map_json).replace("__BG_URI__", bg_uri), encoding="utf-8")
print(f"Built {OUT} ({OUT.stat().st_size:,} bytes); events={len(events)}, articles={len(articles)}, materials={len(materials)}, sources={len(sources)}, runs={len(runs)}")
