#!/usr/bin/env python3
"""PDF -> Markdown (OCR) converter for slide-deck PDFs (image-only pages)."""
import os, sys, re, json, subprocess, tempfile, shutil, statistics, hashlib
from multiprocessing import Pool

DPI = 72
BULLET = re.compile(r'^\s*[·•●▪‣◦∙・\-–—*]\s*')
NUMBUL = re.compile(r'^\s*(\d{1,2}[.、)]|[（(]\d{1,2}[）)]|[一二三四五六七八九十]+[、.])\s*')

_engine = None
def get_engine():
    global _engine
    if _engine is None:
        from rapidocr_onnxruntime import RapidOCR
        _engine = RapidOCR()
    return _engine

def init_engine():
    get_engine()

def ocr_one(job):
    img, out = job
    if os.path.exists(out):
        try:
            json.load(open(out)); return out
        except Exception:
            pass
    try:
        res, _ = get_engine()(img)
    except Exception as e:
        res = None
    items = []
    for it in (res or []):
        box, txt, score = it[0], it[1], it[2]
        xs = [p[0] for p in box]; ys = [p[1] for p in box]
        try: sc = float(score)
        except Exception: sc = 0.0
        items.append({'x0': min(xs), 'y0': min(ys), 'x1': max(xs), 'y1': max(ys),
                      't': txt, 'c': sc})
    json.dump(items, open(out, 'w'), ensure_ascii=False)
    return out

def is_cjk(ch):
    return '\u3400' <= ch <= '\u9fff' or '\uf900' <= ch <= '\ufaff' or ch in '，。、；：？！（）《》“”‘’'

def char_w(it):
    n = max(1, len(it['t']))
    return max(1.0, (it['x1'] - it['x0']) / n)

def cluster_rows(items):
    if not items: return []
    hs = [i['y1'] - i['y0'] for i in items]
    med_h = statistics.median(hs)
    tol = max(6.0, 0.55 * med_h)
    items = sorted(items, key=lambda i: ((i['y0'] + i['y1']) / 2, i['x0']))
    rows = []
    for it in items:
        cy = (it['y0'] + it['y1']) / 2
        placed = False
        for r in rows[-4:]:
            if abs(r['cy'] - cy) <= tol:
                r['items'].append(it)
                r['cy'] = sum((x['y0'] + x['y1']) / 2 for x in r['items']) / len(r['items'])
                r['y0'] = min(r['y0'], it['y0']); r['y1'] = max(r['y1'], it['y1'])
                placed = True; break
        if not placed:
            rows.append({'cy': cy, 'y0': it['y0'], 'y1': it['y1'], 'items': [it]})
    rows.sort(key=lambda r: r['y0'])
    for r in rows:
        r['items'].sort(key=lambda i: i['x0'])
    return rows

def row_text(row):
    out = ''
    prev = None
    for it in row['items']:
        t = it['t'].strip()
        if not t: continue
        if prev is None:
            out = t
        else:
            gap = it['x0'] - prev['x1']
            cw = max(char_w(prev), char_w(it))
            last, first = prev['t'].strip()[-1], t[0]
            if gap > 1.2 * cw:
                sep = ' '
            elif is_cjk(last) or is_cjk(first):
                sep = ''
            else:
                sep = ' '
            out += sep + t
        prev = it
    return re.sub(r'\s+', ' ', out).strip()

def table_of(rows):
    """Detect a simple table among consecutive rows; returns (lines, consumed_idx_range) or None."""
    best = None
    n = len(rows)
    for start in range(n):
        cols = []
        group = []
        for k in range(start, min(n, start + 12)):
            cells = rows[k]['items']
            if len(cells) < 2 or len(cells) > 6:
                break
            group.append(cells)
        if len(group) < 3:
            continue
        # column alignment check
        base = [c['x0'] for c in group[0]]
        ok = True
        for g in group[1:]:
            if len(g) != len(base): ok = False; break
            for c, b in zip(g, base):
                if abs(c['x0'] - b) > max(30.0, 0.06 * max(1.0, b)): ok = False; break
            if not ok: break
        if ok and (best is None or len(group) > best[1]):
            best = (start, len(group), group)
    if not best: return None
    start, length, group = best
    lines = []
    def fmt(cells):
        return '| ' + ' | '.join(re.sub(r'\|', '\\|', c['t'].strip()) for c in cells) + ' |'
    lines.append(fmt(group[0]))
    lines.append('| ' + ' | '.join(['---'] * len(group[0])) + ' |')
    for g in group[1:]:
        lines.append(fmt(g))
    return lines, (start, start + length)

def find_gutter(items, page_w):
    """Return x-center of a vertical gutter separating two columns, or None."""
    if len(items) < 6: return None
    W = int(page_w)
    cov = [0] * W
    for it in items:
        a = max(0, int(it['x0'])); b = min(W, int(it['x1']))
        for x in range(a, b): cov[x] += 1
    bands = []
    start = None
    for x in range(W):
        if cov[x] == 0:
            if start is None: start = x
        else:
            if start is not None:
                if x - start >= 0.045 * W: bands.append((start, x))
                start = None
    if start is not None and W - start >= 0.045 * W:
        bands.append((start, W))
    best = None
    for g0, g1 in bands:
        left = [i for i in items if i['x1'] <= g0 + 2]
        right = [i for i in items if i['x0'] >= g1 - 2]
        if len(left) >= 3 and len(right) >= 3 and g0 > 0.08 * W and g1 < 0.92 * W:
            if best is None or (g1 - g0) > (best[1] - best[0]):
                best = (g0, g1)
    return best

def emit_rows(rows, out):
    if not rows: return
    widths = [r['y1'] - r['y0'] for r in rows]
    med_h = statistics.median(widths) if widths else 20.0
    i = 0
    while i < len(rows):
        tbl = table_of(rows[i:])
        if tbl:
            lines, (s, e) = tbl
            out.extend(lines); out.append('')
            i += e
            continue
        r = rows[i]
        txt = row_text(r)
        if not txt:
            i += 1; continue
        h = r['y1'] - r['y0']
        plain = not re.search(r'[。；，、：:]\s*$', txt)
        if h >= 1.45 * med_h and len(txt) <= 30 and plain:
            out.append('### ' + txt)
        elif h >= 1.15 * med_h and len(txt) <= 24 and plain and not BULLET.match(txt):
            out.append('#### ' + txt)
        elif BULLET.match(txt) or NUMBUL.match(txt):
            clean = BULLET.sub('', txt); clean = NUMBUL.sub('', clean)
            out.append('- ' + clean.strip())
        else:
            out.append(txt)
        i += 1

def compose_page(items, page_w, page_h):
    if not items:
        return '', 0.0, 0, False
    items = sorted(items, key=lambda i: (i['y0'], i['x0']))
    hs = sorted(i['y1'] - i['y0'] for i in items)
    med_h = statistics.median(hs) if hs else 20.0
    # title block: leading large rows
    title_items = []
    rest = list(items)
    first_y = items[0]['y0']
    for it in list(items):
        if (it['y1'] - it['y0']) >= 1.35 * med_h and it['y0'] - first_y <= 0.35 * page_h:
            title_items.append(it)
    rest = [i for i in items if i not in title_items]
    out = []
    emit_rows(cluster_rows(title_items), out)
    gutter = find_gutter(rest, page_w)
    table_like = False
    if gutter:
        g0, g1 = gutter
        left = [i for i in rest if i['x1'] <= g0 + 2]
        right = [i for i in rest if i['x0'] >= g1 - 2]
        mid = [i for i in rest if i not in left and i not in right]
        table_like = len(cluster_rows(left)) >= 4 and len(cluster_rows(right)) >= 4
        emit_rows(cluster_rows(left), out)
        if mid:
            emit_rows(cluster_rows(mid), out)
        emit_rows(cluster_rows(right), out)
    else:
        emit_rows(cluster_rows(rest), out)
    text = '\n'.join(out)
    text = re.sub(r'\n{3,}', '\n\n', text).strip()
    scores = [it['c'] for it in items]
    return text, (sum(scores) / len(scores) if scores else 0.0), len(items), table_like

def render(pdf, outdir):
    subprocess.run(['pdftoppm', '-r', str(DPI), '-jpeg', '-jpegopt', 'quality=90', pdf, os.path.join(outdir, 'p')],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return sorted(f for f in os.listdir(outdir) if f.endswith('.jpg'))

def convert(pdf, out_md, assets_dir, cache_dir, header_lines, workers=4, pool=None):
    stem = os.path.splitext(os.path.basename(pdf))[0]
    safe = re.sub(r'[\\/:*?"<>|\s]+', '_', stem)[:60]
    os.makedirs(cache_dir, exist_ok=True)
    stem_dir = os.path.join(assets_dir, safe)
    os.makedirs(stem_dir, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='ocr_', dir='/tmp')
    try:
        files = render(pdf, tmp)
        jobs = [(os.path.join(tmp, f), os.path.join(cache_dir, f.replace('.jpg', '.json'))) for f in files]
        try:
            if pool is None:
                with Pool(workers) as p2:
                    p2.map(ocr_one, jobs, chunksize=2)
            else:
                pool.map(ocr_one, jobs, chunksize=2)
        except Exception:
            for j in jobs:
                ocr_one(j)
        # page size
        try:
            from PIL import Image
            with Image.open(os.path.join(tmp, files[0])) as im:
                pw, ph = im.size
        except Exception:
            pw, ph = 1654, 1240
        pages = []
        stats = []
        for idx, f in enumerate(files, 1):
            items = json.load(open(os.path.join(cache_dir, f.replace('.jpg', '.json'))))
            text, score, n, table_like = compose_page(items, pw, ph)
            heavy = (len(text) < 200) or (score < 0.72) or table_like or (n >= 26 and len(text) / max(1, n) < 6)
            img_rel = None
            if heavy:
                img_name = f'p{idx:03d}.jpg'
                shutil.copy(os.path.join(tmp, f), os.path.join(stem_dir, img_name))
                img_rel = img_name
            pages.append((idx, text, img_rel, score, n))
            stats.append((idx, len(text), score, n, heavy))
        # write markdown
        lines = list(header_lines)
        low = []
        for idx, text, img_rel, score, n in pages:
            lines.append(f'## 第 {idx} 页')
            lines.append('')
            if text:
                lines.append(text)
                lines.append('')
            else:
                lines.append('_（本页无可识别文字，可能为纯图页或空白页）_')
                lines.append('')
            if img_rel:
                rel = os.path.basename(assets_dir).replace('assets_', '')  # not used
                from urllib.parse import quote
                relp = quote(f'assets/{safe}/{img_rel}')
                lines.append(f'![第 {idx} 页原图]({relp})')
                lines.append('')
            if score < 0.60 or (text and len(text) < 25 and n > 0):
                low.append(idx)
                lines.append(f'> [待核对] 第 {idx} 页识别置信度较低（{score:.2f}），文字与数值请对照原图。')
                lines.append('')
        open(out_md, 'w').write('\n'.join(lines) + '\n')
        return {'pages': len(pages), 'low': low, 'heavy': sum(1 for s in stats if s[4]), 'md': out_md}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

if __name__ == '__main__':
    pdf, out_md, assets_dir, cache_dir, title = sys.argv[1:6]
    hdr = [f'# {title}', '', f'> 源文件：`{os.path.basename(pdf)}`', '> 由本地 OCR（RapidOCR + 版面重排）生成，可按页检索与编辑；数值与公式请对照原图。', '']
    print(json.dumps(convert(pdf, out_md, assets_dir, cache_dir, hdr), ensure_ascii=False))
