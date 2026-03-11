# skillpack

**Different Claude behavior per project — zero manual file editing.**

```bash
pip install git+https://github.com/kyleyan-builds/skillpack.git
```

```bash
skillpack install code-reviewer
# Done. Injected into CLAUDE.md — Claude picks it up immediately.
```

---

## The Problem

Claude Code reads `CLAUDE.md` for project-specific instructions and `~/.claude/CLAUDE.md` for global ones. Managing these manually gets painful fast:

- **Global pollution**: A "think in hardware terms" skill in `~/.claude/CLAUDE.md` leaks into your web projects
- **No versioning**: Edit CLAUDE.md directly, no way to rollback
- **No sharing**: Copy-paste skills between machines and teammates
- **No per-project control**: You want different skills for different repos

## How skillpack Solves This

`skillpack install` writes skill content directly into `CLAUDE.md` with trackable markers. Claude Code reads it immediately — no extra steps.

```bash
# Install to this project's CLAUDE.md (default in git repos)
skillpack install code-reviewer

# Install globally to ~/.claude/CLAUDE.md
skillpack install --global code-reviewer

# Install as a slash command (/review)
skillpack install --command review code-reviewer
```

### Three Scopes

| Scope | Target File | When to Use |
|-------|------------|-------------|
| **project** (default) | `./CLAUDE.md` | Skills for this repo only |
| **global** (`--global`) | `~/.claude/CLAUDE.md` | Skills for all projects |
| **command** (`--command`) | `.claude/commands/<name>.md` | On-demand slash commands |

### What Gets Written

skillpack wraps skill content in markers so it can track, update, and remove cleanly:

```markdown
<!-- skillpack:start code-reviewer@1.0.0 -->
<!-- skillpack:hash b0cfb6b0fd820151 -->
# Code Reviewer

Your skill instructions here...

<!-- skillpack:end code-reviewer -->
```

Your own content in CLAUDE.md is never touched.

## Quick Start

```bash
# 1. Set up default source + GitHub auth
skillpack auth

# 2. Install a skill
skillpack install code-reviewer

# 3. Check what's active
skillpack list
```

```
PROJECT  (./CLAUDE.md)
    code-reviewer    v1.0.0    active
```

## Commands

| Command | What it does |
|---------|-------------|
| `skillpack init` | Interactive setup — generates `.skillsync.yaml`, scans global CLAUDE.md |
| `skillpack auth` | Store GitHub token + set default skill source |
| `skillpack install` | Install a skill — writes directly to CLAUDE.md |
| `skillpack uninstall` | Remove a skill from CLAUDE.md (backups kept) |
| `skillpack sync` | Sync all skills in `.skillsync.yaml` |
| `skillpack list` | Show active skills — global, project, and commands |
| `skillpack rollback` | Restore a previous version from backup |

### Install

```bash
# Bare name — uses your default source (set via `skillpack auth`)
skillpack install code-reviewer

# Explicit GitHub source
skillpack install myuser/my-skills --skill code-reviewer

# From local directory (great for development)
skillpack install --local ~/my-skills/code-reviewer

# Install globally
skillpack install --global code-reviewer

# Install as slash command
skillpack install --command review code-reviewer
```

### Uninstall

```bash
# Remove from all scopes
skillpack uninstall code-reviewer

# Remove only from global
skillpack uninstall --global code-reviewer

# Remove and delete backups
skillpack uninstall --purge code-reviewer
```

### List

Shows what's active across all three scopes:

```
GLOBAL  (~/.claude/CLAUDE.md)
    code-style       v1.0.0    active

PROJECT  (./CLAUDE.md)
    code-reviewer    v1.0.0    active

COMMANDS  (.claude/commands/)
    /review          slash command
```

### Sync

Define skills in `.skillsync.yaml` for reproducible environments:

```yaml
sources:
  personal: myuser/my-skills

skills:
  - name: code-reviewer
    version: "^1.0.0"
  - name: api-spec
    version: "latest"
    scope: global
```

```bash
skillpack sync              # Apply changes
skillpack sync --dry-run    # Preview first
```

### Auth

GitHub API is limited to 60 requests/hr without a token. Add a token for 5,000/hr and private repo access:

```bash
skillpack auth          # Set token + default source
skillpack auth --remove # Remove token
```

### Rollback

Every install auto-backs up the previous version:

```bash
skillpack rollback code-reviewer@1.0.0
```

## Skill Format

```
my-skill/
├── SKILL.md         # Main content — gets injected into CLAUDE.md
├── skill.toml       # Metadata (name, version, description)
└── CHANGELOG.md     # Optional version history
```

```toml
[skill]
name = "code-reviewer"
version = "1.0.0"
description = "Structured code review with security & performance checks"
author = "your-username"
tags = ["code-review", "development"]
```

Without `skill.toml`, skillpack uses the directory name as the skill name and defaults to v0.1.0.

See [`examples/`](examples/) for ready-to-use skills.

## License

MIT
