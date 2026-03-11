# Commit Style

Enforce consistent git commit messages across the project.

## Format

Every commit message must follow this structure:

```
<type>: <subject>

<body (optional)>
```

### Types

- `feat` — new feature or capability
- `fix` — bug fix
- `refactor` — code change that neither fixes nor adds
- `docs` — documentation only
- `test` — adding or updating tests
- `chore` — tooling, CI, dependencies

### Rules

- **Subject line**: imperative mood, lowercase, no period, max 72 chars
- **Body**: wrap at 80 chars, explain *why* not *what*
- One logical change per commit — don't mix refactors with features
- Reference issue numbers when applicable: `fix: resolve timeout (#42)`

### Examples

Good:
- `feat: add dark mode toggle to settings`
- `fix: prevent crash when user has no avatar`
- `refactor: extract auth logic into middleware`

Bad:
- `Fixed stuff` (vague, past tense)
- `Add feature and also fix some bugs and update deps` (multiple changes)
- `WIP` (not a commit message)
