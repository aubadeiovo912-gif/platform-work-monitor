"""Curated timeline events. Idempotent import from events.csv into the events table.

events.csv is the preferred text source of truth (exported from the curated SQLite
snapshot). If it is absent, the embedded baseline EVENTS (V3/V4 curated subset) is used.
Event dates differ from RSS discovery dates. Re-running updates rows by primary key.
"""
import csv
from pathlib import Path
from monitor import connect

ROOT = Path(__file__).resolve().parent
EVENTS_CSV = ROOT / "events.csv"

DDL = '''CREATE TABLE IF NOT EXISTS events (
 id TEXT PRIMARY KEY,event_date TEXT NOT NULL,country TEXT NOT NULL,title TEXT NOT NULL,
 topic TEXT NOT NULL,kind TEXT NOT NULL,summary TEXT NOT NULL,source TEXT NOT NULL,
 url TEXT,status TEXT NOT NULL,notes TEXT NOT NULL
)'''

COLS = ["id","event_date","country","title","topic","kind","summary","source","url","status","notes"]

EVENTS = [
('PH-2026-11-11','2026-11-11','菲律宾','劳工部发布针对外卖与摩托车网约车骑手的高温防护指引','社保与职业安全','政策发布','第22号劳动咨询要求有关平台和配送主体评估高温风险，提供饮水、休息与必要的调整措施。','菲律宾劳工部 DOLE','https://dole.gov.ph/news/dole-advances-delivery-moto-taxi-riders-welfare-against-el-nino/','已核实原始来源','2026年11月11日发布；应以DOLE咨询原文为准，适用范围涉及厄尔尼诺事件期间。'),
('KH-2026-10-08','2026-10-08','柬埔寨','ILO发布柬埔寨青年平台劳动者研究简报','研究报告','研究发布','基于金边1,237名平台劳动者的调查，分析青年劳动者的工作经历、动机与工作条件。','国际劳工组织 ILO','https://www.ilo.org/resource/brief/young-digital-platform-workers-cambodia-evidence-and-insights','已核实原始来源','金边样本，不代表全国平台劳动者。'),
('KH-2026-09-02','2026-09-02','柬埔寨','ILO发布柬埔寨平台劳动者工作条件与社保覆盖诊断报告','社保与职业安全','研究发布','报告覆盖网约车、嘟嘟车与配送司机，指出就业稳定性、社会保护和劳动代表等方面的挑战。','国际劳工组织 ILO','https://www.ilo.org/publications/diagnostic-review-working-conditions-and-social-security-coverage-digital','已核实原始来源','调查范围与样本口径参照原报告。'),
('KH-2026-07-22','2026-07-22','柬埔寨','国别调研记载第1107号通知涉及平台劳动争议处理','集体行动与争议','政策线索','国别报告记载柬埔寨指定劳动与职业培训部负责处理平台企业与劳动者之间的争议；尚未在本看板独立核对通知原文。','柬埔寨平台劳动治理国别调研报告_结构调整稿.docx','','国别报告待核验','待补官方通知原文，切勿当作已独立核实的法律结论。'),
('TH-2026-06-01','2026-06-01','泰国','独立劳动者保护草案进入议员版意见征询阶段（月份线索）','劳动身份与立法','立法进展','国别报告称2026年6—7月议员版草案向公众征询意见；具体日期和当前审议状态仍待官方档案核验。','泰国 (1)(1).docx','','国别报告待核验','展示日期采用月份第一天作为轴定位，不代表当日正式发布。'),
('TH-2025-05-23','2025-05-23','泰国','foodpanda停止在泰国提供平台服务','行业变化','企业动态','Delivery Hero于2025年4月23日公告，foodpanda将于2025年5月23日停止在泰国外卖及杂货配送平台服务。','Delivery Hero 企业公告','https://ir.deliveryhero.com/news/delivery-hero-setzt-optimierung-seiner-geostrategie-fort-und-zieht-sich-aus-thailand-zurueck/b5b333cb-4569-4490-9cb4-4a644cbc170e','已核实原始来源','属于行业经营事件，不等于劳动立法变化。'),
('TH-2024-03-01','2024-03-01','泰国','国家人权委员会对骑手雇员身份提出意见（月份线索）','劳动身份与立法','机构意见','国别报告记载2024年3月泰国国家人权委员会对骑手身份问题作出意见；本看板尚未复核原文。','泰国 (1)(1).docx','','国别报告待核验','日期为月份定位，不代表确切发文日；机构意见不同于最终法院判决。'),
('VN-2025-07-01','2025-07-01','越南','2024年《社会保险法》开始施行','社保与职业安全','法律生效','越南社会保险署官网列明第41/2024/QH15号《社会保险法》的生效日期为2025年7月1日。其对平台劳动的具体适用需另行判断。','越南社会保险署 VSS','https://vss.gov.vn/english/legal/Pages/default.aspx?ItemID=3571','已核实原始来源','已核实发布和施行信息；不能直接表述为所有平台骑手自动纳入强制保险。'),
('VN-2024-06-29','2024-06-29','越南','国会通过2024年《社会保险法》','社保与职业安全','法律通过','第41/2024/QH15号《社会保险法》于2024年6月29日通过，2025年7月1日施行。','越南社会保险署 VSS','https://vss.gov.vn/english/news/Pages/vietnam-social-security.aspx?CateID=0&ItemID=12399','已核实原始来源','法规是一般社会保障制度，不宜推断平台劳动专门保障已落地。'),
('LA-2023-11-09','2023-11-09','老挝','Xanh SM在万象推出纯电动出租车服务','行业变化','平台进入','老挝通讯社报道，越南GSM在万象推出Xanh SM纯电动出租车服务，用户可通过应用预约车辆。','老挝通讯社 KPL','https://kpl.gov.la/En/detail.aspx?id=78072','已核实原始来源','体现行业平台发展；不说明其司机劳动关系在老挝已确定。'),
('LA-2018-01-01','2018-01-01','老挝','LOCA在老挝建立网约车平台（年份线索）','行业变化','平台进入','国别报告记录LOCA于2018年成立，司机以合作伙伴方式参与网约车服务。','老挝章节-平台劳动治理的制度安排 (1).docx','','国别报告待核验','轴上日期是年份定位，不是确切成立日期。'),
('MM-2022-06-08','2022-06-08','缅甸','foodpanda骑手因报酬和工作条件再次罢工','集体行动与争议','劳动争议','当地报道指出骑手提出每单报酬、软件规则、事故处理与休息安排等诉求。','Burma News International','https://www.bnionline.net/en/news/foodpanda-delivery-riders-go-strike','已核实报道来源','媒体报道已核实；事件当事方观点应注意区别。'),
('MM-2022-04-20','2022-04-20','缅甸','foodpanda骑手联名函反映配送费与道路安全问题','收入与工作条件','劳动者诉求','骑手公开联名函反映2022年3月报酬调整、实际支付额、道路安全与平台管理问题。','骑手公开信 / ICL-CIT','https://www.iclcit.org/storage/Urgent-letter-riders-Foodpanda-Myanmar_no-contact.pdf','已核实原始来源','属于劳动者一方公开陈述，不代表法院对相关争议的认定。'),
('MM-2022-03-18','2022-03-18','缅甸','foodpanda骑手因配送费下调发起抗议','收入与工作条件','劳动争议','《Eleven Media》报道骑手反映配送费下降并开展罢工，涉及每单收入及劳动保障。','Eleven Myanmar','https://elevenmyanmar.com/news/food-panda-riders-strike-over-halving-order-delivery-fees','已核实报道来源','新闻发布日期为3月18日；抗议据报道于3月16日前后开始。'),
('KH-2023-08-28','2023-08-28','柬埔寨','国别报告记载自雇人员自愿医保制度的次级法令','社保与职业安全','法律线索','国别报告称第280号次级法令建立自雇人员自愿医疗保险安排，尚待对原始法令及适用对象作独立核验。','柬埔寨平台劳动治理国别调研报告_结构调整稿.docx','','国别报告待核验','草案或现行法状态待核对。'),
('PH-2025-01-01','2025-01-01','菲律宾','平台劳动者权利保护相关法案持续推进（年份线索）','劳动身份与立法','立法进展','国别报告提到2025年第20届国会相关平台劳动法案提案，尚需核对法案编号、提交日与最新审议状态。','粘贴的文本 (1).txt','','国别报告待核验','仅以年份定位，不能作为具体法律生效事件。'),
]

def _upsert(con, vals):
    con.execute(
        '''INSERT INTO events (id,event_date,country,title,topic,kind,summary,source,url,status,notes)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT(id) DO UPDATE SET
             event_date=excluded.event_date,country=excluded.country,title=excluded.title,
             topic=excluded.topic,kind=excluded.kind,summary=excluded.summary,source=excluded.source,
             url=excluded.url,status=excluded.status,notes=excluded.notes''', vals)

def main():
    con = connect()
    con.execute(DDL)
    n = 0
    if EVENTS_CSV.exists():
        with EVENTS_CSV.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        for e in rows:
            vals = [(e.get(k) or "") for k in COLS]
            if not vals[8]:
                vals[8] = None
            _upsert(con, vals)
            n += 1
        print(f"Historical events seeded from events.csv: {n} rows")
    else:
        for e in EVENTS:
            vals = list(e)
            if not vals[8]:
                vals[8] = None
            _upsert(con, vals)
            n += 1
        print(f"events.csv absent; embedded baseline events seeded: {n} rows")
    con.commit()
    print("events table total:", con.execute('SELECT count(*) FROM events').fetchone()[0])
    con.close()

if __name__ == "__main__":
    main()
