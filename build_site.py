#!/usr/bin/env python3
"""補助王 — 由補助資料庫 CSV 產生 data.json。
用法：python3 build_site.py [CSV路徑]   (預設 /workspace/subsidy/補助資料庫.csv)
每日更新資料庫後重新執行即可。"""
import csv, json, re, sys, datetime, os
from zoneinfo import ZoneInfo

SRC = sys.argv[1] if len(sys.argv) > 1 else '/workspace/subsidy/補助資料庫_full.csv'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data.json')
TZ = ZoneInfo('Asia/Taipei')
today = datetime.datetime.now(TZ).date()

# 22 縣市（2026-11-15：新竹縣／新竹市、嘉義縣／嘉義市分開）。顯示名稱沿用短名，只有新竹、嘉義保留縣市字樣。
COUNTY_FULL = ['臺北市','新北市','桃園市','臺中市','臺南市','高雄市','基隆市','新竹市','新竹縣','嘉義市','嘉義縣',
               '苗栗縣','彰化縣','南投縣','雲林縣','屏東縣','宜蘭縣','花蓮縣','臺東縣','澎湖縣','金門縣','連江縣']
def short(c): return c if c[:2] in ('新竹', '嘉義') else c[:-1]
COUNTIES = [short(c) for c in COUNTY_FULL]

def norm(s): return (s or '').replace('台', '臺').strip()

def level(org):
    o = re.sub(r'[（(][^）)]*[）)]', '', norm(org))   # 括號內的「轉知」等不影響層級
    if re.search(r'科學園區|竹科|中科|南科', o) and re.search(r'管理局', o): return '中央'
    if re.search(r'(鄉|鎮|市|區)公所', o): return '鄉鎮市'
    if re.search(r'(縣|市)政府|(縣|市)議會', o): return '縣市'
    if re.search(r'(部|署|委員會)', o): return '中央'
    if re.search(r'(院|局|中心|館|司)', o) and not re.search(r'(信託|基金會|協會|公司)', o): return '中央'
    return '民間/其他'

def counties_in(text):
    """依出現順序找出文字中的縣市（回傳顯示名稱）。「新竹」「嘉義」沒寫縣或市時不猜。"""
    t = norm(text); found = []
    for c in COUNTY_FULL:
        i = t.find(c)
        if i >= 0: found.append((i, short(c)))
    for c in COUNTY_FULL:
        sc = c[:2]
        if sc in ('新竹', '嘉義'): continue
        i = t.find(sc)
        if i >= 0 and short(c) not in [f for _, f in found]: found.append((i, short(c)))
    found.sort()
    out = []
    for _, c in found:
        if c not in out: out.append(c)
    return out

def regions(org, area, target, lv):
    a = norm(area)
    if a.startswith('全國'): return ['全國']
    if a:
        cs = counties_in(a)
        if cs: return cs
    if lv == '中央':   # 中央機關（含科學園區管理局）不因機關名稱含地名就歸到縣市
        cs = [c for c in COUNTIES if '設籍' + c in norm(target)]
        return cs or ['全國']
    cs = counties_in(org)
    if cs: return cs[:1]
    cs = [c for c in COUNTIES if '設籍' + c in norm(target)]
    return cs or ['全國']

def region(org, target):   # 舊介面相容
    return '、'.join(regions(org, '', target, level(org)))

TGT = [('企業', r'企業|公司|業者|商業|工廠|廠商|產業|法人|製造業|服務業|營利事業|雇主|商家|商圈|出版單位|契約容量'), ('民間團體', r'團體|協會|社區|NGO|機構'),
       ('學校/研究', r'學校|校院|研究|大專'), ('個人/青年', r'個人|青年|學生|民眾|農民|新住民'), ('政府機關', r'政府|公所')]
def targets(t):
    r = [k for k, p in TGT if re.search(p, t or '')]
    return r or ['其他']

# ---- 隱私過濾（2026-11-15 修正）----
# 私人筆記只會出現在「備註/參考連結」欄，所以一般字眼（使用者、日報、個人筆記…）只在備註欄過濾；
# 以前全欄位過濾，把「長期照顧服務使用者自付額補助」等正式名稱、「實際供農業使用者」等摘要句誤刪。
# Drive／Docs 連結、GetGrant 等明確私人標記則所有欄位都擋。
PRIVATE = re.compile(r'使用者|用戶檔案|我的檔案|個人筆記|個人備註|GetGrant|日報|紀錄檔|記錄檔|週期性補助預測|'
                     r'截止時程彙整|彙整報告|地方型SBIR截止彙整|20260920|user_files|'
                     r'drive\.google\.com|docs\.google\.com|googleusercontent', re.I)
STRONG = re.compile(r'GetGrant|週期性補助預測|彙整報告|地方型SBIR截止彙整|20260920|user_files|'
                    r'drive\.google\.com|docs\.google\.com|googleusercontent', re.I)
PRIV_URL = re.compile(r'https?://(?:drive|docs)\.google\.com/\S*|https?://\S*googleusercontent\.com/\S*')
PRIV_PAREN = re.compile(r'[（(][^（）()]*?(?:使用者|GetGrant|日報|紀錄檔|彙整報告|20260920)[^（）()]*?[）)]')

def scrub(text, pat=PRIVATE, paren=True):
    if not text: return text
    t = PRIV_URL.sub('', text)
    if paren: t = PRIV_PAREN.sub('', t)
    parts = re.split(r'(；|;|。)', t)
    keep = []
    for i in range(0, len(parts), 2):
        seg = parts[i]; sep = parts[i+1] if i+1 < len(parts) else ''
        if pat.search(seg): continue
        if seg.strip(): keep.append(seg.strip() + sep)
    out = ''.join(keep).strip(' ；;')
    return out

def calc_status(st, start, dl, today):
    """狀態自動轉換（2026-11-15）：依「受理開始日」與「截止日期」在 即將開放／開放中／已截止 間切換。
    常態性/依公告、歷史(已結束) 不動（常態性有截止日且已過才改已截止）。"""
    if st == '歷史(已結束)': return st
    if dl and dl < today:
        return '已截止' if st in ('開放中', '即將開放', '常態性/依公告', '') else st
    if start:
        if start > today: return '即將開放' if st in ('開放中', '即將開放', '已截止', '') else st
        if st in ('即將開放', '') or (st == '已截止' and dl and dl >= today): return '開放中'
    return st

def parse_date(s):
    try: return datetime.date.fromisoformat(s.strip())
    except Exception: return None

rows = []
with open(SRC, encoding='utf-8-sig') as f:
    for i, r in enumerate(csv.DictReader(f)):
        if not (r.get('補助名稱') or '').strip(): continue
        dl = parse_date(r.get('截止日期', ''))
        sd = parse_date(r.get('受理開始日', '') or '')
        st = calc_status((r.get('狀態') or '').strip(), sd, dl, today)
        lv = (r.get('層級') or '').strip()
        if lv not in ('中央', '縣市', '鄉鎮市', '民間/其他'): lv = level(r.get('主辦單位', ''))   # 「地方」等非標準值重新判斷
        if level(r.get('主辦單位', '')) == '中央' and re.search(r'科學園區', r.get('主辦單位', '')): lv = '中央'
        rg = regions(r.get('主辦單位', ''), r.get('地區', ''), r.get('對象', ''), lv)
        rows.append({
            'id': i + 1,
            'name': r['補助名稱'].strip(),
            'org': r.get('主辦單位', '').strip(),
            'level': lv,
            'region': '、'.join(rg),
            'regions': rg,
            'deadline': dl.isoformat() if dl else None,
            'start': sd.isoformat() if sd else None,
            'deadlineText': (r.get('截止日期') or '').strip(),
            'target': r.get('對象', '').strip(),
            'targets': targets(r.get('對象', '')),
            'summary': r.get('摘要', '').strip(),
            'url': r.get('原始連結', '').strip(),
            'sourceType': r.get('來源類型', '').strip(),
            'firstSeen': r.get('首次收錄日', '').strip(),
            'updated': r.get('最後更新日', '').strip(),
            'verified': (r.get('最後核實日期') or '').strip(),
            'linkStatus': (r.get('連結狀態') or '').strip(),
            'status': st,
            'cycle': r.get('週期規律', '').strip(),
            'nextOpen': r.get('預估下次開放', '').strip(),
            'notes': r.get('備註/參考連結', '').strip(),
            'year': (r.get('年度') or '').strip(),
            'parent': (r.get('所屬計畫') or '').strip(),
            'kind': (r.get('資料類型') or '').strip() or '現行',
        })

for r in rows:
    for k, v in list(r.items()):
        if not isinstance(v, str): continue
        r[k] = scrub(v) if k == 'notes' else scrub(v, STRONG, paren=False)

# 2026-12-28：內部審核標記與工作紀錄字眼不得出現在公開欄位（Claude 內容核實報告）
AGY_NOTE = re.compile(r'agy\s*審核（[^）]*）依據：「(.*?)」', re.S)
WORKLOG = re.compile(r'(?:^|(?<=[；;。]))\s*(?:官方)?已核對[^；;。]*[；;。]?|\d{4}-\d{2}-\d{2}核實|\d{2,3}/\d{1,2}/\d{1,2}\s*核實：|核實\d{3,4}：')
def clean_internal(v):
    if not v: return v
    v = AGY_NOTE.sub(lambda m: '官方公告：' + m.group(1).strip(), v)
    v = v.replace('盒子無法開原頁驗證', '')
    v = WORKLOG.sub('', v)
    v = re.sub(r'[；;、，,\s]*亦見\s*$', '', v)
    return v.strip(' ；;')
for r in rows:
    for k in ('notes', 'summary', 'nextOpen', 'cycle'):
        if isinstance(r.get(k), str): r[k] = clean_internal(r[k])
    if r['url'] and STRONG.search(r['url']): r['url'] = ''
    assert not (r['notes'] and PRIVATE.search(r['notes'])), r['name']
    assert not any(isinstance(v, str) and STRONG.search(v) for v in r.values()), r['name']
    if not r['name']: print('WARN 名稱空白', r['id'])

# GB-106（2026-12-28）合規：公開資料不得出現 .pdf 檔案連結。官方連結若是 PDF，改連到同一公告的官方網頁版或該計畫官方網站；
# 備註中的歷年 PDF 參考連結改連到該計畫目前的官方網頁。只改產生出的公開資料，不動來源 CSV。
PDF_HTML = {
    'https://bdsone.taitung.gov.tw/photodata/20260305201601_a5d87a.pdf': 'https://taitungsbir.taitung.gov.tw/',
    'https://pthg-sbir.nptu.edu.tw/wp-content/uploads/2026/06/%E5%B1%8F%E6%9D%B1%E7%B8%A3115%E5%B9%B4%E5%BA%A6SBIR%E7%94%B3%E8%AB%8B%E9%A0%88%E7%9F%A5.pdf': 'https://pthg-sbir.nptu.edu.tw/%e8%a8%88%e7%95%ab%e7%94%b3%e8%ab%8b/',
    'https://pthg-sbir.nptu.edu.tw/wp-content/uploads/2024/10/%E5%B1%8F%E6%9D%B1%E7%B8%A3113%E5%B9%B4%E5%BA%A6SBIR%E7%94%B3%E8%AB%8B%E9%A0%88%E7%9F%A5.pdf': 'https://pthg-sbir.nptu.edu.tw/%e8%a8%88%e7%95%ab%e7%94%b3%e8%ab%8b/',
    'https://gazette.nat.gov.tw/EG_FileManager/eguploadpub/eg032126/ch05/type3/gov87/num12/Eg.pdf': 'https://gazette.nat.gov.tw/EG_FileManager/eguploadpub/eg032126/ch05/type3/gov87/num12/Eg.htm',
    'https://gazette.nat.gov.tw/EG_FileManager/eguploadpub/eg032176/ch05/type3/gov87/num8/Eg.pdf': 'https://gazette.nat.gov.tw/EG_FileManager/eguploadpub/eg032176/ch05/type3/gov87/num8/Eg.htm',
    'https://gazette.nat.gov.tw/EG_FileManager/eguploadpub/eg032135/ch07/type2/gov88/num17/Eg.pdf': 'https://gazette.nat.gov.tw/EG_FileManager/eguploadpub/eg032135/ch07/type2/gov88/num17/Eg.htm',
    'https://gazette.nat.gov.tw/EG_FileManager/eguploadpub/eg032116/ch05/type3/gov87/num10/Eg.pdf': 'https://gazette.nat.gov.tw/EG_FileManager/eguploadpub/eg032116/ch05/type3/gov87/num10/Eg.htm',
    'https://www.sme.gov.tw/drsme/drsme/Content/Files/Plan/%e6%8f%90%e4%be%9b%e7%a2%b3%e5%81%a5%e6%aa%a2%e8%88%87AI%e8%b2%a1%e5%8b%99%e6%9c%8d%e5%8b%99_%e6%87%b6%e4%ba%ba%e5%8c%85_115%e5%b9%b4.pdf': 'https://www.sme.gov.tw/drsme/',
    'https://orgws.kcg.gov.tw/001/KcgOrgUploadFiles/334/RelFile/0/96481/11f52b15-d1a9-4441-a884-73eb5bc3a3df.pdf': 'https://edbkcg.kcg.gov.tw/',
    'https://hchg-sbir.org/wp-content/uploads/2025/06/114e5b9b4e5baa6e696b0e7abb9e7b8a3sbir_e687b6e4babae58c85-1.pdf': 'https://hchg-sbir.org/',
}
PDF_URL = re.compile(r'https?://[^\s；;，,「」]*?\.pdf(?:\?[^\s；;，,）)「」]*)?', re.I)   # 檔名可能含括號
def unpdf(v, fallback=''):
    if not isinstance(v, str) or '.pdf' not in v.lower(): return v
    def sub(m):
        u = m.group(0)
        if u in PDF_HTML: return PDF_HTML[u]
        g = re.sub(r'\.pdf$', '.htm', u, flags=re.I)
        if 'gazette.nat.gov.tw' in u and g != u: return g   # 行政院公報：同一公告的網頁版
        if fallback and '.pdf' not in fallback.lower(): return fallback
        return 'https://kh-sbir.kcg.gov.tw/' if 'youthfirst.yda.gov.tw' in u else ''
    v = PDF_URL.sub(sub, v)
    v = re.sub(r'(官方計畫)?PDF(?=：)', '網頁', v)
    return v
for r in rows:
    fb = r['url'] if r.get('url') and '.pdf' not in r['url'].lower() else ''
    for k, v in list(r.items()):
        if isinstance(v, str): r[k] = unpdf(v, fb if k != 'url' else '')

# 2026-12-14：民眾申請指南（guides/guides.json → guides_lib）。併入網站清單（data.js），data.json 另放 guides 欄位，不動 items，
# 以免影響獎補助資訊網、研發補助王等讀 data.json 的下游。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guides_lib
GUIDES = guides_lib.load_items(targets)
gen = datetime.datetime.now(TZ).strftime('%Y-%m-%d %H:%M')
# 最後抓取來源時間（由 /workspace/subsidy/daily_fetch.py 或每日例行工作寫入）
fetched = ''
try:
    fetched = json.load(open('/workspace/subsidy/last_fetch.json', encoding='utf-8')).get('time', '')
except Exception: pass
cur = [r for r in rows if r['kind'] != '歷史']
hist = [{k: v for k, v in r.items() if k not in ('cycle','nextOpen','firstSeen','updated','deadlineText','verified','linkStatus','regions','start') and v not in ('', None, [])} for r in rows if r['kind'] == '歷史']
out = {'generated': gen, 'fetched': fetched, 'count': len(cur), 'histCount': len(hist), 'items': cur}
out['guides'] = GUIDES
def js_data(o):
    d = dict(o); d['items'] = list(o['items']) + list(o.get('guides', [])); d['count'] = o['count'] + len(o.get('guides', [])); d.pop('guides', None); return d
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
with open(OUT[:-2], 'w', encoding='utf-8') as f:
    f.write('window.BZW_DATA=' + json.dumps(js_data(out), ensure_ascii=False) + ';')
import glob as _g
for old in _g.glob(os.path.join(os.path.dirname(OUT), 'data_hist*.js')): os.remove(old)
years = sorted({h.get('year','') for h in hist if h.get('year')}, reverse=True)
for y in years:
    with open(os.path.join(os.path.dirname(OUT), f'data_hist_{y}.js'), 'w', encoding='utf-8') as f:
        f.write('(window.BZW_HIST=window.BZW_HIST||{})[%s]=' % json.dumps(y) + json.dumps([h for h in hist if h.get('year')==y], ensure_ascii=False, separators=(',',':')) + ';')
out['histYears'] = {y: sum(1 for h in hist if h.get('year')==y) for y in years}
with open(OUT[:-2], 'w', encoding='utf-8') as f:
    f.write('window.BZW_DATA=' + json.dumps(js_data(out), ensure_ascii=False) + ';')
rows = cur
# 快取版本號：每次建置自動更新 data.js／app.js／style.css 的 ?v=（2026-11-15）
VER = datetime.datetime.now(TZ).strftime('%Y%m%d%H%M')
for hp in _g.glob(os.path.join(os.path.dirname(OUT), '*.html')):
    h0 = open(hp, encoding='utf-8').read()
    h1 = re.sub(r'((?:data|app|style)\.(?:js|css))\?v=\w+', r'\1?v=' + VER, h0)
    # 頁尾時間直接寫進 HTML（搜尋引擎或 JS 未載入時不再顯示「—」）
    h1 = re.sub(r'<b id="updated">[^<]*</b>', f'<b id="updated">{gen}</b>', h1)
    h1 = re.sub(r'<b id="fetched">[^<]*</b>', f'<b id="fetched">{fetched or "—"}</b>', h1)
    h1 = re.sub(r'<span id="total">[^<]*</span>', f'<span id="total">{len(cur) + len(GUIDES)}</span>', h1)
    if h1 != h0: open(hp, 'w', encoding='utf-8').write(h1)
print(f'wrote {OUT} ({len(cur)} current, {len(hist)} history, generated {gen})')
