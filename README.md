# skills

<img src="logo.jpg" alt="Logo" width="300" align="right">

Skills for AI agents.

Made with ✨sparkles✨ by [maragu](https://www.maragu.dev/): independent software consulting for cloud-native Go apps & AI engineering.

[Contact me at markus@maragu.dk](mailto:markus@maragu.dk) for consulting work, or perhaps an invoice to support this project?

## Available Skills

- **bluesky** - Guide for posting content to the Bluesky social network using the bsky terminal app
- **brainstorm** - Guide for brainstorming ideas and turning them into fully formed designs through iterative questioning
- **code-review** - Guide for making code reviews sized to risk: light Claude review, codex review, or a deep combined review for critical changes
- **collaboration** - Guide for collaborating on code in open source projects (forking, PRs, reviews, issues)
- **datastar** - Guide for building interactive web UIs with Datastar and gomponents-datastar
- **decisions** - Guide for recording significant architectural and design decisions in `docs/decisions.md`
- **delegate-implementation** - Guide for keeping design, planning and review on the session's own model and handing implementation that a design already specifies to an Opus subagent
- **git** - Guide for using git according to preferences (branch naming, commit messages, issue references)
- **go** - Guide for developing Go apps and modules/libraries (code style, testing, dependency injection, package structure)
- **gomponents** - Guide for working with gomponents, a pure Go HTML component library for building HTML views
- **journal** - Guide for using the AI's persistent journal database to capture insights and lessons learned
- **nanobanana** - Guide for generating and editing images using generative AI with the nanobanana CLI
- **observable-notebooks** - Guide for creating Observable Notebooks 2.0, the open-source notebook system for interactive data visualization
- **observable-plot** - Guide for using Observable Plot, a JavaScript library for exploratory data visualization with marks, scales, and transforms
- **overview** - Guide for one plain-language picture of the work in flight across parallel agent sessions, open PRs and the issue board
- **save-web-page** - Guide for saving a web page for offline use using the [monolith CLI](https://github.com/Y2Z/monolith)
- **skill-creator** - Guide for creating effective skills that extend AI capabilities with specialized knowledge and workflows
- **worktrees** - Guide for using git worktrees to parallelize development with coding agents in isolated environments

## Deployment

Use the provided Makefile to symlink every skill into both the Claude Code and Codex skill directories:

- `make deploy` – deploys to both agents (`~/.claude/skills` and `~/.codex/skills`) and refreshes the corresponding instruction files
- `make deploy-claude` – only refresh Claude Code's skills plus `~/.claude/CLAUDE.md`
- `make deploy-codex` – only refresh Codex's skills plus `~/.codex/AGENTS.md`

## PR review gate (hook)

`code-review/scripts/pr_gate.py` is a Claude Code `PreToolUse` hook that keeps every PR a draft until the `code-review` skill has posted a `MERGE` verdict for its current head commit. It denies `gh pr create` without `--draft`, and `gh pr ready` / `gh pr merge` without that verdict. Add it to `~/.claude/settings.json`:

```json
"hooks": {
  "PreToolUse": [
    {
      "matcher": "Bash",
      "hooks": [{ "type": "command", "command": "python3 ~/skills/code-review/scripts/pr_gate.py", "timeout": 40 }]
    }
  ]
}
```

It only sees Claude's own `gh` calls; the GitHub UI and other tools aren't gated.
