#!/usr/bin/env bash
# ─── Demo / Test Script ──────────────────────────────────────────────────────
# Run this to see what the statusline looks like with mock data.
# Usage: ./test.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo ""
echo "═══════════════════════════════════════════════════════════════"
echo "  devopsline — Test / Preview"
echo "═══════════════════════════════════════════════════════════════"
echo ""

# ─── Test 1: Full mock data ──────────────────────────────────────────────────
echo "▸ Test 1: Full Claude Code session data (simulated)"
echo "  ─────────────────────────────────────────────────"
echo '{
  "model": {"display_name": "Claude Opus 4"},
  "context_window": {
    "total_input_tokens": 85000,
    "total_output_tokens": 15000,
    "context_window_size": 200000
  },
  "cost_usd": 2.47,
  "cwd": "'"$(pwd)"'"
}' | python3 "$SCRIPT_DIR/statusline.py"
echo ""
echo ""

# ─── Test 2: High context usage ──────────────────────────────────────────────
echo "▸ Test 2: High context usage (warning colors)"
echo "  ─────────────────────────────────────────────────"
echo '{
  "model": {"display_name": "Sonnet 4"},
  "context_window": {
    "total_input_tokens": 160000,
    "total_output_tokens": 25000,
    "context_window_size": 200000
  },
  "cost_usd": 8.92,
  "cwd": "'"$(pwd)"'"
}' | python3 "$SCRIPT_DIR/statusline.py"
echo ""
echo ""

# ─── Test 3: Minimal data ───────────────────────────────────────────────────
echo "▸ Test 3: Empty session (DevOps widgets only)"
echo "  ─────────────────────────────────────────────────"
echo '{}' | python3 "$SCRIPT_DIR/statusline.py"
echo ""
echo ""

# ─── Test 4: Low usage ──────────────────────────────────────────────────────
echo "▸ Test 4: Fresh session (low usage)"
echo "  ─────────────────────────────────────────────────"
echo '{
  "model": {"display_name": "Opus 4"},
  "context_window": {
    "total_input_tokens": 5000,
    "total_output_tokens": 2000,
    "context_window_size": 200000
  },
  "cost_usd": 0.12,
  "cwd": "'"$(pwd)"'"
}' | python3 "$SCRIPT_DIR/statusline.py"
echo ""

echo "═══════════════════════════════════════════════════════════════"
echo "  DevOps widgets shown above depend on tools installed locally"
echo "  (kubectl, aws, terraform, docker, argocd, git)"
echo "═══════════════════════════════════════════════════════════════"
echo ""
