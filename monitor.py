"""Six-country platform-economy & labour governance monitor (V5.3).

Multi-channel, daily, no-human-gate collection:
  News   -> articles table
    1. Google News RSS targeted queries (English + local-language + official domains)
    2. GDELT DOC 2.0 API (global news, free, no key)
    3. Direct RSS/Atom feeds of verified local media / regional bodies
  Papers -> materials table
    4. Crossref works API (journal articles, free, no key)
    5. arXiv API (preprints, tolerant of 403/rate-limit)

Design notes:
  * Relevance is scored, not hard-gated: platform term + labour/governance term = strong;
    platform term + country/local context = accepted (kept as lower relevance).
  * Country is resolved from content (host suffix / alias / direct-feed country), never
    force-assigned from the query country, so global news is not mislabeled to a SEA state.
  * Articles are deduplicated globally by normalized URL hash; materials by DOI/URL id.
  * Any single channel/source failure is recorded and skipped; the run still succeeds
    as long as at least one channel scanned items.

Run:
  python monitor.py                      # last 3 days, all channels
  python monitor.py --days 7             # workflow default
  python monitor.py --dry-run             # scan/score without writing
  python monitor.py --no-papers --no-gdelt
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, sqlite3, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit, parse_qsl, urlencode
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import xml.etree.ElementTree as ET
from dateutil import parser as dateparser

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get('MONITOR_DB', ROOT / 'data' / 'monitor.sqlite3'))

COUNTRIES = {
    '泰国': {'en': 'Thailand', 'native': 'ไทย ไรเดอร์ แพลตฟอร์ม แรงงาน',
             'aliases': ['thailand', 'thai', 'bangkok', 'ประเทศไทย', 'ไทย', 'chiang mai', 'phuket',
                         'nonthaburi', 'pattaya', 'hat yai', 'khon kaen', 'chiang rai', 'nakhon ratchasima']},
    '越南': {'en': 'Vietnam', 'native': 'Việt Nam tài xế công nghệ giao hàng lao động',
             'aliases': ['vietnam', 'viet nam', 'hanoi', 'ho chi minh', 'saigon', 'việt nam', 'vietnamese',
                         'da nang', 'hai phong', 'can tho', 'nha trang', 'binh duong', 'dong nai']},
    '菲律宾': {'en': 'Philippines', 'native': 'Pilipinas delivery rider manggagawa platform',
               'aliases': ['philippines', 'filipino', 'manila', 'cebu', 'davao', 'pilipinas', 'philippine',
                           'quezon city', 'caloocan', 'makati', 'pasig', 'cavite', 'bulacan', 'pampanga']},
    '柬埔寨': {'en': 'Cambodia', 'native': 'កម្ពុជា អ្នកដឹកជញ្ជូន កម្មករ',
               'aliases': ['cambodia', 'khmer', 'phnom penh', 'kampuchea', 'កម្ពុជា', 'cambodian',
                           'siem reap', 'sihanoukville', 'battambang', 'kampong cham']},
    '老挝': {'en': 'Laos', 'native': 'ລາວ ຄົນຂັບ ສົ່ງອາຫານ',
             'aliases': ['laos', 'lao pdr', 'lao', 'vientiane', 'ລາວ', 'laotian',
                         'luang prabang', 'champasak', 'savannakhet']},
    '缅甸': {'en': 'Myanmar', 'native': 'မြန်မာ delivery rider အလုပ်သမား',
             'aliases': ['myanmar', 'burma', 'yangon', 'rangoon', 'မြန်မာ', 'burmese',
                         'mandalay', 'naypyidaw', 'nay pyi taw', 'taunggyi']},
}
COUNTRY_ORDER = list(COUNTRIES.keys())
# Host suffix / known media host -> country (used for direct feeds and source domains).
HOST_COUNTRY = {
    '.th': '泰国', '.vn': '越南', '.ph': '菲律宾', '.kh': '柬埔寨', '.la': '老挝', '.mm': '缅甸',
    'bangkokpost.com': '泰国', 'khaosodenglish.com': '泰国', 'nationthailand.com': '泰国',
    'e.vnexpress.net': '越南', 'vietnamnews.vn': '越南', 'tuoitrenews.vn': '越南',
    'rappler.com': '菲律宾', 'inquirer.net': '菲律宾', 'philstar.com': '菲律宾', 'manilatimes.net': '菲律宾',
    'bworldonline.com': '菲律宾',
    'cambodiadaily.com': '柬埔寨', 'khmertimeskh.com': '柬埔寨', 'phnompenhpost.com': '柬埔寨',
    'kpl.gov.la': '老挝', 'vientianetimes.org.la': '老挝',
    'irrawaddy.com': '缅甸', 'elevenmyanmar.com': '缅甸', 'mmtimes.com': '缅甸', 'mizzima.com': '缅甸',
    'asean.org': '区域', 'ilo.org': '区域', 'worldbank.org': '区域', 'adb.org': '区域',
}

ISSUES = {
    '市场结构与平台发展': ['market share', 'market concentration', 'competition', 'food delivery market',
        'ride-hailing market', 'platform exit', 'platform entry', 'market expansion', 'platform economy',
        'gmv', 'digital economy', 'delivery platform', 'การแข่งขัน', 'thị trường giao đồ ăn', 'nền tảng số',
        '平台经济', '市场份额', '外卖市场', '网约车市场'],
    '劳动身份与立法': ['employment status', 'employee status', 'employment relationship', 'independent contractor',
        'labour law', 'labor law', 'labor advisory', 'rider bill', 'rider law', 'gig worker law', 'platform worker law',
        'legislation', 'กฎหมายแรงงาน', 'luật lao động', 'batas paggawa', '劳动关系', '骑手立法', '劳动法', '用工身份'],
    '算法管理与利益分配': ['algorithm', 'account deactivation', 'rating system', 'app ban', 'platform rules',
        'dispatch', 'automated decision', 'algorithmic', 'delivery fee', 'commission', 'pay cut', 'thuật toán',
        'ค่าจ้าง', '算法', '抽成', '派单', '封号', '佣金', '降薪'],
    '社保与职业安全': ['social security', 'insurance', 'occupational', 'injury', 'heat stress', 'road safety',
        'accident', 'health coverage', 'social protection', 'social insurance', 'bảo hiểm', 'ประกันสังคม',
        '社保', '工伤保险', '职业安全', '高温', '交通事故', '保险'],
    '集体协商与争议': ['strike', 'protest', 'union', 'collective bargaining', 'rider demonstration', 'labor dispute',
        'labour dispute', 'industrial action', 'đình công', 'ประท้วง', '罢工', '工会', '集体协商', '劳动争议', '抗议'],
}
PLATFORM_TERMS = [
    'rider', 'delivery worker', 'delivery driver', 'food delivery', 'ride-hailing', 'ride hailing',
    'motorcycle taxi', 'gig worker', 'gig economy', 'platform worker', 'platform labour', 'platform labor',
    'platform economy', 'digital labour platform', 'digital labor platform', 'grab driver', 'grab rider',
    'foodpanda rider', 'app-based driver', 'courier', 'delivery app', 'e-hailing', 'on-demand worker',
    'platform-based worker', 'tài xế công nghệ', 'giao hàng', 'ไรเดอร์', 'คนขับ', 'manggagawa',
    'អ្នកដឹកជញ្ជូន', 'ຄົນຂັບ', 'အလုပ်သမား', 'แพลตฟอร์ม', 'nền tảng', 'paggawa', 'អ្នកបើកបរ', 'ແຮງງານ',
    'ပို့ဆောင်ရေး', 'delivery rider', '外卖骑手', '网约车司机', '骑手', '外卖员', '平台用工', '零工', '配送员',
    'delivery service', 'delivery services', 'delivery sector', 'delivery platform',
    'delivery network', 'delivery fleet', 'delivery startup', 'last-mile', 'last mile', 'on-demand',
    'on demand', 'parcel delivery', 'express delivery', 'mobility platform', 'ride-hailing service',
    'taxi app', 'food delivery app', 'gig platform', 'gig driver', '配送', '外卖', '网约车', '平台经济',
]
LABOR_TERMS = [
    'labor', 'labour', 'worker', 'wage', 'salary', 'rights', 'law', 'regulat', 'policy', 'insurance',
    'market', 'competition', 'gmv', 'strike', 'union', 'safety', 'protection', 'working conditions',
    'benefit', 'earnings', 'pay', 'dispute', 'employment', 'driver', 'rider', 'social security',
    'social protection', 'occupational', 'injury', 'heat', 'algorithm', 'commission', 'deactivation',
    'contractor', 'collective bargaining', 'ค่าจ้าง', 'แรงงาน', 'luật', 'lao động', 'bảo hiểm',
    'manggagawa', 'កម្មករ', 'အလုပ်သမား', 'bảo hiểm xã hội', 'សិទ្ធិការងារ', 'ປະກັນສັງຄົມ',
    'အလုပ်သမားအခွင့်အရေး', '劳动', '劳工', '劳动者', '工资', '社保', '工会', '罢工', '算法', '抽成',
    '工伤', '职业安全', '集体协商', '就业', '权益', '补贴',
]
USER_AGENT = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
              '(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 '
              'PlatformWorkMonitor/5.3 (academic research; public RSS/API fetcher)')

# Verified direct RSS/Atom feeds (reachable & parsed during development).
# Each entry: (feed_name, feed_url). Country keyed; '区域' applies region-wide.
DIRECT_FEEDS = {
    '区域': [
        ('ASEAN 官方 RSS', 'https://asean.org/feed/'),
        ('CNA 亚洲', 'https://www.channelnewsasia.com/rssfeeds/8395986'),
        ('The Diplomat 东南亚', 'https://thediplomat.com/feed/'),
        ('Rest of World 全球科技', 'https://restofworld.org/feed/'),
        ('SCMP 亚洲', 'https://www.scmp.com/rss/91/feed'),
        ('Al Jazeera 国际', 'https://www.aljazeera.com/xml/rss/all.xml'),
    ],
    '泰国': [
        ('Bangkok Post 商业', 'https://www.bangkokpost.com/rss/data/business.xml'),
        ('Bangkok Post 头条', 'https://www.bangkokpost.com/rss/data/topstories.xml'),
        ('Khaosod English', 'https://www.khaosodenglish.com/feed/'),
    ],
    '越南': [
        ('VnExpress 商业', 'https://e.vnexpress.net/rss/business.rss'),
        ('VnExpress 头条', 'https://e.vnexpress.net/rss/news.rss'),
        ('Tuoi Tre News', 'https://tuoitrenews.vn/rss'),
    ],
    '菲律宾': [
        ('Rappler 商业', 'https://www.rappler.com/business/feed/'),
        ('Rappler 头条', 'https://www.rappler.com/feed/'),
        ('Inquirer 商业', 'https://business.inquirer.net/feed'),
        ('Inquirer 头条', 'https://www.inquirer.net/feed'),
        ('BusinessWorld 商业', 'https://www.bworldonline.com/feed/'),
        ('Philstar 商业', 'https://www.philstar.com/rss/business'),
    ],
    '柬埔寨': [
        ('Cambodia Daily', 'https://www.cambodiadaily.com/feed/'),
        ('Phnom Penh Post', 'https://www.phnompenhpost.com/rss'),
    ],
    '老挝': [],
    '缅甸': [
        ('The Irrawaddy', 'https://www.irrawaddy.com/feed/'),
    ],
}

# Official / authoritative domains for site: targeted Google News queries.
OFFICIAL_DOMAINS = {
    '泰国': ['mol.go.th', 'sso.go.th', 'nhrc.or.th', 'parliament.go.th', 'ratchakitcha.soc.go.th', 'prd.go.th'],
    '越南': ['vss.gov.vn', 'vbpl.vn', 'baochinhphu.vn', 'molisa.gov.vn', 'quochoi.vn', 'news.gov.vn'],
    '菲律宾': ['dole.gov.ph', 'oshc.dole.gov.ph', 'sss.gov.ph', 'ltfrb.gov.ph', 'dotr.gov.ph', 'philhealth.gov.ph'],
    '柬埔寨': ['mlvt.gov.kh', 'nssf.gov.kh', 'cdc.gov.kh', 'khmertimeskh.com'],
    '老挝': ['molsw.gov.la', 'lsso.gov.la', 'kpl.gov.la', 'na.gov.la'],
    '缅甸': ['mol.gov.mm', 'bnionline.net', 'mna.gov.mm', 'mswrr.gov.mm', 'elevenmyanmar.com'],
}
NATIVE_QUERY = {
    '泰国': 'ไรเดอร์ แพลตฟอร์ม แรงงาน ค่าจ้าง ประกันสังคม',
    '越南': 'tài xế công nghệ giao hàng nền tảng lao động bảo hiểm xã hội',
    '菲律宾': 'manggagawa delivery rider plataporma sahod karapatan paggawa',
    '柬埔寨': 'កម្មករ អ្នកដឹកជញ្ជូន វេទិកាឌីជីថល សិទ្ធិការងារ',
    '老挝': 'ຄົນຂັບ ສົ່ງອາຫານ ແຮງງານ ປະກັນສັງຄົມ',
    '缅甸': 'အလုပ်သမား ပို့ဆောင်ရေး delivery rider လူမှုဖူလုံရေး',
}

# --------------------------------------------------------------------------- #
# DB
# --------------------------------------------------------------------------- #
def connect(db=DB):
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    con.executescript('''
      CREATE TABLE IF NOT EXISTS articles (
       id TEXT PRIMARY KEY, country TEXT NOT NULL, title TEXT NOT NULL, title_zh TEXT, url TEXT NOT NULL,
       source TEXT, published_utc TEXT, discovered_utc TEXT NOT NULL, summary TEXT, summary_zh TEXT,
       topic TEXT, relevance INTEGER NOT NULL, status TEXT NOT NULL DEFAULT '自动发现',
       source_type TEXT NOT NULL DEFAULT '新闻/检索发现', query TEXT);
      CREATE INDEX IF NOT EXISTS ix_articles_date ON articles(published_utc);
      CREATE INDEX IF NOT EXISTS ix_articles_country ON articles(country);
    ''')
    _art_cols={r[1] for r in con.execute("PRAGMA table_info(articles)")}
    for _col in ("title_zh", "summary_zh"):
        if _col not in _art_cols:
            con.execute(f"ALTER TABLE articles ADD COLUMN {_col} TEXT")
    con.executescript('''
      CREATE TABLE IF NOT EXISTS runs (
       id INTEGER PRIMARY KEY AUTOINCREMENT, started_utc TEXT, finished_utc TEXT,
       sources_checked INTEGER, items_scanned INTEGER, items_accepted INTEGER,
       items_inserted INTEGER, errors TEXT);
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
      CREATE TABLE IF NOT EXISTS events (
       id TEXT PRIMARY KEY, event_date TEXT NOT NULL, country TEXT NOT NULL, title TEXT NOT NULL,
       topic TEXT NOT NULL, kind TEXT NOT NULL, summary TEXT NOT NULL, source TEXT NOT NULL,
       url TEXT, status TEXT NOT NULL, notes TEXT NOT NULL);
    ''')
    return con

# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def normalize_url(url):
    try:
        p = urlsplit(url)
        params = [(k, v) for k, v in parse_qsl(p.query) if not k.startswith('utm_') and k not in ('fbclid', 'gclid')]
        return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path.rstrip('/'), urlencode(params), ''))
    except Exception:
        return url

def host_of(url):
    try:
        return urlsplit(url).netloc.lower().replace('www.', '')
    except Exception:
        return ''

def resolve_country(text, host, feed_country=None):
    """Content/host-based country resolution. feed_country only for trusted direct feeds."""
    h = (host or '').lower()
    for suffix, c in HOST_COUNTRY.items():
        if h.endswith(suffix) or h == suffix.lstrip('.'):
            return c
    low = (text or '').lower()
    best, best_n = None, 0
    for c, info in COUNTRIES.items():
        n = sum(low.count(a.lower()) for a in info['aliases'])
        if n > best_n:
            best, best_n = c, n
    if best:
        return best
    return feed_country or '区域'

def classify(title, summary, host='', feed_country=None):
    """Return (topic, relevance 1-3, country). relevance 0 means reject."""
    text = (title + ' ' + summary).lower()
    p_hits = [t for t in PLATFORM_TERMS if t in text]
    if not p_hits:
        return None, 0, '区域'
    # Reject pure crime / traffic-incident stories that merely mention a rider,
    # unless they carry labour-governance, safety or platform-economy signals.
    crime_terms = ['assault', 'attacked', 'attack', 'killed', 'murder', 'murdered', 'executed', 'arrested',
        'charged', 'charge with', 'convicted', 'sentenced', 'jailed', 'prison', 'stabbed', 'shot',
        'shooting', 'brawl', 'boxer', 'robbery', 'robber', 'mugging', 'rape', 'violence', 'beaten',
        'knife', 'gunshot', 'homicide', 'manslaughter', 'slain', 'death', 'dies', 'dead', 'fatal',
        'crash', 'collision', 'ran over', 'hit by', 'kidnapped', 'body found', 'suspect', 'police said',
        'police arrested', 'shabu', 'drug', 'drugs', 'narcotic', 'smuggl', 'contraband', 'seized',
        'peddler', 'drug bust', 'meth', 'cocaine', 'heroin', 'marijuana', 'drug trafficking', 'fraud',
        'scam', 'theft', 'stolen', '袭击', '殴打', '杀死', '遇害', '被捕', '持刀', '枪击', '斗殴',
        '凶杀', '强奸', '抢劫', '暴力', '撞死', '身亡', '命案', '刑拘', '起诉', '毒品', '贩毒',
        '吸毒', '诈骗', '盗窃', '失窃']
    gov_terms = ['labor law', 'labour law', 'employment law', 'rider law', 'gig worker law',
        'platform worker law', 'legislation', 'regulation', 'regulat', 'policy', 'ministry', 'government',
        'parliament', 'bill', 'decree', 'license', 'licence', 'permit', 'labor court', 'labour court',
        'industrial tribunal', 'employment tribunal', 'court rules', 'supreme court', 'constitutional court',
        'unfair dismissal', 'wrongful dismissal', 'labor dispute', 'labour dispute', 'rights', 'union',
        'strike', 'collective bargaining', 'collective agreement', 'wage', 'salary', 'minimum wage',
        'minimum pay', 'living wage', 'commission', 'delivery fee', 'fare', 'insurance', 'social security',
        'social protection', 'benefit', 'pension', 'injury', 'occupational', 'road safety', 'algorithm',
        'deactivation', 'account ban', 'rating', 'dispatch', 'gig economy', 'platform economy',
        'delivery platform', 'ride-hailing market', 'market share', 'competition', 'grab', 'shopee',
        'foodpanda', 'line man', 'grabfood', 'gojek', 'employment status', 'independent contractor',
        'protest', 'demonstration', 'rally', '劳动法', '工会', '罢工', '社保', '工资', '抽成', '算法',
        '封号', '派单', '骑手立法', '劳动关系', '权益', '补贴', '保险', '职业安全', '集体协商',
        '劳动争议', '抗议', '政策', '监管', '牌照', '法规', '法案', '平台经济', '市场份额',
        '外卖市场', '网约车市场', 'ค่าจ้าง', 'กฎหมาย', 'ประกันสังคม', 'ประท้วง', 'bảo hiểm',
        'luật lao động', 'đình công', 'sahod', 'karapatan']
    if any(t in text for t in crime_terms) and not any(t in text for t in gov_terms):
        return None, 0, '区域'
    l_hits = [t for t in LABOR_TERMS if t in text]
    country = resolve_country(text, host, feed_country)
    strong_platform = any(t in text for t in
                          ['rider', 'gig', 'food delivery', 'delivery rider', 'delivery driver',
                           'delivery app', 'delivery service', 'delivery platform', 'ride-hailing',
                           'ride hailing', 'platform worker', 'courier', 'on-demand', 'e-hailing',
                           'motorcycle taxi', '骑手', '外卖', '网约车', '零工', '配送员', '配送'])
    if l_hits:
        rel = 3
    elif country != '区域' and strong_platform:
        rel = 2
    elif strong_platform and any(t in text for t in ['platform', '平台', 'app', 'grab', 'shopee', 'foodpanda', 'gojek']):
        rel = 2
    else:
        return None, 0, country
    # Unattributed / region-wide items must carry a clear platform-labour signal;
    # country-local feeds stay broad to capture national platform news.
    if country == '区域':
        regional_ok = any(t in text for t in ['rider', 'gig', 'ride-hailing', 'ride hailing',
            'platform worker', 'food delivery', 'delivery rider', 'delivery driver', 'delivery app',
            'e-hailing', 'motorcycle taxi', 'courier', 'grab', 'shopee', 'foodpanda', 'gojek',
            'gig economy', 'platform economy', 'delivery platform', 'labor', 'labour', 'worker',
            'wage', 'union', 'insurance', 'algorithm', 'commission', 'social security', 'strike',
            'regulation', '骑手', '外卖', '网约车', '零工', '平台', '配送员', '工会', '社保', '工资'])
        if not regional_ok:
            return None, 0, '区域'
    scored = {name: sum(1 for t in terms if t in text) for name, terms in ISSUES.items()}
    topic = max(scored, key=scored.get) if any(scored.values()) else '其他平台劳动'
    return topic, rel, country

def date_iso(entry):
    for val in (entry.get('published'), entry.get('updated')):
        if val:
            try:
                d = dateparser.parse(val)
                if not d.tzinfo:
                    d = d.replace(tzinfo=timezone.utc)
                return d.astimezone(timezone.utc).isoformat(timespec='seconds')
            except (ValueError, TypeError, OverflowError):
                pass
    return None

def parse_rss(xml_bytes):
    root = ET.fromstring(xml_bytes)
    entries = []
    for node in root.findall('.//channel/item'):
        def field(tag):
            el = node.find(tag)
            return ''.join(el.itertext()).strip() if el is not None else ''
        source = node.find('source')
        entries.append({'title': field('title'), 'summary': field('description'),
                        'published': field('pubDate'), 'link': field('link'),
                        'source': {'title': ''.join(source.itertext()).strip() if source is not None else ''}})
    return entries

def parse_atom(xml_bytes):
    root = ET.fromstring(xml_bytes)
    ns = {'a': 'http://www.w3.org/2005/Atom'}
    entries = []
    for node in root.findall('a:entry', ns):
        def atext(name):
            el = node.find('a:' + name, ns)
            return ''.join(el.itertext()).strip() if el is not None else ''
        link = ''
        for le in node.findall('a:link', ns):
            if le.get('href') and le.get('rel') in (None, 'alternate'):
                link = le.get('href'); break
        author = node.find('a:author/a:name', ns)
        entries.append({'title': atext('title'), 'summary': atext('summary') or atext('content'),
                        'published': atext('published') or atext('updated'), 'link': link,
                        'source': {'title': author.text.strip() if author is not None and author.text else ''}})
    return entries

def parse_feed(xml_bytes):
    head = xml_bytes[:400].lstrip().lower()
    if b'<feed' in head or b'xmlns="http://www.w3.org/2005/atom"' in head:
        try:
            return parse_atom(xml_bytes)
        except ET.ParseError:
            pass
    return parse_rss(xml_bytes)

def registry_domains(con, country):
    domains = set(OFFICIAL_DOMAINS.get(country, []))
    try:
        rows = con.execute(
            "SELECT url,source_type FROM source_registry WHERE active=1 AND country IN (?, '区域')",
            (country,)).fetchall()
    except sqlite3.OperationalError:
        return sorted(domains)
    for r in rows:
        if '用户资料表来源候选' in (r['source_type'] or ''):
            continue
        h = host_of(r['url'])
        if h:
            domains.add(h)
    return sorted(domains)

def gnews_queries(country, days, domains=None):
    en = COUNTRIES[country]['en']
    native = COUNTRIES[country]['native']
    win = 'when:90d'  # wide GNews window; local cutoff + global URL dedup handle daily increments
    platform = ('"delivery rider" OR "delivery driver" OR "ride-hailing driver" OR "ride hailing" OR '
                '"gig worker" OR "platform worker" OR "food delivery" OR "motorcycle taxi" OR "gig economy" OR '
                '"delivery app" OR "e-hailing" OR courier')
    qs = [
        # Wide recall: country + platform terms only; classify() does relevance filtering.
        f'({en}) ({platform}) {win}',
        # Precise labour-governance query.
        f'({en}) ({platform}) (labor OR labour OR wage OR insurance OR law OR strike OR union OR algorithm OR safety OR social security OR regulation) {win}',
        # Native-language recall.
        f'({native}) ({en}) (rider OR platform OR worker OR labor OR policy OR insurance OR delivery) {win}',
    ]
    if domains:
        dq = ' OR '.join('site:' + d for d in domains[:8])
        qs.append(f'({dq}) ({en}) ({platform}) {win}')
    return qs

def gnews_url(query):
    return 'https://news.google.com/rss/search?q=' + quote(query) + '&hl=en-US&gl=US&ceid=US:en'

def _make_session():
    s = requests.Session()
    retry = Retry(total=3, connect=3, read=3, backoff_factor=0.8,
                  status_forcelist=(429, 500, 502, 503, 504), allowed_methods=frozenset(['GET']))
    s.mount('https://', HTTPAdapter(max_retries=retry))
    s.mount('http://', HTTPAdapter(max_retries=retry))
    s.headers.update({'User-Agent': USER_AGENT,
                     'Accept': 'application/rss+xml, application/atom+xml, application/xml, text/xml;q=0.9, */*;q=0.8'})
    return s

def _clean(text, limit=2500):
    return re.sub(r'<[^>]+>', ' ', text or '').strip()[:limit]

_TRANS_CACHE = {}
_CJK_RE = re.compile(r'[\u4e00-\u9fff]')

def translate_zh(text, max_len=480):
    """容错英译中：Google gtx 优先、MyMemory 兜底。任何异常/超时/解析失败都返回 None，
    调用方保留原文即可，绝不影响采集主流程；已是中文或无实质内容时跳过。结果进程内缓存。"""
    if not text:
        return None
    t = _clean(text, max_len)
    if len(t) < 2 or _CJK_RE.search(t):
        return None
    if t in _TRANS_CACHE:
        return _TRANS_CACHE[t]
    headers = {'User-Agent': USER_AGENT, 'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8'}
    out = None
    try:
        r = requests.get('https://translate.googleapis.com/translate_a/single',
                         params={'client': 'gtx', 'sl': 'auto', 'tl': 'zh-CN', 'dt': 't', 'q': t},
                         headers=headers, timeout=(4, 7))
        if r.status_code == 200:
            segs = (r.json() or [None])[0] or []
            cand = ''.join(seg[0] for seg in segs if seg and seg[0])
            if cand and _CJK_RE.search(cand):
                out = cand.strip()
    except Exception:
        out = None
    if not out:
        try:
            r = requests.get('https://api.mymemory.translated.net/get',
                             params={'q': t, 'langpair': 'en|zh-CN'},
                             headers=headers, timeout=(4, 8))
            if r.status_code == 200:
                cand = ((r.json() or {}).get('responseData') or {}).get('translatedText')
                if cand and _CJK_RE.search(cand):
                    out = cand.strip()
        except Exception:
            out = None
    _TRANS_CACHE[t] = out
    return out

# --------------------------------------------------------------------------- #
# Ingestion
# --------------------------------------------------------------------------- #
def ingest_article(con, item, started, cutoff, channel, source_type, qlabel, counts, dry_run, feed_country=None):
    counts['items_scanned'] += 1
    title = _clean(item.get('title', ''), 400)
    summary = _clean(item.get('summary', ''))
    published = date_iso(item)
    if not published or datetime.fromisoformat(published) < cutoff:
        return False
    url = normalize_url(item.get('link', ''))
    if not url or not title:
        return False
    src = item.get('source', {}).get('title', '') if hasattr(item.get('source', {}), 'get') else ''
    if not src:
        src = host_of(url)
    topic, rel, country = classify(title, summary, host_of(url), feed_country)
    if rel == 0:
        return False
    counts['items_accepted'] += 1
    uid = hashlib.sha256(url.encode()).hexdigest()[:24]
    if not dry_run:
        title_zh = translate_zh(title)
        summary_zh = translate_zh(summary) if summary else None
        cur = con.execute('''INSERT OR IGNORE INTO articles
          (id,country,title,title_zh,url,source,published_utc,discovered_utc,summary,summary_zh,topic,relevance,status,source_type,query)
          VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
          (uid, country, title, title_zh, url, src, published, started, summary, summary_zh, topic, rel,
           '自动发现', source_type, qlabel))
        counts['items_inserted'] += max(cur.rowcount, 0)
    return True

def ingest_material(con, mid, country, title, original, mtype, topic, pub_date, publisher, url, summary,
                    counts, dry_run):
    if not title or not url:
        return
    counts['items_scanned'] += 1
    if not dry_run:
        cur = con.execute('''INSERT OR IGNORE INTO materials
          (material_id,country,title_zh,title_original,material_type,topic,published_date,publisher,url,
           summary,verification_status,evidence_level,added_utc)
          VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
          (mid, country, title, original or title, mtype, topic, pub_date, publisher or '未知来源', url,
           summary or '', '自动采集', '自动', datetime.now(timezone.utc).isoformat(timespec='seconds')))
        counts['items_inserted'] += max(cur.rowcount, 0)
    else:
        counts['items_inserted'] += 1

# --------------------------------------------------------------------------- #
# Channels
# --------------------------------------------------------------------------- #
def channel_gnews(con, s, country, days, started, cutoff, counts, channels, errors, dry_run):
    name = f'GNews/{country}'
    st = {'scanned': 0, 'accepted': 0, 'inserted': 0}
    try:
        domains = registry_domains(con, country)
        for q in gnews_queries(country, days, domains):
            counts['sources_checked'] += 1
            try:
                r = s.get(gnews_url(q), timeout=(10, 25))
                r.raise_for_status()
                entries = parse_rss(r.content)
                before = counts['items_scanned']
                for it in entries:
                    if ingest_article(con, it, started, cutoff, 'gnews', 'GNews新闻', q[:180], counts, dry_run):
                        pass
                st['scanned'] += counts['items_scanned'] - before
                con.commit()
            except Exception as ex:
                errors.append(f'{name}: {str(ex)[:200]}')
            time.sleep(0.3)
        st['accepted'] = counts['items_accepted']
        st['inserted'] = counts['items_inserted']
    finally:
        channels[name] = st

def channel_gdelt(con, s, country, days, started, cutoff, counts, channels, errors, dry_run):
    name = f'GDELT/{country}'
    st = {'scanned': 0, 'accepted': 0, 'inserted': 0}
    try:
        en = COUNTRIES[country]['en']
        native = COUNTRIES[country]['native'].split()[0]
        q = (f'(rider OR gig OR "delivery worker" OR "ride-hailing" OR "platform worker" OR "food delivery") '
             f'AND (labor OR worker OR wage OR strike OR insurance OR law OR union OR safety) '
             f'AND ({en} OR {native})')
        url = ('https://api.gdeltproject.org/api/v2/doc/doc?query=' + quote(q) +
               '&mode=artlist&maxrecords=40&format=json&sort=datedesc&timespan=90d')
        counts['sources_checked'] += 1
        r = s.get(url, timeout=(10, 25))
        r.raise_for_status()
        data = r.json()
        before = counts['items_scanned']
        for a in data.get('articles', []):
            seendate = a.get('seendate', '')
            pub = None
            if seendate:
                try:
                    pub = datetime.strptime(seendate, '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc).isoformat(timespec='seconds')
                except ValueError:
                    pub = None
            item = {'title': a.get('title', ''), 'summary': a.get('title', ''), 'link': a.get('url', ''),
                    'published': pub, 'source': {'title': a.get('domain', '')}}
            if ingest_article(con, item, started, cutoff, 'gdelt', 'GDELT新闻', f'gdelt:{country}', counts, dry_run):
                pass
        st['scanned'] = counts['items_scanned'] - before
        con.commit()
    except Exception as ex:
        errors.append(f'{name}: {str(ex)[:200]}')
    finally:
        channels[name] = st

def channel_direct_feeds(con, s, started, cutoff, counts, channels, errors, dry_run, countries=None):
    for country, feeds in DIRECT_FEEDS.items():
        if countries and country != '区域' and country not in countries:
            continue
        for feed_name, feed_url in feeds:
            name = f'RSS/{country}/{feed_name}'
            st = {'scanned': 0, 'accepted': 0, 'inserted': 0}
            try:
                counts['sources_checked'] += 1
                r = s.get(feed_url, timeout=(10, 25))
                r.raise_for_status()
                entries = parse_feed(r.content)
                before = counts['items_scanned']
                for it in entries:
                    ingest_article(con, it, started, cutoff, 'rss', 'RSS直连', f'direct:{feed_name}',
                                   counts, dry_run, feed_country=country)
                st['scanned'] = counts['items_scanned'] - before
                con.commit()
            except Exception as ex:
                errors.append(f'{name}: {str(ex)[:180]}')
            finally:
                channels[name] = st
            time.sleep(0.3)

def channel_crossref(con, s, days, started, counts, channels, errors, dry_run, countries=None):
    name = 'Crossref论文'
    st = {'scanned': 0, 'accepted': 0, 'inserted': 0}
    try:
        since = (datetime.now(timezone.utc) - timedelta(days=max(days, 90))).date().isoformat()
        seen = set()
        for country in (countries or COUNTRY_ORDER):
            en = COUNTRIES[country]['en']
            native = COUNTRIES[country]['native'].split()[0]
            q = (f'({en} OR {native}) AND (gig OR rider OR "platform worker" OR "delivery worker" '
                 f'OR "ride-hailing" OR "food delivery") AND (labor OR worker OR insurance OR law OR safety OR wage)')
            url = ('https://api.crossref.org/works?query=' + quote(q) +
                   f'&filter=from-pub-date:{since}&rows=20'
                   '&select=DOI,title,author,published,issued,container-title,publisher,URL,abstract'
                   '&mailto=monitor@platform-work.local')
            counts['sources_checked'] += 1
            r = s.get(url, timeout=(12, 30))
            r.raise_for_status()
            items = r.json().get('message', {}).get('items', [])
            for it in items:
                doi = (it.get('DOI') or '').strip()
                if not doi or doi in seen:
                    continue
                seen.add(doi)
                title = ' '.join(it.get('title', [])).strip()
                if not title:
                    continue
                abstract = _clean(it.get('abstract', ''), 1800)
                topic, rel, cc = classify(title, abstract, 'doi.org', None)
                if rel == 0:
                    continue
                country_use = cc if cc != '区域' else country
                date_parts = (it.get('published') or it.get('issued') or {}).get('date-parts', [[]])[0]
                pub_date = '-'.join(str(x) for x in date_parts) if date_parts else ''
                publisher = it.get('container-title', [''])[0] or it.get('publisher', '')
                url = it.get('URL') or f'https://doi.org/{doi}'
                mid = 'cr-' + hashlib.sha256(doi.encode()).hexdigest()[:20]
                before = counts['items_inserted']
                ingest_material(con, mid, country_use, title, title, '学术论文', topic, pub_date,
                                publisher, url, abstract, counts, dry_run)
                st['inserted'] += counts['items_inserted'] - before
            time.sleep(0.2)
        con.commit()
    except Exception as ex:
        errors.append(f'{name}: {str(ex)[:200]}')
    finally:
        channels[name] = st

def channel_arxiv(con, s, started, counts, channels, errors, dry_run):
    name = 'arXiv预印本'
    st = {'scanned': 0, 'accepted': 0, 'inserted': 0}
    try:
        q = 'all:"gig worker" OR all:"platform labor" OR all:"delivery rider" OR all:"ride-hailing driver"'
        url = ('https://export.arxiv.org/api/query?search_query=' + quote(q) +
               '&start=0&max_results=20&sortBy=submittedDate&sortOrder=descending')
        counts['sources_checked'] += 1
        r = s.get(url, timeout=(12, 30))
        r.raise_for_status()
        entries = parse_atom(r.content)
        for it in entries:
            title = _clean(it.get('title', ''), 400)
            summary = _clean(it.get('summary', ''), 1800)
            link = it.get('link', '')
            if not title or not link:
                continue
            topic, rel, country = classify(title, summary, host_of(link), None)
            if rel == 0:
                continue
            pub = (it.get('published') or '')[:10]
            mid = 'ax-' + hashlib.sha256(link.encode()).hexdigest()[:20]
            before = counts['items_inserted']
            ingest_material(con, mid, country, title, title, '预印本', topic, pub, 'arXiv', link,
                            summary, counts, dry_run)
            st['inserted'] += counts['items_inserted'] - before
        con.commit()
    except Exception as ex:
        errors.append(f'{name}: {str(ex)[:200]}')
    finally:
        channels[name] = st

# --------------------------------------------------------------------------- #
# Orchestration
# --------------------------------------------------------------------------- #
def collect(days=3, request_timeout=(10, 25), sleep_seconds=.3, dry_run=False,
            use_direct=True, use_papers=True, use_gdelt=True, countries=None):
    con = connect()
    started = datetime.now(timezone.utc).isoformat(timespec='seconds')
    counts = {'sources_checked': 0, 'items_scanned': 0, 'items_accepted': 0, 'items_inserted': 0}
    channels, errors = {}, []
    # News channels use a wide 90-day window: GNews/GDELT time filters are unreliable
    # under complex queries, and daily runs dedup by global URL, so a wider window
    # backfills missed items without duplicating them. Research channels use `days`.
    news_days = max(days, 90)
    cutoff = datetime.now(timezone.utc) - timedelta(days=news_days)
    s = _make_session()
    targets = countries or COUNTRY_ORDER

    # News channels
    for country in targets:
        channel_gnews(con, s, country, days, started, cutoff, counts, channels, errors, dry_run)
        if use_gdelt:
            channel_gdelt(con, s, country, days, started, cutoff, counts, channels, errors, dry_run)
    if use_direct:
        channel_direct_feeds(con, s, started, cutoff, counts, channels, errors, dry_run, countries)

    # Research channels
    if use_papers:
        channel_crossref(con, s, days, started, counts, channels, errors, dry_run, countries)
        channel_arxiv(con, s, started, counts, channels, errors, dry_run)

    finished = datetime.now(timezone.utc).isoformat(timespec='seconds')
    detail = {'channels': channels, 'errors': errors}
    con.execute('''INSERT INTO runs(started_utc,finished_utc,sources_checked,items_scanned,items_accepted,items_inserted,errors)
                   VALUES (?,?,?,?,?,?,?)''',
                (started, finished, counts['sources_checked'], counts['items_scanned'],
                 counts['items_accepted'], counts['items_inserted'], json.dumps(detail, ensure_ascii=False)))
    con.commit()
    con.close()
    output = {**counts, 'started_utc': started, 'finished_utc': finished,
              'channels': channels, 'errors': errors}
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return output

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--days', type=int, default=3)
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--no-direct', action='store_true')
    p.add_argument('--no-papers', action='store_true')
    p.add_argument('--no-gdelt', action='store_true')
    p.add_argument('--countries', default='', help='comma-separated country names, e.g. 泰国,越南')
    args = p.parse_args()
    targets = [c for c in args.countries.split(',') if c.strip()] or None
    result = collect(days=args.days, dry_run=args.dry_run, use_direct=not args.no_direct,
                      use_papers=not args.no_papers, use_gdelt=not args.no_gdelt, countries=targets)
    if result['items_scanned'] == 0 and result['sources_checked'] > 0 and result['errors']:
        sys.exit(2)
