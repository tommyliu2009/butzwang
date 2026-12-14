#!/usr/bin/env python3
"""補助王「民眾申請指南」專頁（2026-12-14 起）。
資料來源：guides/guides.json（人工整理、逐項對照官方頁面，每筆附資料來源與最後核對日）。
build_site.py 把這些指南併入網站清單（category 欄位：補助／貸款，guide=True），
build_geo.py 產生 /p/<id>.html 專頁、sitemap、JSON-LD。兩者每天重建時都會重新讀取本檔資料，
因此每日自動部署不會覆蓋這些頁面。要新增或修改指南，只改 guides/guides.json。"""
import json, os, html, re

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, 'guides', 'guides.json')
esc = lambda s: html.escape(str(s if s is not None else ''), quote=True)


def load_raw():
    with open(PATH, encoding='utf-8') as f:
        return json.load(f)['guides']


def load_items(targets_fn):
    """回傳可併入 data 的清單項目（欄位與 build_site.py 的一般項目相同，另加 category、guide）。"""
    out = []
    for g in load_raw():
        out.append({
            'id': g['id'], 'name': g['name'], 'org': g['org'], 'level': '中央', 'region': '全國', 'regions': ['全國'],
            'deadline': g.get('deadline'), 'start': g.get('start'), 'deadlineText': g.get('deadlineText', ''),
            'target': g['target'], 'targets': targets_fn(g['target']), 'summary': g['summary'], 'url': g['url'],
            'sourceType': '民眾申請指南', 'firstSeen': g['verified'], 'updated': g['verified'], 'verified': g['verified'],
            'linkStatus': '', 'status': g['status'], 'cycle': '', 'nextOpen': '', 'notes': '', 'year': '', 'parent': '',
            'kind': '現行', 'category': g.get('category', '補助'), 'guide': True,
        })
    return out


def _lst(tag, items):
    return '<%s>%s</%s>' % (tag, ''.join('<li>%s</li>' % esc(x) for x in items), tag)


def render_body(g, related):
    """專頁內文（HTML）。related：[(id, name, org, status)]。"""
    parts = []
    if g.get('category') == '貸款':
        parts.append('<div class="card"><h2>先確認：這是貸款，不是補助</h2><p>本頁介紹的是政府協助創業的貸款，需向承貸金融機構申請、日後依約還款，與免還款的補助不同；政府提供的是利息補貼、信用保證等協助。</p></div>')
    if g.get('alert'):
        parts.append('<div class="card"><h2>目前狀態</h2><p>%s</p></div>' % esc(g['alert']))
    rows = ''.join('<tr><th>%s</th><td>%s</td></tr>' % (esc(a), esc(b)) for a, b in g['overview'])
    parts.append('<div class="card"><h2>重點一覽</h2><table>%s</table></div>' % rows)
    for s in g['sections']:
        inner = ''
        if s.get('p'): inner += '<p>%s</p>' % esc(s['p'])
        if s.get('ul'): inner += _lst('ul', s['ul'])
        if s.get('ol'): inner += _lst('ol', s['ol'])
        parts.append('<div class="card"><h2>%s</h2>%s</div>' % (esc(s['h']), inner))
    src = ''
    for name, url in g['sources']:
        src += '<li>%s</li>' % (('<a href="%s" target="_blank" rel="noopener">%s</a>' % (esc(url), esc(name))) if url else esc(name))
    parts.append('<div class="card"><h2>官方連結與資料來源</h2><p>最後核對日：%s。內容整理自下列官方資料，金額、期限與條件可能調整，申請前請再確認官方最新公告。</p><ul>%s</ul>'
                 '<p><a href="%s" target="_blank" rel="noopener">前往官方頁面</a></p></div>' % (esc(g['verified']), src, esc(g['url'])))
    if related:
        parts.append('<div class="card"><h2>其他申請指南</h2><ul>%s</ul></div>' % ''.join(
            '<li><a href="/p/%s.html">%s</a>｜%s</li>' % (x[0], esc(x[1]), esc(x[2])) for x in related))
    return ''.join(parts)


def faq(g):
    """結構化資料用的簡短問答（取自頁面已有的內容）。"""
    return []
