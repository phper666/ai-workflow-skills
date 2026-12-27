#!/usr/bin/env bash
# ai-workflow-skills 一键安装：克隆 + 链接 14 个 skill + 全局 AGENTS.md 导航段
# 用法：
#   bash install.sh [--platform <name>] [--ref <tag|branch|commit>] [--uninstall]（平台清单见 platforms/*/manifest.yml，如 opencode / pi / dsh-harness）
# 可覆盖：SKILLS_DIR=...（legacy 平台目录）；AGENTS_FILE=...；AGENTS_SKILLS_DIR=...；AGENTS_SYNC_BIN=...；REPO_URL=...；SKILLS_SRC_DIR=...；WORKFLOW_REF=...
set -euo pipefail
REPO_URL="${REPO_URL:-https://github.com/phper666/ai-workflow-skills.git}"
SRC_DIR="${SKILLS_SRC_DIR:-$HOME/ai-workflow-skills}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
AGENTS_SKILLS_DIR="${AGENTS_SKILLS_DIR:-$HOME/.agents/skills}"
PLATFORM=""
REF="${WORKFLOW_REF:-}"
UNINSTALL=0

usage() {
  cat <<'EOF'
用法：bash install.sh [选项]
  --platform <name>  指定平台（读取 platforms/<name>/manifest.yml：skills_dir / instructions_file）
  --ref <ref>        锁定安装版本（tag / branch / commit；默认跟随当前 clone/pull 的 main）
  --uninstall        移除本仓库 skill 链接与 AGENTS.md 中的 team-workflow 段
  -h, --help         显示帮助
环境变量：SKILLS_DIR / AGENTS_FILE / AGENTS_SKILLS_DIR / AGENTS_SYNC_BIN / REPO_URL / SKILLS_SRC_DIR / WORKFLOW_REF
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --platform)
      [ $# -ge 2 ] || { echo "--platform 需要参数" >&2; exit 2; }
      PLATFORM="$2"; shift 2 ;;
    --platform=*) PLATFORM="${1#*=}"; shift ;;
    --ref)
      [ $# -ge 2 ] || { echo "--ref 需要参数" >&2; exit 2; }
      REF="$2"; shift 2 ;;
    --ref=*) REF="${1#*=}"; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "未知参数: $1" >&2; usage >&2; exit 2 ;;
  esac
done

expand_home() {
  case "$1" in
    "~/"*) printf '%s/%s\n' "$HOME" "${1#\~/}" ;;
    *) printf '%s\n' "$1" ;;
  esac
}

inject_team_workflow() {
  local target="$1"
  mkdir -p "$(dirname "$target")"
  if [ -f "$target" ] && grep -q "team-workflow:begin" "$target"; then
    python3 - "$target" "$SRC_DIR/core/templates/AGENTS.global.md" <<'PY'
import datetime, re, shutil, sys
from pathlib import Path

path = Path(sys.argv[1])
tpl = Path(sys.argv[2]).read_text(encoding="utf-8").strip()
text = path.read_text(encoding="utf-8")
new, n = re.subn(
    r"<!-- team-workflow:begin v\d+ -->[\s\S]*?<!-- team-workflow:end v\d+ -->",
    tpl,
    text,
    count=1,
)
if n != 1:
    sys.exit("team-workflow markers: expected 1 block, found %d" % n)
if not new.endswith("\n"):
    new += "\n"
if new == text:
    print("   team-workflow 段已是当前模板，跳过写入（不生成备份）")
    raise SystemExit(0)
stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
bak = path.with_name(f"{path.name}.bak.{stamp}")
i = 1
while bak.exists():
    bak = path.with_name(f"{path.name}.bak.{stamp}-{i}")
    i += 1
shutil.copy2(path, bak)
path.write_text(new, encoding="utf-8")
m = re.search(r"<!-- team-workflow:begin v\d+ -->", tpl)
print("   已替换 team-workflow 段：" + (m.group(0) if m else "模板缺标记") + f"（备份：{bak}）")
PY
  else
    python3 - "$target" "$SRC_DIR/core/templates/AGENTS.global.md" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
tpl = Path(sys.argv[2]).read_text(encoding="utf-8").strip()
existing = path.read_text(encoding="utf-8") if path.exists() else ""
prefix = existing
if prefix and not prefix.endswith("\n"):
    prefix += "\n"
new = prefix + tpl + "\n"
if existing == new:
    print(f"   {path} 已包含当前 team-workflow 模板，跳过写入")
    raise SystemExit(0)
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(new, encoding="utf-8")
print(f"   已追加到 {path}")
PY
  fi
}

strip_team_workflow() {
  local target="$1"
  if [ ! -f "$target" ] || ! grep -q "team-workflow:begin" "$target"; then
    return 0
  fi
  python3 - "$target" <<'PY'
import datetime, re, shutil, sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
new, n = re.subn(
    r"\n?<!-- team-workflow:begin[^>]*-->[\s\S]*?<!-- team-workflow:end[^>]*-->\n?",
    "\n",
    text,
)
if not n:
    raise SystemExit(0)
new = re.sub(r"\n{3,}", "\n\n", new).strip("\n") + "\n"
if new == text:
    raise SystemExit(0)
stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
bak = path.with_name(f"{path.name}.bak.{stamp}")
i = 1
while bak.exists():
    bak = path.with_name(f"{path.name}.bak.{stamp}-{i}")
    i += 1
shutil.copy2(path, bak)
path.write_text(new, encoding="utf-8")
print(f"   已移除 team-workflow 段（备份：{bak}）")
PY
}

checkout_ref() {
  local repo="$1" ref="$2" target=""
  git -C "$repo" fetch --tags --force origin
  if git -C "$repo" rev-parse --verify --quiet "refs/remotes/origin/${ref}^{commit}" >/dev/null 2>&1; then
    target="origin/${ref}"
  elif git -C "$repo" rev-parse --verify --quiet "${ref}^{commit}" >/dev/null 2>&1; then
    target="$ref"
  else
    echo "❌ 无法解析 --ref ${ref}（已 fetch origin 与 tags）" >&2
    return 2
  fi
  git -C "$repo" checkout --detach "$target"
  echo "   已锁定到 ${target}（$(git -C "$repo" rev-parse --short HEAD)）"
}

manifest_path_for() {
  local p="$1" candidate
  for candidate in "$SCRIPT_DIR/platforms/$p/manifest.yml" "$SRC_DIR/platforms/$p/manifest.yml"; do
    if [ -f "$candidate" ]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  return 1
}

manifest_field() {
  local key="$1" file="$2"
  sed -n "s/^${key}:[[:space:]]*//p" "$file" | head -n1 | tr -d '"'
}

platform_skills_dir() {
  local file val
  file="$(manifest_path_for "$1")" || return 1
  val="$(manifest_field skills_dir "$file")"
  [ -n "$val" ] || return 1
  expand_home "$val"
}

platform_instructions_file() {
  local file val
  file="$(manifest_path_for "$1")" || return 1
  val="$(manifest_field instructions_file "$file")"
  [ -n "$val" ] || return 1
  expand_home "$val"
}

platform_commands_dir() {
  local file val
  file="$(manifest_path_for "$1")" || return 1
  val="$(manifest_field commands_dir "$file")"
  [ -n "$val" ] || return 1
  expand_home "$val"
}

install_platform_commands() {
  local platform="${PLATFORM:-opencode}" src_root cmd_dir f dest base link_target
  for candidate in \
    "$SRC_DIR/adapters/platform/$platform/commands" \
    "$SCRIPT_DIR/adapters/platform/$platform/commands"; do
    if [ -d "$candidate" ]; then src_root="$candidate"; break; fi
  done
  [ -n "${src_root:-}" ] || return 0
  cmd_dir="$(platform_commands_dir "$platform" 2>/dev/null || true)"
  [ -n "$cmd_dir" ] || return 0
  mkdir -p "$cmd_dir"
  for f in "$src_root"/*.md; do
    [ -f "$f" ] || continue
    base="$(basename "$f")"
    dest="$cmd_dir/$base"
    if [ -e "$dest" ] && [ ! -L "$dest" ]; then
      echo "   ⚠️ 已有同名命令文件（未覆盖）：$dest" >&2
      continue
    fi
    if [ -L "$dest" ]; then
      link_target="$(readlink "$dest" || true)"
      case "$link_target" in
        "$SRC_DIR"/*|"$SCRIPT_DIR"/*) ;;
        *) echo "   ⚠️ 已有同名命令链接指向别处（未覆盖）：$dest" >&2; continue ;;
      esac
    fi
    ln -sfn "$f" "$dest"
    echo "   已链接命令 /$(basename "$base" .md) -> $dest"
  done
}

uninstall_platform_commands() {
  local platform="${PLATFORM:-opencode}" cmd_dir f link_target
  cmd_dir="$(platform_commands_dir "$platform" 2>/dev/null || true)"
  [ -n "$cmd_dir" ] && [ -d "$cmd_dir" ] || return 0
  for f in "$cmd_dir"/*.md; do
    [ -L "$f" ] || continue
    link_target="$(readlink "$f" || true)"
    case "$link_target" in
      "$SRC_DIR"/*|"$SCRIPT_DIR"/*) rm -f "$f" ;;
    esac
  done
}

# agents-sync 检测：显式 AGENTS_SYNC_BIN > 仓库内置 scripts/agents-sync > PATH > ~/.local/bin/agents-sync
# 显式 AGENTS_SYNC_BIN=none 可禁用 agents-sync 镜像（legacy 回退）
AGENTS_SYNC=""
find_slim_sync() {
  local candidate
  for candidate in \
    "$SCRIPT_DIR/adapters/platform/opencode/sync_orchestrator_append.py" \
    "$SRC_DIR/adapters/platform/opencode/sync_orchestrator_append.py"; do
    if [ -f "$candidate" ]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  return 1
}

detect_agents_sync() {
  AGENTS_SYNC=""
  if [ -n "${AGENTS_SYNC_BIN:-}" ]; then
    if [ "$AGENTS_SYNC_BIN" = "none" ]; then return 0; fi
    AGENTS_SYNC="$AGENTS_SYNC_BIN"
    return 0
  fi
  local candidate
  for candidate in "$SCRIPT_DIR/scripts/agents-sync" "$SRC_DIR/scripts/agents-sync"; do
    if [ -x "$candidate" ]; then
      AGENTS_SYNC="$candidate"
      return 0
    fi
  done
  if command -v agents-sync >/dev/null 2>&1; then
    AGENTS_SYNC="$(command -v agents-sync)"
  elif [ -x "$HOME/.local/bin/agents-sync" ]; then
    AGENTS_SYNC="$HOME/.local/bin/agents-sync"
  fi
}

SKILLS=(phper666-teamflow-bugfix phper666-teamflow-change-propagation phper666-teamflow-consensus-doc phper666-teamflow-consensus-scan phper666-teamflow-implement-discipline phper666-teamflow-lesson-deposit phper666-teamflow-project-overview phper666-teamflow-story-to-contract phper666-teamflow-tech-design phper666-teamflow-workflow-setup phper666-git-commit phper666-git-worktree phper666-git-rollback phper666-git-pr)

resolve_targets() {
  if [ -n "$PLATFORM" ] && [ -n "$AGENTS_SYNC" ]; then
    # agents-sync 模式：canonical 统一维护，随后 agents-sync --fix 镜像平台入口
    TARGET_DIR="$AGENTS_SKILLS_DIR"
    AGENTS="${AGENTS_FILE:-$HOME/.agents/AGENTS.md}"
  elif [ -n "$PLATFORM" ]; then
    TARGET_DIR="${SKILLS_DIR:-$(platform_skills_dir "$PLATFORM")}"
    AGENTS="${AGENTS_FILE:-$(platform_instructions_file "$PLATFORM")}"
  else
    AGENTS="${AGENTS_FILE:-$HOME/.agents/AGENTS.md}"
    if [ -n "$AGENTS_SYNC" ]; then
      TARGET_DIR="$AGENTS_SKILLS_DIR"
    else
      TARGET_DIR="${SKILLS_DIR:-$HOME/.config/opencode/skills}"
    fi
  fi
}

if [ "$UNINSTALL" -eq 1 ]; then
  if [ -f "core/templates/AGENTS.global.md" ] && ls core/skills/phper666-teamflow-*/SKILL.md >/dev/null 2>&1; then
    SRC_DIR="$(pwd)"
  elif [ -f "$SCRIPT_DIR/core/templates/AGENTS.global.md" ]; then
    SRC_DIR="$SCRIPT_DIR"
  fi
  if [ -n "$PLATFORM" ] && ! manifest_path_for "$PLATFORM" >/dev/null 2>&1; then
    echo "不支持的平台: ${PLATFORM}（平台 manifest 不存在）" >&2
    exit 2
  fi
  detect_agents_sync
  resolve_targets
  removed=0
  for s in "${SKILLS[@]}"; do
    dest="$TARGET_DIR/$s"
    if [ -L "$dest" ]; then
      link_target="$(readlink "$dest" || true)"
      case "$link_target" in
        "$SRC_DIR"/*) rm -f "$dest"; removed=$((removed + 1)) ;;
      esac
    fi
  done
  uninstall_platform_commands
  strip_team_workflow "$AGENTS"
  if [ -z "$PLATFORM" ] || [ "$PLATFORM" = "opencode" ]; then
    if SLIM_SYNC="$(find_slim_sync)"; then
      python3 "$SLIM_SYNC" --uninstall || echo "   ⚠️ opencode+slim orchestrator append 卸载同步失败（继续）" >&2
    fi
  fi
  if [ "$PLATFORM" = "pi" ]; then
    PI_AGENTS="$(platform_instructions_file pi)"
    PI_APPEND="$(dirname "$PI_AGENTS")/APPEND_SYSTEM.md"
    if [ -f "$PI_APPEND" ] && [ -f "$SRC_DIR/platforms/pi/APPEND_SYSTEM.md" ] && cmp -s "$PI_APPEND" "$SRC_DIR/platforms/pi/APPEND_SYSTEM.md"; then
      rm -f "$PI_APPEND"
    fi
  fi
  echo "已卸载 ${removed} 个 skill 链接（目标目录：${TARGET_DIR}；AGENTS：${AGENTS}）"
  exit 0
fi

echo "== 1/4 克隆/更新仓库"
if [ -f "core/templates/AGENTS.global.md" ] && ls core/skills/phper666-teamflow-*/SKILL.md >/dev/null 2>&1; then
  SRC_DIR="$(pwd)"   # 已在仓库内运行（AI 直接安装场景），跳过克隆
  if [ -n "$REF" ]; then
    requested_commit="$(git -C "$SRC_DIR" rev-parse --verify "${REF}^{commit}" 2>/dev/null || true)"
    current_commit="$(git -C "$SRC_DIR" rev-parse --verify HEAD 2>/dev/null || true)"
    if [ -z "$requested_commit" ]; then
      echo "❌ 无法解析 --ref ${REF}（当前在仓库内执行，不会自动 fetch/切换版本；请先 git checkout ${REF} 或使用独立目录安装）" >&2
      exit 2
    fi
    if [ "$requested_commit" != "$current_commit" ]; then
      echo "❌ 当前仓库 HEAD（${current_commit}）不等于 --ref ${REF}（${requested_commit}）；请先 git checkout ${REF}，或改用独立 SRC_DIR 让安装器检出" >&2
      exit 2
    fi
    echo "   已在仓库内（${SRC_DIR}），HEAD 与 --ref ${REF} 一致"
  else
    echo "   已在仓库内（${SRC_DIR}），跳过克隆"
  fi
elif [ -d "${SRC_DIR}/.git" ]; then
  if [ -n "$REF" ]; then
    echo "   已存在 ${SRC_DIR}，fetch 并锁定检出 ${REF}"
    checkout_ref "$SRC_DIR" "$REF"
  else
    echo "   已存在 ${SRC_DIR}，git pull 更新"
    git -C "${SRC_DIR}" pull --ff-only
  fi
else
  git clone "$REPO_URL" "$SRC_DIR"
  if [ -n "$REF" ]; then
    echo "   检出指定版本 ${REF}"
    checkout_ref "$SRC_DIR" "$REF"
  fi
fi
if [ -d "${SRC_DIR}/.git" ]; then
  echo "   installed ref: $(git -C "${SRC_DIR}" describe --tags --always --dirty 2>/dev/null || echo "${REF:-unknown}") (requested: ${REF:-default})"
fi

if [ -n "$PLATFORM" ] && [ ! -f "$SRC_DIR/platforms/$PLATFORM/manifest.yml" ]; then
  echo "不支持的平台: ${PLATFORM}（平台 manifest 不存在: $SRC_DIR/platforms/$PLATFORM/manifest.yml）" >&2
  exit 2
fi

detect_agents_sync
resolve_targets
if [ -n "$PLATFORM" ] && [ -z "$AGENTS_SYNC" ]; then
  echo "== 2/4 链接 skills 到平台目录（--platform ${PLATFORM}）"
elif [ -n "$AGENTS_SYNC" ]; then
  echo "== 2/4 链接 skills 到 canonical（方案 1：agents-sync 镜像）"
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
      2) TARGET_DIR="$HOME/.claude/skills" ;;
      3) TARGET_DIR="$HOME/.cursor/skills" ;;
      4) read -r -p "   输入目录路径: " TARGET_DIR ;;
      *) TARGET_DIR="${SKILLS_DIR:-$HOME/.config/opencode/skills}" ;;
    esac
  fi
fi
mkdir -p "$TARGET_DIR"
for s in "${SKILLS[@]}"; do
  dest="$TARGET_DIR/$s"
  if [ -e "$dest" ] && [ ! -L "$dest" ]; then
    echo "   ❌ $dest 是实体目录（非 symlink），为避免覆盖已中止；请先归档或迁移后重跑" >&2
    exit 1
  fi
  ln -sfn "${SRC_DIR}/core/skills/$s" "$dest"
done
echo "   linked ${#SKILLS[@]} 个 skill -> $TARGET_DIR"
install_platform_commands
echo "== 2.5/4 冲突检测（git skills 同类冲突）"
if [ -f "$SCRIPT_DIR/scripts/detect-git-conflicts.sh" ]; then
  SKILLS_DIR="$TARGET_DIR" bash "$SCRIPT_DIR/scripts/detect-git-conflicts.sh" || true   # 提示语气，不阻断
elif [ -f "$SRC_DIR/scripts/detect-git-conflicts.sh" ]; then
  SKILLS_DIR="$TARGET_DIR" bash "$SRC_DIR/scripts/detect-git-conflicts.sh" || true
else
  echo "   未找到冲突检测脚本，跳过"
fi
echo "== 3/4 AGENTS.md 导航段（按标记替换/幂等）"
inject_team_workflow "$AGENTS"
if [ "$PLATFORM" = "pi" ]; then
  PI_AGENTS="$(platform_instructions_file pi)"
  if [ -f "$SRC_DIR/platforms/pi/APPEND_SYSTEM.md" ]; then
    PI_APPEND="$(dirname "$PI_AGENTS")/APPEND_SYSTEM.md"
    if [ -e "$PI_APPEND" ] && ! cmp -s "$SRC_DIR/platforms/pi/APPEND_SYSTEM.md" "$PI_APPEND"; then
      echo "   保留现有 ${PI_APPEND}（未覆盖）；如需路由提示请手动合并 platforms/pi/APPEND_SYSTEM.md" >&2
    else
      mkdir -p "$(dirname "$PI_APPEND")"
      cp "$SRC_DIR/platforms/pi/APPEND_SYSTEM.md" "$PI_APPEND"
      echo "   已写入 Pi 路由提示：${PI_APPEND}"
    fi
  fi
  PI_SETTINGS="$(dirname "$PI_AGENTS")/settings.json"
  python3 - "$PI_SETTINGS" <<'PY'
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
try:
    raw = path.read_text(encoding="utf-8") if path.exists() else ""
    data = json.loads(raw) if raw.strip() else {}
except Exception as exc:
    print(f"   保留现有 {path}（JSON 解析失败：{exc}）；未写入 defaultThinkingLevel", file=sys.stderr)
    raise SystemExit(0)
if not isinstance(data, dict):
    print(f"   保留现有 {path}（非 JSON 对象）；未写入 defaultThinkingLevel", file=sys.stderr)
    raise SystemExit(0)
if "defaultThinkingLevel" in data:
    if data["defaultThinkingLevel"] != "high":
        print(f"   保留现有 {path} 的 defaultThinkingLevel={data['defaultThinkingLevel']}（不覆盖为 high）")
else:
    path.parent.mkdir(parents=True, exist_ok=True)
    data["defaultThinkingLevel"] = "high"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"   已补齐 Pi 默认思考级别 high：{path}")
PY
fi
echo "== 3.5/4 opencode+slim orchestrator append（自动）"
if [ -z "$PLATFORM" ] || [ "$PLATFORM" = "opencode" ]; then
  if SLIM_SYNC="$(find_slim_sync)"; then
    python3 "$SLIM_SYNC" || echo "   ⚠️ opencode+slim orchestrator append 同步失败（继续安装）" >&2
  else
    echo "   未找到 sync_orchestrator_append.py，跳过"
  fi
else
  echo "   非 opencode 平台，跳过"
fi
echo "== 4/4 平台镜像同步（agents-sync）"
if [ -n "$AGENTS_SYNC" ]; then
  if SKILLS_SYNC_NO_BOOTSTRAP=1 "$AGENTS_SYNC" --fix; then
    echo "   ✅ agents-sync --fix 已同步各平台镜像与 AGENTS.md 入口"
  else
    echo "   ⚠️ agents-sync --fix 失败，请手动运行 agents-sync --fix 排查" >&2
  fi
else
  echo "   未检测到 agents-sync，跳过平台镜像（仅链接 ${TARGET_DIR}；AGENTS 写入 ${AGENTS}）"
fi
# 仓库内置 agents-sync 统一交付：新环境自动提供 ~/.local/bin/agents-sync 软链（不覆盖已有真实文件）
if [ -z "${AGENTS_SYNC_BIN:-}" ] && [ -n "$AGENTS_SYNC" ]; then
  case "$AGENTS_SYNC" in
    "$SCRIPT_DIR"/scripts/agents-sync|"$SRC_DIR"/scripts/agents-sync)
      CLI_SYNC="$HOME/.local/bin/agents-sync"
      if [ ! -e "$CLI_SYNC" ] && [ ! -L "$CLI_SYNC" ]; then
        mkdir -p "$HOME/.local/bin"
        ln -s "$AGENTS_SYNC" "$CLI_SYNC"
        echo "   已链接 agents-sync CLI：${CLI_SYNC} -> ${AGENTS_SYNC}"
      elif [ -L "$CLI_SYNC" ]; then
        if [ "$(readlink "$CLI_SYNC")" != "$AGENTS_SYNC" ]; then
          ln -sfn "$AGENTS_SYNC" "$CLI_SYNC"
          echo "   已更新 agents-sync CLI 链接：${CLI_SYNC} -> ${AGENTS_SYNC}"
        fi
      elif ! cmp -s "$CLI_SYNC" "$AGENTS_SYNC"; then
        echo "   检测到已有 ${CLI_SYNC}（内容不同，未覆盖）；install.sh 仍使用仓库内置版本" >&2
      fi
      ;;
  esac
fi
echo "== 完成。项目侧：跑 phper666-teamflow-workflow-setup（\"给这个项目接入研发工作流\"）"
