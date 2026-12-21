#!/usr/bin/env bash
# 工作流确定性脚本唯一运行时前置检查：Python 3.10+（仅标准库）。
# 用法：
#   bash scripts/ensure-python.sh --check [--quiet]
#   bash scripts/ensure-python.sh --install         # 需用户明确同意后执行
#   PYTHON_BIN=/path/to/python3 bash scripts/ensure-python.sh --check
# 退出码：0 可用；2 不可用/安装失败；1 用法错误。
set -euo pipefail

PY="${PYTHON_BIN:-python3}"
MODE="check"
QUIET=0

usage() {
  printf '%s\n' "用法: bash scripts/ensure-python.sh [--check|--install] [--quiet]"
  printf '%s\n' "  --check    检查 python3 是否 >=3.10（默认）"
  printf '%s\n' "  --install  在用户明确同意后尝试用系统包管理器安装 Python"
  printf '%s\n' "  --quiet    成功时不输出 JSON；失败仍输出 JSON"
}

for arg in "$@"; do
  case "$arg" in
    --check) MODE="check" ;;
    --install) MODE="install" ;;
    --quiet) QUIET=1 ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 1 ;;
  esac
done

detect_installer() {
  OS="$(uname -s 2>/dev/null || echo unknown)"
  INSTALL_CMD=""
  INSTALL_TOOL="manual"
  if [ "$OS" = "Darwin" ]; then
    if command -v brew >/dev/null 2>&1; then
      INSTALL_TOOL="brew"
      INSTALL_CMD="brew install python"
    fi
  elif [ "$OS" = "Linux" ]; then
    if command -v apt-get >/dev/null 2>&1; then
      INSTALL_TOOL="apt-get"
      INSTALL_CMD="sudo apt-get update && sudo apt-get install -y python3"
    elif command -v dnf >/dev/null 2>&1; then
      INSTALL_TOOL="dnf"
      INSTALL_CMD="sudo dnf install -y python3"
    elif command -v yum >/dev/null 2>&1; then
      INSTALL_TOOL="yum"
      INSTALL_CMD="sudo yum install -y python3"
    elif command -v apk >/dev/null 2>&1; then
      INSTALL_TOOL="apk"
      INSTALL_CMD="sudo apk add python3"
    elif command -v pacman >/dev/null 2>&1; then
      INSTALL_TOOL="pacman"
      INSTALL_CMD="sudo pacman -S --noconfirm python"
    elif command -v zypper >/dev/null 2>&1; then
      INSTALL_TOOL="zypper"
      INSTALL_CMD="sudo zypper --non-interactive install python3"
    fi
  else
    case "$OS" in
      MINGW*|MSYS*|CYGWIN*)
        if command -v winget >/dev/null 2>&1; then
          INSTALL_TOOL="winget"
          INSTALL_CMD="winget install -e --id Python.Python.3.12"
        fi
        ;;
    esac
  fi
}

print_unavailable() {
  local error="$1" message="$2" detail="${3:-}"
  detect_installer
  printf '{"ok":false,"runtime":"python3","required":">=3.10","python":"%s","error":"%s","message":"%s","version":"%s","install_tool":"%s","install_command":"%s","manual_url":"https://www.python.org/downloads/"}\n' \
    "$PY" "$error" "$message" "$detail" "$INSTALL_TOOL" "$INSTALL_CMD"
}

print_ok() {
  local version="$1"
  if [ "$QUIET" -eq 1 ]; then
    return 0
  fi
  printf '{"ok":true,"runtime":"python3","required":">=3.10","python":"%s","version":"%s"}\n' "$PY" "$version"
}

check_version() {
  if ! command -v "$PY" >/dev/null 2>&1; then
    return 10
  fi
  local version
  version="$("$PY" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 2>/dev/null || true)"
  if [ -z "$version" ]; then
    return 11
  fi
  local major="${version%%.*}"
  local rest="${version#*.}"
  local minor="${rest%%.*}"
  case "$major$minor" in
    *[!0-9]*|"") return 11 ;;
  esac
  if [ "$major" -lt 3 ] || { [ "$major" -eq 3 ] && [ "$minor" -lt 10 ]; }; then
    LAST_VERSION="$version"
    return 12
  fi
  LAST_VERSION="$version"
  return 0
}

LAST_VERSION=""
set +e
check_version
status=$?
set -e

if [ "$status" -eq 0 ]; then
  print_ok "$LAST_VERSION"
  exit 0
fi

case "$status" in
  10) print_unavailable "runtime_unavailable" "未检测到 Python 3.10+（未找到 python3）。工作流确定性脚本不可用；请在 CI 执行，或按 install_command 安装/让用户自行安装。" "" ;;
  12) print_unavailable "runtime_too_old" "Python 版本低于 3.10，工作流脚本不可用；请升级到 Python 3.10+。" "$LAST_VERSION" ;;
 *) print_unavailable "runtime_error" "python3 无法执行版本检查；工作流脚本不可用，请修复/重装 Python 3.10+。" "" ;;
esac

if [ "$MODE" = "install" ]; then
  detect_installer
  if [ -z "$INSTALL_CMD" ]; then
    printf '%s\n' "未找到可自动使用的系统包管理器；请手动安装 Python 3.10+：https://www.python.org/downloads/" >&2
    exit 2
  fi
  printf '%s\n' "正在执行安装命令: $INSTALL_CMD" >&2
  if ! bash -c "$INSTALL_CMD" >&2; then
    printf '%s\n' "自动安装失败；请改用系统包管理器或手动安装 Python 3.10+。" >&2
    exit 2
  fi
  set +e
  check_version
  status=$?
  set -e
  if [ "$status" -eq 0 ]; then
    print_ok "$LAST_VERSION"
    exit 0
  fi
  printf '%s\n' "安装后仍未检测到可用的 Python 3.10+（可能是 PATH 未刷新）；请新开终端重试。" >&2
  exit 2
fi
exit 2
