"""Generate fixtures/distractors.json: 500 SYNTHETIC distractor team facts (seeded, deterministic).

They look like real team notes about the shop and sibling services but none touch the 10 real facts
(money units, ledger refunds, timestamps, time-freezing tests, remote-call retries, feature flags, log redaction,
migrations, search caches, API renames). Run: python scripts/gen_distractors.py
"""
import json
import pathlib
import random

SEED = 20261205
SERVICES = ["inventory-svc", "notify-svc", "shipping-svc", "returns-svc", "auth-svc", "reports-svc", "catalog-sync",
            "storefront", "admin-console", "fulfillment-worker", "email-worker", "webhook-relay", "image-service",
            "loyalty-svc", "address-svc", "ops-dashboard"]
TOPICS = [
    ("code style", [
        "uses {tool} with line length {n}; CI fails on warnings",
        "keeps modules under {n} lines; split before adding another class",
        "names test files test_<module>.py and never nests test packages deeper than {d} levels",
        "requires type hints on every public function; private helpers may skip them",
        "orders imports stdlib, third party, local, one blank line between groups",
        "forbids wildcard imports outside __init__.py files"]),
    ("review", [
        "needs {rev} approving reviews for changes under its auth-adjacent folders, otherwise 1",
        "wants PR titles in the form 'area: short summary' under {n} characters",
        "asks authors to link the ticket id in the first line of the PR description",
        "requires a screenshot or terminal capture for any user-visible change",
        "squash-merges feature branches; release branches are merged with a merge commit"]),
    ("deploy", [
        "deploys on Tuesdays and Thursdays only; no Friday deploys after {n}:00",
        "uses blue-green releases with a {n} minute soak before the old color is drained",
        "keeps the previous {d} release images so rollback is a one line change",
        "rolls out to {pct} of pods first and watches error rate for ten minutes",
        "runs smoke checks against the staging URL before every production deploy"]),
    ("oncall", [
        "pages the primary on-call when the error budget burn rate exceeds {d}x for an hour",
        "rotates on-call weekly on Monday mornings; handoff notes go in the shared channel",
        "expects an acknowledgement within {n} minutes and a status update every {n2} minutes",
        "writes a blameless postmortem within {d} working days of any sev-1 incident",
        "keeps its runbooks in the docs folder, one markdown file per alert"]),
    ("data", [
        "retains raw event rows for {n} days, then rolls them up into daily aggregates",
        "uses snake_case for column names and singular table names",
        "never joins across more than {d} tables in a request path; precompute instead",
        "backs up its database nightly and restores a copy into staging every Sunday",
        "stores enum values as short lowercase strings, not integers"]),
    ("api", [
        "paginates list endpoints with a cursor and a default page size of {n}",
        "returns errors as an object with code, message and request_id",
        "versions its HTTP API in the path (v{d}); breaking changes need a new version",
        "limits request bodies to {n} kilobytes and answers 413 beyond that",
        "accepts an Idempotency-Key header on every POST and remembers it for {n} hours"]),
    ("tooling", [
        "pins its dependencies with a lock file and updates them in one batch on the first Monday of the month",
        "runs the formatter as a pre-commit hook; do not bypass it with no-verify",
        "uses make targets (make test, make lint) as the only documented entry points",
        "keeps local secrets in a gitignored .env.local that is never copied into images",
        "builds container images from a slim base and runs as a non-root user"]),
    ("testing", [
        "marks tests that need the network with the slow marker and skips them on pull requests",
        "keeps the unit test suite under {n} seconds on a laptop",
        "uses factory functions in tests/factories.py instead of copying fixture dicts around",
        "requires a regression test in the same PR as any bug fix",
        "does not mock the database in integration tests; it uses a throwaway local instance"]),
    ("docs", [
        "writes an architecture decision record for any choice that is hard to reverse",
        "keeps the README quickstart runnable in under {n} minutes on a clean machine",
        "documents every environment setting in one table in the ops guide",
        "adds a changelog line under Unreleased in every user-facing PR",
        "uses docstrings with one summary line, then a blank line, then details"]),
    ("perf", [
        "treats any endpoint above {n} ms at p95 as a bug to triage within the sprint",
        "caps background jobs at {d} concurrent workers per host",
        "batches outbound notifications in groups of {n} per second",
        "adds an index only with an explain plan attached to the PR",
        "profiles with sampling before optimizing; no guessing in PRs"]),
]
TOOLS = ["black", "ruff", "isort", "flake8", "pyright", "mypy"]


def build():
    rng = random.Random(SEED)
    out, seen = [], set()
    pool = [(s, tmpl) for s in SERVICES for _, ts in TOPICS for tmpl in ts]
    rng.shuffle(pool)
    for s, tmpl in pool:
        for _ in range(3):
            text = tmpl.format(tool=rng.choice(TOOLS), n=rng.choice([5, 10, 15, 20, 30, 45, 60, 90, 120, 200, 250]),
                               n2=rng.choice([15, 30, 60]), d=rng.choice([2, 3, 4, 5, 7]),
                               rev=rng.choice([2, 3]), pct=rng.choice(["5%", "10%", "20%", "25%"]))
            fact = f"Team note for {s}: it {text}."
            if fact not in seen:
                seen.add(fact)
                out.append({"id": f"d{len(out):03d}", "fact": fact})
                break
        if len(out) == 500:
            break
    return out


if __name__ == "__main__":
    rows = build()
    path = pathlib.Path(__file__).resolve().parents[1] / "fixtures" / "distractors.json"
    path.write_text(json.dumps({"_note": "SYNTHETIC distractor team facts for the scaling test; generated by "
                                "scripts/gen_distractors.py (seeded). None relate to the 10 real hidden facts.",
                                "facts": rows}, indent=1) + "\n")
    print(len(rows), "->", path)
