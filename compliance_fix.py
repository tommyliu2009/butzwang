#!/usr/bin/env python3
"""2026-12-28 合規修正：補助王／獎補助資訊網移除「LINE 官方帳號」個人連結（line.me/ti/p/~tommyliu2009），
改以三行純文字聯絡資訊呈現。由 deploy.sh、themes/grantking/deploy_gk.sh 在 matrix_apply 之後呼叫。
用法：compliance_fix.py <網站資料夾>"""
import os, re, sys, glob
d = sys.argv[1]
AD = '<span class="rh-contact">仁禾資訊管理<br><a href="mailto:tommyliu2009@gmail.com">tommyliu2009@gmail.com</a><br>Line 帳號: tommyliu2009</span>'
n_cta = n_fab = n_same = n_txt = 0
for p in glob.glob(os.path.join(d, '**', '*.html'), recursive=True) + glob.glob(os.path.join(d, '**', '*.txt'), recursive=True):
    if '/.git/' in p.replace('\\', '/'): continue
    h0 = open(p, encoding='utf-8', errors='ignore').read(); h = h0
    h, a = re.subn(r'<a class="mx-cta"[^>]*line\.me/ti/p/~tommyliu2009[^>]*>.*?</a>', AD, h, flags=re.S); n_cta += a
    h, a = re.subn(r'<!--MX:fab--><a class="mx-fab"[^>]*line\.me/ti/p/~tommyliu2009[^>]*>.*?</a><!--/MX:fab-->', '', h, flags=re.S); n_fab += a
    h, a = re.subn(r',?\s*"sameAs":\s*\[\s*"https://line\.me/ti/p/~tommyliu2009"\s*\]', '', h); n_same += a
    h, a = re.subn(r'LINE 官方帳號[：:]?\s*<a href="https://line\.me/ti/p/~tommyliu2009"[^>]*>tommyliu2009</a>', 'Line 帳號: tommyliu2009', h); n_txt += a
    h, a = re.subn(r'LINE 官方帳號[：:]?\s*tommyliu2009', 'Line 帳號: tommyliu2009', h); n_txt += a
    # 其他殘留的個人 LINE 連結：只留文字
    h, a = re.subn(r'<a [^>]*href="https://line\.me/ti/p/~tommyliu2009"[^>]*>(.*?)</a>', r'\1', h, flags=re.S); n_txt += a
    if h != h0: open(p, 'w', encoding='utf-8').write(h)
print(f'合規修正：問診按鈕改三行文字 {n_cta}、移除浮動 LINE 按鈕 {n_fab}、移除 sameAs LINE {n_same}、其他 LINE 字樣 {n_txt}')
