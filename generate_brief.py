#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""平台之下 · 东南亚六国观察站 —— 政策简报证据底稿生成器（阶段一）。

从 data/monitor.sqlite3 读取 materials / articles / events，按与看板前端一致的
筛选与「相关法律」白名单口径，生成智库报告结构的 Word(.docx) 证据底稿：
报告头 → 资料概览 → 分国别/区域动态 → 相关法律时间线 → 来源清单 → 待分析重点。

本脚本只做「证据整理与排版」，不生成分析性结论（克制、可追溯、不编造）。
阶段二将在 build_brief_model() 之上接入 AI 综合段落（--ai，需 API Key）。

用法：
  python generate_brief.py                         # 全部国家、全部议题、全部时间
  python generate_brief.py --country 泰国 --range 365
  python generate_brief.py --country 全部国家 --topic 劳动身份与相关法律 --kind 六国比较报告
  python generate_brief.py --focus "重点关注劳动者身份认定与职业伤害保障" --out brief_output/x.docx
"""
from __future__ import annotations

import argparse
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Cm, Pt, RGBColor

from monitor import DB, connect

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "brief_output"

COUNTRIES = ["泰国", "越南", "菲律宾", "柬埔寨", "老挝", "缅甸"]
COUNTRY_FILTERS = COUNTRIES + ["区域"]
TOPICS = [
    "社会保障与职业安全", "集体协商与劳动争议", "劳动身份与相关法律",
    "收入、算法与工作条件", "平台市场与行业发展", "研究与其他",
]
KINDS = ["国别政策简报", "六国比较报告", "专题政策简报", "企业出海风险提示"]

# --------------------------------------------------------------------------- #
# 口径复刻（与 build_dashboard.py 前端保持一致；修改时两边同步）
# --------------------------------------------------------------------------- #

def topic_group(t: str) -> str:
    t = str(t or "")
    if re.search(r"社保|职业安全|社会保障|工伤|职业伤害|高温", t):
        return "社会保障与职业安全"
    if re.search(r"集体|协商|争议|罢工|诉求|工会", t):
        return "集体协商与劳动争议"
    if re.search(r"身份|立法|法律|法规|政策|劳动咨询|劳动关系|合同|公共治理", t):
        return "劳动身份与相关法律"
    if re.search(r"收入|工资|薪酬|工作条件|劳动条件|工时|算法|平台管理|利益分配", t):
        return "收入、算法与工作条件"
    if re.search(r"市场|平台|行业|规模|结构|发展|进入|经济", t):
        return "平台市场与行业发展"
    return "研究与其他"


def is_legal_material(x: dict) -> bool:
    mt = str(x.get("material_type") or "")
    t = mt + " " + str(x.get("title_zh") or "") + " " + str(x.get("title_original") or "")
    if re.search(r"新闻|新闻报道|新闻稿|公告|法律解读|学术论文|学位论文|研究报告|研究简报|研究/评论|调查研究|行业报告|机构.*研究|政策简报|政策分析|工作报告|网络文章|数据库|企业公开材料|官网页面|访谈|公开信|劳动者公开材料|区域行业报告|官方统计", mt):
        return False
    if re.search(r"报道|解读|评析|评论|研究|调查|报告|论文|培训材料|培训|目录|诊断性审查|诊断|请愿|批评|访谈|公开信|企业|市场结构|消费者|满意度|罢工|抗议|抵制|联名函|庆祝|周年|招聘|招募|骑手中心|业务页面|午餐|断网|生计|减薪|停工|维权|抗争|世界银行|世行", str(x.get("title_zh") or "")):
        return False
    return bool(re.search(r"法律|法规|法条|法令|法案|条例|规章|公约|建议书|立法|劳动咨询|社会保障法|社会保险法|工会法|最低工资|工资支付|劳动组织|劳动争议|就业与技能|草案|司法判例|判例|判决|裁决|仲裁|法院|G\.R\.|NLRC|劳动法|Law\b|Act\b|Decree|Prakas|Convention|Recommendation|Regulation|Advisory|NĐ-CP|NA\/|PO/", t, re.I))


def legal_kind(x: dict) -> str:
    mt = str(x.get("material_type") or "")
    t = mt + " " + str(x.get("title_zh") or "") + " " + str(x.get("title_original") or "")
    research_mt = bool(re.search(r"学术论文|学位论文|期刊|研究报告|研究简报|调查研究|研究/评论|行业报告|机构/研究报告|工作报告|网络文章|数据库|法律解读|政策简报|政策分析", mt))
    if re.search(r"国际公约|公约|建议书|Convention|Recommendation", t, re.I):
        return "国际劳工标准"
    if re.search(r"草案|法案|draft|bill", t, re.I) and not research_mt:
        return "立法草案"
    if re.search(r"劳动咨询|Advisory", t, re.I):
        return "劳动咨询"
    if re.search(r"行政法规|次级法令|部级规章|条例|法令|Decree|Prakas|Regulation|NĐ-CP", t, re.I) or re.search(r"行政法规|法令|规章", mt):
        return "行政法规与规章"
    if re.search(r"司法判例|裁判文书|法院判决|G\.R\.|NLRC", mt) or re.search(r"司法判例|G\.R\.|NLRC", t, re.I):
        return "司法判例"
    if re.search(r"法律法规|法律生效|^法律$|法律$", mt) or (re.search(r"劳动法|社会保险|社会保障|工会|最低工资|工资支付|劳动组织|劳动争议|就业与技能|商店与营业|Law|Act", t, re.I) and not research_mt):
        return "现行法律"
    if research_mt or re.search(r"解读|分析|简报|报告|研究|评论|论文|期刊", t):
        return "研究与解读"
    if re.search(r"新闻|政府动态|政策文件|新闻稿|公告", mt) or re.search(r"政策|监管|动态", t):
        return "政策动态"
    return "其他"


LEGAL_KEEP = {"现行法律", "立法草案", "行政法规与规章", "司法判例", "劳动咨询", "国际劳工标准"}
LEGAL_W = {"现行法律": 0, "行政法规与规章": 1, "司法判例": 2, "劳动咨询": 3, "国际劳工标准": 4, "立法草案": 5, "政策动态": 6, "研究与解读": 7, "其他": 8}
PLACEHOLDER_PUB = re.compile(r"用户汇总|用户资料|汇总资料表")


def _clean_pub(pub: str) -> str:
    pub = str(pub or "").strip()
    return "" if PLACEHOLDER_PUB.search(pub) else pub


def _norm_date(d) -> str:
    """把 2026-9-22 / 2026-09-22 统一为 YYYY-MM-DD，便于字典序排序与展示；无法解析则原样返回。"""
    s = str(d or "").strip()
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    m = re.match(r"^(\d{4})-(\d{1,2})$", s)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}"
    return s


# --------------------------------------------------------------------------- #
# 数据读取与标准化
# --------------------------------------------------------------------------- #

def load_records(con) -> list[dict]:
    def q(sql):
        try:
            return [dict(r) for r in con.execute(sql)]
        except Exception:
            return []

    records: list[dict] = []
    for e in q("SELECT * FROM events ORDER BY event_date DESC"):
        records.append({
            "_type": "历史事件", "date": _norm_date(e.get("event_date")), "title": e.get("title"),
            "summary": e.get("summary") or e.get("notes"), "source": e.get("source"),
            "url": e.get("url"), "country": e.get("country"), "topic": e.get("topic"),
        })
    for a in q("SELECT * FROM articles ORDER BY published_utc DESC"):
        records.append({
            "_type": "动态候选", "date": _norm_date(str(a.get("published_utc") or a.get("discovered_utc") or "")[:10]),
            "title": a.get("title_zh") or a.get("title"), "summary": a.get("summary_zh") or a.get("summary"),
            "source": a.get("source"), "url": a.get("url"), "country": a.get("country"), "topic": a.get("topic"),
        })
    for m in q("SELECT * FROM materials ORDER BY published_date DESC"):
        records.append({
            "_type": "研究资料", "date": _norm_date(m.get("published_date")),
            "title": m.get("title_zh") or m.get("title_original"), "summary": m.get("summary"),
            "source": _clean_pub(m.get("publisher")), "url": m.get("url"), "country": m.get("country"),
            "topic": m.get("topic"), "material_type": m.get("material_type"),
            "title_original": m.get("title_original"), "enact_date": m.get("enact_date"),
            "effective_date": m.get("effective_date"), "revision_status": m.get("revision_status"),
            "original_comment": m.get("original_comment"),
        })
    return records


def load_legal(con) -> list[dict]:
    rows = []
    for m in con.execute("SELECT * FROM materials"):
        x = dict(m)
        x["published_date"] = _norm_date(x.get("published_date"))
        if is_legal_material(x):
            x["_kind"] = legal_kind(x)
            if x["_kind"] in LEGAL_KEEP:
                rows.append(x)
    rows.sort(key=lambda x: (
        COUNTRY_FILTERS.index(x.get("country")) if x.get("country") in COUNTRY_FILTERS else 99,
        LEGAL_W.get(x["_kind"], 9),
        str(x.get("published_date") or ""),
    ))
    return rows


def build_brief_model(con, country: str, topic: str, rng: str, kind: str, focus: str) -> dict:
    today = datetime.now().date()
    cut = None if rng == "all" else (today - timedelta(days=int(rng))).isoformat()
    records = load_records(con)

    def in_scope(x):
        if country != "全部国家" and x.get("country") != country:
            return False
        if topic and topic_group(x.get("topic")) != topic:
            return False
        if cut:
            d = str(x.get("date") or "")
            if d and d < cut:
                return False
        return True

    rows = [x for x in records if in_scope(x)]

    groups: dict[str, list[dict]] = {}
    for x in rows:
        groups.setdefault(x.get("country") or "未标注", []).append(x)
    sections = []
    for k in COUNTRY_FILTERS:
        if groups.get(k):
            items = sorted(groups[k], key=lambda x: str(x.get("date") or ""), reverse=True)
            sections.append({"country": k, "items": items})
    for k, items in groups.items():
        if k not in COUNTRY_FILTERS:
            sections.append({"country": k, "items": sorted(items, key=lambda x: str(x.get("date") or ""), reverse=True)})

    n = 0
    sources = []
    for s in sections:
        for x in s["items"]:
            n += 1
            x["_src_no"] = n
            sources.append({"n": n, "title": x.get("title"), "source": x.get("source"),
                            "date": x.get("date"), "url": x.get("url"), "country": x.get("country")})

    by_country: dict[str, int] = {}
    by_type: dict[str, int] = {}
    for x in rows:
        by_country[x.get("country") or "未标注"] = by_country.get(x.get("country") or "未标注", 0) + 1
        by_type[x.get("_type") or "资料"] = by_type.get(x.get("_type") or "资料", 0) + 1
    dates = sorted(str(x.get("date")) for x in rows if x.get("date"))
    span = f"{dates[0]} 至 {dates[-1]}" if dates else "日期未标注"

    legal = []
    for x in load_legal(con):
        if country != "全部国家" and x.get("country") != country:
            continue
        if topic and topic_group(x.get("topic")) != topic:
            continue
        if cut and x.get("published_date") and str(x["published_date"]) < cut:
            continue
        legal.append(x)

    return {
        "country": country, "topic": topic or "全部议题", "range": rng, "kind": kind,
        "focus": focus.strip(), "cut": cut, "rows": rows, "sections": sections,
        "sources": sources, "by_country": by_country, "by_type": by_type, "span": span,
        "legal": legal, "generated": datetime.now().strftime("%Y-%m-%d"),
    }


# --------------------------------------------------------------------------- #
# Word 渲染
# --------------------------------------------------------------------------- #

def _set_run_font(run, name_cn="宋体", name_en="Times New Roman", size=10.5, bold=False, color=None):
    run.font.name = name_en
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), name_cn)


def _add_hyperlink(paragraph, url: str, text: str, size=9):
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rfonts = OxmlElement("w:rFonts")
    rfonts.set(qn("w:ascii"), "Times New Roman")
    rfonts.set(qn("w:hAnsi"), "Times New Roman")
    rfonts.set(qn("w:eastAsia"), "宋体")
    rpr.append(rfonts)
    sz = OxmlElement("w:sz"); sz.set(qn("w:val"), str(size * 2)); rpr.append(sz)
    color = OxmlElement("w:color"); color.set(qn("w:val"), "B07A2E"); rpr.append(color)
    u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); rpr.append(u)
    new_run.append(rpr)
    t = OxmlElement("w:t"); t.text = text; new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def _para(doc, text="", size=10.5, bold=False, cn="宋体", color=None, space_after=4, align=None):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    if text:
        r = p.add_run(text)
        _set_run_font(r, name_cn=cn, size=size, bold=bold, color=color)
    return p


def _heading(doc, text, level=1):
    sizes = {0: 18, 1: 14, 2: 12}
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12 if level else 6)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    _set_run_font(r, name_cn="黑体", size=sizes.get(level, 12), bold=True, color="2F2117")
    return p


def render_docx(model: dict, out_path: Path):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(2.2)
    sec.left_margin = sec.right_margin = Cm(2.3)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.5)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    # 页脚
    footer_p = sec.footer.paragraphs[0]
    fr = footer_p.add_run("平台之下 · 东南亚六国平台经济与劳动治理观察站 · 政策简报证据底稿（自动生成，仅供研究参考）")
    _set_run_font(fr, size=8, color="9A8468")

    # 报告头
    _para(doc, "SOUTHEAST ASIA PLATFORM ECONOMY MONITOR · 政策简报证据底稿", size=9, bold=True, cn="黑体", color="B07A2E", space_after=2)
    _heading(doc, model["kind"], level=0)
    meta = (f"覆盖范围：{model['country']}　｜　研究议题：{model['topic']}　｜　资料时间：{model['span']}"
            f"　｜　生成日期：{model['generated']}　｜　条目数量：{len(model['rows'])} 条　｜　法律文本：{len(model['legal'])} 件")
    _para(doc, meta, size=9.5, color="6F5B49", space_after=6)
    note = ("说明：本报告为证据整理底稿，按当前筛选条件汇编观察站数据库内已核验资料，每条附来源编号与原文链接，"
            "供研究引用与改写；报告不自动生成分析性结论，政策判断与建议需结合研究判断，或在阶段二使用 AI 综合功能。")
    _para(doc, note, size=9.5, color="6A543D", space_after=8)

    # 一、概览
    _heading(doc, "一、资料概览", 1)
    bc = "；".join(f"{k} {v}" for k, v in sorted(model["by_country"].items(), key=lambda kv: -kv[1])) or "无"
    bt = "；".join(f"{k} {v}" for k, v in sorted(model["by_type"].items(), key=lambda kv: -kv[1])) or "无"
    _para(doc, "国别分布：" + bc, size=10)
    _para(doc, "类型分布：" + bt, size=10)

    # 二、分国别动态
    _heading(doc, "二、分国别与区域政策动态", 1)
    if not model["sections"]:
        _para(doc, "当前筛选下无匹配动态条目。", size=10, color="9A8468")
    for s in model["sections"]:
        _heading(doc, f"{s['country']}（{len(s['items'])} 条）", 2)
        for x in s["items"]:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(f"[{x['_src_no']}] ")
            _set_run_font(r, size=10, bold=True, color="B07A2E")
            r = p.add_run(str(x.get("title") or "未命名"))
            _set_run_font(r, size=10.5, bold=True, color="33241A")
            meta_line = f"{x.get('date') or '日期未标注'}"
            tg = topic_group(x.get("topic"))
            if tg and tg != "研究与其他":
                meta_line += f" · {tg}"
            r = p.add_run("　" + meta_line)
            _set_run_font(r, size=8.5, color="9A8468")
            if x.get("summary"):
                _para(doc, str(x["summary"]), size=10, space_after=2)
            sp = doc.add_paragraph()
            sp.paragraph_format.space_after = Pt(6)
            r = sp.add_run(f"来源：{x.get('source') or '未注明'}（原文链接见第四节来源清单 [{x['_src_no']}]）")
            _set_run_font(r, size=8.5, color="8A7358")

    # 三、法律时间线
    _heading(doc, "三、相关法律与政策时间线", 1)
    if not model["legal"]:
        _para(doc, "当前筛选下无符合官方文本白名单的法律文件。", size=10, color="9A8468")
    for x in model["legal"]:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(str(x.get("title_zh") or x.get("title_original") or "未命名法规"))
        _set_run_font(r, size=10, bold=True, color="33241A")
        dates = "；".join(d for d in [
            f"颁布 {x['enact_date']}" if x.get("enact_date") else "",
            f"生效 {x['effective_date']}" if x.get("effective_date") else "",
        ] if d) or (x.get("published_date") or "日期未标注")
        r = p.add_run(f"　〔{x.get('_kind')}〕　{dates}")
        _set_run_font(r, size=8.5, color="8A5410")
        if x.get("url"):
            lp = doc.add_paragraph()
            lp.paragraph_format.space_after = Pt(5)
            _add_hyperlink(lp, str(x["url"]), "查看官方原文", size=8.5)

    # 四、来源清单
    _heading(doc, "四、来源清单", 1)
    for s in model["sources"]:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(f"[{s['n']}] {s['title']} — {s.get('source') or '未注明'}，{s.get('date') or '日期未标注'}")
        _set_run_font(r, size=9, color="554433")
        if s.get("url"):
            up = doc.add_paragraph()
            up.paragraph_format.space_after = Pt(3)
            _add_hyperlink(up, str(s["url"]), str(s["url"]), size=8.5)

    # 五、待分析重点
    _heading(doc, "五、待分析重点（用户补充）", 1)
    _para(doc, model["focus"] or "未填写。建议围绕劳动者身份认定、薪酬与劳动条件、社会保障、集体协商与争议解决、平台监管执行等维度展开比较分析。", size=10)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)


def render_markdown(model: dict, out_path: Path):
    L = [f"# {model['kind']}", "",
         "**东南亚六国平台经济与劳动治理观察站 · 政策简报证据底稿**", "",
         f"- 覆盖范围：{model['country']}　研究议题：{model['topic']}　资料时间：{model['span']}　生成日期：{model['generated']}",
         f"- 条目数量：{len(model['rows'])} 条；法律文本：{len(model['legal'])} 件", "",
         "> 本报告为证据整理底稿，每条附来源编号与原文链接；分析性结论需结合研究判断。", "",
         "## 一、资料概览",
         f"- 国别分布：{'；'.join(f'{k} {v}' for k,v in sorted(model['by_country'].items(), key=lambda kv:-kv[1]))}",
         f"- 类型分布：{'；'.join(f'{k} {v}' for k,v in sorted(model['by_type'].items(), key=lambda kv:-kv[1]))}", "",
         "## 二、分国别与区域政策动态"]
    for s in model["sections"]:
        L.append(f"### {s['country']}（{len(s['items'])}）")
        for x in s["items"]:
            L.append(f"- **{x.get('title')}** [{x['_src_no']}]（{x.get('date') or '日期未标注'}；{x.get('_type')}）")
            if x.get("summary"):
                L.append(f"  - {x['summary']}")
            L.append(f"  - 来源：{x.get('source') or '未注明'}{(' ' + x['url']) if x.get('url') else ''}")
    L += ["", "## 三、相关法律与政策时间线"]
    if not model["legal"]:
        L.append("当前筛选下无符合官方文本白名单的法律文件。")
    for x in model["legal"]:
        d = "；".join(d for d in [f"颁布{x['enact_date']}" if x.get("enact_date") else "",
                                  f"生效{x['effective_date']}" if x.get("effective_date") else ""] if d) or x.get("published_date") or "日期未标注"
        L.append(f"- **{x.get('title_zh') or x.get('title_original')}**（{x['_kind']}；{d}）{(' ' + x['url']) if x.get('url') else ''}")
    L += ["", "## 四、来源清单"]
    for s in model["sources"]:
        L.append(f"[{s['n']}] {s['title']} — {s.get('source') or '未注明'}，{s.get('date') or '日期未标注'}{(' ' + s['url']) if s.get('url') else ''}")
    L += ["", "## 五、待分析重点", model["focus"] or "未填写。"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(L), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="生成政策简报证据底稿（Word/Markdown）")
    ap.add_argument("--country", default="全部国家", help="全部国家 / 泰国 / 越南 / 菲律宾 / 柬埔寨 / 老挝 / 缅甸 / 区域")
    ap.add_argument("--topic", default="", choices=[""] + TOPICS, help="研究议题")
    ap.add_argument("--range", default="all", choices=["all", "365", "90", "30"], help="资料时间范围")
    ap.add_argument("--kind", default="国别政策简报", choices=KINDS, help="报告类型（写入标题）")
    ap.add_argument("--focus", default="", help="补充关注重点（写入第五节）")
    ap.add_argument("--out", default="", help="输出 .docx 路径（默认 brief_output/政策简报_<范围>_<日期>.docx）")
    ap.add_argument("--no-md", action="store_true", help="不额外输出同名 Markdown")
    args = ap.parse_args()

    con = connect(DB)
    con.row_factory = sqlite3.Row
    model = build_brief_model(con, args.country, args.topic, args.range, args.kind, args.focus)
    con.close()

    stamp = model["generated"]
    safe_country = re.sub(r"[\\/:*?\"<>|\s]", "_", args.country)
    base = OUT_DIR / f"政策简报_{safe_country}_{stamp}"
    docx_path = Path(args.out) if args.out else base.with_suffix(".docx")
    render_docx(model, docx_path)
    print(f"Word 已生成：{docx_path}（{len(model['rows'])} 条动态 / {len(model['legal'])} 件法律）")
    if not args.no_md:
        md_path = docx_path.with_suffix(".md")
        render_markdown(model, md_path)
        print(f"Markdown 已生成：{md_path}")


if __name__ == "__main__":
    main()
