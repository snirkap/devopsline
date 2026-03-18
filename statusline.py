#!/usr/bin/env python3
"""
devopsline — A DevOps-focused status line for Claude Code.

Displays infrastructure context (K8s, AWS, Terraform, ArgoCD, Docker)
alongside standard Claude Code metrics (model, context %, git, cost).

Reads JSON session data from stdin (piped by Claude Code) and prints
a formatted, color-coded status line to stdout.
"""

from __future__ import annotations

import json
import os
import sys
import subprocess
import shutil
from pathlib import Path

# ─── ANSI Color Helpers ───────────────────────────────────────────────────────

class C:
    """ANSI color/style codes."""
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"

    # Foreground
    RED     = "\033[31m"
    GREEN   = "\033[32m"
    YELLOW  = "\033[33m"
    BLUE    = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN    = "\033[36m"
    WHITE   = "\033[37m"
    GRAY    = "\033[90m"
    ORANGE  = "\033[38;5;208m"

    # Bright
    BR_RED    = "\033[91m"
    BR_GREEN  = "\033[92m"
    BR_YELLOW = "\033[93m"
    BR_BLUE   = "\033[94m"
    BR_CYAN   = "\033[96m"

    @staticmethod
    def colored(text: str, color: str) -> str:
        return f"{color}{text}{C.RESET}"


# ─── Configuration ────────────────────────────────────────────────────────────

DEFAULT_CONFIG = {
    "widgets": {
        "claude_model": True,
        "context_usage": True,
        "cost": True,
        "git": True,
        "kubernetes": True,
        "aws": True,
        "terraform": True,
        "argocd": True,
        "docker": True,
    },
    "layout": {
        "separator": " │ ",
        "lines": 2,           # 1 = single line, 2 = two lines
        "line1": ["kubernetes", "aws", "terraform", "docker", "argocd"],
        "line2": ["claude_model", "context_usage", "cost", "git"],
    },
    "argocd": {
        "server": "",         # ArgoCD server URL (empty = auto-detect from env)
        "app_name": "",       # Specific app to monitor (empty = detect from git)
    },
    "context_thresholds": {
        "green": 50,
        "yellow": 70,
        "orange": 85,
        # above 85 = red
    },
    "cost_thresholds": {
        "green": 1,
        "yellow": 5,
        # above 5 = red
    },
}


def load_config() -> dict:
    """Load config from ~/.claude/devopsline.json, falling back to defaults."""
    config_paths = [
        Path.home() / ".claude" / "devopsline.json",
        Path.home() / ".config" / "devopsline" / "config.json",
    ]
    for p in config_paths:
        if p.exists():
            try:
                with open(p) as f:
                    user_cfg = json.load(f)
                # Deep merge with defaults
                merged = {**DEFAULT_CONFIG}
                for key, val in user_cfg.items():
                    if isinstance(val, dict) and key in merged and isinstance(merged[key], dict):
                        merged[key] = {**merged[key], **val}
                    else:
                        merged[key] = val
                return merged
            except (json.JSONDecodeError, OSError):
                pass
    return DEFAULT_CONFIG


# ─── Utility ──────────────────────────────────────────────────────────────────

def run_cmd(cmd: list[str], timeout: float = 2.0) -> str | None:
    """Run a command and return stripped stdout, or None on failure."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        pass
    return None


def cmd_exists(name: str) -> bool:
    """Check if a CLI tool is available on PATH."""
    return shutil.which(name) is not None


# ─── Widget: Claude Model ────────────────────────────────────────────────────

def widget_claude_model(data: dict) -> str:
    model_info = data.get("model", {})
    name = model_info.get("display_name", "") or model_info.get("name", "")
    if not name:
        return ""
    return C.colored(f"🤖 {name}", C.BR_CYAN)


# ─── Widget: Context Usage ───────────────────────────────────────────────────

def widget_context_usage(data: dict, config: dict) -> str:
    cw = data.get("context_window", {})
    total_in = cw.get("total_input_tokens", 0)
    total_out = cw.get("total_output_tokens", 0)
    window_size = cw.get("context_window_size", 200000)

    if window_size == 0:
        return ""

    used = total_in + total_out
    if used == 0 and not cw:
        return ""
    pct = (used / window_size) * 100

    thresholds = config.get("context_thresholds", DEFAULT_CONFIG["context_thresholds"])

    if pct < thresholds["green"]:
        color = C.GREEN
    elif pct < thresholds["yellow"]:
        color = C.YELLOW
    elif pct < thresholds["orange"]:
        color = C.ORANGE
    else:
        color = C.BR_RED

    # Build a mini progress bar
    bar_width = 12
    filled = int((pct / 100) * bar_width)
    filled = min(filled, bar_width)
    bar = "█" * filled + "░" * (bar_width - filled)

    used_k = used / 1000
    window_k = window_size / 1000

    return C.colored(f"📟 {used_k:.0f}k/{window_k:.0f}k [{bar}] {pct:.1f}%", color)


# ─── Widget: Cost ────────────────────────────────────────────────────────────

def widget_cost(data: dict, config: dict) -> str:
    cost_usd = data.get("cost", {}).get("total_cost_usd", 0) or data.get("cost_usd", 0)
    if cost_usd and cost_usd > 0:
        thresholds = config.get("cost_thresholds", DEFAULT_CONFIG["cost_thresholds"])
        fmt = f"${cost_usd:.3f}" if cost_usd < 1 else f"${cost_usd:.2f}"
        if cost_usd < thresholds["green"]:
            return C.colored(f"💰 {fmt}", C.GREEN)
        elif cost_usd < thresholds["yellow"]:
            return C.colored(f"💰 {fmt}", C.YELLOW)
        else:
            return C.colored(f"💰 {fmt}", C.BR_RED)
    return ""


# ─── Widget: Git ─────────────────────────────────────────────────────────────

def widget_git(data: dict) -> str:
    cwd = data.get("cwd", os.getcwd())

    branch = run_cmd(["git", "-C", cwd, "--no-optional-locks", "rev-parse", "--abbrev-ref", "HEAD"])
    if not branch:
        return ""

    # Count changes
    staged = run_cmd(["git", "-C", cwd, "--no-optional-locks", "diff", "--cached", "--numstat"])
    unstaged = run_cmd(["git", "-C", cwd, "--no-optional-locks", "diff", "--numstat"])

    staged_count = len(staged.splitlines()) if staged else 0
    unstaged_count = len(unstaged.splitlines()) if unstaged else 0

    parts = [C.colored(f"🌿 {branch}", C.GREEN)]

    if staged_count > 0:
        parts.append(C.colored(f"+{staged_count}", C.BR_GREEN))
    if unstaged_count > 0:
        parts.append(C.colored(f"~{unstaged_count}", C.YELLOW))

    return " ".join(parts)


# ─── Widget: Kubernetes ──────────────────────────────────────────────────────

def widget_kubernetes(data: dict) -> str:
    if not cmd_exists("kubectl"):
        return ""

    context = run_cmd(["kubectl", "config", "current-context"])
    if not context:
        return ""

    namespace = run_cmd([
        "kubectl", "config", "view", "--minify",
        "--output", "jsonpath={.contexts[0].context.namespace}"
    ])
    namespace = namespace or "default"

    # Color-code production contexts as red warning
    ctx_display = context
    if any(prod in context.lower() for prod in ["prod", "production", "prd", "live"]):
        ctx_color = C.BR_RED
        icon = "☸️ "
    elif any(stg in context.lower() for stg in ["staging", "stg", "preprod", "pre-prod"]):
        ctx_color = C.YELLOW
        icon = "☸️ "
    else:
        ctx_color = C.CYAN
        icon = "☸️ "

    # Shorten long EKS/GKE context names
    if "eks" in context.lower() or ":cluster/" in context:
        # arn:aws:eks:region:account:cluster/name → name
        parts = context.split("/")
        if len(parts) > 1:
            ctx_display = parts[-1]
    elif "_gke_" in context:
        # gke_project_region_name → name
        parts = context.split("_")
        if len(parts) >= 4:
            ctx_display = parts[-1]

    ns_color = C.BR_RED if namespace in ("kube-system", "default") else C.CYAN

    return (
        C.colored(f"{icon}{ctx_display}", ctx_color)
        + C.colored("/", C.GRAY)
        + C.colored(namespace, ns_color)
    )


# ─── Widget: AWS ─────────────────────────────────────────────────────────────

def widget_aws(data: dict) -> str:
    profile = os.environ.get("AWS_PROFILE", "")
    region = os.environ.get("AWS_REGION", "") or os.environ.get("AWS_DEFAULT_REGION", "")

    # Try to get from AWS config if not in env
    if not cmd_exists("aws"):
        if not profile and not region:
            return ""
    else:
        if not profile:
            caller = run_cmd(["aws", "sts", "get-caller-identity", "--query", "Account", "--output", "text"])
            if not caller:
                if not region:
                    return ""
            else:
                profile = "default"
        if not region:
            region = run_cmd(["aws", "configure", "get", "region"]) or ""

    if not profile and not region:
        return ""

    # Color-code production profiles
    if any(prod in profile.lower() for prod in ["prod", "production", "prd", "live"]):
        color = C.BR_RED
    elif any(stg in profile.lower() for stg in ["staging", "stg", "preprod"]):
        color = C.YELLOW
    else:
        color = C.BR_YELLOW

    parts = []
    if profile:
        parts.append(profile)
    if region:
        parts.append(region)

    display = ":".join(parts) if parts else ""
    return C.colored(f"☁️  {display}", color) if display else ""


# ─── Widget: Terraform ───────────────────────────────────────────────────────

def widget_terraform(data: dict) -> str:
    cwd = data.get("cwd", os.getcwd())

    # Check if we're in a Terraform directory
    tf_dir = Path(cwd) / ".terraform"
    has_tf_files = any(Path(cwd).glob("*.tf"))

    if not tf_dir.exists() and not has_tf_files:
        return ""

    if not cmd_exists("terraform"):
        return ""

    workspace = run_cmd(["terraform", f"-chdir={cwd}", "workspace", "show"])
    if not workspace:
        return ""

    # Color-code workspaces
    if any(prod in workspace.lower() for prod in ["prod", "production", "prd", "live"]):
        color = C.BR_RED
    elif any(stg in workspace.lower() for stg in ["staging", "stg", "preprod"]):
        color = C.YELLOW
    elif workspace == "default":
        color = C.GRAY
    else:
        color = C.MAGENTA

    return C.colored(f"🏗️  {workspace}", color)


# ─── Widget: ArgoCD ──────────────────────────────────────────────────────────

def widget_argocd(data: dict, config: dict) -> str:
    if not cmd_exists("argocd"):
        return ""

    argocd_cfg = config.get("argocd", {})
    app_name = argocd_cfg.get("app_name", "")

    # Try to detect app from git repo name
    if not app_name:
        cwd = data.get("cwd", os.getcwd())
        repo_name = run_cmd(["git", "-C", cwd, "rev-parse", "--show-toplevel"])
        if repo_name:
            app_name = Path(repo_name).name

    if not app_name:
        return ""

    # Get sync status — try CLI first, fall back gracefully
    sync_info = run_cmd(["argocd", "app", "get", app_name, "--output", "json"], timeout=3.0)
    if not sync_info:
        return C.colored(f"🔄 {app_name}:?", C.GRAY)

    try:
        app_data = json.loads(sync_info)
        sync_status = app_data.get("status", {}).get("sync", {}).get("status", "Unknown")
        health_status = app_data.get("status", {}).get("health", {}).get("status", "Unknown")

        sync_colors = {
            "Synced": C.GREEN,
            "OutOfSync": C.BR_RED,
            "Unknown": C.GRAY,
        }
        health_colors = {
            "Healthy": C.GREEN,
            "Degraded": C.BR_RED,
            "Progressing": C.YELLOW,
            "Suspended": C.GRAY,
            "Missing": C.BR_RED,
            "Unknown": C.GRAY,
        }

        sync_c = sync_colors.get(sync_status, C.GRAY)
        health_c = health_colors.get(health_status, C.GRAY)

        sync_icon = "✓" if sync_status == "Synced" else "✗" if sync_status == "OutOfSync" else "?"

        return (
            C.colored(f"🔄 {app_name}:", C.CYAN)
            + C.colored(f"{sync_icon}{sync_status}", sync_c)
            + C.colored("/", C.GRAY)
            + C.colored(health_status, health_c)
        )
    except (json.JSONDecodeError, KeyError):
        return C.colored(f"🔄 {app_name}:?", C.GRAY)


# ─── Widget: Docker ──────────────────────────────────────────────────────────

def widget_docker(data: dict) -> str:
    if not cmd_exists("docker"):
        return ""

    context = run_cmd(["docker", "context", "show"])
    if not context:
        return ""

    # Count running containers (fast check)
    running = run_cmd(["docker", "ps", "-q", "--no-trunc"])
    container_count = len(running.splitlines()) if running else 0

    if context == "default" and container_count == 0:
        return ""  # Don't show if nothing interesting

    parts = [C.colored(f"🐳 {context}", C.BLUE)]
    if container_count > 0:
        parts.append(C.colored(f"({container_count}↑)", C.BR_BLUE))

    return " ".join(parts)


# ─── Layout & Rendering ─────────────────────────────────────────────────────

WIDGET_MAP = {
    "claude_model": lambda data, cfg: widget_claude_model(data),
    "context_usage": lambda data, cfg: widget_context_usage(data, cfg),
    "cost": lambda data, cfg: widget_cost(data, cfg),
    "git": lambda data, cfg: widget_git(data),
    "kubernetes": lambda data, cfg: widget_kubernetes(data),
    "aws": lambda data, cfg: widget_aws(data),
    "terraform": lambda data, cfg: widget_terraform(data),
    "argocd": lambda data, cfg: widget_argocd(data, cfg),
    "docker": lambda data, cfg: widget_docker(data),
}


def render_line(widget_names: list[str], data: dict, config: dict) -> str:
    """Render a single status line from a list of widget names."""
    sep = config.get("layout", {}).get("separator", " │ ")
    enabled = config.get("widgets", {})

    segments = []
    for name in widget_names:
        if not enabled.get(name, True):
            continue
        widget_fn = WIDGET_MAP.get(name)
        if widget_fn:
            output = widget_fn(data, config)
            if output:
                segments.append(output)

    return (C.colored(sep, C.GRAY)).join(segments)


def main():
    # Read JSON from stdin
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
    except (json.JSONDecodeError, OSError):
        data = {}

    config = load_config()
    layout = config.get("layout", DEFAULT_CONFIG["layout"])
    num_lines = layout.get("lines", 2)

    if num_lines >= 2:
        line1 = render_line(layout.get("line1", []), data, config)
        line2 = render_line(layout.get("line2", []), data, config)

        output_parts = []
        if line1:
            output_parts.append(line1)
        if line2:
            output_parts.append(line2)

        print("\n".join(output_parts))
    else:
        # Single-line mode: combine all
        all_widgets = layout.get("line1", []) + layout.get("line2", [])
        print(render_line(all_widgets, data, config))


if __name__ == "__main__":
    main()
