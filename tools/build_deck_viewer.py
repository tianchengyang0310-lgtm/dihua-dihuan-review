#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把课件 PDF 渲染成「图 + 可展开文字层」的 HTML 阅读页，并生成课件索引。
用法：python tools/build_deck_viewer.py <仓库根目录>
需要：poppler(pdftoppm)、Pillow
"""
import os, re, sys, subprocess, tempfile, shutil, json
from multiprocessing import Pool
from PIL import Image

REPO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
DOCS = os.path.join(REPO, 'docs')
PAGES = os.path.join(DOCS, 'pages')
DECKS = os.path.join(DOCS, 'decks')
WIDTH, QUALITY = 1100, 72

SOURCES = [
    ('普通地球化学', os.path.expanduser('~/Downloads/普通地球化学2026年秋冬学期_课件')),
    ('环境过程地理学', os.path.expanduser('~/Downloads/环境过程地理学_全部课件_PDF_20261210-0004')),
]

def slug(course, stem):
    if course == '普通地球化学':
        m = re.match(r'(\d{4})-(\d{2})-(\d{2})', stem)
        return 'geo-' + ''.join(m.groups()) if m else 'geo-' + str(abs(hash(stem)) % 9999)
    m = re.match(r'(\d{2})', stem)
    return 'env-' + (m.group(1) if m else str(abs(hash(stem)) % 99))

def convert_one(args):
    jpg, out = args
    if os.path.exists(out):
        return out
    im = Image.open(jpg).convert('RGB')
    if im.width > WIDTH:
        im = im.resize((WIDTH, round(WIDTH * im.height / im.width)), Image.LANCZOS)
    im.save(out, 'WEBP', quality=QUALITY, method=4)
    return out

def pages_of(md_path):
    txt = open(md_path, encoding='utf-8').read()
    parts = re.split(r'^## 第 (\d+) 页\s*$', txt, flags=re.M)
    out = {}
    for i in range(1, len(parts), 2):
        body = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', parts[i + 1])
        body = re.sub(r'^>\s?', '', body, flags=re.M)
        out[int(parts[i])] = body.strip()
    return out

CSS = """
:root{--ink:#1f2328;--sub:#59636e;--line:#d8dee4;--accent:#1f5fa9;--bg:#fff}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.7 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
header.top{position:sticky;top:0;z-index:9;background:#fffffff2;backdrop-filter:blur(8px);
 border-bottom:1px solid var(--line);padding:10px 20px;display:flex;gap:14px;align-items:center;flex-wrap:wrap}
header.top h1{font-size:16px;margin:0;font-weight:600}
header.top .meta{color:var(--sub);font-size:13px}
header.top input{padding:6px 10px;border:1px solid var(--line);border-radius:8px;font-size:13px;min-width:220px}
header.top button{padding:6px 12px;border:1px solid var(--line);background:#fff;border-radius:8px;cursor:pointer;font-size:13px}
header.top button:hover{border-color:#9db8d6;color:var(--accent)}
nav.pages{position:fixed;left:0;top:56px;bottom:0;width:78px;overflow:auto;border-right:1px solid var(--line);
 padding:8px 6px;background:#fafbfc}
nav.pages a{display:block;text-align:center;font-size:12px;color:var(--sub);text-decoration:none;padding:3px 0;border-radius:5px}
nav.pages a:hover,nav.pages a.on{background:#e8eef6;color:var(--accent);font-weight:600}
main{margin-left:78px;padding:22px 26px 120px;max-width:1200px}
section.page{margin:0 0 30px;padding-bottom:22px;border-bottom:1px dashed var(--line)}
section.page h2{font-size:15px;color:var(--accent);margin:0 0 10px;font-weight:600}
section.page img{width:100%;max-width:1100px;display:block;border:1px solid var(--line);border-radius:8px;background:#fff}
details{margin-top:10px}
details summary{cursor:pointer;color:var(--sub);font-size:13px;user-select:none}
details pre{white-space:pre-wrap;word-break:break-word;background:#f7f9fb;border:1px solid var(--line);
 border-radius:8px;padding:12px;font-size:13.5px;line-height:1.75;max-height:520px;overflow:auto;
 font-family:inherit;margin:8px 0 0}
.hide-text details{display:none}
.hide-img img{display:none}
@media (max-width:820px){nav.pages{display:none}main{margin-left:0;padding:16px}}
"""

def build_deck(course, pdf, md, pool):
    stem = os.path.splitext(os.path.basename(pdf))[0]
    s = slug(course, stem)
    cslug = 'geo' if course == '普通地球化学' else 'env'
    outdir = os.path.join(PAGES, cslug, s)
    os.makedirs(outdir, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='deck_')
    try:
        subprocess.run(['pdftoppm', '-r', '72', '-jpeg', '-jpegopt', 'quality=90', pdf, os.path.join(tmp, 'p')],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        files = sorted(f for f in os.listdir(tmp) if f.endswith('.jpg'))
        jobs = [(os.path.join(tmp, f), os.path.join(outdir, f'p{i:03d}.webp')) for i, f in enumerate(files, 1)]
        pool.map(convert_one, jobs, chunksize=8)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    texts = pages_of(md) if os.path.exists(md) else {}
    n = len(files)
    secs, nav = [], []
    for i in range(1, n + 1):
        body = texts.get(i, '')
        nav.append(f'<a href="#p{i}" data-p="{i}">{i}</a>')
        secs.append(f'''<section class="page" id="p{i}" data-text="{re.sub(r'[<>&"]', ' ', body)[:600]}">
<h2>第 {i} 页</h2>
<img src="../pages/{cslug}/{s}/p{i:03d}.webp" alt="第 {i} 页" loading="lazy">
<details><summary>OCR 文字</summary><pre>{body.replace('&','&amp;').replace('<','&lt;') or '（本页无文字）'}</pre></details>
</section>''')
    html = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{stem} · 课件阅读</title><style>{CSS}</style></head><body>
<header class="top">
  <h1>{stem}</h1><span class="meta">{course} · {n} 页</span>
  <input id="q" placeholder="搜索本课件文字…">
  <button id="tg">显示/隐藏文字层</button>
  <a href="index.html" style="font-size:13px;color:var(--accent)">← 全部课件</a>
</header>
<nav class="pages">{''.join(nav)}</nav>
<main>{''.join(secs)}</main>
<script>
const q=document.getElementById('q'),main=document.querySelector('main');
q.oninput=()=>{{const v=q.value.trim();document.querySelectorAll('section.page').forEach(s=>{{
  s.style.display=(!v||s.dataset.text.includes(v)||s.querySelector('pre').textContent.includes(v))?'':'none';}});}};
document.getElementById('tg').onclick=()=>document.body.classList.toggle('hide-text');
document.addEventListener('keydown',e=>{{if(e.key==='ArrowRight')location.hash='p'+(parseInt(location.hash.slice(2))||1)+1;
  if(e.key==='ArrowLeft')location.hash='p'+Math.max(1,(parseInt(location.hash.slice(2))||1)-1);}});
</script></body></html>"""
    os.makedirs(DECKS, exist_ok=True)
    open(os.path.join(DECKS, f'{s}.html'), 'w', encoding='utf-8').write(html)
    return dict(course=course, stem=stem, slug=s, pages=n, html=f'decks/{s}.html')

def main():
    os.makedirs(PAGES, exist_ok=True); os.makedirs(DECKS, exist_ok=True)
    pool = Pool(4)
    out = []
    for course, folder in SOURCES:
        if not os.path.isdir(folder):
            print('缺少源目录', folder); continue
        pdfs = sorted(f for f in os.listdir(folder) if f.lower().endswith('.pdf'))
        for f in pdfs:
            stem = f[:-4]
            md = os.path.join(REPO, course, '课件Markdown', stem + '.md')
            r = build_deck(course, os.path.join(folder, f), md, pool)
            print('ok', r['slug'], r['pages'], flush=True)
            out.append(r)
    pool.close(); pool.join()
    json.dump(out, open('/tmp/decks.json', 'w'), ensure_ascii=False)
    print('decks', len(out), 'pages', sum(x['pages'] for x in out))

if __name__ == '__main__':
    main()
