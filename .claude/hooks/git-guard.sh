#!/bin/bash
# PreToolUse hook for the Bash tool.
# From chapter 5 Claude may commit, but only on a chapter branch (ch-NN/<topic>).
# Pushing, merging and rewriting history are always done by the user.
# Exit code 2 blocks the tool call; stderr is shown to Claude.

# Extract the command Claude is about to run from the JSON on stdin.
CMD=$(jq -r '.tool_input.command // empty')
[ -z "$CMD" ] && exit 0

# Pushing is always done by the user, never by Claude.
if echo "$CMD" | grep -Eq '\bgit\b.*\bpush\b'; then
  echo "Blocked: pushing is done by the user. Stop after committing on the branch." >&2
  exit 2
fi

# Merging and rewriting history are done by the user.
if echo "$CMD" | grep -Eq '\bgit\b.*\b(merge|rebase|cherry-pick)\b' ||
   echo "$CMD" | grep -Eq -- '--amend|reset --hard'; then
  echo "Blocked: merge, rebase, cherry-pick, amend and reset --hard are done by the user." >&2
  exit 2
fi

# Commits only on a chapter branch, and never in the same command as a branch change
# (the branch is checked before the command runs).
if echo "$CMD" | grep -Eq '\bgit\b.*\bcommit\b'; then
  if echo "$CMD" | grep -Eq '\bgit\b.*\b(switch|checkout)\b'; then
    echo "Blocked: do not change branch and commit in the same command." >&2
    exit 2
  fi
  BRANCH=$(git -C "$CLAUDE_PROJECT_DIR" rev-parse --abbrev-ref HEAD 2>/dev/null)
  if ! echo "$BRANCH" | grep -Eq '^ch-[0-9]{2}/[a-z0-9-]+$'; then
    echo "Blocked: commits are allowed only on a chapter branch ch-NN/<topic> (current: $BRANCH)." >&2
    exit 2
  fi
fi

exit 0
