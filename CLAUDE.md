# CLAUDE.md

@AGENTS.md

## Claude Code specifics

- The roles in `AGENTS.md` are subagents in `.claude/agents/`. Delegate to them. A subagent can't invoke
  another or talk to the developer, so **you drive the loop**: you relay a role's review checkpoint to the
  developer and resume the role with their corrections; you route a red result back to the role that made
  the change; and you own the runtime check, doc sync and the final report.
- A role's "done" is its claim, not a result. Before the final report, check `git diff` matches what the
  roles said they changed, and re-run the `engineering_context.md` §3 gates yourself.
- Each role's model is pinned in its own frontmatter. `fix`, `feature` and `tester` deliberately
  have **no** `model:` key, so they inherit the developer's `/model`. Do not add one, and do not pass
  a `model` override to the Agent tool.
- Jira and GitHub are reached through the Studio Vault gateway (`jira-mcp` and `github-mcp` in `.mcp.json`,
  opted in via `.claude/settings.local.json`). Check with `/mcp`; if one is not connected, fix the connection
  rather than hand-copying ticket text.
