# -*- coding: utf-8 -*-
import os, re, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cards_geochemistry as data_a, cards_envgeo as data_b

VAULT = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else '~/Documents/Obsidian Vault')
CARD = os.path.join(VAULT, '20_概念卡')
CHAP = os.path.join(VAULT, '05_章节')
MOC  = os.path.join(VAULT, '00_课程MOC')
DECK = os.path.join(VAULT, '10_课件')
for d in (CARD, CHAP, MOC): os.makedirs(d, exist_ok=True)

COURSES = {
    '普通地球化学': dict(cards=data_a.CARDS, deck_dir='普通地球化学', moc='普通地球化学 MOC',
        order=['第一章 绪论','第二章 太阳系元素丰度','第三章 地球的化学组成','第四章 晶体化学',
               '第五章 晶体场理论','第九章 环境地球化学','第十章 水圈环境地球化学',
               '第十一章 土壤圈环境地球化学','第十二章 大气圈环境地球化学'],
        blurb='地球化学原理（丰度—晶体化学—晶体场）+ 环境应用（水圈·土壤圈·大气圈）'),
    '环境过程地理学': dict(cards=data_b.CARDS, deck_dir='环境过程地理学', moc='环境过程地理学 MOC',
        order=['第三章 土壤环境过程','第四章 大气环境过程','第五章 生物地理过程','第六章 典型环境问题'],
        blurb='土壤固液界面 → 生态系统 → 氧化还原与土壤退化'),
}

def deck_pages(course, deck):
    p = os.path.join(DECK, COURSES[course]['deck_dir'], deck + '.md')
    if not os.path.exists(p): return 0
    return len(re.findall(r'^## 第 \d+ 页', open(p, encoding='utf-8').read(), flags=re.M))

def deck_list(course):
    d = os.path.join(DECK, COURSES[course]['deck_dir'])
    out = []
    for f in sorted(os.listdir(d)):
        if f.endswith('.md'):
            out.append((f[:-3], deck_pages(course, f[:-3])))
    return out

# ---------- 概念卡 ----------
for course, cfg in COURSES.items():
    for c in cfg['cards']:
        lines = ['---', f'type: concept', f'course: {course}', f'chapter: "{c["ch"]}"',
                 'tags:']
        for t in c['tags']:
            lines.append(f'  - {t}')
        lines += ['aliases:', f'  - {c["n"]}', '---', '', f'# {c["n"]}', '']
        lines += [f'> {c["defn"]}', '', '## 要点']
        for p in c['pts']:
            lines.append(f'- {p}')
        if c.get('f'):
            lines += ['', '## 关键公式/判据', '', '```text', c['f'], '```']
        lines += ['', '## 在课件里']
        for deck, page in c['pages']:
            lines.append(f'- [[{deck}#第 {page} 页]]')
        if c.get('rel'):
            lines += ['', '## 相关概念', ' · '.join(f'[[{r}]]' for r in c['rel'])]
        lines += ['', '---', f'← 返回 [[{cfg["moc"]}]]']
        fn = os.path.join(CARD, c['n'].replace('/', '／') + '.md')
        open(fn, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')

# ---------- 章节笔记 ----------
for course, cfg in COURSES.items():
    for ch in cfg['order']:
        cs = [c for c in cfg['cards'] if c['ch'] == ch]
        if not cs: continue
        decks = {}
        for c in cs:
            for deck, page in c['pages']:
                decks.setdefault(deck, set()).add(page)
        L = ['---', 'type: chapter', f'course: {course}', f'tags:', f'  - 课程/章节', '---', '',
             f'# {ch}', '', f'> 所属课程：[[{cfg["moc"]}]]　|　本节点概念 {len(cs)} 个', '',
             '## 本节概念']
        for c in cs:
            L.append(f'- [[{c["n"]}]] — {c["defn"][:60]}…')
        L += ['', '## 本节涉及的课件页']
        for deck in sorted(decks):
            pages = sorted(decks[deck])
            shown = '、'.join(f'[[{deck}#第 {p} 页|第 {p} 页]]' for p in pages)
            L.append(f'- **{deck}**：{shown}')
        L += ['', '## 复习顺序建议', '', '1. 先看概念卡的「一句话」与「要点」；',
              '2. 点「在课件里」回到原 PPT 页，对照图与公式；',
              '3. 在自测题里自检，错题回链到对应概念卡。', '',
              '---', f'← 返回 [[{cfg["moc"]}]]']
        open(os.path.join(CHAP, f'{course} - {ch}.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

# ---------- 课程 MOC ----------
for course, cfg in COURSES.items():
    decks = deck_list(course)
    total = sum(n for _, n in decks)
    L = ['---', 'type: moc', f'course: {course}', 'tags:', '  - 课程/MOC', '---', '',
         f'# {course} · 课程图谱', '',
         f'> {cfg["blurb"]}', f'> 课件 {len(decks)} 份，共 {total} 页；概念卡 {len(cfg["cards"])} 张。', '',
         '## 章节']
    for ch in cfg['order']:
        cs = [c for c in cfg['cards'] if c['ch'] == ch]
        if cs:
            L.append(f'- [[{course} - {ch}]]（{len(cs)} 个概念）')
    L += ['', '## 概念速查']
    cur = None
    for c in cfg['cards']:
        if c['ch'] != cur:
            cur = c['ch']
            L += ['', f'**{cur}**：']
        L.append(f'- [[{c["n"]}]]')
    L += ['', '## 课件索引']
    for d, n in decks:
        L.append(f'- [[{d}]]（{n} 页）')
    L += ['', '## 怎么用', '',
          '- `Cmd + G` 打开全局图谱：彩色簇＝概念，灰色辐条＝课件页；',
          '- 点任一概念卡，用「局部图谱」看它的上下游；',
          '- 复习时从章节页进，概念卡→课件页一跳回到原 PPT。', '',
          '---', '← 返回 [[00_图谱总览]]']
    open(os.path.join(MOC, f'{course} MOC.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

# ---------- 总览 ----------
A = COURSES['普通地球化学']; B = COURSES['环境过程地理学']
da, db = deck_list('普通地球化学'), deck_list('环境过程地理学')
L = ['---', 'type: dashboard', 'tags:', '  - 图谱/总览', '---', '', '# 课程知识图谱 · 总览', '',
     '> 两层结构：**课程 MOC → 章节 → 概念卡 → 课件页**。所有连线都是 `[[双链]]` 自动生成。', '',
     '## 两门课']
L.append(f'- [[{A["moc"]}]]：{len(da)} 份课件 / {sum(n for _,n in da)} 页 / {len(A["cards"])} 张概念卡')
L.append(f'- [[{B["moc"]}]]：{len(db)} 份课件 / {sum(n for _,n in db)} 页 / {len(B["cards"])} 张概念卡')
L += ['', '## 概念卡清单（Dataview）', '',
      '```dataview', 'TABLE course AS 课程, chapter AS 章节, length(file.inlinks) AS 被引用',
      'FROM "20_概念卡"', 'SORT course ASC, chapter ASC', '```', '',
      '> 没装 Dataview 插件时上面会显示为代码块，不影响图谱与双链。', '',
      '## 课件页被概念引用最多的（找重点章节）', '',
      '```dataview', 'TABLE length(file.inlinks) AS 被引用', 'FROM "10_课件"',
      'WHERE length(file.inlinks) > 0', 'SORT length(file.inlinks) DESC', 'LIMIT 20', '```', '',
      '## 图谱配色建议', '',
      '`Cmd + G` → 右上角 ⚙️ → Groups，按路径着色：', '',
      '| 路径 | 建议颜色 | 代表 |', '|---|---|---|',
      '| `path:00_课程MOC` | 红 | 课程总入口 |',
      '| `path:05_章节` | 黄 | 章节点 |',
      '| `path:20_概念卡` | 橙 | 概念节点（图谱主体） |',
      '| `path:10_课件` | 灰/浅蓝 | 课件页节点 |', '',
      '再在 Filters 里加 `-path:99_其他` 排除杂项，Forces 里把 Link distance 调到 120 左右。', '',
      '## 维护小贴士', '',
      '- 新增概念：在 `20_概念卡/` 新建 `概念名.md`，套 frontmatter，底部写「相关概念」；',
      '- 概念卡至少要有一条链接指回章节页或课件页，否则会成为孤岛（图谱里会飘在外面）；',
      '- 每周看一次 Orphans（Graph 设置里打开 Show orphans），给孤岛补链接。']
open(os.path.join(MOC, '00_图谱总览.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

print('cards', len(os.listdir(CARD)), 'chapters', len(os.listdir(CHAP)), 'mocs', len(os.listdir(MOC)))
