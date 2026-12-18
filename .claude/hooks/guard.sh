#!/bin/sh
# The Bash tool's PreToolUse hook (sh on macOS and Linux, Git Bash on Windows): runs guard.py with
# the first Python 3.9+ among python3, python, py -3. With none yet (onboarding installs it), a
# plain check of the same names, so the commands that install Python still run. Exit 2 blocks.
here=$(dirname "$0")
input=$(cat)
for p in python3 python "py -3"; do
  # macOS without the developer tools: /usr/bin/python3 only opens their install dialog
  if [ "$(uname)" = Darwin ] && [ "$(command -v "${p%% *}")" = /usr/bin/python3 ] \
     && ! xcode-select -p >/dev/null 2>&1; then
    continue
  fi
  if $p -c "import sys; sys.exit(sys.version_info < (3, 9))" >/dev/null 2>&1; then
    printf '%s' "$input" | $p "$here/guard.py"
    exit $?
  fi
done
if printf '%s' "$input" | grep -iqE \
   '(^|[^[:alnum:]_$])\.env([^[:alnum:]_.-]|$)|preview\.html|pending\.json|approval\.json|sent\.json|drafted\.json'; then
  echo "kit guard: no Python 3.9+ found, so a plain check ran: this command names the secrets file or a file of the green light, which you never open (AGENTS.md). Install Python first (flow/tools.md § Python setup)." >&2
  exit 2
fi
exit 0
