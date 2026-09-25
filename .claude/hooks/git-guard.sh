#!/bin/bash
# PreToolUse hook for the Bash tool.
# Blocks any git push by Claude, and commit/merge while on main.
# Exit code 2 blocks the tool call; stderr is shown to Claude.

# Extract the command Claude is about to run from the JSON on stdin.
CMD=$(jq -r '.tool_input.command // empty')
[ -z "$CMD" ] && exit 0

# Pushing is always done by the user, never by Claude.
if echo "$CMD" | grep -Eq '\bgit\b.*\bpush\b'; then
  echo "Blocked: pushing is done by the user. Stop after committing on the branch." >&2
  exit 2
fi

# Commit and merge are allowed only on a feature branch, never on main.
if echo "$CMD" | grep -Eq '\bgit\b.*\b(commit|merge)\b'; then
  BRANCH=$(git -C "$CLAUDE_PROJECT_DIR" rev-parse --abbrev-ref HEAD 2>/dev/null)
  if [ "$BRANCH" = "main" ]; then
    echo "Blocked: you are on main. Create a branch with: git switch -c <name>" >&2
    exit 2
  fi
fi

exit 0
