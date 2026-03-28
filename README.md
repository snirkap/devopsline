# ☸️ devopsline

[![gitcgr](https://gitcgr.com/badge/snirkap/devopsline.svg)](https://gitcgr.com/snirkap/devopsline)

**A DevOps-focused status line for [Claude Code](https://docs.anthropic.com/en/docs/claude-code) — because `kubectl apply` to the wrong cluster at 3 AM is not a vibe.**

> Every Claude Code statusline shows model name and token count.  
> This one also shows which Kubernetes cluster you're about to deploy to.

<p align="center">
  <img src="assets/image.png" alt="devopsline demo" width="800">
</p>

---

## Why?

There are 15+ Claude Code statusline projects. They all show the same thing: model, tokens, git branch, cost.

**None of them show the infrastructure context that DevOps engineers actually need.**

If you're using Claude Code for Terraform, Kubernetes, CI/CD pipelines, or cloud infrastructure work — you need to know _where_ your commands are going, not just how many tokens you've used.

**devopsline** gives you:

| Line | What you see |
|------|-------------|
| **Line 1** | ☸️ `prod-cluster/api` │ ☁️ `production:us-east-1` │ 🏗️ `prod` │ 🐳 `default(3↑)` │ 🔄 `my-app:✓Synced/Healthy` |
| **Line 2** | 🤖 `Opus 4` │ 📟 `45k/200k [█████░░░░░░░] 22.5%` │ 💰 `$1.23` │ 🌿 `main +2 ~1` |

Production contexts are **red**. Staging is **yellow**. You'll never accidentally `terraform apply` to prod again.

---

## Features

### 🔧 DevOps Widgets

| Widget | What it shows | Color coding |
|--------|--------------|-------------|
| **☸️ Kubernetes** | Current context + namespace | 🔴 prod / 🟡 staging / 🔵 dev |
| **☁️ AWS** | Profile + region from env | 🔴 prod / 🟡 staging / 🟡 default |
| **🏗️ Terraform** | Active workspace | 🔴 prod / 🟡 staging / ⚫ default |
| **🐳 Docker** | Context + running container count | 🔵 always |
| **🔄 ArgoCD** | App sync status + health | 🟢 synced / 🔴 out-of-sync |

### 📊 Claude Code Widgets

| Widget | What it shows |
|--------|--------------|
| **🤖 Model** | Active model name (Opus, Sonnet, etc.) |
| **📟 Context** | Token usage with color-coded progress bar |
| **💰 Cost** | Session cost in USD |
| **🌿 Git** | Branch + staged/unstaged counts |

### ⚡ Design Principles

- **Zero dependencies** — pure Python 3, no pip install needed
- **Fast** — all subprocess calls have 2s timeout, won't block your session
- **Smart hiding** — widgets auto-hide when their tool isn't installed or not relevant
- **Production safety** — red color coding for production contexts across ALL widgets
- **Modular** — enable/disable any widget via config
- **Two-line layout** — DevOps context on top, Claude metrics below (or single-line mode)

---

## Quick Start

### One-line install

```bash
git clone https://github.com/snirkap/devopsline.git
cd devopsline
./install.sh
```

### Manual install

```bash
# Copy the script
mkdir -p ~/.claude/devopsline
cp statusline.py ~/.claude/devopsline/statusline.py
chmod +x ~/.claude/devopsline/statusline.py

# Configure Claude Code
# Add to ~/.claude/settings.json:
{
  "statusLine": {
    "type": "command",
    "command": "python3 ~/.claude/devopsline/statusline.py",
    "padding": 0
  }
}
```

Restart Claude Code. Done.

### Test it

```bash
# Test with empty data (shows only DevOps widgets)
echo '{}' | python3 ~/.claude/devopsline/statusline.py

# Test with mock Claude Code data
echo '{"model":{"display_name":"Opus 4"},"context_window":{"total_input_tokens":50000,"total_output_tokens":10000,"context_window_size":200000},"cwd":"'$(pwd)'"}' | python3 ~/.claude/devopsline/statusline.py
```

---

## Configuration

Edit `~/.claude/devopsline.json`:

```json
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
```

### Layout Options

**Two-line mode** (default) — DevOps context on line 1, Claude metrics on line 2:
```json
{
  "layout": {
    "lines": 2,
    "line1": ["kubernetes", "aws", "terraform"],
    "line2": ["claude_model", "context_usage", "git"]
  }
}
```

**Single-line mode** — everything on one line:
```json
{
  "layout": {
    "lines": 1,
    "line1": ["kubernetes", "aws", "claude_model", "context_usage"]
  }
}
```

**DevOps-only mode** — skip Claude metrics entirely:
```json
{
  "layout": {
    "lines": 1,
    "line1": ["kubernetes", "aws", "terraform", "docker", "argocd"]
  }
}
```

### Widget-Specific Config

**ArgoCD** — monitor a specific app:
```json
{
  "argocd": {
    "app_name": "my-production-api"
  }
}
```

**Context thresholds** — customize when the progress bar changes color:
```json
{
  "context_thresholds": {
    "green": 40,
    "yellow": 60,
    "orange": 80
  }
}
```

**Cost thresholds** — customize when the cost changes color (in USD):
```json
{
  "cost_thresholds": {
    "green": 1,
    "yellow": 5
  }
}
```
Below `green` → green, between `green` and `yellow` → yellow, above `yellow` → red.

---

## How It Works

Claude Code pipes JSON session data to your statusline script via stdin. The JSON includes model info, token counts, cost, and workspace path.

```
┌──────────────┐  JSON stdin  ┌──────────────────┐  stdout  ┌──────────┐
│  Claude Code │ ───────────► │  statusline.py   │ ───────► │ Terminal │
│   Session    │              │                  │          │  Status  │
└──────────────┘              │  + kubectl       │          │   Bar    │
                              │  + aws cli       │          └──────────┘
                              │  + terraform     │
                              │  + docker        │
                              │  + argocd        │
                              └──────────────────┘
```

The script:
1. Reads JSON from stdin
2. Loads config from `~/.claude/devopsline.json`
3. Runs each enabled widget (subprocess calls to kubectl, aws, terraform, etc.)
4. Assembles color-coded output
5. Prints to stdout (Claude Code renders it)

All subprocess calls have a **2-second timeout** — if a tool hangs, the widget is skipped silently.

---

## Smart Context Detection

### Kubernetes
- Shortens EKS ARNs: `arn:aws:eks:us-east-1:123456:cluster/my-cluster` → `my-cluster`
- Shortens GKE names: `gke_project_region_cluster` → `cluster`
- Shows namespace (highlights `default` and `kube-system` in red as a warning)

### AWS
- Reads `AWS_PROFILE` and `AWS_REGION` / `AWS_DEFAULT_REGION` from environment
- Falls back to `aws configure get region` for region when env vars aren't set
- Falls back to `aws sts get-caller-identity` for profile detection

### Terraform
- Only shows when `.terraform/` directory or `*.tf` files exist in CWD
- Runs `terraform workspace show` to get active workspace

### ArgoCD
- Auto-detects app name from current git repo name (e.g. repo `my-api` → looks up ArgoCD app `my-api`)
- Override with `"argocd": {"app_name": "custom-name"}` in config
- Shows both sync status (Synced/OutOfSync) and health (Healthy/Degraded)

### Docker
- Shows which Docker daemon you're targeting (local `default`, remote host, etc.)
- Hides when context is `default` and no containers are running
- Shows running container count

---

## Compared to Other Statuslines

| Feature | ccstatusline | cc-statusline | claude-powerline | **This** |
|---------|-------------|---------------|-----------------|----------|
| Model / Tokens / Cost | ✅ | ✅ | ✅ | ✅ |
| Git branch | ✅ | ✅ | ✅ | ✅ |
| K8s context | ❌ | ❌ | ❌ | ✅ |
| AWS profile | ❌ | ❌ | ❌ | ✅ |
| Terraform workspace | ❌ | ❌ | ❌ | ✅ |
| ArgoCD sync | ❌ | ❌ | ❌ | ✅ |
| Docker context | ❌ | ❌ | ❌ | ✅ |
| Prod color warning | ❌ | ❌ | ❌ | ✅ |
| Zero dependencies | ❌ (Node.js) | ❌ (jq/Node.js) | ❌ (Node.js) | ✅ (Python 3) |

---

## Requirements

- **Python 3.8+** (pre-installed on most systems)
- **Claude Code** v1.0.71+ (statusline feature)
- DevOps tools on PATH (only the ones you want widgets for):
  - `kubectl` — for Kubernetes widget
  - `aws` — for AWS widget
  - `terraform` — for Terraform widget
  - `argocd` — for ArgoCD widget
  - `docker` — for Docker widget
  - `git` — for Git widget

Widgets auto-hide when their CLI tool is not installed.

---

## Uninstall

```bash
./uninstall.sh
# Or manually:
rm -rf ~/.claude/devopsline
# Remove "statusLine" key from ~/.claude/settings.json
```

---

## Contributing

PRs welcome! Some ideas for new widgets:
- **Helm** — current release / chart version
- **Flux** — GitOps reconciliation status
- **Vault** — connected namespace / auth status
- **GCP** — active project + region
- **Azure** — active subscription
- **CI/CD** — GitHub Actions / GitLab CI last run status
- **Costs** — cloud cost anomaly indicator

---

## License

MIT — see [LICENSE](LICENSE).
