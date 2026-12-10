# 地化——地环复习项目

> 把**课堂课件 PDF**（图片型/扫描型）变成**可搜索的 Markdown** → **PPT 对照复习讲义** → **Word** → **Obsidian 知识图谱**的完整、可复现流水线。
>
> 两门课：**普通地球化学**（14 次课 / 965 页）、**环境过程地理学**（13 次课 / 1804 页）。

---

**🌐 在线预览：<https://tianchengyang0310-lgtm.github.io/dihua-dihuan-review/>**


- **课件浏览（页面版）**：<https://tianchengyang0310-lgtm.github.io/dihua-dihuan-review/decks/index.html>
  —— 27 份课件、2,769 页，每页 = **原幻灯片截图** + 可展开的 OCR 文字层；支持跨页搜索、键盘 ←/→ 翻页、一键隐藏文字。
  图片为 1100 px 宽 WebP（约 176 MB），保留了原版式，比纯 OCR 文字好读得多（尤其是"整页是论文截图"的页）。


- **对照学习（推荐）**：<https://tianchengyang0310-lgtm.github.io/dihua-dihuan-review/study-geochemistry.html> / <https://tianchengyang0310-lgtm.github.io/dihua-dihuan-review/study-envgeo.html>
  —— **左边课件原页、右边讲义讲解**，往下滚左边自动翻到对应页；也可点页码自己翻、用 ←/→ 键、直达 `#p35`。

## 一、这个仓库里有什么

| 课程 | 课件 Markdown | 复习讲义 | 概念卡 | 页数 |
|---|---:|---:|---:|---:|
| 普通地球化学 | 14 份 | 1 份（+ Word） | 33 张 | 965 |
| 环境过程地理学 | 13 份 | 1 份（+ Word） | 27 张 | 1804 |

- **课件 Markdown**：每页一个 `## 第 N 页` 小节，按阅读顺序还原标题、列表、表格、公式、图注；图表密集页保留原图引用（仓库为控制体积未收录图片，见「已知限制」）。
- **复习讲义**：按「PPT 页码 → 讲解 → 考点 → 易错点」组织，含公式速查、中英名词、高频考点、自测题与答案。
- **提示词**：`提示词.md` 里是从零复现这套流程的**逐条提示词**，可直接粘给 AI 使用。
- **脚本**：`tools/` 下是 PDF→Markdown、Markdown→Word、Obsidian 图谱生成的实现。

---

## 二、目录

```text
地化-地环复习项目/
├── README.md
├── 提示词.md                  # ⭐ 复现用的提示词（6 条）
├── docs/
│   ├── 方法论.md              # 为什么这样转、OCR 选型、版面重排规则
│   └── 复现清单.md            # 逐项勾选表
├── 普通地球化学/
│   ├── 课件Markdown/          # 14 份
│   └── 复习资料/              # 讲义 md + docx + figs/
├── 环境过程地理学/
│   ├── 课件Markdown/          # 13 份
│   └── 复习资料/
└── tools/
    ├── pdf_to_markdown.py     # PDF → Markdown（RapidOCR + 版面重排）
    ├── md_to_docx.py          # Markdown → Word（A4、页码、表格、图片）
    ├── build_vault_graph.py   # 生成 Obsidian 概念卡 / 章节页 / MOC
    ├── cards_geochemistry.py  # 普通地球化学 33 张概念卡数据
    ├── cards_envgeo.py        # 环境过程地理学 27 张概念卡数据
    └── requirements.txt
```

---

## 三、快速开始（只想看结果）

1. 打开 `普通地球化学/复习资料/普通地球化学_复习讲义.md`（或 `.docx`）；
2. 想查原 PPT：打开 `…/课件Markdown/2026-10-19_普通地球化学_课堂课件.md`，按 `## 第 N 页` 定位；
3. 想建知识图谱：把 `课件Markdown/` 放进 Obsidian，再跑 `tools/build_vault_graph.py`。

---

## 四、完整复现（约 4 小时，可中断续跑）

| 步骤 | 做什么 | 用到的提示词 | 产出 |
|---|---|---|---|
| 1 | 从教学平台导出课堂课件 PDF | 提示词 ① | `日期_课程_课堂课件.pdf` |
| 2 | PDF → Markdown（OCR） | 提示词 ② | 27 份 `.md`，每页 `## 第 N 页` |
| 3 | 验收（页码连续、断链、抽查） | 提示词 ② 的验收段 | 验收记录 |
| 4 | 写 PPT 对照复习讲义 | 提示词 ③ | 2 份讲义 `.md` |
| 5 | 导出 Word | 提示词 ④ | 2 份 `.docx` |
| 6 | 建 Obsidian 图谱 | 提示词 ⑤ | 60 张概念卡 + 13 章节 + 3 MOC |

```bash
# 步骤 2：PDF → Markdown
python tools/pdf_to_markdown.py 输入.pdf 输出.md assets目录 缓存目录 "标题"
# 步骤 4→5：Markdown → Word
python tools/md_to_docx.py 讲义.md 讲义.docx
# 步骤 6：生成 Obsidian 图谱
python tools/build_vault_graph.py ~/Documents/Obsidian\ Vault
```

---

## 五、技术选型（为什么是这套）

| 环节 | 选择 | 原因 |
|---|---|---|
| OCR | **RapidOCR**（PP-OCR 系列，CPU） | 中文准确率高、离线、无 GPU 也能跑；比 macOS Vision 更少错字（实测「天津大学」不会被读成「天淖大学」） |
| 渲染分辨率 | **72 DPI（原生 1280×960）** | 课件本来就是截图，放大到 150 DPI 只是浪费算力（1.24 s/页 → 0.38 s/页） |
| 版面重排 | 按坐标聚行 + **自动分栏** + 网格表格识别 | 课件大量双栏/表格版式，纯按 OCR 顺序拼会错乱 |
| 讲义 | 以**页码为锚**的对照写法 | 每句讲解都能回到原 PPT 核对，避免"AI 编造" |
| 图谱 | Obsidian `[[双链]]` + frontmatter | 纯文本、可迁移、不锁定软件 |

详细规则见 [`docs/方法论.md`](docs/方法论.md)。

---

## 六、质量与验收

- 27 份 Markdown 页码 **1…N 连续且唯一**，与 PDF 页数逐一相等（2,769 页全核对）；
- 表格转 Markdown 表 167 处；图表密集页附原页图（本地版 1,121 张）；
- 低置信度页标 `[待核对]`（共 25 页），清单中列明页码；
- 讲义中凡课件未明说、属于教材通用结论的内容，均已标注「通用/教材」，避免与老师原话混淆。

---

## 七、已知限制

1. **图片未入库**：逐页截图（1,121 张 JPEG，约 210 MB）因体积与版权原因未上传，运行 `tools/pdf_to_markdown.py` 可从原 PDF 重新生成到 `assets/`。
2. **公式与上下标**：OCR 对下标、希腊字母、单位上下标仍可能出错（如把「5.2.1」读成「2.1」），引用前请对照原页。
3. **复杂表格**：被换行拆散的单元格会退化成逐行文本，数值与顺序保留，但不再是表格。
4. **Word 字体**：讲义用 macOS 的「Songti SC / Heiti SC」，Windows 打开若字体缺失，全选改「宋体/黑体」即可。

---

## 八、版权与使用

- **代码**（`tools/`）：MIT。
- **课件正文与复习讲义**：整理自课堂录播，**版权归授课教师与天津大学所有**，此处仅作个人学习与教学法交流；请勿商用、勿二次公开分发。若你是课程方并要求下架，联系仓库作者即可删除。
- 引用本项目的方法与提示词，注明来源即可。

---

## 九、在线预览与自动部署

- 站点地址：<https://tianchengyang0310-lgtm.github.io/dihua-dihuan-review/>
- 源文件：`docs/`（`index.html` 首页 + `geochemistry.html` + `envgeo.html` + `figs-*/`），GitHub Pages 直接从 `main` 分支的 `/docs` 目录发布，`.nojekyll` 关闭 Jekyll 处理。
- 页面特点：左侧**侧边目录**（自动从标题生成）、表格/公式/图注完整、**不依赖任何 CDN**（内联 CSS，可离线打开）。
- 讲义更新后重建站点：

```bash
bash tools/build_site.sh                       # 重新渲染两份讲义
python tools/build_study.py .                   # 重新生成「对照学习」双栏页
python tools/build_deck_viewer.py .             # 重新生成 27 份课件阅读页 + 逐页图片
git add -A && git commit -m "site: 更新" && git push
```

---

## 十、致谢

方法来自一次完整的两门课复习整理实践：先解决"课件是图片、搜不到也改不了"，再解决"复习要能对着 PPT 看"，最后解决"知识要能连成网"。
