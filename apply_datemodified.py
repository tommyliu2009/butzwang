#!/usr/bin/env python3
"""GB-106 項目 2：補助王 /p/ 詳情頁 JSON-LD 補 dateModified（2026-12-28）。
日期由 build_geo.py 依詳情頁內容雜湊決定（狀態檔 /workspace/butzwang_tools/geo_lastmod.json 的 dm: 鍵），
只有該計畫頁內容真正改變時才更新。本腳本在 deploy.sh 的矩陣、GA、合規修正之後執行，
因為 build_geo.py 每天會先刪除並重建 /p/ 頁面；重複執行結果相同（冪等）。
用法：apply_datemodified.py [網站資料夾]"""
import os, re, sys, json, glob
d = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
STATE = '/workspace/butzwang_tools/geo_lastmod.json'
LM = json.load(open(STATE, encoding='utf-8')) if os.path.exists(STATE) else {}
changed = same = missing = 0
for fp in sorted(glob.glob(os.path.join(d, 'p', '*.html'))):
    rel = 'p/' + os.path.basename(fp)
    dm = LM.get('dm:' + rel, [None, None])[1]
    if not dm:
        missing += 1; continue
    h = open(fp, encoding='utf-8').read()
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
    if not m:
        missing += 1; continue
    g = json.loads(m.group(1))
    nodes = g.get('@graph', [g])
    dirty = False
    for node in nodes:
        if node.get('@type') == 'WebPage' and node.get('url', '').endswith('/' + rel):
            if node.get('dateModified') != dm:
                node['dateModified'] = dm; dirty = True
    if dirty:
        js = json.dumps(g, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
        h = h[:m.start(1)] + js + h[m.end(1):]
        open(fp, 'w', encoding='utf-8').write(h); changed += 1
    else:
        same += 1
print(f'dateModified：寫入 {changed} 頁、已是最新 {same} 頁、找不到日期或 JSON-LD {missing} 頁')
