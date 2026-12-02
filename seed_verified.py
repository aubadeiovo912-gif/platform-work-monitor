"""Import manually checked primary-source baseline articles.

Prefers articles_seed.csv (text source of truth). If absent, inserts the embedded
verified baseline item. These are NOT today's news; they are baseline records kept in
the articles table so the dashboard shows them on a fresh database. Idempotent.
"""
import csv
from datetime import datetime, timezone
from pathlib import Path
from monitor import connect

ROOT = Path(__file__).resolve().parent
SEED_CSV = ROOT / "articles_seed.csv"

COLS = ["id","country","title","url","source","published_utc","discovered_utc",
        "summary","topic","relevance","status","source_type","query"]

EMBEDDED = [{
 'id':'PH-DOLE-2026-LA22', 'country':'菲律宾',
 'title':'菲律宾劳工部发布第22号劳动咨询：保护外卖骑手及摩托车网约车司机免受极端高温职业风险',
 'url':'https://dole.gov.ph/news/dole-advances-delivery-moto-taxi-riders-welfare-against-el-nino/',
 'source':'Philippines Department of Labor and Employment', 'published_utc':'2026-11-11T00:00:00+00:00',
 'discovered_utc':datetime.now(timezone.utc).isoformat(timespec='seconds'),
 'summary':'2026年11月11日菲律宾劳工部新闻稿介绍第22号劳动咨询，涉及工作环境高温风险评估、饮水与休息安排以及危险天气下的配送调整；法规完整适用范围请以官方原文为准。',
 'topic':'社保与职业安全','relevance':3,'status':'已核实','source_type':'官方新闻稿/政策',
 'query':'人工核实的历史基线（非今日消息）'
}]

def main():
    con = connect()
    rows = []
    if SEED_CSV.exists():
        with SEED_CSV.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
    else:
        rows = EMBEDDED
    n = 0
    for r in rows:
        vals = []
        for k in COLS:
            v = r.get(k) or ""
            if k == "relevance":
                try: v = int(v)
                except (TypeError, ValueError): v = 0
            vals.append(v)
        con.execute(
            '''INSERT OR IGNORE INTO articles
               (id,country,title,url,source,published_utc,discovered_utc,summary,topic,relevance,status,source_type,query)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''', vals)
        n += 1
    con.commit()
    print(f"Verified baseline articles seeded: {n} rows; articles total {con.execute('SELECT count(*) FROM articles').fetchone()[0]}")
    con.close()

if __name__ == "__main__":
    main()
