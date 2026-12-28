#!/usr/bin/env python3
"""補助王 GEO：產生靜態補助清單頁（/open.html、/list.html、/r/、/t/）、faq.html、about.html、llms.txt、llms-full.txt、robots.txt、sitemap.xml，
並在所有頁面（含 index.html）注入 JSON-LD／og／canonical／重點摘要。由 deploy.sh 在 build_site.py 之後呼叫（冪等）。"""
import sys,os,re,json,glob,hashlib,datetime,urllib.parse,collections
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,'/workspace/shared-data'); import geo
from geo import esc
BASE='https://www.subsidyking.tw'; NAME='補助王'
NOW=datetime.datetime.now(); NOWS=NOW.strftime('%Y-%m-%d %H:%M'); TODAY=NOW.date().isoformat()
D=json.load(open('data.json')); GEN=D.get('generated',NOWS)
import guides_lib   # 2026-12-14：民眾申請指南併入清單與專頁（guides/guides.json）
GRAW={g['id']:g for g in guides_lib.load_raw()}
IT=D['items']+D.get('guides',[])
C=len(IT); H=D.get('histCount',0)
st=collections.Counter(i['status'] for i in IT); lv=collections.Counter(i['level'] for i in IT)
OPEN=sorted([i for i in IT if i['status'] in ('開放中','即將開放')],key=lambda i:i.get('deadline') or '9999')
# 縣市數依實際收錄計算（2026-11-15；以前寫死 22）
NCTY=len({r for i in IT for r in (i.get('regions') or [i['region']]) if r and r!='全國'})
SRC=f'中央部會、{NCTY} 縣市政府與鄉鎮市公所官網公告，以及政府新聞稿'
# 舊的地區／對象頁先刪除再重建（地區改名，例如「新竹」拆成新竹縣、新竹市，避免舊頁留在 sitemap）
for _old in glob.glob('./r/*.html')+glob.glob('./t/*.html'): os.remove(_old)
for _old in glob.glob('./list-*.html'): os.remove(_old)   # GB-106：舊分頁先刪除再重建
DESC=f'補助王彙整台灣中央部會、縣市政府與鄉鎮市公所的補助計畫，現行 {C:,} 筆、歷史（109–115 年）{H:,} 筆，可依截止日、主辦層級、補助對象與地區查詢，並推估週期性補助的下次開放時間。'
AD='<div class="adbox"><b>仁禾資訊管理</b><br><a href="mailto:tommyliu2009@gmail.com">tommyliu2009@gmail.com</a><br>Line 帳號: tommyliu2009</div>'
CSS='''<style>body{margin:0;font-family:-apple-system,"PingFang TC","Noto Sans TC","Microsoft JhengHei",sans-serif;color:#1f2933;background:#f6f7f9;line-height:1.6}a{color:#e8590c}.wrap{max-width:1100px;margin:0 auto;padding:0 16px}
.top{background:linear-gradient(135deg,#fff4e6,#ffe8cc 55%,#fff9db);border-bottom:1px solid #ffd8a8;padding:14px 0 18px}.hd{display:flex;gap:16px;align-items:flex-start;justify-content:space-between}
.brand{font-weight:800;color:#e8590c;text-decoration:none;font-size:20px}h1{font-size:26px;margin:8px 0 4px}.crumb{font-size:13px;color:#6b7785}.lead{color:#5c4a3a;margin:4px 0 0}
.adbox{flex:0 0 230px;padding:10px 12px;border:2px solid #f08a24;border-radius:12px;background:#fff7ee;text-align:center;line-height:1.5;font-size:14px}.adbox b{color:#d2691e}.adbox a{color:#d2691e;word-break:break-all}
.card{background:#fff;border:1px solid #e6e9ee;border-radius:14px;padding:14px 16px;margin:16px 0}h2{font-size:19px;margin:0 0 10px}table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:7px 6px;border-bottom:1px solid #eef0f3;text-align:left;vertical-align:top}th{color:#6b7785;white-space:nowrap}
.pager{margin:12px 0 0;font-size:14px;display:flex;flex-wrap:wrap;gap:6px;align-items:center}.pager a,.pager span{display:inline-block;padding:3px 10px;border:1px solid #ffd8a8;border-radius:8px;background:#fff;text-decoration:none}.pager span.cur{background:#e8590c;color:#fff;border-color:#e8590c}.pager .info{border:0;background:none;color:#6b7785;padding:3px 4px}.lsearch{display:flex;gap:8px;flex-wrap:wrap;margin:4px 0 0}.lsearch input{flex:1 1 240px;padding:7px 10px;border:1px solid #ffd8a8;border-radius:8px;font-size:14px}.lsearch button{padding:7px 14px;border:0;border-radius:8px;background:#e8590c;color:#fff;font-size:14px;cursor:pointer}
.tags a{display:inline-block;margin:3px 4px 3px 0;padding:3px 10px;border:1px solid #ffd8a8;border-radius:999px;background:#fff;font-size:13px;text-decoration:none}.foot{color:#6b7785;font-size:13px;padding:20px 0 40px}
@media(max-width:760px){td,th{overflow-wrap:anywhere}table{max-width:100%}.hd{flex-direction:column}.adbox{flex:none;width:100%;box-sizing:border-box;order:2}h1{font-size:21px}.hide-m{display:none}table{font-size:13px}}</style>'''
NAVL=[('/','首頁'),('/open.html','開放中補助'),('/list.html','全部現行補助'),('/how-to-search.html','政府補助怎麼查'),('/faq.html','常見問答'),('/about.html','關於補助王')]   # GB-106：加入教學頁
NAV=' › '.join(f'<a href="{u}">{n}</a>' for u,n in NAVL)
def slug(s): return re.sub(r'[\\/:*?"<>|#%\s]+','_',s).strip('_')[:60] or '_'
def mk(path,title,desc,h1,lead,body):
    os.makedirs(os.path.dirname('.'+path) or '.',exist_ok=True)
    open('.'+path,'w').write(f'''<!doctype html><html lang="zh-Hant-TW"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{BASE}{urllib.parse.quote(path)}">{CSS}</head><body>
<header class="top"><div class="wrap hd"><div><a class="brand" href="/">👑 補助王--仁禾資訊管理</a><div class="crumb">{NAV}</div><h1>{esc(h1)}</h1><p class="lead">{lead}</p></div>{AD}</div></header>
<main class="wrap">{body}</main><footer class="wrap foot">資料最後更新：{esc(GEN)}（台北時間）。資料來源：{SRC}。「預估下次開放」依過去公告推算，實際以主辦單位公告為準。<br>© 補助王｜仁禾資訊管理</footer></body></html>''')
# 2026-11-16 GEO#2：單筆計畫詳情頁 /p/<id>.html（現行計畫；預設只做有具體公告的計畫＋開放中／即將開放，BZ_DETAIL_ALL=1 則全部現行）
for _old in glob.glob('./p/*.html'): os.remove(_old)
DSEL=[i for i in IT if os.environ.get('BZ_DETAIL_ALL')=='1' or i.get('sourceType')!='法規資料庫' or i['status'] in ('開放中','即將開放')]
DIDS={i['id'] for i in DSEL}
def table(items):
    t='<table><tr><th>補助計畫</th><th class="hide-m">主辦單位</th><th>地區</th><th>截止／狀態</th></tr>'
    for i in items:
        nx=f'<div class="crumb">{esc(i.get("nextOpen",""))}</div>' if i.get('nextOpen') else ''
        t+=f'<tr><td><a href="{esc(i["url"])}" target="_blank" rel="noopener">{esc(i["name"])}</a><div class="crumb">{esc(i.get("target",""))}｜{esc((i.get("summary") or "")[:120])}{(f'｜<a href="/p/{i["id"]}.html">{"申請指南" if i.get("guide") else "計畫詳情"}</a>' if i['id'] in DIDS else '')}</div></td><td class="hide-m">{esc(i["org"])}</td><td>{esc(i["region"])}</td><td>{esc(i.get("deadlineText") or "依公告")}<div class="crumb">{esc(i["status"])}</div>{nx}</td></tr>'
    return t+'</table>'
def srt(items): return sorted(items,key=lambda i:({'開放中':0,'即將開放':1,'常態性/依公告':2,'已截止':3}.get(i['status'],4),i.get('deadline') or '9999'))
REG=[r for r,c in collections.Counter(x for i in IT for x in (i.get('regions') or [i['region']])).most_common() if c>=5]
TGT=[t for t,c in collections.Counter(t for i in IT for t in i['targets']).most_common()]
def tags(): return '<div class="card"><h2>依地區</h2><div class="tags">'+''.join(f'<a href="/r/{urllib.parse.quote(slug(r))}.html">{esc(r)}</a>' for r in REG)+'</div><h2 style="margin-top:12px">依補助對象</h2><div class="tags">'+''.join(f'<a href="/t/{urllib.parse.quote(slug(t))}.html">{esc(t)}</a>' for t in TGT)+'</div></div>'
mk('/open.html','開放中與即將開放的政府補助計畫｜補助王',f'目前開放申請中 {st["開放中"]} 筆、即將開放 {st["即將開放"]} 筆的台灣政府補助計畫，依截止日排序，附主辦單位、補助對象與官方公告連結。','開放中與即將開放的補助',f'開放中 <b>{st["開放中"]}</b> 筆、即將開放 <b>{st["即將開放"]}</b> 筆，依截止日排序。',f'<div class="card">{table(OPEN)}</div>'+tags())
# GB-106 項目 3：大型靜態清單改分頁。第 1 頁沿用原網址，第 n 頁為 <原路徑去 .html>-<n>.html；每頁靜態 HTML，分頁連結可被爬蟲跟隨。
PAGE_SIZE=200; PAGES={}   # 額外分頁路徑 -> (第1頁路徑, 頁碼, 總頁數, 名稱)
def _ppath(p,n): return p if n<=1 else p[:-5]+f'-{n}.html'
def _pager(p,n,np_,total):
    if np_<=1: return ''
    a=(n-1)*PAGE_SIZE+1; b=min(n*PAGE_SIZE,total)
    L=[f'<span class="info">第 {a:,}–{b:,} 筆，共 {total:,} 筆（第 {n}／{np_} 頁）</span>']
    if n>1: L.append(f'<a href="{urllib.parse.quote(_ppath(p,n-1))}" rel="prev">‹ 上一頁</a>')
    for k in range(1,np_+1):
        L.append(f'<span class="cur" aria-current="page">{k}</span>' if k==n else f'<a href="{urllib.parse.quote(_ppath(p,k))}">{k}</a>')
    if n<np_: L.append(f'<a href="{urllib.parse.quote(_ppath(p,n+1))}" rel="next">下一頁 ›</a>')
    L.append(f'<span class="info">全部 {total:,} 筆的文字清單也整理在 <a href="/llms-full.txt">llms-full.txt</a>；要用條件篩選請到<a href="/">補助王首頁</a>。</span>')
    return '<nav class="pager" aria-label="分頁">'+''.join(L)+'</nav>'
LSEARCH=('<form class="lsearch" action="/" method="get" role="search"><input type="search" name="q" placeholder="輸入關鍵字，到補助王首頁搜尋與篩選（例：SBIR、租金、雲林）" aria-label="搜尋補助"><button type="submit">搜尋</button></form>'
         '<p class="crumb" style="margin:6px 0 0">想依狀態、主辦層級、補助對象、截止區間或地區篩選？請用<a href="/">補助王首頁的篩選條件</a>。不知道從哪裡開始？看<a href="/how-to-search.html">政府補助怎麼查</a>。</p>')
def paged(p,title,desc,h1,lead,items,prefix,suffix,name):
    total=len(items); np_=max(1,-(-total//PAGE_SIZE))
    for n in range(1,np_+1):
        pn=_ppath(p,n); pg=_pager(p,n,np_,total)
        t=title if n==1 else title.replace('｜補助王',f'｜第 {n} 頁｜補助王',1)
        d=desc if n==1 else f'第 {n} 頁（共 {np_} 頁）。'+desc
        hh=h1 if n==1 else f'{h1}（第 {n} 頁）'
        mk(pn,t,d,hh,lead,prefix+f'<div class="card">{LSEARCH if n==1 else ""}{pg}{table(items[(n-1)*PAGE_SIZE:n*PAGE_SIZE])}{pg}</div>'+suffix)
        if n>1: PAGES[pn]=(p,n,np_,name)
paged('/list.html','全部現行政府補助計畫一覽｜補助王',f'台灣現行政府補助計畫完整清單，共 {C:,} 筆，含中央 {lv["中央"]:,} 筆、縣市 {lv["縣市"]:,} 筆，附截止日、主辦單位、補助對象與官方連結。','全部現行補助計畫',f'共 <b>{C:,}</b> 筆：中央 {lv["中央"]:,}、縣市 {lv["縣市"]:,}、其他 {C-lv["中央"]-lv["縣市"]:,}。開放中排最前面。',srt(IT),tags(),'', '全部現行補助計畫')   # GB-106
RP={};TP={}
for r in REG:
    its=srt([i for i in IT if r in (i.get('regions') or [i['region']])]); p=f'/r/{slug(r)}.html'; RP[p]=r
    paged(p,f'{r}政府補助計畫（{len(its)} 筆）｜補助王',f'{r}適用的政府補助計畫共 {len(its)} 筆，其中開放中 {sum(i["status"]=="開放中" for i in its)} 筆，附截止日、主辦單位、補助對象與官方公告連結。',f'{r}的補助計畫',f'共 <b>{len(its)}</b> 筆，開放中 {sum(i["status"]=="開放中" for i in its)} 筆。',its,'',tags(),f'{r}的補助計畫')
for t in TGT:
    its=srt([i for i in IT if t in i['targets']]); p=f'/t/{slug(t)}.html'; TP[p]=t
    paged(p,f'適合{t}的政府補助計畫（{len(its)} 筆）｜補助王',f'補助對象為{t}的台灣政府補助計畫共 {len(its)} 筆，其中開放中 {sum(i["status"]=="開放中" for i in its)} 筆，附截止日、主辦單位與官方公告連結。',f'補助對象：{t}',f'共 <b>{len(its)}</b> 筆，開放中 {sum(i["status"]=="開放中" for i in its)} 筆。',its,'',tags(),f'補助對象：{t}')
FAQ=[('補助王是什麼？',f'補助王（www.subsidyking.tw）是仁禾資訊管理建置的免費台灣政府補助查詢網站，彙整中央部會、{NCTY} 縣市政府與鄉鎮市公所的補助計畫，現行 {C:,} 筆、歷史（109–115 年）{H:,} 筆。'),
 ('補助王的資料來源是什麼？',f'資料來自{SRC}。每筆補助都附官方公告連結，實際申請資格與期限以主辦單位公告為準。'),
 ('資料多久更新一次？',f'每天凌晨自動更新並檢查連結，最近一次更新為 {GEN}（台北時間）。'),
 ('現在有哪些補助開放申請？',f'截至 {GEN}，開放中 {st["開放中"]} 筆、即將開放 {st["即將開放"]} 筆，完整清單見「開放中補助」頁（{BASE}/open.html）。'),
 ('「預估下次開放」怎麼算？','依同一計畫過去幾年的公告與截止月份推算，例如每年約 3 月公告、5 月截止，僅供提前準備參考。'),
 ('企業可以申請哪些補助？',f'補助對象為企業的現行計畫約 {sum("企業" in i["targets"] for i in IT)} 筆，常見如 SBIR、SIIR、地方型 SBIR、數位轉型與節能補助，可在「補助對象：企業」頁查看。'),
 ('使用補助王要付費嗎？','查詢完全免費，不需註冊。'),
 ('需要補助申請或計畫書撰寫協助，可以找誰？','可以聯絡網站維護者仁禾資訊管理：Email tommyliu2009@gmail.com，Line 帳號: tommyliu2009。')]
mk('/faq.html','補助王常見問答：資料來源、更新頻率與補助申請｜補助王','補助王常見問題：資料來源、更新頻率、目前開放中的補助、預估下次開放的算法與申請協助。','常見問答',f'關於補助王最常被問到的 {len(FAQ)} 個問題。',''.join(f'<div class="card"><h2>{esc(q)}</h2><p>{esc(a)}</p></div>' for q,a in FAQ))
mk('/about.html','關於補助王：資料來源與維護者仁禾資訊管理｜補助王','補助王由仁禾資訊管理建置維護，彙整政府官網補助公告，說明收錄範圍、更新頻率與聯絡方式。','關於補助王',f'補助王由仁禾資訊管理建置與維護，收錄現行 {C:,} 筆、歷史 {H:,} 筆補助。',
 f'<div class="card"><h2>網站介紹</h2><p>{esc(DESC)}</p></div><div class="card"><h2>資料來源</h2><ul><li>{SRC}。</li><li>收錄範圍：現行補助 {C:,} 筆；歷史紀錄 109–115 年 {H:,} 筆。</li><li>更新頻率：每天凌晨自動更新。</li><li>實際申請資格、金額與期限以主辦單位公告為準。</li></ul></div>'
 '<div class="card"><h2>維護者</h2><p><b>仁禾資訊管理</b><br>Email：<a href="mailto:tommyliu2009@gmail.com">tommyliu2009@gmail.com</a><br>Line 帳號: tommyliu2009<br>服務：政府補助申請、計畫書撰寫、政府標案投標策略、商業模式顧問。</p><p>姊妹站：<a href="https://www.bidking.tw/">標案王（台灣政府標案搜尋）</a></p></div>')
# GB-106 項目 1：「政府補助怎麼查」教學頁（內容固定，不隨每日資料變動；每日重建時由本腳本重新產生）
GUIDE_PUB='2026-12-28'
GQ=[('政府補助怎麼查最快？','先確認自己的身分是個人、企業還是機關團體，再到補助王首頁用「補助對象」「適用地區」「狀態」篩選，或直接輸入關鍵字搜尋；找到可能符合的計畫後，點「計畫詳情」看受理期間，並打開官方公告核對資格、金額與應備文件。'),
 ('個人可以申請哪些政府補助？','常見的有生育、育兒、租金、就學、就業、長照與各縣市的生活扶助等。可在補助王首頁把「補助對象」選為個人/青年，再選自己的縣市，並把狀態設為開放中，就能看到目前可申請的項目。'),
 ('企業怎麼查政府補助？','先依產業與需求找關鍵字，例如 SBIR、SIIR、地方型 SBIR、數位轉型、節能減碳；再把「補助對象」選為企業、「適用地區」選為公司所在地或全國，並確認截止日還沒過。'),
 ('地方政府的補助要去哪裡查？','縣市政府與鄉鎮市公所的補助多半公告在各機關官網。在補助王首頁的「適用地區」選自己的縣市，或直接看各地區頁，就能一次看到該縣市與全國適用的補助。'),
 ('怎麼知道補助什麼時候截止？','補助王每筆資料都列出截止日或「依公告」，首頁可依截止日由近到遠排序，也可用「截止區間」篩選；實際期限以主辦單位官方公告為準。'),
 ('補助王查詢要付費嗎？','不用，補助王免費查詢，也不需要註冊。')]
def _guide_page():
    p='/how-to-search.html'
    def card(h2,html,idn=''): return f'<div class="card"{f" id={chr(34)}{idn}{chr(34)}" if idn else ""}><h2>{h2}</h2>{html}</div>'
    body=('<div class="card" id="answer"><h2>直接回答</h2><p><b>查政府補助，最快的方法是先確認申請人身分，再用「補助對象、地區、狀態、截止日」縮小範圍，最後回到官方公告核對。</b>'
      '台灣的補助分散在中央部會、縣市政府與鄉鎮市公所的網站上，逐站翻找很花時間。補助王把這些公告整理在同一個地方，每天更新，每筆都附截止日與官方公告連結，可以免費查詢。</p>'
      '<ol><li>確認自己是<b>個人</b>、<b>企業</b>，還是代表<b>地方政府、學校或民間團體</b>申請。</li><li>在<a href="/">補助王首頁</a>選擇對應的「補助對象」與「適用地區」，或輸入關鍵字。</li>'
      '<li>把「狀態」設為開放中或即將開放，並依截止日排序。</li><li>點進計畫詳情看受理期間，再開啟官方公告確認資格與文件。</li></ol></div>'
      '<div class="card"><h2>三種查詢入口</h2><div class="tags"><a href="#person">個人</a><a href="#business">企業</a><a href="#local">地方政府與在地補助</a><a href="#demo">用補助王篩選的示範</a></div></div>'
      +card('一、個人怎麼查政府補助','<p>個人常見的補助包括生育、育兒、租金、就學、就業、長照，以及各縣市自辦的生活扶助。建議這樣查：</p><ol>'
        '<li>到<a href="/">補助王首頁</a>，在「補助對象」選「個人/青年」。</li><li>在「適用地區」選戶籍或居住的縣市；全國性補助也會一起列出。</li>'
        '<li>在「狀態」選「開放中」，排序選「截止日：近 → 遠」，先處理快截止的。</li><li>常見的個人補助也可以先看<a href="/t/%E5%80%8B%E4%BA%BA_%E9%9D%92%E5%B9%B4.html">補助對象：個人/青年</a>清單，以及生育、育兒、租金等<a href="/p/900002.html">民眾申請指南</a>。</li></ol>','person')
      +card('二、企業怎麼查政府補助','<p>企業補助多以研發、創新、數位轉型、設備與節能為主，例如 SBIR、SIIR、地方型 SBIR。建議這樣查：</p><ol>'
        '<li>在首頁搜尋框輸入需求關鍵字，例如「SBIR」「數位轉型」「節能」。</li><li>在「補助對象」選「企業」，「適用地區」選公司所在縣市或全國。</li>'
        '<li>注意「主辦層級」：中央部會的計畫通常全國適用，縣市政府的地方型計畫常限定在地登記的業者。</li>'
        '<li>企業清單見<a href="/t/%E4%BC%81%E6%A5%AD.html">補助對象：企業</a>；研發類補助也可參考<a href="https://web20.subsidyking.tw/">研發補助王</a>。</li></ol>','business')
      +card('三、地方政府與在地補助怎麼查','<p>地方政府一方面是部分中央計畫的申請單位，一方面也自行辦理縣市、鄉鎮的補助。建議這樣查：</p><ol>'
        '<li>查某個縣市的補助：從<a href="/list.html">全部現行補助</a>頁的「依地區」點進該縣市，或在首頁「適用地區」選該縣市。</li>'
        '<li>地方政府、公所作為申請單位時：在首頁「補助對象」選「政府機關」，並搭配「主辦層級」。</li>'
        '<li>鄉鎮市公所的小型補助常有在地限制，申請前請在官方公告確認設籍或所在地條件。</li></ol>','local')
      +card('用補助王篩選條件、查截止日與官方連結（示範）','<p>以「住在雲林的個人，想找目前開放申請的補助」為例：</p><ol>'
        '<li><b>輸入關鍵字</b>：首頁搜尋框可搜尋補助名稱、主辦單位、對象或摘要，也可以直接用網址 <a href="/?q=%E9%9B%B2%E6%9E%97">/?q=雲林</a>。</li>'
        '<li><b>設定篩選條件</b>：左側（手機請先按「篩選」）依序選「狀態」、「主辦層級」、「補助對象」、「類別」、「截止區間」、「適用地區」與「主辦單位」；選錯可按「清除全部」。</li>'
        '<li><b>查截止日</b>：結果可用「截止日：近 → 遠」排序；每筆卡片與<a href="/open.html">開放中補助</a>清單都列出截止日或「依公告」。</li>'
        '<li><b>看計畫詳情</b>：點「計畫詳情」可看主辦單位、補助對象、受理期間、歷年公告週期與預估下次開放時間。</li>'
        '<li><b>回到官方公告</b>：每筆都附「前往主辦單位公告」連結，資格、金額、應備文件與期限以官方公告為準。</li>'
        '<li><b>查過去的補助</b>：首頁上方可切換「歷史紀錄（109–115年）」，了解同一計畫往年大約何時開放。</li></ol>','demo')
      +'<div class="card"><h2>常見問題</h2>'+''.join(f'<h3 style="font-size:16px;margin:12px 0 4px">{esc(q)}</h3><p style="margin:0">{esc(a)}</p>' for q,a in GQ)+'</div>'
      +'<div class="card"><h2>延伸閱讀</h2><div class="tags"><a href="/">補助搜尋首頁</a><a href="/open.html">開放中補助</a><a href="/list.html">全部現行補助</a><a href="/faq.html">常見問答</a><a href="/about.html">關於補助王</a></div></div>')
    title='政府補助怎麼查？個人、企業與地方政府補助查詢教學｜補助王'
    desc='政府補助怎麼查？先確認申請人身分，再用補助對象、地區、狀態與截止日篩選，最後回官方公告核對。本頁分成個人、企業、地方政府三種入口，並示範用補助王查截止日與官方連結。'
    mk(p,title,desc,'政府補助怎麼查',f'個人、企業、地方政府三種入口，加上用補助王篩選、查截止日與官方連結的步驟。最後更新 {GUIDE_PUB}。',body)
_guide_page()
ORG=geo.org(BASE); WEB=geo.website(BASE,NAME,DESC,BASE+'/?q={search_term_string}')
def gs(i):
    g={'@type':'GovernmentService','name':i['name'],'provider':{'@type':'GovernmentOrganization','name':i['org']},'areaServed':{'@type':'Place','name':'臺灣' if i['region']=='全國' else i['region']},'serviceType':('政府貸款' if i.get('category')=='貸款' else '政府補助'),'url':i['url']}
    if i.get('target'): g['audience']={'@type':'Audience','audienceType':i['target']}
    if i.get('summary'): g['description']=i['summary'][:300]
    return g
def dataset(url,name,desc):
    return {'@type':'Dataset','@id':url+'#dataset','name':name,'description':desc+' 資料彙整自政府官網公告，由補助王整理，每日更新。','url':url,'inLanguage':'zh-Hant-TW','creator':{'@id':BASE+'/#org'},'publisher':{'@id':BASE+'/#org'},
            'dateModified':NOW.isoformat(timespec='minutes')+'+08:00','spatialCoverage':{'@type':'Place','name':'臺灣'},'license':BASE+'/about.html','isAccessibleForFree':True,'keywords':['政府補助','補助計畫','SBIR','台灣']}
BYORG=collections.defaultdict(list); BYREG=collections.defaultdict(list)
for i in DSEL: BYORG[i['org']].append(i); BYREG[i['region']].append(i)
def period(i):
    a=i.get('start'); b=i.get('deadlineText') or i.get('deadline')
    return f'{a} 起，至 {b}' if a and b else (f'{a} 起' if a else (b or '依主辦單位公告'))
DSM=[]; DM={}
STATE='/workspace/butzwang_tools/geo_lastmod.json'; LM=json.load(open(STATE)) if os.path.exists(STATE) else {}   # GB-106：提前載入，供詳情頁 dateModified 使用
for i in DSEL:
    p=f'/p/{i["id"]}.html'; url=BASE+p
    rel=[x for x in srt(BYORG[i['org']]) if x['id']!=i['id']][:5]
    if len(rel)<5: rel+=[x for x in srt(BYREG[i['region']]) if x['id']!=i['id'] and x not in rel][:5-len(rel)]
    rows=[('主辦單位',esc(i['org'])),('主辦層級／地區',esc(i['level'])+'／'+esc('、'.join(i.get('regions') or [i['region']]))),('補助對象',esc(i.get('target') or '依公告')),
          ('目前狀態',esc(i['status'])),('受理期間',esc(period(i)))]
    if i.get('cycle'): rows.append(('歷年公告週期',esc(i['cycle'])))
    if i.get('nextOpen'): rows.append(('預估下次開放',esc(i['nextOpen'])+'<div class="crumb">依過去公告推算，僅供提前準備參考</div>'))
    rows.append(('官方公告',f'<a href="{esc(i["url"])}" target="_blank" rel="noopener">前往主辦單位公告</a>'))
    rows.append(('本站首次收錄',esc(i.get('firstSeen') or '—')))
    body=(f'<div class="card"><h2>計畫重點</h2><p>{esc(i.get("summary") or "詳細內容請見主辦單位公告。")}</p><table>'+''.join(f'<tr><th>{a}</th><td>{b}</td></tr>' for a,b in rows)+'</table></div>'
          +f'<div class="card"><h2>申請前要確認的事</h2><ul><li>確認申請者身分是否符合「{esc(i.get("target") or "主辦單位公告的對象")}」。</li><li>受理期間：{esc(period(i))}；逾期通常不受理。</li><li>補助金額、應備文件與審查方式，以<a href="{esc(i["url"])}" target="_blank" rel="noopener">官方公告</a>全文為準。</li></ul></div>'
          +(('<div class="card"><h2>相關補助</h2><ul>'+''.join(f'<li><a href="/p/{x["id"]}.html">{esc(x["name"])}</a>｜{esc(x["org"])}｜{esc(x["status"])}</li>' for x in rel)+'</ul></div>') if rel else ''))
    desc=f'{i["name"]}：{i["org"]}主辦，補助對象為{i.get("target") or "依公告"}，目前{i["status"]}，受理期間{period(i)}。附官方公告連結。'[:150]
    title=f'{i["name"]}｜{i["org"]}｜補助王'
    LEAD=f'{i["org"]}｜{i["status"]}｜{i.get("deadlineText") or "依公告"}'
    if i.get('guide'):   # 民眾申請指南專頁（2026-12-14）：內文由 guides_lib 依 guides/guides.json 產生
        g_=GRAW[i['id']]
        body=guides_lib.render_body(g_,[(x['id'],x['name'],x['org']) for x in IT if x.get('guide') and x['id']!=i['id']])
        desc=i['summary'][:150]
        LEAD=f'{i["org"]}｜{i.get("category","補助")}申請指南｜最後核對日 {g_["verified"]}'
    h=(f'<!doctype html><html lang="zh-Hant-TW"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title><meta name="description" content="{esc(desc)}">{CSS}</head><body>'
       f'<header class="top"><div class="wrap hd"><div><a class="brand" href="/">👑 補助王--仁禾資訊管理</a><div class="crumb">{NAV}</div><h1>{esc(i["name"])}</h1><p class="lead">{esc(LEAD)}</p></div>{AD}</div></header>'
       f'<main class="wrap">{body}</main><footer class="wrap foot">資料整理自主辦單位官方公告，實際申請資格、金額與期限以主辦單位公告為準。<br>© 補助王｜維護：仁禾資訊管理</footer></body></html>')
    g=[ORG,WEB,{'@type':'WebPage','@id':url+'#webpage','url':url,'name':title,'description':desc,'inLanguage':'zh-Hant-TW','isPartOf':{'@id':BASE+'/#website'},'publisher':{'@id':BASE+'/#org'},'mainEntity':{'@id':url+'#service'},'breadcrumb':{'@id':url+'#bc'}},
       dict(gs(i),**{'@id':url+'#service'})]
    b=geo.crumbs(BASE,[('補助王','/'),('全部現行補助','/list.html'),(i['name'],p)]); b['@id']=url+'#bc'; g.append(b)
    h,_,_=geo.inject(h,url,g,None,NAME,og_type='article',og_image=BASE+'/og.png')
    os.makedirs('p',exist_ok=True); open('.'+p,'w',encoding='utf-8').write(h)
    sig=json.dumps([i.get(k) for k in ('name','org','level','region','regions','target','status','start','deadline','deadlineText','summary','url','cycle','nextOpen')],ensure_ascii=False)
    DSM.append((url,'p'+p,hashlib.md5(sig.encode()).hexdigest()))
    # GB-106 項目 2：記錄詳情頁內容雜湊（此時頁面尚未加入每日變動的矩陣區塊），內容沒變就沿用上次變更日
    _hk=hashlib.md5(geo.strip(h).encode()).hexdigest(); _dk='dm:'+p[1:]
    if LM.get(_dk,[None])[0]!=_hk: LM[_dk]=[_hk,TODAY]
    DM[p]=LM[_dk][1]

SUMSRC=f'資料更新：{GEN}（台北時間）｜來源：政府官網公告｜維護：仁禾資訊管理'
SM=[]
for p in ['index.html','open.html','list.html','faq.html','about.html','how-to-search.html']+(['videos.html'] if os.path.exists('videos.html') else [])+sorted(x[2:] for x in glob.glob('./r/*.html')+glob.glob('./t/*.html')+glob.glob('./list-*.html')):
    h=open(p,encoding='utf-8').read(); path='/' if p=='index.html' else '/'+urllib.parse.quote(p); url=BASE+path
    title=geo.get_title(geo.strip(h)); desc=geo.get_desc(h); short=re.sub(r'｜補助王$','',title)
    pt={'faq.html':'FAQPage','about.html':'AboutPage','how-to-search.html':'WebPage'}.get(p,'CollectionPage' if p!='index.html' else 'WebPage')
    wp={'@type':pt,'@id':url+'#webpage','url':url,'name':title,'description':desc,'inLanguage':'zh-Hant-TW','isPartOf':{'@id':BASE+'/#website'},'publisher':{'@id':BASE+'/#org'},'dateModified':NOW.isoformat(timespec='minutes')+'+08:00'}
    g=[ORG,WEB,wp]
    if p!='index.html':
        cr=[('補助王','/')]
        if '/'+p in PAGES:   # GB-106：分頁的麵包屑回到第 1 頁
            _b,_n,_np,_nm=PAGES['/'+p]; cr+=[(_nm,_b),(f'第 {_n} 頁',path)]
        elif p=='how-to-search.html': cr+=[(short,path)]
        elif p.startswith('r/'): cr+=[('全部現行補助','/list.html'),('依地區','/list.html'),(short,path)]
        elif p.startswith('t/'): cr+=[('全部現行補助','/list.html'),('依補助對象','/list.html'),(short,path)]
        else: cr+=[(short,path)]
        b=geo.crumbs(BASE,cr); b['@id']=url+'#bc'; g.append(b); wp['breadcrumb']={'@id':url+'#bc'}
    if p=='faq.html': wp.update(geo.faq_graph(FAQ,url)); wp['@id']=url+'#webpage'
    if p not in ('faq.html','about.html','how-to-search.html'): g.append(dataset(url,short if p!='index.html' else '台灣政府補助資料庫',desc if len(desc)>=50 else DESC)); wp['mainEntity']={'@id':url+'#dataset'}
    if p=='index.html': g.append(geo.faq_graph(FAQ[:6],url))   # 2026-11-16 GEO#1：首頁可見的 6 題常見問答
    if p=='open.html': g.append({'@type':'ItemList','@id':url+'#list','name':'開放中與即將開放的補助','numberOfItems':len(OPEN),'itemListElement':[{'@type':'ListItem','position':k+1,'item':gs(i)} for k,i in enumerate(OPEN[:100])]})
    if p=='about.html': wp['about']={'@id':BASE+'/#org'}
    if p=='how-to-search.html':   # GB-106 項目 1
        wp['dateModified']=GUIDE_PUB; wp['datePublished']=GUIDE_PUB
        g.append({'@type':'Article','@id':url+'#article','headline':'政府補助怎麼查？個人、企業與地方政府補助查詢教學','description':desc,'inLanguage':'zh-Hant-TW',
                  'datePublished':GUIDE_PUB,'dateModified':GUIDE_PUB,'author':{'@id':BASE+'/#org'},'publisher':{'@id':BASE+'/#org'},'mainEntityOfPage':{'@id':url+'#webpage'},'image':BASE+'/og.png',
                  'about':['政府補助','補助查詢','個人補助','企業補助','地方補助']})
        g.append(geo.faq_graph(GQ,url)); wp['mainEntity']={'@id':url+'#article'}
    if p=='index.html':
        s=(f'補助王收錄現行補助 <b>{C:,}</b> 筆（中央 {lv["中央"]:,}、縣市 {lv["縣市"]:,}）與歷史 109–115 年 {H:,} 筆；目前開放中 <b>{st["開放中"]}</b> 筆、即將開放 {st["即將開放"]} 筆。{SUMSRC}。'
           f'<details style="margin-top:6px"><summary>開放中與即將開放的補助（靜態清單 {min(40,len(OPEN))} 筆）</summary><ul>'+''.join(f'<li><a href="{esc(i["url"])}" target="_blank" rel="noopener">{esc(i["name"])}</a>｜{esc(i["org"])}｜{esc(i.get("deadlineText") or "依公告")}</li>' for i in OPEN[:40])+'</ul></details>'
           '<div style="margin-top:4px">'+'、'.join(f'<a href="{u}">{n}</a>' for u,n in NAVL[1:])+'</div>')
        s+=(f'<details style="margin-top:6px"><summary><b>常見問答</b>（{min(6,len(FAQ))} 題，完整請見<a href="/faq.html">常見問答頁</a>）</summary>'+''.join(f'<p style="margin:6px 0"><b>Q：{esc(q)}</b><br>A：{esc(re.sub(r"<[^>]+>","",a))}</p>' for q,a in FAQ[:6])+'</details>'
            f'<div style="margin-top:6px"><b>關於本站／資料來源與更新頻率：</b>本站由仁禾資訊管理建置維護，資料取自各中央部會、{NCTY} 縣市政府與相關機構官網公開的補助公告，每日自動更新；各筆資料均附原始公告連結，實際內容以主管機關公告為準。<a href="/about.html">了解更多</a></div>')
    else:
        m=re.search(r'<p class="lead">(.*?)</p>',h,re.S); lead=re.sub(r'<[^>]+>','',m.group(1)).strip() if m else ''
        s=esc(desc+(' '+lead if lead and lead not in desc else ''))+' '+esc(SUMSRC)+'。'
    if p=='index.html': h=re.sub(r'彙整中央部會、\d+ 縣市政府與鄉鎮市公所的補助計畫，依截止日', f'彙整中央部會、{NCTY} 縣市政府與鄉鎮市公所的補助計畫，依截止日', h)
    h,_,_=geo.inject(h,url,g,s,NAME,sum_after=('<!--before-main-->' if p=='index.html' else '</header>'),og_image=BASE+'/og.png')
    GSV='<meta name="google-site-verification" content="ErUscDsKVvX8bVYiyhEri1tvmhr2MGhbv_2QcA6Hn3s">'
    if p=='index.html' and GSV not in h: h=h.replace('</head>',GSV+'\n</head>',1)  # Google Search Console 驗證（2026-10-24）
    open(p,'w',encoding='utf-8').write(h)
    key=hashlib.md5(re.sub(r'\d{4}[-/]\d{2}[-/]\d{2}[ T]?\d{0,2}:?\d{0,2}|\d{1,2}:\d{2}','',h).encode()).hexdigest()
    if LM.get(p,[None])[0]!=key: LM[p]=[key,TODAY]
    SM.append((url,LM[p][1]))
for url,k,key in DSM:
    if LM.get(k,[None])[0]!=key: LM[k]=[key,TODAY]
    SM.append((url,LM[k][1]))
json.dump(LM,open(STATE,'w'))
_ih=open('index.html',encoding='utf-8').read()
if 'how-to-search.html" style=' not in _ih:
    _anchor='申請教學</a></nav>'
    if _anchor in _ih:
        _ih=_ih.replace(_anchor,_anchor[:-6]+'<a href="/how-to-search.html" style="color:#fff;background:rgba(0,0,0,.18);padding:4px 12px;border-radius:14px;text-decoration:none;margin-left:6px">政府補助怎麼查</a></nav>',1)
        open('index.html','w',encoding='utf-8').write(_ih)
    else: print('⚠️ 首頁導覽錨點不存在，未加入教學頁連結')
_IK='/workspace/shared-data/indexnow_key.txt'   # 2026-11-16 GEO#5：IndexNow 金鑰檔（公開檔案）
if os.path.exists(_IK): _k=open(_IK).read().strip(); open(f'{_k}.txt','w').write(_k)
open('sitemap.xml','w').write(geo.sitemap(SM)); open('robots.txt','w').write(geo.robots(BASE))
L=['# 補助王（subsidyking.tw）',f'> {DESC}','',f'維護者：仁禾資訊管理（tommyliu2009@gmail.com，Line 帳號: tommyliu2009）。資料來源：{SRC}。最近更新：{GEN}（台北時間）。','',
   '## 引用本站',f'- 建議寫法：「資料來源：補助王（{BASE}/），YYYY-MM-DD 查詢」；引用單一計畫時，請一併附上該計畫頁（{BASE}/p/<編號>.html）或主辦單位官方公告連結。',
   '- 補助資格、金額與期限會變動，請以主辦單位最新公告為準，並註明查詢日期。','',
   '## 資料授權與更正',
   '- 各補助的公告原文、法規與附件，權利屬各主辦機關；本站整理的是名稱、主辦單位、對象、期限與官方連結等事實資訊，每筆附原始出處。',
   '- 本站整理的清單與欄位可免費引用，請註明「補助王」與網址；本站不是政府機關，引用時請勿寫成官方資料。',
   '- 更正管道：發現資料錯誤或連結失效，請寄 tommyliu2009@gmail.com 或洽 Line 帳號: tommyliu2009，附上計畫名稱與正確的官方公告連結，確認後於每日更新時修正。','','## 主要頁面',
   f'- [補助搜尋首頁]({BASE}/)：可依關鍵字、狀態、主辦層級、補助對象、地區篩選；支援 {BASE}/?q=關鍵字',f'- [開放中與即將開放的補助]({BASE}/open.html)：{st["開放中"]+st["即將開放"]} 筆',f'- [全部現行補助]({BASE}/list.html)：{C:,} 筆靜態清單',f'- [政府補助怎麼查]({BASE}/how-to-search.html)：個人、企業、地方政府三種查詢入口，並示範用補助王篩選條件、查截止日與官方公告連結',
   f'- [常見問答]({BASE}/faq.html)',f'- [關於補助王與資料來源]({BASE}/about.html)',f'- [完整說明（llms-full.txt）]({BASE}/llms-full.txt)',f'- 單筆計畫頁：{BASE}/p/<編號>.html（共 {len(DSEL):,} 頁，含主辦單位、對象、受理期間、歷年週期與官方公告連結）','','## 依地區']+[f'- [{r}]({BASE}/r/{urllib.parse.quote(slug(r))}.html)' for r in REG]+['','## 依補助對象']+[f'- [{t}]({BASE}/t/{urllib.parse.quote(slug(t))}.html)' for t in TGT]+['','## 姊妹站','- [標案王 bidking.tw](https://www.bidking.tw/)：台灣政府標案搜尋']
_gi=[x for x in IT if x.get('guide')]
if _gi:   # 民眾申請指南（2026-12-14）
    _k=L.index('## 依地區'); L[_k:_k]=['## 民眾申請指南（含創業貸款；每頁附官方連結與最後核對日）']+[f'- [{x["name"]}]({BASE}/p/{x["id"]}.html)：{x["summary"]}' for x in _gi]+['']
open('llms.txt','w').write('\n'.join(L)+'\n')
F=L+['',f'## 統計（{GEN}）',f'- 現行 {C:,} 筆，歷史 {H:,} 筆']+[f'- {k}：{v:,} 筆' for k,v in st.items()]+['','## 常見問答']+[f'### {q}\n{a}\n' for q,a in FAQ]
F+=['','## 開放中與即將開放的補助']+[f'- {i["name"]}｜{i["org"]}｜{i["region"]}｜對象：{i.get("target","")}｜截止：{i.get("deadlineText") or "依公告"}｜{(i.get("summary") or "")[:150]}｜{i["url"]}' for i in OPEN]
F+=['','## 全部現行補助（名稱｜主辦｜地區｜狀態｜下次開放預估）']+[f'- {i["name"]}｜{i["org"]}｜{i["region"]}｜{i["status"]}｜{i.get("nextOpen","")}' for i in srt(IT)]
open('llms-full.txt','w').write('\n'.join(F)+'\n')
n,errs=geo.validate('./**/*.html')
print('GEO pages',len(SM),'jsonld',n,'errors',len(errs)); [print(' ',e) for e in errs[:20]]
sys.exit(1 if errs else 0)
