#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""幂等更新缅甸七部劳动法律的原文链接与英文译本链接。

- 为 materials 表新增 url_en 列（英文译本 URL，可空）。
- 按 country='缅甸' + title_original 精确定位七部法律，更新 url（原始法律文本）与 url_en（英文版本）。
- 日期（enact_date/effective_date/revision_status）已在库中，本脚本不改动。
重复运行安全：列已存在则跳过，UPDATE 按标题匹配。
"""
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "monitor.sqlite3"

# title_original -> (原始法律文本 URL, 英文版本 URL)
LAWS = {
    "Employment and Skill Development Law": (
        "https://natlex.ilo.org/dyn/natlex2/natlex2/files/download/90699/MMR90699%20Bur.pdf",
        "https://www.mol.gov.mm/en/wp-content/uploads/2016/10/ESD_Law_Eng.pdf",
    ),
    "Minimum Wage Law": (
        "https://www.mol.gov.mm/wp-content/uploads/2014/05/4.Minimum-Wages-Law-2013-.pdf",
        "https://www.burmalibrary.org/sites/burmalibrary.org/files/obl/docs18/2013-Minimum_Wage_Law-7-en.pdf",
    ),
    "Payment of Wages Law": (
        "https://www.burmalibrary.org/sites/burmalibrary.org/files/obl/docs21/2016-01-25-2016_Wage_Law-17-bu.pdf",
        "https://natlex.ilo.org/dyn/natlex2/natlex2/files/download/103626/MMR103626%20Eng.pdf",
    ),
    "Labour Organization Law": (
        "https://www.burmalibrary.org/sites/burmalibrary.org/files/obl/docs15/2011-Pyidaungsu_Hluttaw_Law_07-2011-bu.pdf",
        "https://www.mol.gov.mm/en/wp-content/uploads/2016/11/Labour-Org-Law-Eng.pdf",
    ),
    "Settlement of Labour Disputes Law": (
        "https://www.burmalibrary.org/sites/burmalibrary.org/files/obl/docs13/Labour_Disputes_Settlement_Act-2012-en.pdf",
        "https://www.mol.gov.mm/en/wp-content/uploads/2016/11/1.Settlement-dispute-law-RuleEng.pdf",
    ),
    "Social Security Law": (
        "https://www.burmalibrary.org/sites/burmalibrary.org/files/obl/docs16/2012-08-31-Pyidaungsu_Hluttaw_Law15-bu-red.pdf",
        "https://www.mol.gov.mm/en/wp-content/uploads/2016/10/Social-Security-Law-2012-E.pdf",
    ),
    "Shops and Establishments Law": (
        "https://www.mol.gov.mm/wp-content/uploads/2014/05/shop-and-office-place-law.pdf",
        "https://www.lincolnmyanmar.com/wp-content/uploads/2016/11/25-Jan-2016-Shops-and-Establishments-Law-2016.pdf",
    ),
}


def main() -> None:
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    cols = [r[1] for r in con.execute("PRAGMA table_info(materials)")]
    if "url_en" not in cols:
        con.execute("ALTER TABLE materials ADD COLUMN url_en TEXT")
        print("已新增列 materials.url_en")
    else:
        print("列 materials.url_en 已存在，跳过建列")

    updated = 0
    for title, (url, url_en) in LAWS.items():
        row = con.execute(
            "SELECT material_id, title_zh FROM materials WHERE country='缅甸' AND title_original=?",
            (title,),
        ).fetchone()
        if not row:
            print(f"[未找到] {title}")
            continue
        con.execute(
            "UPDATE materials SET url=?, url_en=? WHERE material_id=?",
            (url, url_en, row["material_id"]),
        )
        updated += 1
        print(f"[更新] {row['material_id']} {row['title_zh']}")
    con.commit()

    print("\n校验：缅甸法律双链接")
    for r in con.execute(
        "SELECT title_zh, url, url_en FROM materials WHERE country='缅甸' AND material_type='法律法规/政策文件' ORDER BY title_zh"
    ):
        print(f"- {r['title_zh']}\n    原文: {r['url']}\n    英译: {r['url_en']}")
    con.close()
    print(f"\n完成，更新 {updated}/{len(LAWS)} 部。")


if __name__ == "__main__":
    main()
