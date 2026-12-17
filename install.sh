#!/usr/bin/env bash
# ai-workflow-skills 一键安装：克隆 + 链接 13 个 skill + 全局 AGENTS.md 导航段
# 用法：bash <(curl -fsSL https://raw.githubusercontent.com/phper666/ai-workflow-skills/main/install.sh)
# 可覆盖：SKILLS_DIR=...（无 agents-sync 时的回退平台目录）；AGENTS_FILE=...；AGENTS_SKILLS_DIR=...；AGENTS_SYNC_BIN=...；REPO_URL=...
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/phper666/ai-workflow-skills.git}"
SRC_DIR="${SKILLS_SRC_DIR:-$HOME/ai-workflow-skills}"
AGENTS="${AGENTS_FILE:-$HOME/.agents/AGENTS.md}"
AGENTS_SKILLS_DIR="${AGENTS_SKILLS_DIR:-$HOME/.agents/skills}"

# agents-sync 检测：显式 AGENTS_SYNC_BIN > PATH > ~/.local/bin/agents-sync（设为 none 可禁用）
if [ -n "${AGENTS_SYNC_BIN:-}" ]; then
  if [ "$AGENTS_SYNC_BIN" = "none" ]; then AGENTS_SYNC=""; else AGENTS_SYNC="$AGENTS_SYNC_BIN"; fi
elif command -v agents-sync >/dev/null 2>&1; then
  AGENTS_SYNC="$(command -v agents-sync)"
elif [ -x "$HOME/.local/bin/agents-sync" ]; then
  AGENTS_SYNC="$HOME/.local/bin/agents-sync"
else
  AGENTS_SYNC=""
fi

SKILLS=(phper666-teamflow-change-propagation phper666-teamflow-consensus-doc phper666-teamflow-consensus-scan phper666-teamflow-implement-discipline phper666-teamflow-lesson-deposit phper666-teamflow-project-overview phper666-teamflow-story-to-contract phper666-teamflow-tech-design phper666-teamflow-workflow-setup phper666-git-commit phper666-git-worktree phper666-git-rollback phper666-git-pr)

echo "== 1/4 克隆/更新仓库"
if [ -f "templates/AGENTS.global.md" ] && ls phper666-teamflow-*/SKILL.md >/dev/null 2>&1; then
  SRC_DIR="$(pwd)"   # 已在仓库内运行（AI 直接安装场景），跳过克隆
  echo "   已在仓库内（${SRC_DIR}），跳过克隆"
elif [ -d "${SRC_DIR}/.git" ]; then
  echo "   已存在 ${SRC_DIR}，git pull 更新"
  git -C "${SRC_DIR}" pull --ff-only
else
  git clone "$REPO_URL" "$SRC_DIR"
fi

if [ -n "$AGENTS_SYNC" ]; then
  echo "== 2/4 链接 skills 到 canonical（方案 1：agents-sync 镜像）"
  TARGET_DIR="$AGENTS_SKILLS_DIR"
else
  echo "== 2/4 链接 skills 到平台目录（legacy 无 agents-sync 模式）"
  # 平台选择：显式 SKILLS_DIR > 交互菜单 > 默认 opencode
  if [ -z "${SKILLS_DIR:-}" ] && [ -t 0 ]; then
    echo "   选择安装到哪个 agent 平台："
    echo "   1) opencode        (~/.config/opencode/skills/)  [默认]"
    echo "   2) Claude Code     (~/.claude/skills/)"
    echo "   3) Cursor          (~/.cursor/skills/)"
    echo "   4) 自定义目录"
    read -r -p "   输入 1-4（回车默认 1）: " CHOICE || true
    case "$CHOICE" in
      2) SKILLS_DIR="$HOME/.claude/skills" ;;
      3) SKILLS_DIR="$HOME/.cursor/skills" ;;
      4) read -r -p "   输入目录路径: " SKILLS_DIR ;;
      *) SKILLS_DIR="${SKILLS_DIR:-$HOME/.config/opencode/skills}" ;;
    esac
  fi
  TARGET_DIR="${SKILLS_DIR:-$HOME/.config/opencode/skills}"
fi
mkdir -p "$TARGET_DIR"
for s in "${SKILLS[@]}"; do
  dest="$TARGET_DIR/$s"
  if [ -e "$dest" ] && [ ! -L "$dest" ]; then
    echo "   ❌ $dest 是实体目录（非 symlink），为避免覆盖已中止；请先归档或迁移后重跑" >&2
    exit 1
  fi
  ln -sfn "${SRC_DIR}/$s" "$dest"
done
echo "   linked ${#SKILLS[@]} 个 skill -> $TARGET_DIR"

echo "== 2.5/4 冲突检测（git skills 同类冲突）"
if [ -f "$(dirname "$0")/scripts/detect-git-conflicts.sh" ]; then
  # 以当前仓库 scripts 为准；AI 在仓库内安装时用相对路径，外部安装用 SRC_DIR
  CONFLICT_SCRIPT="$(dirname "$0")/scripts/detect-git-conflicts.sh"
  [ -f "$CONFLICT_SCRIPT" ] || CONFLICT_SCRIPT="${SRC_DIR}/scripts/detect-git-conflicts.sh"
  SKILLS_DIR="$TARGET_DIR" bash "$CONFLICT_SCRIPT" || true   # 提示语气，不阻断
else
  echo "   未找到冲突检测脚本，跳过"
fi

echo "== 3/4 AGENTS.md 导航段（按标记替换/幂等）"
mkdir -p "$(dirname "$AGENTS")"
if [ -f "$AGENTS" ] && grep -q "team-workflow:begin" "$AGENTS"; then
  cp "$AGENTS" "$AGENTS.bak.$(date +%Y%m%d-%H%M%S)"
  python3 - "$AGENTS" "$SRC_DIR/templates/AGENTS.global.md" <<'PY'
import re, sys
path, tpl_path = sys.argv[1], sys.argv[2]
text = open(path, encoding='utf-8').read()
tpl = open(tpl_path, encoding='utf-8').read().strip()
new, n = re.subn(
    r'<!-- team-workflow:begin v\d+ -->[\s\S]*?<!-- team-workflow:end v\d+ -->',
    tpl, text, count=1,
)
if n != 1:
    sys.exit('team-workflow markers: expected 1 block, found %d' % n)
open(path, 'w', encoding='utf-8').write(new if new.endswith('\n') else new + '\n')
m = re.search(r'<!-- team-workflow:begin v\d+ -->', tpl)
print('   已替换 team-workflow 段：' + (m.group(0) if m else '模板缺标记'))
PY
else
  cat "$SRC_DIR/templates/AGENTS.global.md" >> "$AGENTS"
  echo "   已追加到 $AGENTS"
fi

echo "== 4/4 平台镜像同步（agents-sync）"
if [ -n "$AGENTS_SYNC" ]; then
  if "$AGENTS_SYNC" --fix; then
    echo "   ✅ agents-sync --fix 已同步各平台镜像与 AGENTS.md 入口"
  else
    echo "   ⚠️ agents-sync --fix 失败，请手动运行 agents-sync --fix 排查" >&2
  fi
else
  echo "   未检测到 agents-sync，跳过平台镜像（仅链接 ${TARGET_DIR}；AGENTS 写入 ${AGENTS}）"
fi

echo "== 完成。项目侧：跑 phper666-teamflow-workflow-setup（\"给这个项目接入研发工作流\"）"
