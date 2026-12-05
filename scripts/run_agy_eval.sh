#!/usr/bin/env bash
# Second agent: Google Antigravity CLI (agy, Gemini 4 Hydrogen) on all 10 tasks, WITHOUT vs WITH Meko, N repeats.
# Needs a signed-in agy profile under $AGY_HOME with the meko MCP server registered (see README). Sequential only.
set -eu
cd "$(dirname "$0")/.."
: "${MEKO_API_KEY:?set MEKO_API_KEY}"
: "${AGY_HOME:?set AGY_HOME to the HOME holding the signed-in Antigravity profile}"
export CC_TRANSCRIPT_DIR="${CC_TRANSCRIPT_DIR:-results/transcripts}"
exec venv/bin/python -m eval.run --agent antigravity --memory meko --repeats "${REPEATS:-3}" "$@"
