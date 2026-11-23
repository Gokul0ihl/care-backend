#!/bin/sh
# G19 kit: no agent opens a .env file, even when the developer asks. Only .env.example (and .sample,
# .template) stays readable. Claude Code runs this before every Read, Grep, Glob, Bash and PowerShell call
# (.claude/settings.json); exit 2 blocks the call, in every permission mode.
# ponytail: matches the call's text, so a command that names a .env file is blocked even when it only checks
# it exists; a deliberately obfuscated name gets past. The deny rules in settings.json are the second layer.
input=$(cat | sed -E 's/"(cwd|transcript_path)": *"[^"]*"//g; s/\\u0027/'"'"'/g; s/\.env\.(example|sample|template)//g')
if printf '%s' "$input" | grep -Eq '(^|[^A-Za-z0-9_])\.env($|[^A-Za-z0-9_])'; then
  echo "Blocked: .env files hold live secrets, and agents never open one, even when asked. Use .env.example" \
       "for the config keys; for anything that needs the real values, ask the developer to run it." >&2
  exit 2
fi
exit 0
