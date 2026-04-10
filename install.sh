#!/usr/bin/env bash
# AI Marketing Toolkit — installer for Claude Code
#
# Copies skills, agents, scripts, and templates into ~/.claude/ so Claude Code
# picks them up globally. Safe to re-run: overwrites existing files in place.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_DIR="${CLAUDE_DIR:-$HOME/.claude}"

say() { printf "\033[1;34m==>\033[0m %s\n" "$*"; }
ok()  { printf "\033[1;32m ✓ \033[0m %s\n" "$*"; }
warn(){ printf "\033[1;33m ! \033[0m %s\n" "$*"; }

say "Installing AI Marketing Toolkit into $CLAUDE_DIR"

mkdir -p "$CLAUDE_DIR/skills"
mkdir -p "$CLAUDE_DIR/agents"
mkdir -p "$CLAUDE_DIR/scripts"
mkdir -p "$CLAUDE_DIR/templates"

# Root orchestrator: market/SKILL.md → skills/market/SKILL.md
mkdir -p "$CLAUDE_DIR/skills/market"
cp "$SCRIPT_DIR/market/SKILL.md" "$CLAUDE_DIR/skills/market/SKILL.md"
ok "Installed root orchestrator (/market)"

# Skills
for d in "$SCRIPT_DIR/skills"/*/; do
  name="$(basename "$d")"
  mkdir -p "$CLAUDE_DIR/skills/$name"
  cp "$d/SKILL.md" "$CLAUDE_DIR/skills/$name/SKILL.md"
  ok "Installed skill: $name"
done

# Agents
for f in "$SCRIPT_DIR/agents"/*.md; do
  cp "$f" "$CLAUDE_DIR/agents/$(basename "$f")"
  ok "Installed agent: $(basename "$f" .md)"
done

# Scripts (make executable)
for f in "$SCRIPT_DIR/scripts"/*.py; do
  cp "$f" "$CLAUDE_DIR/scripts/$(basename "$f")"
  chmod +x "$CLAUDE_DIR/scripts/$(basename "$f")"
  ok "Installed script: $(basename "$f")"
done

# Templates
for f in "$SCRIPT_DIR/templates"/*.md; do
  cp "$f" "$CLAUDE_DIR/templates/$(basename "$f")"
  ok "Installed template: $(basename "$f")"
done

echo
say "Done."
echo
echo "Try it out:"
echo "  /market audit https://example.com"
echo "  /market landing https://example.com"
echo "  /market brand https://example.com"
echo
echo "Optional (for PDF reports):"
echo "  pip3 install reportlab"

# Soft reportlab check
if python3 -c "import reportlab" 2>/dev/null; then
  ok "reportlab detected — PDF reports will work"
else
  warn "reportlab not installed — /market report --format pdf will prompt you to install it"
fi
