#!/usr/bin/env bash
set -euo pipefail

CLAUDE_DIR="$HOME/.claude"
INSTALL_DIR="$CLAUDE_DIR/devopsline"
SETTINGS_FILE="$CLAUDE_DIR/settings.json"

GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[0;33m'
RESET='\033[0m'

echo ""
echo -e "${YELLOW}Uninstalling devopsline...${RESET}"

# Remove statusLine from settings.json
if [ -f "$SETTINGS_FILE" ]; then
    python3 << 'PYEOF'
import json
from pathlib import Path

p = Path.home() / ".claude" / "settings.json"
if p.exists():
    with open(p) as f:
        settings = json.load(f)
    if "statusLine" in settings:
        cmd = settings["statusLine"].get("command", "")
        if "devopsline" in cmd:
            del settings["statusLine"]
            with open(p, "w") as f:
                json.dump(settings, f, indent=2)
            print("Removed statusLine from settings.json")
        else:
            print("statusLine points to a different script — leaving it alone")
    else:
        print("No statusLine in settings.json")
PYEOF
fi

# Remove install directory
if [ -d "$INSTALL_DIR" ]; then
    rm -rf "$INSTALL_DIR"
    echo -e "${GREEN}Removed $INSTALL_DIR${RESET}"
fi

# Check for backup
latest_backup=$(ls -t "$CLAUDE_DIR"/statusline-backup-*.json 2>/dev/null | head -1 || true)
if [ -n "$latest_backup" ]; then
    echo ""
    echo -e "${CYAN}Found backup: $latest_backup${RESET}"
    echo -e "${CYAN}To restore your previous statusline, run:${RESET}"
    echo -e "  python3 -c \"import json; s=json.load(open('$SETTINGS_FILE')); s['statusLine']=json.load(open('$latest_backup')); json.dump(s, open('$SETTINGS_FILE','w'), indent=2)\""
fi

echo ""
echo -e "${GREEN}✅ Uninstalled. Restart Claude Code to apply.${RESET}"
echo ""
