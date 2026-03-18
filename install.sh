#!/usr/bin/env bash
set -euo pipefail

# ─── devopsline installer ───────────────────────────────────────
#
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/snirkap/devopsline/main/install.sh | bash
#   or
#   git clone ... && cd devopsline && ./install.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_DIR="$HOME/.claude"
INSTALL_DIR="$CLAUDE_DIR/devopsline"
SETTINGS_FILE="$CLAUDE_DIR/settings.json"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
CYAN='\033[0;36m'
RED='\033[0;31m'
RESET='\033[0m'

info()  { echo -e "${CYAN}[INFO]${RESET}  $*"; }
ok()    { echo -e "${GREEN}[OK]${RESET}    $*"; }
warn()  { echo -e "${YELLOW}[WARN]${RESET}  $*"; }
error() { echo -e "${RED}[ERROR]${RESET} $*"; }

echo ""
echo -e "${CYAN}╔══════════════════════════════════════════════════╗${RESET}"
echo -e "${CYAN}║         devopsline — Installer                   ║${RESET}"
echo -e "${CYAN}║  DevOps context in your Claude Code session      ║${RESET}"
echo -e "${CYAN}╚══════════════════════════════════════════════════╝${RESET}"
echo ""

# ─── Check Python 3 ──────────────────────────────────────────────────────────
if ! command -v python3 &>/dev/null; then
    error "Python 3 is required but not found."
    error "Install it with: sudo apt install python3  (or brew install python3)"
    exit 1
fi

PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
info "Found Python $PYTHON_VERSION"

# ─── Check optional tools ────────────────────────────────────────────────────
echo ""
info "Checking DevOps tools on PATH..."

check_tool() {
    local tool=$1
    local widget=$2
    if command -v "$tool" &>/dev/null; then
        ok "$tool found → ${widget} widget enabled"
    else
        warn "$tool not found → ${widget} widget will be hidden"
    fi
}

check_tool "kubectl"    "Kubernetes"
check_tool "aws"        "AWS"
check_tool "terraform"  "Terraform"
check_tool "argocd"     "ArgoCD"
check_tool "docker"     "Docker"
check_tool "git"        "Git"

# ─── Backup existing statusline ──────────────────────────────────────────────
echo ""
if [ -f "$SETTINGS_FILE" ]; then
    existing_sl=$(python3 -c "
import json, sys
try:
    with open('$SETTINGS_FILE') as f:
        d = json.load(f)
    sl = d.get('statusLine', {})
    if sl:
        print(json.dumps(sl))
except:
    pass
" 2>/dev/null || true)

    if [ -n "$existing_sl" ]; then
        backup_file="$CLAUDE_DIR/statusline-backup-$(date +%Y%m%d%H%M%S).json"
        echo "$existing_sl" > "$backup_file"
        ok "Backed up existing statusLine config → $backup_file"
    fi
fi

# ─── Install files ───────────────────────────────────────────────────────────
info "Installing to $INSTALL_DIR..."
mkdir -p "$INSTALL_DIR"

cp "$SCRIPT_DIR/statusline.py" "$INSTALL_DIR/statusline.py"
chmod +x "$INSTALL_DIR/statusline.py"
ok "Copied statusline.py"

# ─── Create default config if not exists ─────────────────────────────────────
CONFIG_FILE="$CLAUDE_DIR/devopsline.json"
if [ ! -f "$CONFIG_FILE" ]; then
    cat > "$CONFIG_FILE" << 'DEFAULTCONFIG'
{
  "widgets": {
    "claude_model": true,
    "context_usage": true,
    "cost": true,
    "git": true,
    "kubernetes": true,
    "aws": true,
    "terraform": true,
    "argocd": true,
    "docker": true
  },
  "layout": {
    "separator": " │ ",
    "lines": 2,
    "line1": ["kubernetes", "aws", "terraform", "docker", "argocd"],
    "line2": ["claude_model", "context_usage", "cost", "git"]
  },
  "argocd": {
    "server": "",
    "app_name": ""
  },
  "context_thresholds": {
    "green": 50,
    "yellow": 70,
    "orange": 85
  }
}
DEFAULTCONFIG
    ok "Created default config → $CONFIG_FILE"
else
    ok "Config already exists → $CONFIG_FILE (keeping yours)"
fi

# ─── Update Claude Code settings.json ────────────────────────────────────────
info "Configuring Claude Code settings..."

mkdir -p "$CLAUDE_DIR"

python3 << PYEOF
import json
from pathlib import Path

settings_path = Path("$SETTINGS_FILE")

if settings_path.exists():
    with open(settings_path) as f:
        settings = json.load(f)
else:
    settings = {}

settings["statusLine"] = {
    "type": "command",
    "command": "python3 $INSTALL_DIR/statusline.py",
    "padding": 0
}

with open(settings_path, "w") as f:
    json.dump(settings, f, indent=2)

print("Done")
PYEOF

ok "Updated $SETTINGS_FILE"

# ─── Done ────────────────────────────────────────────────────────────────────
echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════════╗${RESET}"
echo -e "${GREEN}║  Installation complete!                          ║${RESET}"
echo -e "${GREEN}║                                                  ║${RESET}"
echo -e "${GREEN}║  Restart Claude Code to see your new statusline  ║${RESET}"
echo -e "${GREEN}║                                                  ║${RESET}"
echo -e "${GREEN}║  Config:  ~/.claude/devopsline.json              ║${RESET}"
echo -e "${GREEN}║  Script:  ~/.claude/devopsline/statusline.py     ║${RESET}"
echo -e "${GREEN}╚══════════════════════════════════════════════════╝${RESET}"
echo ""
echo -e "  ${CYAN}Customize:${RESET} Edit ~/.claude/devopsline.json"
echo -e "  ${CYAN}Test:${RESET}      echo '{}' | python3 $INSTALL_DIR/statusline.py"
echo -e "  ${CYAN}Uninstall:${RESET} ./uninstall.sh"
echo ""
