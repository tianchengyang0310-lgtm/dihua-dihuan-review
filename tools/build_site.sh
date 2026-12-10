#!/bin/bash
# 由讲义 Markdown 重新生成 GitHub Pages 站点（docs/）
set -e
REPO="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO"
mkdir -p docs/figs-geo docs/figs-env
cp 普通地球化学/复习资料/figs/*.jpg docs/figs-geo/ 2>/dev/null || true
cp 环境过程地理学/复习资料/figs/*.jpg docs/figs-env/ 2>/dev/null || true
touch docs/.nojekyll
PY=${PY:-python3}
$PY tools/md2html.py "普通地球化学/复习资料/普通地球化学_复习讲义.md" docs/geochemistry.html \
  "普通地球化学 · 复习讲义（PPT 对照版）" "依 14 次课堂课件（965 页）整理 · 每节标注 PPT 出处页码" "figs-geo/"
$PY tools/md2html.py "环境过程地理学/复习资料/环境过程地理学_复习讲义.md" docs/envgeo.html \
  "环境过程地理学 · 复习讲义（PPT 对照版）" "依 13 份课堂课件（1804 页）整理 · 每节标注 PPT 出处页码" "figs-env/"
echo "站点已更新：docs/index.html 为首页（index 页需手工维护）"
