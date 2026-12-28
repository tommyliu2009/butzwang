#!/usr/bin/env python3
"""獎補助資訊網（www.grantking.tw）產生器。
讀補助王同一次建置產生的 data.json（同一資料庫），輸出完全不同結構、版面、文字的靜態網站到 /workspace/grant-king。
每頁 canonical 指向本站自身網址。摘要用 rewrite.py 快取的改寫版，沒有則用原文。
用法：python3 build_theme.py [--dry-run]（dry-run 輸出到 /tmp/grant-king-dry）"""
import os,sys,json,re,shutil,html,hashlib,datetime,collections,urllib.parse
H=os.path.dirname(os.path.abspath(__file__)); SRC='/workspace/butzwang'
DRY='--dry-run' in sys.argv; OUT='/tmp/grant-king-dry' if DRY else '/workspace/grant-king'
BASE='https://www.grantking.tw'; NAME='獎補助資訊網'; GA='G-7374EDFKBH'
D=json.load(open(f'{SRC}/data.json')); IT=D['items']; GEN=D.get('generated','')
CACHE=json.load(open(f'{H}/summary_cache.json')) if os.path.exists(f'{H}/summary_cache.json') else {}
TODAY=datetime.date.today().isoformat(); E=html.escape
def summ(i): return (CACHE.get(str(i['id'])) or {}).get('s') or i.get('summary') or ''
URLRE=re.compile(r'(https?://\S+|www\.\S+)')
def sents(t): return [x.strip(' ；;，,') for x in re.split(r'[。；;\n]',URLRE.sub('',t or '')) if len(x.strip())>3]
def pick(i,pat): 
    out=[];[out.append(x) for x in sents(summ(i))+sents(i.get('summary')) if re.search(pat,x) and x not in out]; return out[:4]
AMT=r'(\d[\d,\.]*\s*(萬|億|千)?\s*元|上限|最高補助|補助比例|補助額度|每案|獎金|\d+\s*%)'
DOC=r'(檢附|應備|文件|計畫書|申請表|證明|切結書|企劃書)'
def q(s): return urllib.parse.quote(s)
def oslug(o): return 'org-'+hashlib.md5(o.encode()).hexdigest()[:8]
AUD={'企業':('business','企業與商家'),'民間團體':('nonprofit','協會・社區・民間團體'),'學校/研究':('academic','學校與研究單位'),
     '個人/青年':('individual','個人・青年・學生'),'政府機關':('public','政府機關與公所'),'其他':('others','其他對象')}
ORD={'開放中':0,'即將開放':1,'常態性/依公告':2,'已截止':3}
def srt(x): return sorted(x,key=lambda i:(ORD.get(i['status'],4),i.get('deadline') or '9999'))
ST=collections.Counter(i['status'] for i in IT)
ORGS=collections.defaultdict(list)
for i in IT: ORGS[i['org']].append(i)
BIGORG=sorted([o for o,v in ORGS.items() if len(v)>=3],key=lambda o:-len(ORGS[o]))
# 2026-12-01：為所有主管機關產生頁面（不再限 3 筆以上），避免週報／對象頁連到不存在的機關頁
ALLORG=sorted(ORGS.keys(),key=lambda o:-len(ORGS[o]))
AD=('<div class="adbox"><b>仁禾資訊管理</b><br><a href="mailto:tommyliu2009@gmail.com">tommyliu2009@gmail.com</a><br>'
    'Line 帳號: tommyliu2009</div>')
MENU=[('/','首頁'),('/search.html','找獎補助'),('/deadlines.html','截止日曆'),('/weekly.html','每週摘要'),('/agencies/','依主管機關'),('/audiences/','依申請對象'),('/guide.html','申請指南'),('/glossary.html','名詞解釋'),('/qa.html','常見問答'),('/about-data.html','關於本站')]
ORGJ={"@type":"Organization","@id":BASE+"/#publisher","name":"仁禾資訊管理","email":"tommyliu2009@gmail.com","url":BASE+"/"}
pages=[]; PLM_KEY={}
# 2026-11-16 GEO#11/14：搜尋引擎驗證碼（使用者從 Search Console／Bing 取得後填入 /workspace/shared-data/site_verification.json，不填就不輸出）
_VF='/workspace/shared-data/site_verification.json'; _V=(json.load(open(_VF)).get('www.grantking.tw',{}) if os.path.exists(_VF) else {})
VERMETA=''.join(f'<meta name="{k}" content="{E(v)}">' for k,v in (('google-site-verification',_V.get('google')),('msvalidate.01',_V.get('bing'))) if v)
def ld(*objs): return '<script type="application/ld+json">'+json.dumps({"@context":"https://schema.org","@graph":list(objs)},ensure_ascii=False)+'</script>'
def crumbs(path,trail):
    items=[{"@type":"ListItem","position":1,"name":NAME,"item":BASE+"/"}]+[{"@type":"ListItem","position":k+2,"name":n,"item":BASE+u} for k,(u,n) in enumerate(trail)]
    vis=' / '.join(['<a href="/">首頁</a>']+[f'<a href="{u}">{E(n)}</a>' for u,n in trail[:-1]]+[E(trail[-1][1])]) if trail else ''
    return {"@type":"BreadcrumbList","@id":BASE+path+"#crumbs","itemListElement":items},vis
def page(path,title,desc,body,graph=(),trail=None,lead='',h1=None):
    bc,vis=crumbs(path,trail) if trail else (None,'')
    g=[ORGJ]+list(graph)+([bc] if bc else [])
    nav=''.join(f'<a href="{u}"{" class=on" if u==path else ""}>{n}</a>' for u,n in MENU)
    full=f'''<!doctype html><html lang="zh-Hant-TW"><head><meta charset="utf-8">
<script async src="https://www.googletagmanager.com/gtag/js?id={GA}"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{GA}');</script>
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(title)}</title><meta name="description" content="{E(desc)}">
<link rel="canonical" href="{BASE}{path}"><meta property="og:type" content="website"><meta property="og:site_name" content="{NAME}"><meta property="og:locale" content="zh_TW">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{BASE}{path}"><meta property="og:image" content="{BASE}/og.png">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{E(title)}"><meta name="twitter:description" content="{E(desc)}"><meta name="twitter:image" content="{BASE}/og.png">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect x='2' y='2' width='60' height='60' rx='8' fill='%238b6937'/%3E%3Ctext x='32' y='29' font-size='24' font-weight='900' fill='white' text-anchor='middle' font-family='sans-serif'%3E補%3C/text%3E%3Ctext x='32' y='55' font-size='24' font-weight='900' fill='white' text-anchor='middle' font-family='sans-serif'%3E助%3C/text%3E%3C/svg%3E">
{VERMETA if path=='/' else ''}<link rel="stylesheet" href="/gk.css?v={hashlib.md5(open(H+'/gk.css','rb').read()).hexdigest()[:6]}">{ld(*g)}</head><body>
<div class="util"><div class="in"><span>臺灣公部門獎勵・補助計畫整理平台</span><span>資料更新 {E(GEN)}（台北時間）</span></div></div>
<header class="mast"><div class="in"><a class="logo" href="/"><span class="seal" aria-hidden="true"><i>補</i><i>助</i></span><span><b>{NAME}</b><small>Taiwan Grant &amp; Award Information</small></span></a>{AD}</div>
<nav class="menu"><div class="in">{nav}</div></nav></header>
<main class="in body">{('<div class="crumb">'+vis+'</div>') if vis else ''}{('<h1>'+E(h1 or title.split(' – ')[0])+'</h1>') if path!='/' else ''}{('<p class="lead">'+lead+'</p>') if lead else ''}{body}</main>
<footer class="foot"><div class="in cols"><div><b>{NAME}</b><small class="en">Taiwan Grant &amp; Award Information</small><p>以主管機關、申請對象與截止日期三種角度整理臺灣中央與地方的獎補助公告，協助企業與團體掌握申請時機。</p></div>
<div><b>瀏覽</b>{''.join(f'<a href="{u}">{n}</a>' for u,n in MENU[1:6])}</div><div><b>說明</b>{''.join(f'<a href="{u}">{n}</a>' for u,n in MENU[6:])}<a href="/sitemap.xml">網站地圖</a></div></div>
<div class="in copy">© {NAME}｜仁禾資訊管理　各計畫內容以主管機關正式公告為準。</div></footer></body></html>'''
    assert '劉靜渡' not in full
    p=OUT+(path+'index.html' if path.endswith('/') else path); os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w').write(full); pages.append(path)
    PLM_KEY[path]=hashlib.md5(re.sub(r'\d{4}[-/]\d{2}[-/]\d{2}([ T]\d{1,2}:\d{2})?|\d{1,2}:\d{2}|gk\.css\?v=\w+','',full).encode()).hexdigest()
def rows(items,show_org=True):
    t='<table class="gt"><thead><tr><th>狀態</th><th>計畫名稱</th>'+('<th class="m-hide">主管機關</th>' if show_org else '')+'<th>收件截止</th></tr></thead><tbody>'
    for i in items:
        t+=(f'<tr><td><span class="st s{ORD.get(i["status"],4)}">{E(i["status"])}</span></td><td><a href="/grants/{i["id"]}.html">{E(i["name"])}</a>'
            f'<div class="sm">{E(i["region"])}・{E(i.get("target") or "")[:40]}</div></td>'+(f'<td class="m-hide"><a href="/agencies/{oslug(i["org"])}.html">{E(i["org"])}</a></td>' if show_org else '')+f'<td class="dl">{E(i.get("deadlineText") or "依公告")}</td></tr>')
    return t+'</tbody></table>'
def itemlist(path,items,name):
    return {"@type":"ItemList","@id":BASE+path+"#list","name":name,"numberOfItems":len(items),"itemListElement":[{"@type":"ListItem","position":k+1,"url":f"{BASE}/grants/{i['id']}.html","name":i['name']} for k,i in enumerate(items[:50])]}
if os.path.isdir(OUT):
    for d in ('grants','agencies','audiences'): shutil.rmtree(f'{OUT}/{d}',ignore_errors=True)
os.makedirs(OUT,exist_ok=True)
for f in ('gk.css','og.png'): shutil.copy2(f'{H}/{f}',f'{OUT}/{f}')
shutil.copy2(f'{SRC}/data.js',f'{OUT}/data.js')
open(f'{OUT}/CNAME','w').write('www.grantking.tw\n')
FAQ=[('這個網站整理了哪些獎補助？',f'目前收錄 {len(IT):} 項仍可查詢的獎勵與補助計畫，主辦單位涵蓋中央各部會、直轄市與縣市政府，以及鄉鎮市區公所。'),
('我要怎麼找到符合自己條件的計畫？','可以從「依申請對象」選擇企業、民間團體、學校或個人，再從「依主管機關」縮小範圍；想掌握時程則看「截止日曆」，依月份排列各計畫的收件截止日。'),
('狀態欄的「開放中」「即將開放」「常態性/依公告」代表什麼？','開放中表示目前在收件期間；即將開放表示已公告但尚未開始收件；常態性/依公告表示全年受理或尚未公布明確時程，需留意主管機關公告。'),
('多久更新一次？','每天清晨自動彙整各機關官網與公開平台的新公告後重新產生網頁，頁首會顯示最後更新時間（台北時間）。'),
('可以直接在這裡送件嗎？','不行。本站只做整理與導覽，每個計畫頁都附主管機關原始公告連結，申請表件與送件方式請依原公告辦理。'),
('「預估下次開放」是怎麼來的？','依同一計畫過去幾年的公告與截止時間推算，只供規劃參考，實際仍以主管機關最新公告為準。'),
('需要有人協助規劃或撰寫申請文件怎麼辦？','可聯繫頁面上的仁禾資訊管理（tommyliu2009@gmail.com、Line 帳號: tommyliu2009）。')]
def faqld(path): return {"@type":"FAQPage","@id":BASE+path+"#faq","mainEntity":[{"@type":"Question","name":a,"acceptedAnswer":{"@type":"Answer","text":b}} for a,b in FAQ]}
def faqhtml(n=None): return '<div class="faq">'+''.join(f'<details><summary>{E(a)}</summary><p>{E(b)}</p></details>' for a,b in FAQ[:n])+'</div>'
ABOUT=(f'<section class="box" id="about"><h2>關於本站・資料來源與更新頻率</h2><ul><li><b>資料來源：</b>中央部會、各縣市政府與鄉鎮市區公所官方網站公告，並參考政府新聞稿與公開彙整平台。</li>'
       f'<li><b>更新頻率：</b>每日清晨自動更新一次，最近一次為 {E(GEN)}（台北時間）。</li><li><b>收錄規模：</b>現行計畫 {len(IT):} 項，其中開放收件 {ST["開放中"]} 項、即將開放 {ST["即將開放"]} 項；另保存 109–115 年歷史資料 {D.get("histCount",0):} 筆。</li>'
       '<li><b>維運：</b>仁禾資訊管理。內容若與主管機關公告不同，以主管機關公告為準。</li></ul></section>')
OPEN=srt([i for i in IT if i['status'] in ('開放中','即將開放')])
NEW=sorted(IT,key=lambda i:i.get('firstSeen') or '',reverse=True)[:10]
DS='WebSite'
web={"@type":"WebSite","@id":BASE+"/#site","url":BASE+"/","name":NAME,"alternateName":"Taiwan Grant & Award Information","inLanguage":"zh-Hant-TW","publisher":{"@id":BASE+"/#publisher"},"potentialAction":{"@type":"SearchAction","target":{"@type":"EntryPoint","urlTemplate":BASE+"/search.html?k={search_term_string}"},"query-input":"required name=search_term_string"}}
dset={"@type":"Dataset","@id":BASE+"/#dataset","name":"臺灣公部門獎補助計畫目錄","description":f"整理臺灣中央與地方政府獎勵、補助計畫 {len(IT):} 項，含主管機關、申請對象、收件截止日與狀態，每日更新。","url":BASE+"/","license":"https://creativecommons.org/licenses/by/4.0/","isAccessibleForFree":True,"creator":{"@id":BASE+"/#publisher"},"dateModified":TODAY,"spatialCoverage":"臺灣","keywords":["獎補助","政府補助","獎勵計畫","補助申請"]}
aud_counts=collections.Counter(t for i in IT for t in i.get('targets',[]))
home=(f'<h1>{NAME}：臺灣政府獎勵與補助計畫查詢</h1><section class="band"><form action="/search.html"><label>快速搜尋獎補助</label><input name="k" placeholder="輸入關鍵字，例如：數位轉型、文化、青年創業"><button>搜尋</button></form></section>'
 f'<section class="kpi"><div><b>{ST["開放中"]}</b>項 收件中</div><div><b>{ST["即將開放"]}</b>項 即將開放</div><div><b>{len(ORGS)}</b>個 主管機關分類</div><div><b>{len(IT):}</b>項 現行計畫</div></section>'
 f'<p class="lead">{NAME}以「誰主辦、誰能申請、何時截止」三個角度，整理臺灣中央與地方政府的獎勵與補助公告，每天更新一次。</p>'
 f'<section class="box"><h2>收件中與即將開放</h2>{rows(OPEN[:15])}<p class="more"><a href="/deadlines.html">查看完整截止日曆 →</a></p></section>'
 '<div class="two"><section class="box"><h2>依申請對象瀏覽</h2><ul class="tiles">'+''.join(f'<li><a href="/audiences/{AUD[k][0]}.html">{AUD[k][1]}<span>{aud_counts[k]}</span></a></li>' for k in AUD if aud_counts[k])+'</ul></section>'
 '<section class="box"><h2>補助件數最多的主管機關</h2><ul class="tiles">'+''.join(f'<li><a href="/agencies/{oslug(o)}.html">{E(o)}<span>{len(ORGS[o])}</span></a></li>' for o in BIGORG[:12])+'</ul><p class="more"><a href="/agencies/">全部主管機關 →</a></p></section></div>'
 f'<section class="box"><h2>最近新增</h2>{rows(NEW)}</section>'
 '<section class="box"><h2>第一次申請？</h2><p>從確認資格、準備公司登記與財務文件，到撰寫計畫書與送件，請看<a href="/guide.html">申請流程與準備文件清單</a>；看不懂公告用語時，可查<a href="/glossary.html">獎補助名詞解釋</a>。</p></section>'
 f'<section class="box"><h2>常見問答</h2>{faqhtml(4)}<p class="more"><a href="/qa.html">更多問答 →</a></p></section>{ABOUT}'+'<!--MX:related--><section class="box mx-box mx-related" aria-label="延伸資源"><h2>延伸資源</h2><ul><li><a href="/about-data.html">關於本站與資料來源</a>：資料來源、更新頻率、收錄規模與維運單位說明。</li><li><a href="https://www.subsidyking.tw/">補助王</a>：全台政府補助資料庫</li><li><a href="https://web20.subsidyking.tw/">研發補助王</a>：SBIR 與研發補助</li><li><a href="https://web7.subsidyking.tw/">節能補助王</a>：節能與設備汰換補助</li><li><a href="https://news.subsidyking.tw/">台灣政府補助新聞網</a>：最新政府補助新聞與公告</li><li><a href="https://web18.subsidyking.tw/">仁禾資訊管理</a>：補助申請與標案備標顧問</li></ul></section><!--/MX:related-->')
page('/',f'{NAME}｜臺灣政府獎勵與補助計畫查詢・截止日曆','獎補助資訊網是一份臺灣公部門獎勵與補助公告的目錄，從主管機關、申請對象、收件截止日三個角度編排，涵蓋中央部會、縣市政府與鄉鎮市區公所。可依截止日曆、每週摘要與對象分類瀏覽，每一筆都附原始公告連結，方便核對資格與送件時程。',home,[web,dset,itemlist('/',OPEN,'收件中與即將開放的獎補助'),faqld('/')])
# 搜尋頁（前端篩選，資料來自同一份 data.js）
page('/search.html',f'找獎補助 – {NAME}','輸入關鍵字，即時篩選臺灣政府獎勵與補助計畫，可依狀態、主管層級與地區縮小範圍。',
 '<div class="sbar"><input id="k" placeholder="關鍵字"><select id="st"><option value="">全部狀態</option><option>開放中</option><option>即將開放</option><option>常態性/依公告</option><option>已截止</option></select><select id="lv"><option value="">全部層級</option><option>中央</option><option>縣市</option><option>鄉鎮市</option><option>民間/其他</option></select></div><p id="n" class="sm"></p><table class="gt"><thead><tr><th>狀態</th><th>計畫名稱</th><th class="m-hide">主管機關</th><th>收件截止</th></tr></thead><tbody id="tb"></tbody></table>'
 '<script src="/data.js"></script><script>const A=window.BZW_DATA.items,O={"開放中":0,"即將開放":1,"常態性/依公告":2,"已截止":3},e=s=>(s||"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",\'"\':"&quot;"}[c]));A.sort((a,b)=>(O[a.status]??4)-(O[b.status]??4)||(a.deadline||"9").localeCompare(b.deadline||"9"));'
 'const k=document.getElementById("k");k.value=new URLSearchParams(location.search).get("k")||"";function r(){const w=k.value.trim().toLowerCase(),s=st.value,l=lv.value;const f=A.filter(i=>(!s||i.status==s)&&(!l||i.level==l)&&(!w||(i.name+i.org+(i.target||"")+(i.summary||"")+i.region).toLowerCase().includes(w)));n.textContent="符合 "+f.length+" 項（最多顯示 200 項）";'
 'tb.innerHTML=f.slice(0,200).map(i=>`<tr><td><span class="st s${O[i.status]??4}">${e(i.status)}</span></td><td><a href="/grants/${i.id}.html">${e(i.name)}</a><div class="sm">${e(i.region)}・${e((i.target||"").slice(0,40))}</div></td><td class="m-hide">${e(i.org)}</td><td class="dl">${e(i.deadlineText||"依公告")}</td></tr>`).join("")}[k,st,lv].forEach(x=>x.addEventListener("input",r));r();</script>',
 [{"@type":"SearchResultsPage","@id":BASE+"/search.html#page","name":"找獎補助"}],[('/search.html','找獎補助')])
# 截止日曆
bym=collections.defaultdict(list)
for i in IT:
    d=i.get('deadline') or ''
    if d>=TODAY: bym[d[:7]].append(i)
cal=''.join(f'<section class="box month"><h2>{m[:4]} 年 {int(m[5:])} 月截止（{len(v)} 項）</h2><ol class="tl">'+''.join(f'<li><time>{E(i["deadline"][5:])}</time><a href="/grants/{i["id"]}.html">{E(i["name"])}</a><span class="sm">{E(i["org"])}</span></li>' for i in sorted(v,key=lambda i:i['deadline']))+'</ol></section>' for m,v in sorted(bym.items())[:12])
calitems=sorted([i for v in bym.values() for i in v],key=lambda i:i['deadline'])
page('/deadlines.html',f'獎補助截止日曆 – {NAME}','依月份排列尚未截止的臺灣政府獎勵與補助計畫，掌握每項計畫的收件截止日，提早準備申請文件。',cal or '<p>目前沒有已公告截止日的計畫。</p>',[itemlist('/deadlines.html',calitems,'依截止日排列的獎補助')],[('/deadlines.html','截止日曆')],'只列出已公布截止日期、且尚未截止的計畫；常態受理或未公告日期者請用<a href="/search.html">找獎補助</a>查詢。')
# 主管機關
page('/agencies/',f'依主管機關瀏覽獎補助 – {NAME}','依中央部會、縣市政府與公所等主管機關分類瀏覽獎勵與補助計畫，查看各機關目前受理與即將開放的項目。',
 '<ul class="tiles wide">'+''.join(f'<li><a href="/agencies/{oslug(o)}.html">{E(o)}<span>{len(ORGS[o])}</span></a></li>' for o in ALLORG)+'</ul>',[],[('/agencies/','依主管機關')],f'共 {len(ALLORG)} 個主管機關；其中 {len(BIGORG)} 個有 3 項以上計畫。每一個被引用的機關都有獨立頁面。')
for o in ALLORG:
    v=srt(ORGS[o]); op=sum(1 for i in v if i['status']=='開放中'); p=f'/agencies/{oslug(o)}.html'
    rel=[x for x in ALLORG if x!=o and (x[:3]==o[:3])][:6]
    page(p,f'{o}獎補助計畫 – {NAME}',f'{o}主管的獎勵與補助計畫共 {len(v)} 項，目前收件中 {op} 項，附收件截止日與原始公告連結。',
     rows(v,False)+(('<section class="box"><h2>相關機關</h2><ul class="tiles">'+''.join(f'<li><a href="/agencies/{oslug(x)}.html">{E(x)}<span>{len(ORGS[x])}</span></a></li>' for x in rel)+'</ul></section>') if rel else ''),
     [{"@type":"GovernmentOrganization","name":o},itemlist(p,v,f'{o}獎補助')],[('/agencies/','依主管機關'),(p,o)],f'{E(o)}目前列管 {len(v)} 項計畫，其中 {op} 項收件中。')
# 申請對象
for k,(s,lab) in AUD.items():
    v=srt([i for i in IT if k in i.get('targets',[])])
    if not v: continue
    p=f'/audiences/{s}.html'
    if k=='企業':
        TH=[('研發與創新','研發|創新|SBIR|SIIR|技術'),('數位轉型與AI','數位|AI|智慧|雲端|資訊'),('節能減碳與綠色','節能|減碳|淨零|綠|能源|環保'),('行銷與國際拓展','行銷|拓銷|展覽|國際|出口|品牌'),('人才培訓與僱用','人才|培訓|訓練|僱用|就業|職'),('創業與青年','創業|青年|新創'),('地方產業與商圈','商圈|地方|產業園|觀光|農')]
        opn=[i for i in v if i['status'] in ('開放中','即將開放')]
        bz=(f'<section class="box"><h2>企業申請前先看三件事</h2><ol><li>先確認公司規模與產業別：多數計畫限中小企業，部分限定製造業、服務業或特定區域設籍。</li><li>注意自籌款比例：企業類補助多需配合自籌，申請前先評估現金流。</li><li>研發與數位類計畫審查重計畫書，建議至少預留一個月準備。</li></ol></section>'
            f'<section class="box"><h2>現在可以申請（{len(opn)} 項）</h2>{rows(opn[:60])}</section>')
        for tn,pat in TH:
            tv=[i for i in v if re.search(pat,i['name']+(i.get('target') or ''))]
            if not tv: continue
            bz+=f'<section class="box"><h2>{tn}類（{len(tv)} 項）</h2><ul class="cols2">'+''.join(f'<li><a href="/grants/{i["id"]}.html">{E(i["name"])}</a> <span class="sm">{E(i["org"])}・{E(i["status"])}</span></li>' for i in tv[:12])+'</ul></section>'
        bz+='<section class="box"><h2>依主管層級</h2><ul>'+''.join(f'<li>{lv}：{n} 項</li>' for lv,n in collections.Counter(i['level'] for i in v).most_common())+'</ul><p class="more"><a href="/search.html">用關鍵字搜尋全部企業計畫 →</a></p></section>'
        page(p,f'企業可申請的政府補助：依主題整理 – {NAME}',f'依研發、數位轉型、節能減碳、行銷拓展、人才、創業與地方產業七大主題，整理企業可申請的政府獎勵與補助 {len(v)} 項。',bz,[itemlist(p,opn,'企業現在可申請的獎補助'),{"@type":"Audience","audienceType":lab}],[('/audiences/','依申請對象'),(p,lab)],f'共 {len(v)} 項，先列現在可以申請的計畫，其餘依主題分類。')
        continue
    page(p,f'適合{lab}的獎補助 – {NAME}',f'整理適合{lab}申請的政府獎勵與補助計畫 {len(v)} 項，依收件狀態與截止日排序。',rows(v[:300]),[itemlist(p,v,f'{lab}可申請的獎補助'),{"@type":"Audience","audienceType":lab}],[('/audiences/','依申請對象'),(p,lab)],f'共 {len(v)} 項，先列收件中與即將開放者（最多顯示 300 項）。')
page('/audiences/',f'依申請對象瀏覽獎補助 – {NAME}','依企業、民間團體、學校研究單位、個人青年等申請身分，找出可以申請的政府獎勵與補助。',
 '<ul class="tiles wide">'+''.join(f'<li><a href="/audiences/{AUD[k][0]}.html">{AUD[k][1]}<span>{aud_counts[k]}</span></a></li>' for k in AUD if aud_counts[k])+'</ul>',[],[('/audiences/','依申請對象')])
def _clip(t,n):
    t=URLRE.sub('',t or '').strip()
    return t if len(t)<=n else t[:n].rstrip('，,、；; ')+'…'
def who_sentence(i,tg,rg,amt):
    nm=_clip(i.get('name') or '',60); org=i.get('org') or '主管機關'
    tgt=_clip(i.get('target') or '',80); st=i.get('status') or ''
    h=int(hashlib.md5(str(i['id']).encode()).hexdigest(),16)
    if tgt:
        lead=[f'「{nm}」由{org}辦理，公告寫明的申請對象是「{tgt}」，送件前先逐項核對自己是否屬於這個範圍。',
              f'{org}主辦的「{nm}」，開放給「{tgt}」申請；資格若有疑義，以主管機關公告全文的解釋為準。',
              f'想申請{org}的「{nm}」，先看公告所列的申請對象「{tgt}」，確認單位性質、規模或身分都符合再準備文件。'][h%3]
    else:
        lead=f'「{nm}」由{org}辦理，公告未另外列出申請對象，請直接向{org}確認是否符合資格。'
    parts=[lead]
    if tg: parts.append('以申請人身分來看，本站將它歸入'+'、'.join(f'「{t}」' for t in tg)+'可申請的計畫。')
    if rg and rg!='全國': parts.append(f'適用地區為{rg}，通常限於在{rg}設籍、設立或執行的申請案。')
    elif rg=='全國': parts.append('適用地區為全國，各地申請人都可以提出。')
    if amt: parts.append(f'補助內容方面，公告摘要提到「{_clip(amt[0],50)}」。')
    dl=i.get('deadlineText') or ''
    if st=='開放中': parts.append('目前正在收件'+('，截止日為 '+dl if dl else '')+'。')
    elif st=='即將開放': parts.append('目前尚未開始收件'+('，受理開始日為 '+i['start'] if i.get('start') else '')+'。')
    elif st=='已截止': parts.append('本期收件已截止，可留意'+org+'之後是否再公告下一期。')
    elif st=='常態性/依公告': parts.append('屬於常態受理或依公告辦理的計畫，送件前請先向'+org+'確認是否仍在受理。')
    return ''.join(parts)
# 單筆計畫頁
for i in IT:
    p=f'/grants/{i["id"]}.html'; s=summ(i); sib=[x for x in srt(ORGS[i['org']]) if x['id']!=i['id']][:5]
    kv=[('主管機關',f'<a href="/agencies/{oslug(i["org"])}.html">{E(i["org"])}</a>'),('辦理層級',E(i['level'])),('適用地區',E(i['region'])),('申請對象',E(i.get('target') or '')),('收件截止',E(i.get('deadlineText') or '依公告')),('目前狀態',E(i['status']))]
    if i.get('cycle'): kv.append(('歷年辦理週期',E(i['cycle'])))
    if i.get('nextOpen'): kv.append(('下次開放（推估）',E(i['nextOpen'])))
    elig=[x for x in [i.get('target'),('身分類別：'+'、'.join(i.get('targets') or [])) if i.get('targets') else '',('適用地區：'+i['region']) if i.get('region') else ''] if x]
    amt=pick(i,AMT); docs=pick(i,DOC)
    # 2026-11-16 GEO#12：白話申請資格與常見不符合情形（只用資料庫既有欄位與官方摘要句子改寫，不另外推測）
    ELIG=r'(資格|對象|限|須|需|應|符合|設籍|設立|登記|立案|未滿|以上|以下|年滿|不得|排除)'
    elsent=[x for x in pick(i,ELIG) if x not in amt and x not in docs][:3] if len(sents(s))>1 else []
    rg=('、'.join(i.get('regions') or [])) or i.get('region') or ''
    plain=[]
    # 2026-12-28 GEO #9：原本每頁相同的模板句「申請者的身分要和這段文字相符」，改成依該計畫的名稱、主管機關、申請對象、對象類別、地區、狀態、截止日與補助內容組合
    _tg=[t for t in (i.get('targets') or []) if t!='其他']
    plain.append(who_sentence(i,_tg,rg,amt))
    plain+= [f'公告摘要提到：{x}。' for x in elsent]
    miss=[]
    if i.get('target'): miss.append(f'申請者不屬於「{i["target"][:60]}」所列對象。')
    if rg and rg!='全國': miss.append(f'申請者不在{rg}，或計畫不在當地執行。')
    if i.get('deadline'): miss.append(f'超過收件截止日 {i["deadline"]} 才送件。')
    if i.get('start') and i['status']=='即將開放': miss.append(f'在受理開始日 {i["start"]} 之前送件。')
    if i['status']=='已截止': miss.append('本期已截止；要等下一期公告再申請。')
    if docs: miss.append('應備文件不齊或使用舊年度表件（公告提到的文件見下方）。')
    miss.append('未依公告指定方式送件（線上系統、郵寄或臨櫃），或未在通知期限內補件。')
    tm=[x for x in [('收件截止：'+i['deadlineText']) if i.get('deadlineText') else '',('歷年辦理週期：'+URLRE.sub('',i['cycle'])) if i.get('cycle') else '',URLRE.sub('',i['nextOpen']) if i.get('nextOpen') else ''] if x]
    gf=[(f'「{i["name"]}」由哪個機關主辦？',f'由{i["org"]}主辦，辦理層級為{i["level"]}，適用地區為{i["region"]}。')]
    if i.get('target'): gf.append((f'誰可以申請「{i["name"]}」？',f'公告所列申請對象為：{i["target"]}。實際資格條件請以主管機關公告為準。'))
    gf.append(('目前的收件狀態與截止日？',f'目前狀態為「{i["status"]}」'+(f'，收件截止為 {i["deadlineText"]}' if i.get('deadlineText') else '，截止日依主管機關公告')+'。'))
    if amt: gf.append(('補助金額或額度是多少？','公告摘要提到：'+'；'.join(amt)+'。'))
    if i.get('nextOpen'): gf.append(('下次大概什麼時候開放？',URLRE.sub('',i['nextOpen'])+'（依歷年公告推估，僅供參考）。'))
    det=('<section class="box"><h2>誰可以申請？（白話說明）</h2><ul>'+''.join(f'<li>{E(x)}</li>' for x in plain)+'</ul><p class="sm">以上依公告摘要與資料庫欄位整理，實際資格以主管機關公告全文為準。</p></section>' if plain else '')+\
        ('<section class="box"><h2>哪些情況常常不符合？</h2><ul>'+''.join(f'<li>{E(x)}</li>' for x in miss)+'</ul></section>')+\
        ('<section class="box"><h2>補助多少錢？</h2><ul>'+''.join(f'<li>{E(x)}</li>' for x in amt)+'</ul></section>' if amt else '')+\
        ('<section class="box"><h2>要準備哪些文件？</h2><ul>'+''.join(f'<li>{E(x)}</li>' for x in docs)+'</ul><p class="sm">完整文件以公告為準，通用清單見<a href="/guide.html">申請指南</a>。</p></section>' if docs else '')+\
        ('<section class="box"><h2>什麼時候截止？下次何時開放？</h2><ul>'+''.join(f'<li>{E(x)}</li>' for x in tm)+'</ul></section>' if tm else '')+\
        '<section class="box"><h2>還有哪些常見問題？</h2><div class="faq">'+''.join(f'<details><summary>{E(a)}</summary><p>{E(b)}</p></details>' for a,b in gf)+'</div></section>'
    gfl={"@type":"FAQPage","@id":BASE+p+"#faq","mainEntity":[{"@type":"Question","name":a,"acceptedAnswer":{"@type":"Answer","text":b}} for a,b in gf]}
    body=(f'<section class="box"><h2>這個計畫補助什麼？</h2><p>{E(s)}</p></section><table class="kv">'+''.join(f'<tr><th>{a}</th><td>{b}</td></tr>' for a,b in kv)+'</table>'+det+
          f'<p><a class="btn" href="{E(i["url"])}" target="_blank" rel="noopener nofollow">前往主管機關公告</a>　<a href="/guide.html">申請前準備清單</a></p>'
          +(('<section class="box"><h2>同一機關還有哪些計畫？</h2><ul>'+''.join(f'<li><a href="/grants/{x["id"]}.html">{E(x["name"])}</a>（{E(x["status"])}）</li>' for x in sib)+'</ul></section>') if sib else ''))
    g={"@type":"MonetaryGrant","@id":BASE+p+"#grant","name":i['name'],"description":s,"url":BASE+p,"funder":{"@type":"GovernmentOrganization","name":i['org']},"sameAs":i['url']}
    gs={"@type":"GovernmentService","@id":BASE+p+"#service","name":i['name'] or (i['org']+' 獎補助計畫'),"serviceType":"政府獎勵・補助計畫","description":(s+('（收件截止：'+i['deadlineText']+'）' if i.get('deadlineText') else '')).strip(),
        "provider":{"@type":"GovernmentOrganization","name":i['org']},"serviceOperator":{"@type":"GovernmentOrganization","name":i['org']},
        "areaServed":{"@type":"AdministrativeArea","name":('臺灣' if i.get('region') in ('全國','',None) else i['region'])},"url":BASE+p,"sameAs":i['url'],"isRelatedTo":{"@id":BASE+p+"#grant"}}
    if i.get('target'): gs["audience"]={"@type":"Audience","audienceType":i['target'][:200]}
    if i.get('targets'): gs["category"]=list(i['targets'])
    page(p,f'{i["name"]}｜{i["org"]} – {NAME}',f'{i["org"]}「{i["name"]}」：{s[:80]}',body,[g,gs,gfl],[('/agencies/'+oslug(i['org'])+'.html',i['org']),(p,(i['name'] or i['org']+' 獎補助計畫')[:30])],h1=f'{i["name"] or i["org"]+" 獎補助計畫"}：誰可以申請？什麼時候截止？')
GUIDE='''<section class="box"><h2>一、申請流程</h2><ol class="steps"><li><b>確認資格</b>：核對公告中的申請對象、設立年限、所在地區、產業別與是否有重複申請限制。</li><li><b>確認時程</b>：記下收件起訖日、是否分梯次，以及線上系統或紙本郵寄的截止時間（郵戳或送達為準）。</li><li><b>下載表件</b>：自主管機關公告頁下載最新年度的申請須知、計畫書格式與切結書，不要沿用舊年度格式。</li><li><b>撰寫計畫書</b>：寫清楚現況問題、執行內容、時程、預算編列與預期效益（可量化指標）。</li><li><b>編列經費</b>：區分補助款與自籌款，依須知的科目與比例上限編列。</li><li><b>送件與補件</b>：依指定方式送件，留意補件通知期限。</li><li><b>審查與簽約</b>：可能有書面審查、簡報或實地訪視；核定後依規定簽約、執行與核銷。</li></ol></section>
<section class="box"><h2>二、常見準備文件清單</h2><ul class="check"><li>申請表與計畫書（依當年度格式）</li><li>公司或商業登記證明、立案證書（團體）</li><li>負責人身分證明文件影本</li><li>最近年度財務報表或營業稅申報資料</li><li>無欠稅證明（依主管機關要求）</li><li>勞保或投保人數證明（若資格與員工數有關）</li><li>經費預算表與報價單</li><li>切結書、個資同意書、利益迴避聲明等</li><li>其他佐證：專利、合作意向書、過往成果</li></ul><p class="sm">實際應備文件以各計畫申請須知為準。</p></section>
<section class="box"><h2>三、提高通過率的小提醒</h2><ul><li>提早兩到四週開始準備，預留用印與補件時間。</li><li>計畫目標要對應主管機關的政策方向與評分項目。</li><li>預算合理且有報價佐證，避免集中在單一科目。</li><li>送件前再對一次頁數、格式與簽章。</li></ul></section>'''
page('/guide.html',f'政府補助申請流程與準備文件清單 – {NAME}','從確認資格、時程、撰寫計畫書、編列經費到送件審查，一頁看懂政府獎補助申請流程與常見應備文件。',GUIDE,
 [{"@type":"HowTo","name":"政府獎補助申請流程","step":[{"@type":"HowToStep","name":n} for n in ['確認資格','確認時程','下載表件','撰寫計畫書','編列經費','送件與補件','審查與簽約']]}],[('/guide.html','申請指南')])
GL=[('補助','政府對特定對象或活動提供部分經費，通常需提出計畫並配合自籌款。'),('獎勵','對已有成果或符合條件者給予獎金或獎項，多數不需配合款。'),('捐助','政府對民間團體或財團法人辦理公益事務提供的經費支持。'),
('自籌款','申請者自行負擔的經費，常以占總經費一定比例為門檻。'),('配合款','與自籌款相近，指申請者須搭配補助款投入的資金。'),('梯次','同一年度分次受理收件，每梯次有各自的截止日。'),
('核定','主管機關審查通過並確認補助金額的程序。'),('核銷','計畫執行後，依規定檢附單據與成果報告請領或結算補助款。'),('SBIR','小型企業創新研發計畫，由經濟部及各地方政府辦理，補助中小企業研發。'),
('SIIR','服務業創新研發計畫，協助服務業者開發新服務或新營運模式。'),('計畫書','說明執行內容、時程、預算與預期效益的申請文件，是審查主要依據。'),('KPI／量化指標','可衡量的成果目標，例如營收成長、新增就業或服務人次。'),
('期中／期末報告','執行期間或結束時提交的進度與成果報告。'),('利益迴避','審查或執行人員與申請者有利害關係時應迴避的規定。'),('常態性受理','全年隨到隨審、沒有固定截止日的計畫。')]
page('/glossary.html',f'獎補助名詞解釋 – {NAME}','補助、獎勵、自籌款、梯次、核定、核銷、SBIR 等政府獎補助常見用語的白話解釋。',
 '<dl class="gl">'+''.join(f'<dt id="g{k}">{E(a)}</dt><dd>{E(b)}</dd>' for k,(a,b) in enumerate(GL))+'</dl>',
 [{"@type":"DefinedTermSet","@id":BASE+"/glossary.html#terms","name":"獎補助名詞","hasDefinedTerm":[{"@type":"DefinedTerm","name":a,"description":b} for a,b in GL]}],[('/glossary.html','名詞解釋')])
page('/qa.html',f'常見問答 – {NAME}',f'{NAME}的收錄範圍、更新頻率、狀態說明與使用方式等常見問題。',faqhtml(),[faqld('/qa.html')],[('/qa.html','常見問答')])
page('/about-data.html',f'關於本站與資料來源 – {NAME}',f'{NAME}的資料來源、更新頻率、收錄規模與維運單位說明。',ABOUT+f'<section class="box"><h2>聯絡我們</h2>{AD}</section>',[dset],[('/about-data.html','關於本站')])
# 每週摘要（2026-11-02 GEO #11）：本週新開放／即將截止；每天重產本週頁，過去週次保留
_td=datetime.date.today(); _iy,_iw,_=_td.isocalendar(); WK=f'{_iy}-W{_iw:02d}'; _mon=_td-datetime.timedelta(days=_td.weekday()); _sun=_mon+datetime.timedelta(days=6)
NEWW=srt([i for i in IT if (i.get('firstSeen') or '')>=_mon.isoformat() and i['status']!='已截止'])
END14=(_td+datetime.timedelta(days=14)).isoformat()
SOON=sorted([i for i in IT if TODAY<=(i.get('deadline') or '')<=END14],key=lambda i:i['deadline'])
UPC=srt([i for i in IT if i['status']=='即將開放'])
wb=(f'<p class="lead">{_mon.month}/{_mon.day}–{_sun.month}/{_sun.day} 這一週：本週新收錄且仍可申請 {len(NEWW)} 項、未來 14 天內截止 {len(SOON)} 項、即將開放 {len(UPC)} 項。資料更新 {E(GEN)}（台北時間），每天自動重算。</p>'
    f'<section class="box"><h2>本週新開放／新收錄（{len(NEWW)} 項）</h2>{rows(NEWW[:80]) if NEWW else "<p>本週目前沒有新收錄的計畫。</p>"}</section>'
    f'<section class="box"><h2>即將截止：{_td.month}/{_td.day} 起 14 天內（{len(SOON)} 項）</h2>{rows(SOON[:80]) if SOON else "<p>未來 14 天沒有已公告截止日的計畫。</p>"}</section>'
    f'<section class="box"><h2>即將開放（{len(UPC)} 項）</h2>{rows(UPC[:40]) if UPC else "<p>目前沒有已公告即將開放的計畫。</p>"}</section>')
os.makedirs(f'{OUT}/weekly',exist_ok=True)
OLDW=sorted([f[:-5] for f in os.listdir(f'{OUT}/weekly') if re.match(r'\d{4}-W\d{2}\.html$',f) and f[:-5]!=WK],reverse=True)
arch='<section class="box"><h2>過去各週摘要</h2><ul>'+''.join(f'<li><a href="/weekly/{w}.html">{w[:4]} 年第 {int(w[6:])} 週</a></li>' for w in OLDW[:52])+'</ul></section>' if OLDW else ''
wtitle=f'本週新開放與即將截止的政府補助（{_mon.month}/{_mon.day}–{_sun.month}/{_sun.day}）'
wdesc=f'{_iy} 年第 {_iw} 週獎補助摘要：本週新開放 {len(NEWW)} 項、14 天內截止 {len(SOON)} 項、即將開放 {len(UPC)} 項，附主管機關與收件截止日。'
wl=[itemlist('/weekly.html',NEWW+SOON,'本週新開放與即將截止的獎補助')]
page(f'/weekly/{WK}.html',f'{wtitle} – {NAME}',wdesc,wb+'<p class="more"><a href="/weekly.html">最新一週摘要 →</a></p>',wl,[('/weekly.html','每週摘要'),(f'/weekly/{WK}.html',f'{_iy} 年第 {_iw} 週')])
page('/weekly.html',f'{wtitle} – {NAME}',wdesc,wb+arch,wl,[('/weekly.html','每週摘要')])
pages.extend(f'/weekly/{w}.html' for w in OLDW)
# robots / sitemap / llms
_IK='/workspace/shared-data/indexnow_key.txt'   # 2026-11-16 GEO#14：IndexNow 金鑰檔（公開檔案，供 Bing 驗證）
if os.path.exists(_IK): _k=open(_IK).read().strip(); open(f'{OUT}/{_k}.txt','w').write(_k)
open(f'{OUT}/robots.txt','w').write(''.join(f'User-agent: {b}\nAllow: /\n\n' for b in ['GPTBot','OAI-SearchBot','ChatGPT-User','PerplexityBot','ClaudeBot','Claude-SearchBot','anthropic-ai','Google-Extended','Googlebot','Bingbot','Applebot-Extended','CCBot','meta-externalagent','Amazonbot','*'])+f'Sitemap: {BASE}/sitemap.xml\n')
# 2026-12-28 GEO #7：lastmod 只在該頁內容或狀態真的變動時才更新。
# 雜湊只忽略「每次建置都會變、但不代表內容改變」的欄位：頁首「資料更新」時間、Dataset 的 dateModified、CSS 版本號；
# 截止日、狀態等日期仍計入雜湊，所以截止日或狀態改變時 lastmod 會更新。
# 舊狀態檔用的是「去掉所有日期」的雜湊，若舊雜湊仍相符，視為內容未變並沿用原 lastmod（一次性轉換）。
_LMF=f'{H}/gk_lastmod.json'; _LM=json.load(open(_LMF)) if os.path.exists(_LMF) else {}
def _fpath(p): return OUT+(p+'index.html' if p.endswith('/') else p)
def _h_new(t): return hashlib.md5(re.sub(r'資料更新 \d{4}-\d{2}-\d{2} \d{1,2}:\d{2}|"dateModified": ?"[^"]*"|gk\.css\?v=\w+','',t).encode()).hexdigest()
def _h_old(t): return hashlib.md5(re.sub(r'\d{4}[-/]\d{2}[-/]\d{2}([ T]\d{1,2}:\d{2})?|\d{1,2}:\d{2}|gk\.css\?v=\w+','',t).encode()).hexdigest()
for _p in pages:
    _fp=_fpath(_p)
    if not os.path.exists(_fp): continue
    _t=open(_fp,encoding='utf-8').read(); _n=_h_new(_t); _prev=_LM.get(_p)
    if _prev and _prev[0] in (_n,_h_old(_t)): _LM[_p]=[_n,_prev[1]]
    else: _LM[_p]=[_n,TODAY]
# 2026-12-28 GEO #9：已截止的計畫頁與舊週報頁不列入 sitemap（頁面保留，供既有連結存取）
_CLOSED={f'/grants/{i["id"]}.html' for i in IT if i.get('status')=='已截止'}
_OLDWK={f'/weekly/{w}.html' for w in OLDW}
SM=[p for p in pages if p not in _CLOSED and p not in _OLDWK]
if not DRY: json.dump(_LM,open(_LMF,'w'))
open(f'{OUT}/sitemap.xml','w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{BASE}{p}</loc><lastmod>{(_LM.get(p) or [0,TODAY])[1]}</lastmod></url>\n' for p in SM)+'</urlset>\n')
print(f'sitemap：列入 {len(SM)} 頁（產生 {len(pages)} 頁；移出已截止計畫頁 {len(_CLOSED & set(pages))}、舊週報頁 {len(_OLDWK & set(pages))}）')
open(f'{OUT}/llms.txt','w').write(f'''# {NAME}（Taiwan Grant & Award Information，www.grantking.tw）
> 臺灣公部門獎勵與補助計畫目錄：以主管機關、申請對象與截止日期整理中央部會、縣市政府與鄉鎮市區公所的公告，現行 {len(IT):} 項，每日清晨更新（最近：{GEN}，台北時間）。

最後更新：{GEN[:10] or TODAY}（{GEN or TODAY}，台北時間）。下方清單中的日期皆為各計畫的「收件截止日」，不是本站更新日。

維運：仁禾資訊管理（tommyliu2009@gmail.com，Line 帳號: tommyliu2009）。各計畫內容以主管機關公告為準。

## 瀏覽方式
- [找獎補助（關鍵字搜尋）]({BASE}/search.html)
- [截止日曆]({BASE}/deadlines.html)：依月份列出未截止計畫
- [每週摘要：本週新開放／即將截止]({BASE}/weekly.html)
- [依主管機關]({BASE}/agencies/)：{len(ALLORG)} 個機關分類
- [依申請對象]({BASE}/audiences/)：企業、民間團體、學校研究、個人青年、政府機關
- 單一計畫頁：{BASE}/grants/<編號>.html，含主管機關、對象、截止日、狀態、原始公告連結

## 說明
- [完整計畫清單（llms-full.txt）]({BASE}/llms-full.txt)
- [申請流程與準備文件清單]({BASE}/guide.html)
- [獎補助名詞解釋]({BASE}/glossary.html)
- [常見問答]({BASE}/qa.html)
- [關於本站與資料來源]({BASE}/about-data.html)

## 目前收件中（節錄，日期為收件截止日）
'''+''.join(f'- [{i["name"]}]({BASE}/grants/{i["id"]}.html)：{i["org"]}，收件截止 {i.get("deadlineText") or "依公告"}\n' for i in OPEN[:30]))
open(f'{OUT}/llms-full.txt','w').write(f"# {NAME} 完整計畫清單（www.grantking.tw）\n> 現行 {len(IT):} 項，最後更新 {GEN or TODAY}（台北時間）；各項「截止」為收件截止日。各計畫以主管機關公告為準。\n\n"+''.join(f"## {i['name']}\n- 頁面：{BASE}/grants/{i['id']}.html\n- 主管機關：{i['org']}（{i['level']}，{i['region']}）\n- 狀態：{i['status']}；截止：{i.get('deadlineText') or '依公告'}\n- 申請對象：{i.get('target') or '依公告'}\n- 摘要：{URLRE.sub('',summ(i))}\n\n" for i in srt(IT)))
print(f'{NAME}：產生 {len(pages)} 頁，改寫摘要使用 {sum(1 for i in IT if str(i["id"]) in CACHE)}/{len(IT)} 筆 → {OUT}'+('（dry-run）' if DRY else ''))
