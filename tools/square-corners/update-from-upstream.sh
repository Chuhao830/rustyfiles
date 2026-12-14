#!/usr/bin/env bash
# 把「直角界面」重建到最新上游之上（Linux / macOS 版，与 更新到最新上游.ps1 等价）。
#   ./update-from-upstream.sh                重建分支
#   ./update-from-upstream.sh --run          重建完直接启动
#   REPO=/path/to/rustyfiles ./update-from-upstream.sh
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="${REPO:-$here/rustyfiles}"
patch="$here/core-square-corners.patch"
delta="$here/delta-square-extras.patch"
branding="$here/branding-square.patch"
normal="$here/normalize_corners.py"

[ -d "$REPO" ] || { echo "× 找不到仓库：$REPO"; exit 1; }
cd "$REPO"
command -v git >/dev/null || { echo "× 没装 git"; exit 1; }
command -v python3 >/dev/null || command -v python >/dev/null || { echo "× 没装 python"; exit 1; }
PY="$(command -v python3 || command -v python)"
[ -z "$(git status --porcelain)" ] || { echo "× 工作区有未提交改动，先 commit 或 stash"; exit 1; }

echo "→ 拉取上游"
git remote | grep -q '^upstream$' || git remote add upstream https://github.com/gelenmedya/rustyfiles.git
git fetch upstream --prune
head="$(git rev-parse --short upstream/main)"
echo "  上游最新：$head"

echo "→ 重建分支"
git checkout -B square-corners upstream/main >/dev/null

echo "→ 打核心补丁"
if ! git apply --3way "$patch"; then
  echo "核心补丁冲突，手工合并：git apply --reject $patch，改完 .rej 后 git add -A"
  exit 2
fi

echo "→ 重新生成圆角改写"
"$PY" "$normal" .

echo "→ 打附加补丁（默认直角、便携数据、镜片直角）"
if [ -f "$delta" ] && ! git apply --3way "$delta"; then
  echo "附加补丁冲突，手工合并：git apply --reject $delta，改完 .rej 后 git add -A"
  exit 2
fi

echo "→ 打品牌补丁（季节装饰文案、小尺寸图标）"
if [ -f "$branding" ] && ! git apply --3way "$branding"; then
  echo "品牌补丁冲突，手工合并：git apply --reject $branding，改完 .rej 后 git add -A"
  exit 2
fi

echo "→ 提交"
git add -A
ident=()
[ -n "$(git config user.email || true)" ] || ident=(-c user.name="square corners" -c user.email="square@localhost")
git "${ident[@]}" commit -m "Settings > Appearance: square corners, rebuilt on upstream $head" >/dev/null
echo "✓ 完成：分支 square-corners（基于 $head）"

if [ "${1:-}" = "--run" ]; then
  cargo run -p rf-app --bin rustyfiles
fi
