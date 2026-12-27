#!/usr/bin/env python3
"""2026-12-28 部署前防呆：補助王與獎補助資訊網公開輸出不得含內部審核標記、爬蟲代碼、舊公司名或個人 LINE 連結；
並檢查截止日欄位與摘要日期是否衝突。用法：predeploy_check.py <網站資料夾> [--data data.json]
結束碼 1＝阻擋部署。截止日衝突只警告，不阻擋。"""
import os, re, sys, json, glob, datetime
d = sys.argv[1]
errs, warns = [], []
BAN = ['agy 審核', '審核（', '仁禾管理顧問', '劉靜渡', 'line.me/ti/p/~tommyliu2009', 'LINE 官方帳號', '盒子無法開原頁驗證']
CODES = ['sme2', 'moc_grants', 'khcc5600', 'nstc_humlist', 'mohw7283', 'taitung_bds', 'taitung_cul', 'moeaea']
URL = re.compile(r'https?://[^\s"\'<>）)]+')
EXT = ('.html', '.js', '.json', '.txt', '.xml')
files = [p for p in glob.glob(os.path.join(d, '**', '*'), recursive=True)
         if os.path.isfile(p) and p.endswith(EXT) and '/.git/' not in p.replace('\\', '/') and '.bak' not in os.path.basename(p)]
for p in files:
    t = open(p, encoding='utf-8', errors='ignore').read()
    rel = os.path.relpath(p, d)
    for b in BAN:
        if b in t: errs.append(f'{rel}: 含「{b}」x{t.count(b)}')
    t2 = URL.sub(' ', t)   # 官方網址網域（如 moeaea.gov.tw）不算爬蟲代碼
    for c in CODES:
        if re.search(r'(?<![A-Za-z0-9_])' + c + r'(?![A-Za-z0-9_])', t2): errs.append(f'{rel}: 含爬蟲代碼「{c}」')

# 截止日欄位 vs 摘要日期
def roc(iso):
    y, m, dd = map(int, iso.split('-')); return y - 1911, m, dd
data = os.path.join(d, 'data.json')
if '--data' in sys.argv: data = sys.argv[sys.argv.index('--data') + 1]
if not os.path.exists(data) and os.path.exists(os.path.join(d, 'data.js')):
    t = open(os.path.join(d, 'data.js'), encoding='utf-8').read()
    items = json.JSONDecoder().raw_decode(t[t.index('=') + 1:].strip())[0]['items']
elif os.path.exists(data):
    items = json.load(open(data, encoding='utf-8'))['items']
else:
    items = []
DATE = re.compile(r'(?:(1\d\d)\s*[/.年]\s*)?(\d{1,2})\s*[/.月]\s*(\d{1,2})\s*日?\s*(?:（[^）]*）|\([^)]*\))?\s*(前|止|截止)')
for i in items:
    dl = i.get('deadline')
    if not dl or not re.match(r'\d{4}-\d{2}-\d{2}$', dl): continue
    ry, rm, rd_ = roc(dl)
    s = i.get('summary') or ''
    found = []
    for m in DATE.finditer(s):
        y = int(m.group(1)) if m.group(1) else None
        mo, da = int(m.group(2)), int(m.group(3))
        # 沒寫年份時，月份小於等於截止月份且截止在隔年，視為同一年或隔年，兩者都比對
        cands = [(y, mo, da)] if y else [(ry, mo, da), (ry - 1, mo, da)]
        found.append(((ry, rm, rd_) in cands, m.group(0)))
    if found and not any(ok for ok, _ in found):
        warns.append(f'#{i["id"]} {i["name"][:40]}：截止日欄位 {dl}，摘要寫 {"、".join(x for _, x in found)}')
for w in warns: print('⚠️ 截止日與摘要可能不一致：' + w)
if errs:
    print('⛔ 部署前防呆檢查失敗，阻擋部署：', file=sys.stderr)
    for e in errs[:40]: print('  ' + e, file=sys.stderr)
    sys.exit(1)
print(f'部署前防呆檢查通過：{len(files)} 個公開檔案，內部標記 0；截止日警告 {len(warns)} 筆')
