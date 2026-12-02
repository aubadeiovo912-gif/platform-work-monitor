"""Six-country platform-work news monitor. Public RSS discovery, cautious classification.

Channels:
  1. Google News RSS targeted queries (English / local-language / official-domain).
  2. Direct official / authoritative RSS or Atom feeds listed in DIRECT_FEEDS.
  3. Active sources in source_registry are merged into domain-targeted queries.

All discovered items are stored as '待人工核实' unless a human verifies them.
Run: python monitor.py | python monitor.py --days 7 --dry-run | python monitor.py --no-direct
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
    '泰国': {'en':'Thailand', 'native': 'ไทย ไรเดอร์ แพลตฟอร์ม แรงงาน'},
    '越南': {'en':'Vietnam', 'native':'Việt Nam tài xế công nghệ giao hàng lao động'},
    '菲律宾': {'en':'Philippines', 'native':'Pilipinas delivery rider manggagawa platform'},
    '柬埔寨': {'en':'Cambodia', 'native':'កម្ពុជា អ្នកដឹកជញ្ជូន កម្មករ'},
    '老挝': {'en':'Laos', 'native':'ລາວ ຄົນຂັບ ສົ່ງອາຫານ'},
    '缅甸': {'en':'Myanmar', 'native':'မြန်မာ delivery rider အလုပ်သမား'},
}
ISSUES = {
    '市场结构与平台发展': ['market share','market concentration','platform competition','food delivery market','ride-hailing market','platform exit','platform entry','market expansion','platform economy','gmv','digital economy','delivery platform','การแข่งขัน','thị trường giao đồ ăn','nền tảng số'],
    '劳动身份与立法': ['employment status','employee status','employment relationship','independent contractor','labour law','labor law','labor advisory','rider bill','rider law','gig worker law','platform worker law','legislation','กฎหมายแรงงาน','luật lao động','batas paggawa'],
    '算法管理与利益分配': ['algorithm','account deactivation','rating system','app ban','platform rules','dispatch','automated decision','algorithmic','delivery fee','commission','pay cut','thuật toán','ค่าจ้าง'],
    '社保与职业安全': ['social security','insurance','occupational','injury','heat stress','road safety','accident','health coverage','social protection','social insurance','bảo hiểm','ประกันสังคม'],
    '集体协商与争议': ['strike','protest','union','collective bargaining','rider demonstration','labor dispute','labour dispute','industrial action','đình công','ประท้วง'],
}
PLATFORM_TERMS = ['rider','delivery worker','delivery driver','food delivery','ride-hailing','ride hailing',
                  'motorcycle taxi','gig worker','gig economy','platform worker','platform labour','platform economy','digital labour platform',
                  'platform labor','grab driver','grab rider','foodpanda rider','app-based driver',
                  'tài xế công nghệ','giao hàng','ไรเดอร์','คนขับ','manggagawa','delivery rider',
                  'អ្នកដឹកជញ្ជូន','ຄົນຂັບ','အလုပ်သမား','ไรเดอร์','แพลตฟอร์ม','tài xế công nghệ','nền tảng','manggagawa','paggawa','អ្នកបើកបរ','ແຮງງານ','ပို့ဆောင်ရေး','အလုပ်သမားအခွင့်အရေး']
GOVERNANCE_TERMS = ['labor','labour','worker','wage','salary','rights','law','regulat','policy','insurance','market','competition','gmv','platform economy',
                    'strike','union','safety','protection','working conditions','benefit','earnings','pay',
                    'dispute','employment','driver','rider','ค่าจ้าง','แรงงาน','luật','lao động','bảo hiểm',
                    'manggagawa','កម្មករ','အလုပ်သမား','แรงงาน','แพลตฟอร์ม','lao động','bảo hiểm xã hội','សិទ្ធិការងារ','ປະກັນສັງຄົມ','အလုပ်သမားအခွင့်အရေး']
USER_AGENT = 'PlatformWorkPolicyMonitor/0.2 (academic research; RSS fetcher)'

# Verified direct feeds (RSS/Atom). Only add URLs that were actually reachable and parsed.
DIRECT_FEEDS = {
    '区域': [],
    '泰国': [],
    '越南': [],
    '菲律宾': [
        ('DOLE 菲律宾劳工部官方RSS', 'https://dole.gov.ph/feed/'),
    ],
    '柬埔寨': [],
    '老挝': [],
    '缅甸': [],
}

# Official / authoritative domains used for site: targeted Google News queries.
# source_registry (active, non-candidate rows) is merged automatically at runtime.
OFFICIAL_DOMAINS = {
    '泰国': ['mol.go.th','sso.go.th','nhrc.or.th','parliament.go.th','ratchakitcha.soc.go.th','prd.go.th'],
    '越南': ['vss.gov.vn','vbpl.vn','baochinhphu.vn','molisa.gov.vn','quochoi.vn','news.gov.vn'],
    '菲律宾': ['dole.gov.ph','oshc.dole.gov.ph','sss.gov.ph','ltfrb.gov.ph','dotr.gov.ph','philhealth.gov.ph','radyopilipinas.ph'],
    '柬埔寨': ['mlvt.gov.kh','nssf.gov.kh','cdc.gov.kh','khmertimeskh.com'],
    '老挝': ['molsw.gov.la','lsso.gov.la','kpl.gov.la','na.gov.la'],
    '缅甸': ['mol.gov.mm','bnionline.net','mna.gov.mm','mswrr.gov.mm','elevenmyanmar.com'],
}
NATIVE_QUERY = {
    '泰国': 'ไรเดอร์ แพลตฟอร์ม แรงงาน ค่าจ้าง ประกันสังคม',
    '越南': 'tài xế công nghệ giao hàng nền tảng lao động bảo hiểm xã hội',
    '菲律宾': 'manggagawa delivery rider plataporma sahod karapatan paggawa',
    '柬埔寨': 'កម្មករ អ្នកដឹកជញ្ជូន វេទិកាឌីជីថល សិទ្ធិការងារ',
    '老挝': 'ຄົນຂັບ ສົ່ງອາຫານ ແຮງງານ ປະກັນສັງຄົມ',
    '缅甸': 'အလုပ်သမား ပို့ဆောင်ရေး delivery rider လူမှုဖူလုံရေး',
}

def connect(db=DB):
    db.parent.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(db)
    con.row_factory=sqlite3.Row
    con.executescript('''
      CREATE TABLE IF NOT EXISTS articles (
       id TEXT PRIMARY KEY, country TEXT NOT NULL, title TEXT NOT NULL, url TEXT NOT NULL,
       source TEXT, published_utc TEXT, discovered_utc TEXT NOT NULL, summary TEXT,
       topic TEXT, relevance INTEGER NOT NULL, status TEXT NOT NULL DEFAULT '待人工核实',
       source_type TEXT NOT NULL DEFAULT '新闻/检索发现', query TEXT);
      CREATE INDEX IF NOT EXISTS ix_articles_date ON articles(published_utc);
      CREATE INDEX IF NOT EXISTS ix_articles_country ON articles(country);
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

def normalize_url(url):
    try:
        p=urlsplit(url)
        params=[(k,v) for k,v in parse_qsl(p.query) if not k.startswith('utm_') and k not in ('fbclid','gclid')]
        return urlunsplit((p.scheme.lower(),p.netloc.lower(),p.path.rstrip('/'),urlencode(params),''))
    except Exception: return url

def identify(title, summary):
    text=(title+' '+summary).lower()
    if not any(t in text for t in PLATFORM_TERMS): return None,0
    if not any(t in text for t in GOVERNANCE_TERMS): return None,0
    scored={name:sum(1 for t in terms if t in text) for name,terms in ISSUES.items()}
    category=max(scored,key=scored.get)
    score=1+int(scored[category]>0)+int(sum(scored.values())>1)
    return category if scored[category] else '其他平台劳动',score

def date_iso(entry):
    for val in (entry.get('published'),entry.get('updated')):
        if val:
            try:
                d=dateparser.parse(val)
                if not d.tzinfo:d=d.replace(tzinfo=timezone.utc)
                return d.astimezone(timezone.utc).isoformat(timespec='seconds')
            except (ValueError,TypeError,OverflowError):pass
    return None

def parse_rss(xml_bytes):
    """Parse RSS 2.0 Google News feed with stdlib; no heavyweight scraper dependency."""
    root=ET.fromstring(xml_bytes)
    entries=[]
    for node in root.findall('.//channel/item'):
        def field(tag):
            el=node.find(tag)
            return ''.join(el.itertext()).strip() if el is not None else ''
        source=node.find('source')
        entries.append({'title':field('title'),'summary':field('description'),
                        'published':field('pubDate'),'link':field('link'),
                        'source': {'title': ''.join(source.itertext()).strip() if source is not None else ''}})
    return entries

def parse_atom(xml_bytes):
    """Parse Atom feeds (e.g. ILO) with stdlib."""
    root=ET.fromstring(xml_bytes)
    ns={'a':'http://www.w3.org/2005/Atom'}
    entries=[]
    for node in root.findall('a:entry',ns):
        def atext(name):
            el=node.find('a:'+name,ns)
            return ''.join(el.itertext()).strip() if el is not None else ''
        link=''
        for le in node.findall('a:link',ns):
            if le.get('href') and le.get('rel') in (None,'alternate'):
                link=le.get('href'); break
        author=node.find('a:author/a:name',ns)
        entries.append({'title':atext('title'),
                        'summary':atext('summary') or atext('content'),
                        'published':atext('published') or atext('updated'),
                        'link':link,
                        'source':{'title': author.text.strip() if author is not None and author.text else ''}})
    return entries

def parse_feed(xml_bytes):
    """Auto-detect RSS vs Atom."""
    head=xml_bytes[:400].lstrip().lower()
    if b'<feed' in head or b'xmlns="http://www.w3.org/2005/atom"' in head:
        try:
            return parse_atom(xml_bytes)
        except ET.ParseError:
            pass
    return parse_rss(xml_bytes)

def registry_domains(con, country):
    """Merge active, non-candidate registry sources into the site: query domain list."""
    domains=set(OFFICIAL_DOMAINS.get(country,[]))
    try:
        rows=con.execute(
            "SELECT url,source_type FROM source_registry WHERE active=1 AND country IN (?, '区域')",
            (country,)).fetchall()
    except sqlite3.OperationalError:
        return sorted(domains)
    for r in rows:
        if '用户资料表来源候选' in (r['source_type'] or ''):
            continue
        host=urlsplit(r['url']).netloc.lower()
        if host:
            domains.add(host.replace('www.',''))
    return sorted(domains)

def queries(country, domains):
    en=COUNTRIES[country]['en']
    domains_q=' OR '.join('site:'+d for d in domains)
    native=NATIVE_QUERY[country]
    return [
        f'({en}) ("delivery riders" OR "ride-hailing drivers" OR "platform workers" OR "gig workers") (labor OR labour OR wage OR insurance OR law OR strike OR algorithm) when:14d',
        f'({native}) ({en}) (rider OR platform OR labour OR labor OR policy OR worker) when:14d',
        f'({domains_q}) ({en}) (platform worker OR delivery rider OR ride hailing OR labour OR social security OR labor law) when:30d',
    ]

def feed_url(query):
    return 'https://news.google.com/rss/search?q='+quote(query)+'&hl=en-US&gl=US&ceid=US:en'

def _make_session():
    s=requests.Session()
    retry=Retry(total=3, connect=3, read=3, backoff_factor=0.8,
                status_forcelist=(429,500,502,503,504),
                allowed_methods=frozenset(['GET']))
    s.mount('https://',HTTPAdapter(max_retries=retry))
    s.mount('http://',HTTPAdapter(max_retries=retry))
    s.headers.update({'User-Agent':USER_AGENT,'Accept':'application/rss+xml, application/atom+xml, application/xml, text/xml;q=0.9, */*;q=0.8'})
    return s

def _ingest_entries(con, country, entries, started, cutoff, qlabel, source_type, counts, dry_run):
    for item in entries:
        counts['items_scanned']+=1
        title=re.sub(r'<[^>]+>','',item.get('title','')).strip()
        summary=re.sub(r'<[^>]+>',' ',item.get('summary','')).strip()[:2500]
        published=date_iso(item)
        if not published or datetime.fromisoformat(published)<cutoff:
            continue
        topic,relevance=identify(title,summary)
        if not topic:
            continue
        counts['items_accepted']+=1
        url=normalize_url(item.get('link',''))
        if not url:
            continue
        uid=hashlib.sha256((country+'|'+url).encode()).hexdigest()[:24]
        source=item.get('source',{}).get('title','') if hasattr(item.get('source',{}),'get') else ''
        if not source:
            source=urlsplit(url).netloc
        if not dry_run:
            cur=con.execute('''INSERT OR IGNORE INTO articles
              (id,country,title,url,source,published_utc,discovered_utc,summary,topic,relevance,status,source_type,query)
              VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
              (uid,country,title,url,source,published,started,summary,topic,relevance,
               '待人工核实',source_type,qlabel))
            counts['items_inserted']+=max(cur.rowcount,0)

def collect(days=7, request_timeout=(10,25), sleep_seconds=.4, dry_run=False, use_direct=True):
    con=connect()
    started=datetime.now(timezone.utc).isoformat(timespec='seconds')
    counts={'sources_checked':0,'items_scanned':0,'items_accepted':0,'items_inserted':0}
    errors=[]
    cutoff=datetime.now(timezone.utc)-timedelta(days=days)
    s=_make_session()

    for country in COUNTRIES:
      domains=registry_domains(con,country)
      for q in queries(country,domains):
        counts['sources_checked']+=1
        try:
          r=s.get(feed_url(q),timeout=request_timeout)
          r.raise_for_status()
          entries=parse_rss(r.content)
          _ingest_entries(con,country,entries,started,cutoff,q,'RSS新闻发现',counts,dry_run)
          con.commit()
        except Exception as ex:
          errors.append(f'{country}/GNews: {str(ex)[:230]}')
        time.sleep(sleep_seconds)

    if use_direct:
      for country,feeds in DIRECT_FEEDS.items():
        for feed_name,feed in feeds:
          counts['sources_checked']+=1
          try:
            r=s.get(feed,timeout=request_timeout)
            r.raise_for_status()
            entries=parse_feed(r.content)
            _ingest_entries(con,country,entries,started,cutoff,f'direct-feed:{feed_name}','官方/权威RSS直连',counts,dry_run)
            con.commit()
          except Exception as ex:
            errors.append(f'{country}/Feed/{feed_name}: {str(ex)[:200]}')
          time.sleep(sleep_seconds)

    finished=datetime.now(timezone.utc).isoformat(timespec='seconds')
    con.execute('''INSERT INTO runs(started_utc,finished_utc,sources_checked,items_scanned,items_accepted,items_inserted,errors)
               VALUES (?,?,?,?,?,?,?)''',(started,finished,*[counts[k] for k in counts],json.dumps(errors,ensure_ascii=False)))
    con.commit();con.close()
    output={**counts,'started_utc':started,'finished_utc':finished,'errors':errors}
    print(json.dumps(output,ensure_ascii=False,indent=2))
    return output

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--days',type=int,default=7)
    p.add_argument('--dry-run',action='store_true')
    p.add_argument('--no-direct',action='store_true',help='skip direct RSS/Atom feeds')
    args=p.parse_args()
    result=collect(days=args.days,dry_run=args.dry_run,use_direct=not args.no_direct)
    if result['errors'] and result['items_scanned']==0 and result['sources_checked']>0 and len(result['errors'])>=result['sources_checked']:
        sys.exit(2)
