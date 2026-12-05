#!/usr/bin/env bash
# Real-agent eval: Claude Code (Haiku) on all 10 tasks, WITHOUT vs WITH Meko shared memory, N repeats.
set -eu
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"
[ -f ~/.config/environment.d/10-claude-oauth.conf ] && { set -a; . ~/.config/environment.d/10-claude-oauth.conf; set +a; }
: "${MEKO_API_KEY:?set MEKO_API_KEY}"
export CC_TRANSCRIPT_DIR="${CC_TRANSCRIPT_DIR:-results/transcripts}"
exec venv/bin/python -m eval.run --agent claude_code --memory meko --repeats "${REPEATS:-3}" "$@"
