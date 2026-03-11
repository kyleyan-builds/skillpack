# skillpack

Simple AI Skill manager for Claude — install, sync, and version-control skills from GitHub.

```
pip install skillpack
```

## Quick Start

```bash
# Set up your config
skillpack init

# (Optional) Authenticate for private repos & higher rate limits
skillpack auth

# Install a skill from GitHub
skillpack install myuser/my-skills --skill code-reviewer

# Install from a local directory
skillpack install --local ~/my-local-skills/draft-skill

# See what you have
skillpack list
```

## Commands

### `skillpack init`

Interactive setup — generates a `.skillsync.yaml` config file.

```bash
skillpack init
```

Asks three questions:
1. Your GitHub username
2. Default skill install path (default: `~/.skillpack/skills/`)
3. Whether to also sync to the current project (`./doc/skills/`)

### `skillpack auth`

Store a GitHub personal access token for private repo access and higher API rate limits (60/hr → 5000/hr).

```bash
skillpack auth          # Set token
skillpack auth --remove # Remove token
```

### `skillpack install`

Install a skill from GitHub or a local path.

```bash
skillpack install <user>/<repo> --skill <name>
skillpack install --local <path>
```

### `skillpack uninstall`

Remove an installed skill. Backups are kept by default.

```bash
skillpack uninstall <skill-name>
skillpack uninstall <skill-name> --purge  # Also remove backups
```

### `skillpack sync`

Sync all skills defined in `.skillsync.yaml` to their target directories.

```bash
skillpack sync
skillpack sync --dry-run          # Preview changes
skillpack sync --allow-downgrade  # Allow older versions
```

### `skillpack list`

Show all installed skills and their status.

```bash
skillpack list
```

Output:

```
MY SKILLS
  code-reviewer    v1.2.0    installed
  draft-skill      v0.1.0    *local*

PROJECT SKILLS
  project-skill    v0.3.0    installed
```

### `skillpack reload`

Re-read a skill from its original source. Automatically backs up the current version first.

```bash
skillpack reload <skill-name>
```

### `skillpack rollback`

Restore a skill to a previously backed-up version.

```bash
skillpack rollback <skill-name>@<version>
```

## Skill Format

A skill is a directory with this structure:

```
my-skill/
├── SKILL.md         # Main content (required)
├── skill.toml       # Metadata (required)
└── CHANGELOG.md     # Version history (auto-maintained)
```

`skill.toml`:

```toml
[skill]
name = "my-skill"
version = "1.0.0"
description = "What this skill does"
author = "your-username"
tags = ["tag1", "tag2"]
claude_version = "claude-4"
```

## `.skillsync.yaml`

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

## License

MIT
