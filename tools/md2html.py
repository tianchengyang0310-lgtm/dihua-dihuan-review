#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Markdown → 单页 HTML（无外部依赖，内联 CSS，含侧边目录）"""
import re, os, sys, html

CSS = """
:root{--ink:#1f2328;--sub:#59636e;--line:#d8dee4;--bg:#fff;--accent:#1f5fa9;--code:#f6f8fa;}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
 font:16px/1.75 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif}
.wrap{display:flex;max-width:1280px;margin:0 auto;padding:0 24px;gap:36px}
nav.toc{position:sticky;top:0;align-self:flex-start;max-height:100vh;overflow:auto;
 width:260px;flex:0 0 260px;padding:24px 0;font-size:14px;line-height:1.6;border-right:1px solid var(--line)}
nav.toc a{color:var(--sub);text-decoration:none;display:block;padding:3px 0}
nav.toc a:hover{color:var(--accent)}
nav.toc a.h2{font-weight:600;margin-top:10px;color:var(--ink)}
nav.toc a.h3{padding-left:14px}
main{flex:1;min-width:0;padding:32px 0 120px}
h1{font-size:30px;line-height:1.35;margin:8px 0 24px;padding-bottom:14px;border-bottom:2px solid var(--line)}
h2{font-size:22px;margin:44px 0 14px;padding-bottom:8px;border-bottom:1px solid var(--line)}
h3{font-size:18px;margin:30px 0 10px;color:#243b53}
h4{font-size:16px;margin:22px 0 8px;color:#334e68}
p{margin:10px 0}
a{color:var(--accent)}
blockquote{margin:16px 0;padding:10px 16px;border-left:4px solid var(--accent);
 background:#f3f7fb;color:#33414f;border-radius:0 6px 6px 0}
blockquote p{margin:4px 0}
ul,ol{padding-left:1.5em;margin:10px 0}
li{margin:4px 0}
code{background:var(--code);padding:2px 5px;border-radius:4px;font-size:.9em;
 font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
pre{background:var(--code);padding:14px 16px;border-radius:8px;overflow:auto;border:1px solid var(--line)}
pre code{background:none;padding:0}
table{border-collapse:collapse;width:100%;margin:18px 0;font-size:14.5px}
th,td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
th{background:#eef3f9;font-weight:600}
tr:nth-child(even) td{background:#fafbfc}
img{max-width:100%;height:auto;display:block;margin:16px auto;border:1px solid var(--line);border-radius:6px}
figure{margin:22px 0;text-align:center}
figcaption{font-size:13px;color:var(--sub);margin-top:6px}
hr{border:0;border-top:1px solid var(--line);margin:34px 0}
.formula{background:#f8f9fb;border:1px solid var(--line);border-radius:8px;padding:14px;
 text-align:center;font-family:ui-monospace,Menlo,monospace;font-size:15px;overflow-x:auto}
.tags{color:var(--sub);font-size:13px}
@media (max-width:920px){.wrap{display:block;padding:0 16px}nav.toc{position:static;width:auto;flex:none;
 max-height:none;border-right:0;border-bottom:1px solid var(--line);padding:16px 0}}
@media print{nav.toc{display:none}.wrap{display:block}main{padding:0}}
"""

def demath(s):
    s = s.strip().strip('$')
    s = re.sub(r'\\frac\{([^{}]*)\}\{([^{}]*)\}', r'(\1)/(\2)', s)
    s = re.sub(r'\\sqrt\{([^{}]*)\}', r'√(\1)', s)
    rep = {r'\times':'×', r'\cdot':'·', r'\pm':'±', r'\approx':'≈', r'\leq':'≤', r'\geq':'≥',
           r'\rightarrow':'→', r'\Delta':'Δ', r'\delta':'δ', r'\mu':'μ', r'\sigma':'σ',
           r'\log':'log', r'\ln':'ln', r'\quad':' ', r'\;':' ', r'\left':'', r'\right':'',
           r'\mathrm':'', r'\text':'', r'\,':' '}
    for k, v in sorted(rep.items(), key=lambda x: -len(x[0])): s = s.replace(k, v)
    s = s.replace('^{', '^').replace('_{', '_').replace('}', '').replace('{', '')
    return re.sub(r'\s+', ' ', s).replace('\\', '')

def inline(t):
    out = html.escape(t)
    out = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', out)
    out = re.sub(r'`([^`]+)`', r'<code>\1</code>', out)
    return out

def convert(md_path, out_path, title, subtitle, img_prefix):
    src = open(md_path, encoding='utf-8').read().split('\n')
    body, toc = [], []
    i, in_code, in_math = 0, False, False
    skipped_h1 = False
    while i < len(src):
        line = src[i].rstrip()
        if line.startswith('```'):
            in_code = not in_code
            body.append('<pre><code>' if in_code else '</code></pre>')
            i += 1; continue
        if in_code:
            body.append(html.escape(line)); i += 1; continue
        if line.strip().startswith('$$'):
            block = [line.strip()]
            if line.count('$$') % 2 == 1:
                i += 1
                while i < len(src) and '$$' not in src[i]:
                    block.append(src[i].strip()); i += 1
                if i < len(src): block.append(src[i].strip())
            body.append(f'<div class="formula">{html.escape(demath(" ".join(block)))}</div>')
            i += 1; continue
        m = re.match(r'^(#{1,4})\s+(.*)$', line)
        if m:
            lv, txt = len(m.group(1)), m.group(2).strip()
            if lv == 1 and not skipped_h1:
                skipped_h1 = True          # 标题已由页面模板渲染，跳过 md 里的第一个 h1
                i += 1; continue
            anchor = f'h{len(toc)}'
            body.append(f'<h{lv} id="{anchor}">{inline(txt)}</h{lv}>')
            if lv in (2, 3):
                toc.append((lv, anchor, re.sub(r'[*`]', '', txt)))
            i += 1; continue
        if line.strip() == '---':
            body.append('<hr>'); i += 1; continue
        if line.strip().startswith('|') and i + 1 < len(src) and re.match(r'^\|[\s:|-]+\|$', src[i+1].strip()):
            head = [c.strip() for c in line.strip().strip('|').split('|')]
            rows = []
            i += 2
            while i < len(src) and src[i].strip().startswith('|'):
                rows.append([c.strip() for c in src[i].strip().strip('|').split('|')]); i += 1
            t = ['<table><thead><tr>'] + [f'<th>{inline(c)}</th>' for c in head] + ['</tr></thead><tbody>']
            for r in rows:
                t.append('<tr>' + ''.join(f'<td>{inline(r[j]) if j < len(r) else ""}</td>' for j in range(len(head))) + '</tr>')
            t.append('</tbody></table>')
            body.append(''.join(t)); continue
        m = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)\s*$', line)
        if m:
            alt, p = m.group(1), m.group(2)
            p = img_prefix + os.path.basename(p)
            body.append(f'<figure><img src="{html.escape(p)}" alt="{html.escape(alt)}">'
                        f'<figcaption>{inline(alt)}</figcaption></figure>')
            i += 1; continue
        if line.strip().startswith('>'):
            buf = []
            while i < len(src) and src[i].strip().startswith('>'):
                buf.append(re.sub(r'^>\s?', '', src[i])); i += 1
            body.append('<blockquote>' + ''.join(f'<p>{inline(b)}</p>' for b in buf if b.strip()) + '</blockquote>')
            continue
        m = re.match(r'^(\s*)[-*]\s+(.*)$', line)
        if m:
            items = []
            while i < len(src) and re.match(r'^\s*[-*]\s+', src[i]):
                items.append(re.sub(r'^\s*[-*]\s+', '', src[i])); i += 1
            body.append('<ul>' + ''.join(f'<li>{inline(x)}</li>' for x in items) + '</ul>')
            continue
        m = re.match(r'^(\s*)(\d+)[.)]\s+(.*)$', line)
        if m:
            items = []
            while i < len(src) and re.match(r'^\s*\d+[.)]\s+', src[i]):
                items.append(re.sub(r'^\s*\d+[.)]\s+', '', src[i])); i += 1
            body.append('<ol>' + ''.join(f'<li>{inline(x)}</li>' for x in items) + '</ol>')
            continue
        if not line.strip():
            i += 1; continue
        body.append(f'<p>{inline(line)}</p>')
        i += 1

    nav = ''.join(f'<a class="h{lv}" href="#{a}">{html.escape(t)}</a>' for lv, a, t in toc)
    page = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<style>{CSS}</style></head>
<body><div class="wrap">
<nav class="toc"><div style="font-size:12px;color:#8a94a0;margin-bottom:8px">目录</div>{nav}</nav>
<main><h1>{html.escape(title)}</h1>
<p class="tags">{subtitle}</p>
{''.join(body)}
<hr><p class="tags">← <a href="index.html">返回首页</a>　·　本页由 Markdown 自动生成，原文件见仓库 <code>…/复习资料/</code></p>
</main></div></body></html>"""
    open(out_path, 'w', encoding='utf-8').write(page)
    print('wrote', out_path, len(page))

if __name__ == '__main__':
    convert(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else '')
