# skillpack

**One command to install, sync, and version-control Claude skills across machines.**

```bash
pip install git+https://github.com/kyleyan-builds/skillpack.git
```

```bash
skillpack install myuser/my-skills --skill code-reviewer
# Done. Skill is ready to use.
```

---

## Why skillpack?

You have Claude skills (custom instructions, prompts, workflows) scattered across machines and projects. skillpack gives you `npm`-style management for them:

- **Install** skills from GitHub or local directories
- **Sync** the same skills across multiple projects
- **Version-control** with semver, rollback, and backups
- **Share** skills with your team via a single repo

## Quick Start

```bash
# 1. Set up config
skillpack init

# 2. Install a skill
skillpack install myuser/my-skills --skill code-reviewer

# 3. Check what you have
skillpack list
```

```
MY SKILLS
  code-reviewer    v1.2.0    installed
  draft-skill      v0.1.0    *local*
```

## Commands

| Command | What it does |
|---------|-------------|
| `skillpack init` | Interactive setup — generates `.skillsync.yaml` |
| `skillpack auth` | Store GitHub token for private repos & higher rate limits |
| `skillpack install` | Install from GitHub or local path |
| `skillpack uninstall` | Remove a skill (backups kept by default) |
| `skillpack sync` | Sync all skills in `.skillsync.yaml` to targets |
| `skillpack list` | Show installed skills and status |
| `skillpack reload` | Re-fetch a skill from source (auto-backup first) |
| `skillpack rollback` | Restore a previous version from backup |

### Install

```bash
# From GitHub
skillpack install myuser/my-skills --skill code-reviewer

# From local directory
skillpack install --local ~/my-local-skills/draft-skill
```

### Sync

Define your skills in `.skillsync.yaml`, then sync everywhere at once:

```yaml
sources:
  personal: myuser/my-skills

targets:
  - ~/.skillpack/skills/
  - ./doc/skills/

skills:
  - name: code-reviewer
    version: "^1.2.0"
  - name: team-workflow
    version: "latest"
```

```bash
skillpack sync              # Apply changes
skillpack sync --dry-run    # Preview first
```

### Auth

Unauthenticated GitHub API is limited to 60 requests/hr. Add a token to unlock 5,000/hr and access private repos:

```bash
skillpack auth          # Set token
skillpack auth --remove # Remove token
```

### Rollback

Every install, reload, and sync auto-backs up the previous version:

```bash
skillpack rollback code-reviewer@1.0.0
```

## Skill Format

```
my-skill/
├── SKILL.md         # Main content (required)
├── skill.toml       # Metadata (required)
└── CHANGELOG.md     # Version history
```

```toml
[skill]
name = "code-reviewer"
version = "1.0.0"
description = "Structured code review with security & performance checks"
author = "your-username"
tags = ["code-review", "development"]
claude_version = "claude-4"
```

See [`examples/`](examples/) for ready-to-use skills.

## License

MIT
