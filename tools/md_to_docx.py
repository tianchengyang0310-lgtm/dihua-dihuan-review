#!/usr/bin/env python3
import re, os, sys
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC, DST = sys.argv[1], sys.argv[2]
BASE = os.path.dirname(os.path.abspath(SRC))

def set_cn(run, ascii_font='Times New Roman', cn_font='Songti SC', size=None, bold=None, color=None):
    run.font.name = ascii_font
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts'); rPr.append(rFonts)
    rFonts.set(qn('w:eastAsia'), cn_font)
    rFonts.set(qn('w:ascii'), ascii_font)
    rFonts.set(qn('w:hAnsi'), ascii_font)
    if size: run.font.size = Pt(size)
    if bold is not None: run.font.bold = bold
    if color: run.font.color.rgb = color

MATH = {
    r'\frac': '/', r'\times': '×', r'\cdot': '·', r'\pm': '±', r'\approx': '≈',
    r'\leq': '≤', r'\geq': '≥', r'\neq': '≠', r'\rightarrow': '→', r'\to': '→',
    r'\Delta': 'Δ', r'\delta': 'δ', r'\alpha': 'α', r'\beta': 'β', r'\gamma': 'γ',
    r'\mu': 'μ', r'\sigma': 'σ', r'\pi': 'π', r'\infty': '∞', r'\sum': 'Σ',
    r'\log': 'log', r'\ln': 'ln', r'\sqrt': '√', r'\left': '', r'\right': '',
    r'\quad': ' ', r'\;': ' ', r'\mathrm': '', r'\text': '',
}
def demath(s):
    s = s.strip().strip('$')
    s = re.sub(r'\\frac\{([^{}]*)\}\{([^{}]*)\}', r'(\1)/(\2)', s)
    s = re.sub(r'\\sqrt\{([^{}]*)\}', r'√(\1)', s)
    for k, v in sorted(MATH.items(), key=lambda x: -len(x[0])):
        s = s.replace(k, v)
    s = s.replace('^{', '^(').replace('_{', '_(').replace('}', ')').replace('{', '')
    s = s.replace('\\,', ' ').replace('\\', '')
    s = re.sub(r'\s+', ' ', s)
    return s

INLINE = re.compile(r'(\*\*[^*]+\*\*|`[^`]+`|\$[^$]+\$|\[[^\]]*\]\([^)]*\))')
def add_inline(p, text, size=10.5, cn='Songti SC', base_bold=False):
    for part in INLINE.split(text):
        if not part: continue
        if part.startswith('**') and part.endswith('**'):
            r = p.add_run(part[2:-2]); set_cn(r, size=size, cn_font=cn, bold=True)
        elif part.startswith('`') and part.endswith('`'):
            r = p.add_run(part[1:-1]); set_cn(r, 'Consolas', 'Consolas', size=size-0.5, bold=base_bold)
            r.font.color.rgb = RGBColor(0x9C, 0x27, 0x00)
        elif part.startswith('$') and part.endswith('$'):
            r = p.add_run(demath(part)); set_cn(r, size=size, cn_font=cn, bold=base_bold)
        else:
            r = p.add_run(part); set_cn(r, size=size, cn_font=cn, bold=base_bold)

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement('w:shd'); sh.set(qn('w:val'), 'clear')
    sh.set(qn('w:color'), 'auto'); sh.set(qn('w:fill'), hexcolor)
    tcPr.append(sh)

def borders(table):
    tbl = table._tbl; tblPr = tbl.tblPr
    b = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        e = OxmlElement('w:' + edge)
        e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), '4')
        e.set(qn('w:space'), '0'); e.set(qn('w:color'), '999999')
        b.append(e)
    tblPr.append(b)

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
for m in ('top_margin', 'bottom_margin'): setattr(sec, m, Cm(2.2))
for m in ('left_margin', 'right_margin'): setattr(sec, m, Cm(2.0))

st = doc.styles['Normal']
st.font.name = 'Times New Roman'; st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Songti SC')
st.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
st.paragraph_format.space_after = Pt(3)

lines = open(SRC, encoding='utf-8').read().split('\n')
i = 0
first_h1 = True
while i < len(lines):
    line = lines[i]
    s = line.rstrip()

    if s.startswith('```'):
        i += 1
        while i < len(lines) and not lines[i].startswith('```'):
            p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(0.6)
            r = p.add_run(lines[i]); set_cn(r, 'Menlo', 'Menlo', size=9)
            i += 1
        i += 1
        continue

    if re.match(r'^#{1,4} ', s):
        level = len(s) - len(s.lstrip('#'))
        text = s.lstrip('# ').strip()
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14 if level <= 2 else 10)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        sizes = {1: 18, 2: 15, 3: 13, 4: 11.5}
        r = p.add_run(text)
        set_cn(r, 'Arial', 'Heiti SC', size=sizes.get(level, 11), bold=True,
               color=RGBColor(0x1F, 0x3A, 0x5F) if level <= 2 else RGBColor(0x22, 0x22, 0x22))
        if level == 1:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if first_h1:
                first_h1 = False
        i += 1
        continue

    if s.strip().startswith('|') and i + 1 < len(lines) and re.match(r'^\|[\s:|-]+\|$', lines[i+1].strip()):
        header = [c.strip() for c in s.strip().strip('|').split('|')]
        rows = []
        i += 2
        while i < len(lines) and lines[i].strip().startswith('|'):
            rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
            i += 1
        t = doc.add_table(rows=1, cols=len(header))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = True
        borders(t)
        tblPr = t._tbl.tblPr
        lay = OxmlElement('w:tblLayout'); lay.set(qn('w:type'), 'autofit'); tblPr.append(lay)
        # 表头跨页重复
        trPr = t.rows[0]._tr.get_or_add_trPr()
        th = OxmlElement('w:tblHeader'); th.set(qn('w:val'), 'true'); trPr.append(th)
        for j, h in enumerate(header):
            cell = t.rows[0].cells[j]
            cell.text = ''
            p = cell.paragraphs[0]
            r = p.add_run(re.sub(r'\*\*|`', '', h))
            set_cn(r, 'Arial', 'Heiti SC', size=9.5, bold=True)
            shade(cell, 'E8EEF5')
        for row in rows:
            cells = t.add_row().cells
            for j in range(len(header)):
                val = row[j] if j < len(row) else ''
                p = cells[j].paragraphs[0]
                add_inline(p, val, size=9)
        # 按内容长度分配列宽（总宽 16.6 cm）
        ncol = len(header)
        maxlen = []
        for j in range(ncol):
            vals = [re.sub(r'[*`]', '', header[j])] + [re.sub(r'[*`]', '', r[j]) for r in rows if j < len(r)]
            maxlen.append(max((len(v) for v in vals), default=4))
        weights = [min(m, 28) + 5 for m in maxlen]
        tot = sum(weights)
        grid = t._tbl.tblGrid
        cols = grid.findall(qn('w:gridCol'))
        for j, wt in enumerate(weights):
            cw = 16.6 * wt / tot
            for cell in t.columns[j].cells:
                cell.width = Cm(cw)
            if j < len(cols):
                cols[j].set(qn('w:w'), str(int(cw / 2.54 * 1440)))
        doc.add_paragraph().paragraph_format.space_after = Pt(2)
        continue

    m = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)\s*$', s.strip())
    if m:
        alt, path = m.group(1), m.group(2)
        fp = os.path.join(BASE, path)
        if os.path.exists(fp):
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(2)
            p.add_run().add_picture(fp, width=Cm(15.5))
            cap = doc.add_paragraph(); cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cap.paragraph_format.space_after = Pt(8)
            r = cap.add_run(alt); set_cn(r, size=9, color=RGBColor(0x66, 0x66, 0x66))
        i += 1
        continue

    if s.strip() == '---':
        p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(2)
        pPr = p._p.get_or_add_pPr(); b = OxmlElement('w:pBdr')
        bot = OxmlElement('w:bottom'); bot.set(qn('w:val'), 'single'); bot.set(qn('w:sz'), '6')
        bot.set(qn('w:space'), '1'); bot.set(qn('w:color'), 'BBBBBB')
        b.append(bot); pPr.append(b)
        i += 1
        continue

    if s.strip().startswith('>'):
        text = re.sub(r'^>\s?', '', s)
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(4)
        pPr = p._p.get_or_add_pPr(); b = OxmlElement('w:pBdr')
        left = OxmlElement('w:left'); left.set(qn('w:val'), 'single'); left.set(qn('w:sz'), '18')
        left.set(qn('w:space'), '8'); left.set(qn('w:color'), '4466AA')
        b.append(left); pPr.append(b)
        add_inline(p, text, size=10, cn='Songti SC')
        i += 1
        continue

    mb = re.match(r'^(\s*)[-*]\s+(.*)$', s)
    mn = re.match(r'^(\s*)(\d+)[.)]\s+(.*)$', s)
    if mb or mn:
        indent = len((mb or mn).group(1))
        text = mb.group(2) if mb else mn.group(3)
        p = doc.add_paragraph(style='List Bullet' if mb else 'List Number')
        p.paragraph_format.left_indent = Cm(0.75 + 0.5 * (indent // 2))
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        add_inline(p, text, size=10.5)
        i += 1
        continue

    if not s.strip():
        i += 1
        continue

    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0.74)
    p.paragraph_format.space_after = Pt(4)
    add_inline(p, s.strip(), size=10.5)
    i += 1

# 页脚：标题 + 页码
footer = sec.footer
fp = footer.paragraphs[0]
fp.text = ''
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run('环境过程地理学 · 复习讲义　—　第 ')
set_cn(r, size=9, color=RGBColor(0x66, 0x66, 0x66))
fld = OxmlElement('w:fldSimple'); fld.set(qn('w:instr'), 'PAGE')
rr = OxmlElement('w:r'); t = OxmlElement('w:t'); t.text = '1'; rr.append(t); fld.append(rr)
fp._p.append(fld)
r2 = fp.add_run(' 页')
set_cn(r2, size=9, color=RGBColor(0x66, 0x66, 0x66))

cp = doc.core_properties
cp.title = '环境过程地理学 · 复习讲义（PPT 对照版）'
cp.subject = '环境过程地理学 课程复习资料'
cp.author = 'DeepSeek Harness'
cp.keywords = '环境过程地理学;土壤;氧化还原;生态;复习'

doc.save(DST)
print('saved', DST)
