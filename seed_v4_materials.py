"""Idempotently seed curated V4.0 materials and source registry from CSV exports.

research_materials.csv is optional in the code-first repository: if it is absent
(e.g. before the full user import is synced), the source registry is still seeded
and the workflow continues. When the CSV is present it is loaded row-by-row.
"""
import csv, sqlite3
from pathlib import Path
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parent
DB=ROOT/"data"/"monitor.sqlite3"
DB.parent.mkdir(parents=True, exist_ok=True)  # fresh GitHub Actions checkout has no data/ dir
def rows(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
con=sqlite3.connect(DB)
con.executescript("""
CREATE TABLE IF NOT EXISTS materials (
 material_id TEXT PRIMARY KEY, country TEXT NOT NULL, title_zh TEXT NOT NULL,
 title_original TEXT, material_type TEXT NOT NULL, topic TEXT NOT NULL,
 published_date TEXT, publisher TEXT NOT NULL, url TEXT NOT NULL,
 summary TEXT NOT NULL, verification_status TEXT NOT NULL,
 evidence_level TEXT NOT NULL, added_utc TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS source_registry (
 source_id TEXT PRIMARY KEY, country TEXT NOT NULL, source_name TEXT NOT NULL,
 source_type TEXT NOT NULL, url TEXT NOT NULL, language TEXT, priority TEXT,
 monitoring_method TEXT, notes TEXT, active INTEGER NOT NULL DEFAULT 1);
""")
# Preserve imported provenance columns when seeding a clean GitHub Actions database.
existing={x[1] for x in con.execute("PRAGMA table_info(materials)")}
for col in ["original_row_id","contributor","original_category","original_format","original_comment","import_batch","date_precision","enact_date","effective_date","revision_status","source_url"]:
    if col not in existing:
        con.execute(f"ALTER TABLE materials ADD COLUMN {col} TEXT")

materials_csv=ROOT/"research_materials.csv"
n_mat=0
if materials_csv.exists():
    for r in rows(materials_csv):
        cols=["material_id","country","title_zh","title_original","material_type","topic","published_date","publisher","url","summary","verification_status","evidence_level","added_utc","original_row_id","contributor","original_category","original_format","original_comment","import_batch","date_precision","enact_date","effective_date","revision_status","url_en","source_url"]
        nullable={"title_original","published_date","original_row_id","contributor","original_category","original_format","original_comment","import_batch","date_precision","enact_date","effective_date","revision_status","url_en","source_url"}
        vals=[(r.get(k,"") or None) if k in nullable else (r.get(k,"") or "") for k in cols]
        if not vals[12]: vals[12]=datetime.now(timezone.utc).isoformat()
        con.execute(f"INSERT OR IGNORE INTO materials ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})",vals)
        n_mat+=1
else:
    print("research_materials.csv not found; materials seed skipped (source registry still seeded).")

sources_csv=ROOT/"source_catalog.csv"
n_src=0
if sources_csv.exists():
    for r in rows(sources_csv):
        con.execute("""INSERT OR IGNORE INTO source_registry VALUES (?,?,?,?,?,?,?,?,?,?)""",
          (r["source_id"],r["country"],r["source_name"],r["source_type"],r["url"],r["language"],
           r["priority"],r["monitoring_method"],r["notes"],r.get("active") or 1))
        n_src+=1
else:
    print("source_catalog.csv not found; source registry seed skipped.")

con.commit()
print("V4.0 seed complete:",con.execute("select count(*) from materials").fetchone()[0],"materials;",
      con.execute("select count(*) from source_registry").fetchone()[0],"sources")
con.close()
