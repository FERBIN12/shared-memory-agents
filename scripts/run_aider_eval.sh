#!/usr/bin/env bash
# Second agent: Aider + local Ollama model, WITHOUT vs WITH Meko shared memory. Holds the shared GPU lock if present.
set -eu
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"
: "${MEKO_API_KEY:?set MEKO_API_KEY}"
LOCK="${GPU_LOCK:-$HOME/.cache/ferbins-world/gpu.lock}"
if [ -e "$LOCK" ]; then exec flock "$LOCK" venv/bin/python -m eval.run --agent aider --memory meko --repeats "${REPEATS:-3}" "$@"; fi
exec venv/bin/python -m eval.run --agent aider --memory meko --repeats "${REPEATS:-3}" "$@"
