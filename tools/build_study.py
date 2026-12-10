#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成「左课件 / 右讲义」对照学习页（滚动同步）"""
import os, re, sys, json, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from md2html import inline, demath, CSS

REPO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
DOCS = os.path.join(REPO, 'docs')

COURSES = {
    '普通地球化学': dict(md='普通地球化学/复习资料/普通地球化学_复习讲义.md',
                     slug='study-geochemistry.html', prefix='geo',
                     cite=r'(\d{2})-(\d{2})'),
    '环境过程地理学': dict(md='环境过程地理学/复习资料/环境过程地理学_复习讲义.md',
                      slug='study-envgeo.html', prefix='env',
                      cite=r'课件\s*(\d{1,2})'),
}

def load_decks():
    m = {}
    for course in ('geo', 'env'):
        base = os.path.join(DOCS, 'pages', course)
        if not os.path.isdir(base): continue
        for s in sorted(os.listdir(base)):
            n = len([f for f in os.listdir(os.path.join(base, s)) if f.endswith('.webp')])
            m[s] = n
    meta = {}
    for f in ('/tmp/decks.json',):
        if os.path.exists(f):
            for d in json.load(open(f)):
                meta[d['slug']] = d['stem']
    return m, meta

def find_cite(text, prefix, pat):
    """从文本里找第一个 (deck, page, range) 引用"""
    m = re.search(pat, text)
    if not m: return None
    if prefix == 'geo':
        mm, dd = m.group(1), m.group(2)
        slug = f'geo-2026{mm}{dd}'
    else:
        slug = f'env-{int(m.group(1)):02d}'
    tail = text[m.end():m.end() + 40]
    rng = re.search(r'^\s*[^\d]{0,6}第\s*(\d+)\s*[–\-~—]\s*(\d+)\s*页', tail)
    one = re.search(r'^\s*[^\d]{0,6}第\s*(\d+)\s*页', tail)
    if rng: return slug, int(rng.group(1)), (int(rng.group(1)), int(rng.group(2)))
    if one: return slug, int(one.group(1)), (int(one.group(1)), int(one.group(1)))
    return slug, 1, (1, 1)

def render_sections(md_path, prefix, pat, decks):
    src = open(md_path, encoding='utf-8').read().split('\n')
    secs, cur = [], None
    def new(level, title, deck, page, rng):
        return dict(level=level, title=title, deck=deck, page=page, rng=rng, body=[])
    in_code = False
    i = 0
    while i < len(src):
        line = src[i].rstrip()
        if line.startswith('```'):
            in_code = not in_code
            (cur['body'] if cur else secs).append('<pre><code>' if in_code else '</code></pre>')
            i += 1; continue
        if in_code:
            (cur['body'] if cur else secs).append(html.escape(line)); i += 1; continue
        m = re.match(r'^(#{1,4})\s+(.*)$', line)
        if m:
            lv, txt = len(m.group(1)), m.group(2).strip()
            if lv >= 2:
                c = find_cite(txt, prefix, pat) or (None, 1, (1, 1))
                cur = new(lv, txt, c[0], c[1], c[2])
                secs.append(cur)
            else:
                (cur['body'] if cur else secs).append(f'<h1>{inline(txt)}</h1>')
            i += 1; continue
        m = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)\s*$', line)
        if m:
            (cur['body'] if cur else secs).append(
                f'<figure><img src="figs-{prefix}/{os.path.basename(m.group(2))}" alt="{html.escape(m.group(1))}" loading="lazy"><figcaption>{inline(m.group(1))}</figcaption></figure>')
            i += 1; continue
        if line.strip().startswith('|') and i + 1 < len(src) and re.match(r'^\|[\s:|-]+\|$', src[i+1].strip()):
            head = [c.strip() for c in line.strip().strip('|').split('|')]; rows = []
            i += 2
            while i < len(src) and src[i].strip().startswith('|'):
                rows.append([c.strip() for c in src[i].strip().strip('|').split('|')]); i += 1
            t = ['<table><thead><tr>'] + [f'<th>{inline(c)}</th>' for c in head] + ['</tr></thead><tbody>']
            for r in rows:
                t.append('<tr>' + ''.join(f'<td>{inline(r[j]) if j < len(r) else ""}</td>' for j in range(len(head))) + '</tr>')
            t.append('</tbody></table>')
            (cur['body'] if cur else secs).append(''.join(t)); continue
        if line.strip().startswith('>'):
            buf = []
            while i < len(src) and src[i].strip().startswith('>'):
                buf.append(re.sub(r'^>\s?', '', src[i])); i += 1
            (cur['body'] if cur else secs).append('<blockquote>' + ''.join(f'<p>{inline(b)}</p>' for b in buf if b.strip()) + '</blockquote>')
            continue
        if re.match(r'^\s*[-*]\s+', line):
            items = []
            while i < len(src) and re.match(r'^\s*[-*]\s+', src[i]):
                items.append(re.sub(r'^\s*[-*]\s+', '', src[i])); i += 1
            (cur['body'] if cur else secs).append('<ul>' + ''.join(f'<li>{inline(x)}</li>' for x in items) + '</ul>')
            continue
        if re.match(r'^\s*\d+[.)]\s+', line):
            items = []
            while i < len(src) and re.match(r'^\s*\d+[.)]\s+', src[i]):
                items.append(re.sub(r'^\s*\d+[.)]\s+', '', src[i])); i += 1
            (cur['body'] if cur else secs).append('<ol>' + ''.join(f'<li>{inline(x)}</li>' for x in items) + '</ol>')
            continue
        if line.strip().startswith('$$'):
            (cur['body'] if cur else secs).append(f'<div class="formula">{html.escape(demath(line))}</div>')
            i += 1; continue
        if line.strip() == '---' or not line.strip():
            i += 1; continue
        (cur['body'] if cur else secs).append(f'<p>{inline(line)}</p>')
        i += 1
    return [s for s in secs if isinstance(s, dict)]

STYLE = """
body{margin:0;background:#fff;color:#1f2328;font:15px/1.75 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
.study{display:flex;align-items:flex-start;max-width:1680px;margin:0 auto}
.slide-pane{position:sticky;top:0;height:100vh;flex:0 0 44%;max-width:44%;background:#f4f6f8;
 border-right:1px solid #d8dee4;display:flex;flex-direction:column;padding:14px 16px;box-sizing:border-box}
.slide-head{font-size:13px;color:#59636e;display:flex;justify-content:space-between;gap:10px;margin-bottom:8px}
.slide-head b{color:#1f5fa9;font-weight:600}
.slide-box{flex:1;display:flex;align-items:center;justify-content:center;min-height:0}
.slide-box img{max-width:100%;max-height:100%;object-fit:contain;border:1px solid #d8dee4;border-radius:8px;background:#fff;box-shadow:0 4px 18px #1f232814}
.pager{display:flex;align-items:center;justify-content:center;gap:10px;margin-top:10px}
.pager button{border:1px solid #d8dee4;background:#fff;border-radius:8px;padding:6px 14px;cursor:pointer;font-size:13px}
.pager button:hover{border-color:#9db8d6;color:#1f5fa9}
.pager .num{font-variant-numeric:tabular-nums;color:#59636e;font-size:13px;min-width:90px;text-align:center}
.rail{display:flex;flex-wrap:wrap;gap:4px;justify-content:center;margin-top:8px;max-height:64px;overflow:auto}
.rail a{font-size:11px;color:#59636e;text-decoration:none;padding:2px 5px;border-radius:4px;background:#fff;border:1px solid #e3e8ee}
.rail a:hover,.rail a.on{background:#1f5fa9;color:#fff;border-color:#1f5fa9}
.text-pane{flex:1;min-width:0;padding:28px 40px 140px;max-width:960px}
.text-pane h1{font-size:28px;margin:0 0 6px}
.lead{color:#59636e;font-size:14px;margin-bottom:26px}
section.sec{border-left:3px solid transparent;padding-left:16px;margin:0 0 34px;transition:border-color .15s}
section.sec.active{border-left-color:#1f5fa9}
section.sec h2{font-size:21px;margin:0 0 10px;padding-bottom:6px;border-bottom:1px solid #e3e8ee}
section.sec h3{font-size:17px;margin:0 0 8px;color:#243b53}
section.sec h4{font-size:15.5px;margin:16px 0 6px;color:#334e68}
section.sec p{margin:8px 0}
section.sec ul,section.sec ol{margin:8px 0;padding-left:1.4em}
section.sec li{margin:3px 0}
section.sec table{border-collapse:collapse;width:100%;margin:12px 0;font-size:14px}
section.sec th,section.sec td{border:1px solid #d8dee4;padding:7px 9px;text-align:left;vertical-align:top}
section.sec th{background:#eef3f9}
section.sec img{max-width:100%;border:1px solid #d8dee4;border-radius:6px;margin:10px 0}
section.sec blockquote{margin:10px 0;padding:8px 14px;border-left:3px solid #1f5fa9;background:#f3f7fb;color:#33414f}
section.sec code{background:#f6f8fa;padding:2px 5px;border-radius:4px;font-size:.9em}
section.sec td:first-child,section.sec th:first-child{white-space:nowrap}
.formula{background:#f8f9fb;border:1px solid #d8dee4;border-radius:8px;padding:12px;text-align:center;font-family:ui-monospace,Menlo,monospace;overflow-x:auto;margin:10px 0}
.tag{display:inline-block;font-size:12px;color:#1f5fa9;background:#eaf1f9;border-radius:20px;padding:1px 9px;margin-left:8px;vertical-align:middle}
@media (max-width:900px){
 .study{display:block}
 .slide-pane{position:sticky;top:0;height:46vh;flex:none;max-width:none;border-right:0;border-bottom:1px solid #d8dee4;z-index:5}
 .text-pane{padding:20px 18px 80px}
}
"""

JS = """
const secs=[...document.querySelectorAll('section.sec')];
const img=document.getElementById('slide'), label=document.getElementById('deckLabel'),
      num=document.getElementById('pageNum'), rail=document.getElementById('rail'),
      open=document.getElementById('openDeck');
let curDeck=null,curPage=1,range=[1,1];
function src(deck,p){return `pages/${deck.slice(0,3)}/${deck}/p${String(p).padStart(3,'0')}.webp`;}
function set(deck,page,rng,stem){
  if(!deck){return;}
  range=rng||[page,page];
  curDeck=deck;curPage=Math.min(Math.max(page,range[0]),range[1]);
  img.src=src(deck,curPage);
  label.textContent=stem||deck;
  num.textContent=`第 ${curPage} / ${pageCounts[deck]||'?'} 页`;
  open.href=`decks/${deck}.html#p${curPage}`;
  rail.innerHTML='';
  const a=Math.max(1,range[0]-2), b=Math.min(pageCounts[deck]||range[1],range[1]+2);
  for(let p=a;p<=b;p++){const el=document.createElement('a');el.textContent=p;el.href='#';
    el.className=(p===curPage?'on':'');el.onclick=e=>{e.preventDefault();go(p);};rail.appendChild(el);}
}
function go(p){if(!curDeck)return;curPage=Math.min(Math.max(p,1),pageCounts[curDeck]||1);img.src=src(curDeck,curPage);
  num.textContent=`第 ${curPage} / ${pageCounts[curDeck]||'?'} 页`;open.href=`decks/${curDeck}.html#p${curPage}`;
  [...rail.children].forEach(a=>a.classList.toggle('on',a.textContent==String(curPage)));}
document.getElementById('prev').onclick=()=>go(curPage-1);
document.getElementById('next').onclick=()=>go(curPage+1);
document.addEventListener('keydown',e=>{
  if(e.target.tagName==='INPUT')return;
  if(e.key==='ArrowLeft'){go(curPage-1);e.preventDefault();}
  if(e.key==='ArrowRight'){go(curPage+1);e.preventDefault();}});
const io=new IntersectionObserver(es=>{
  es.forEach(en=>{if(en.isIntersecting){en.target.classList.add('active');
    const d=en.target.dataset.deck;if(d)set(d,+en.target.dataset.page,
      en.target.dataset.rng.split('-').map(Number),en.target.dataset.stem);}
    else en.target.classList.remove('active');});
},{rootMargin:'-15% 0px -70% 0px',threshold:0});
secs.forEach(s=>io.observe(s));
const first=secs.find(s=>s.dataset.deck);
if(first)set(first.dataset.deck,+first.dataset.page,first.dataset.rng.split('-').map(Number),first.dataset.stem);
"""

def build(course, cfg, decks, meta, prefix):
    md = os.path.join(REPO, cfg['md'])
    secs = render_sections(md, prefix, cfg['cite'], decks)
    # 补全 deck/stem
    out = []
    pagesjs = {k: v for k, v in decks.items()}
    for s in secs:
        d = s['deck']
        if d and d not in decks: d = None
        s['deck'] = d
        stem = meta.get(d, d or '')
        cls = f"sec lv{s['level']}"
        rng = f"{s['rng'][0]}-{s['rng'][1]}"
        tag = ''
        if d:
            if d.startswith('geo-'):
                short = d[8:12] + '-' + d[12:14]
            else:
                short = '课件 ' + d.split('-')[1]
            span = f'{s["rng"][0]}' if s["rng"][0] == s["rng"][1] else f'{s["rng"][0]}–{s["rng"][1]}'
            tag = f'<span class="tag">{short} · 第 {span} 页</span>'
        title = f"<h{s['level']}>{inline(s['title'])}{tag}</h{s['level']}>"
        out.append(f'<section class="{cls}" data-deck="{d or ""}" data-page="{s["page"]}" data-rng="{rng}" data-stem="{html.escape(stem or "")}">{title}{"".join(s["body"])}</section>')
    first = next((x for x in secs if x['deck']), None)
    init_src = f"pages/{first['deck'][:3]}/{first['deck']}/p{first['page']:03d}.webp" if first else ""
    init_label = html.escape(meta.get(first['deck'], first['deck'])) if first else "—"
    init_num = f"第 {first['page']} / {decks.get(first['deck'], '?')} 页" if first else "—"
    init_open = f"decks/{first['deck']}.html#p{first['page']}" if first else "#"
    init_rail = ''.join(f'<a href="#" class="{"on" if p==first["page"] else ""}">{p}</a>'
                        for p in range(max(1, first['rng'][0]-2), min(decks.get(first['deck'], 1), first['rng'][1]+2)+1)) if first else ''
    html_doc = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{course} · 对照学习</title><style>{CSS}{STYLE}</style></head><body>
<div class="study">
<aside class="slide-pane">
  <div class="slide-head"><span>课件：<b id="deckLabel">{init_label}</b></span><a id="openDeck" href="{init_open}" style="color:#1f5fa9;text-decoration:none">打开整份课件 →</a></div>
  <div class="slide-box"><img id="slide" src="{init_src}" alt="课件当前页"></div>
  <div class="pager"><button id="prev">◀ 上一页</button><span class="num" id="pageNum">{init_num}</span><button id="next">下一页 ▶</button></div>
  <div class="rail" id="rail">{init_rail}</div>
</aside>
<main class="text-pane">
<h1>{course} · 对照学习</h1>
<p class="lead">左边是课件原页，右边是讲义；<b>往下滚，左边自动翻到对应页</b>。也可以点左边的页码自己翻，或用 ← / → 键。</p>
{''.join(out)}
<p class="lead" style="margin-top:60px">← <a href="index.html">返回首页</a> · <a href="decks/index.html">全部课件</a></p>
</main></div>
<script>const pageCounts={json.dumps(pagesjs,ensure_ascii=False)};{JS}</script>
</body></html>"""
    out_path = os.path.join(DOCS, cfg['slug'])
    open(out_path, 'w', encoding='utf-8').write(html_doc)
    print('wrote', out_path, 'sections', len(out))

if __name__ == '__main__':
    decks, meta = load_decks()
    for course, cfg in COURSES.items():
        build(course, cfg, decks, meta, cfg['prefix'])
