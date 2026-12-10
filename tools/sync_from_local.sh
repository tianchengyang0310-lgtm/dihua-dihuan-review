#!/bin/bash
# 把本机最新产物同步到本仓库（再提交推送）
# 用法：bash tools/sync_from_local.sh
set -e
REPO="$(cd "$(dirname "$0")/.." && pwd)"
SRC_MD="$HOME/Downloads/两门课_PDF转Markdown"
GUIDE1="$HOME/Downloads/普通地球化学_复习讲义"
GUIDE2="$HOME/Downloads/环境过程地理学_复习讲义"

echo "1/3 同步课件 Markdown（去掉逐页图片引用，控制仓库体积）"
for pair in "普通地球化学:$SRC_MD/普通地球化学" "环境过程地理学:$SRC_MD/环境过程地理学"; do
  name="${pair%%:*}"; src="${pair#*:}"
  [ -d "$src" ] || { echo "  跳过 $name（源目录不存在）"; continue; }
  mkdir -p "$REPO/$name/课件Markdown"
  /tmp/ocr/venv/bin/python - "$src" "$REPO/$name/课件Markdown" <<'PY'
import os,re,sys
src,dst=sys.argv[1],sys.argv[2]
note='> 说明：本文件是课件 PDF 的 OCR 文字版；逐页原图（`assets/`）因体积与版权原因未收录，可用 `tools/pdf_to_markdown.py` 从原 PDF 重新生成。'
for f in os.listdir(src):
    if not f.endswith('.md'): continue
    s=open(os.path.join(src,f),encoding='utf-8').read()
    s=re.sub(r'!\[[^\]]*\]\(assets/[^)]*\)\n?','',s)
    s=re.sub(r'\n{3,}','\n\n',s)
    lines=s.split('\n'); ins=1
    for i,l in enumerate(lines[:8]):
        if l.startswith('>'): ins=i+1
    lines.insert(ins, note)
    open(os.path.join(dst,f),'w',encoding='utf-8').write('\n'.join(lines))
print('  ',len([x for x in os.listdir(dst) if x.endswith('.md')]),'份 ->',dst)
PY
done

echo "2/3 同步复习讲义（md + docx + figs）"
[ -d "$GUIDE1" ] && { cp "$GUIDE1"/*.md "$GUIDE1"/*.docx "$REPO/普通地球化学/复习资料/" 2>/dev/null || true; mkdir -p "$REPO/普通地球化学/复习资料/figs"; cp "$GUIDE1"/figs/*.jpg "$REPO/普通地球化学/复习资料/figs/" 2>/dev/null || true; }
[ -d "$GUIDE2" ] && { cp "$GUIDE2"/*.md "$GUIDE2"/*.docx "$REPO/环境过程地理学/复习资料/" 2>/dev/null || true; mkdir -p "$REPO/环境过程地理学/复习资料/figs"; cp "$GUIDE2"/figs/*.jpg "$REPO/环境过程地理学/复习资料/figs/" 2>/dev/null || true; }

echo "3/3 提交并推送"
cd "$REPO"
git add -A
git -c user.name="$(git config user.name)" -c user.email="$(git config user.email)" commit -m "sync: $(date '+%Y-%m-%d %H:%M') 同步本地最新文档" || echo "  没有变化"
git push
