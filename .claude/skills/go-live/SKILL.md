---
name: go-live
description: Publish StatsBotEval to the live Azure URL. It re-aggregates the corpus, uploads the aggregates blob, and deploys the dashboard/API bundle. Also covers the weekly data refresh (extract, roster check, classify), which brings the dashboard up to the latest complete week. Use when the user says go live, publish, deploy, ship it, make it live, push the dashboard to production, or refresh the dashboard figures. It runs re-aggregate-only by default; extract and classify run only when the user asks.
---

# Go live

Takes the current repo state to <https://statsboteval.azurewebsites.net>. Two halves that
fail independently, so always know which one you are doing:

| half | what changes | script |
|---|---|---|
| **data** | the aggregates blob the API reads | `infra/scripts/04_publish_production.sh` |
| **code** | the API + the built dashboard bundle | `infra/scripts/02_deploy_app.sh` |

A schema bump needs **both** — an old bundle ignores new fields silently, which looks like
"my change didn't deploy". A copy-only dashboard change needs code only. A weekly data
refresh needs data only.

## 1 · Preflight

```bash
az account show --query name -o tsv          # must print: MOPS (Methods of Psychology)
git status --short                           # know what you are shipping
az webapp show -n statsboteval -g Lehrprojekt --query state -o tsv   # must be Running
```

If `state` is `QuotaExceeded`, the F1 daily CPU quota is burned (usually a crash loop) and
**deploying will not help** — it resets on the hour boundary of the daily window (09:00 UTC).
Say so and stop.

Do not run the pipeline test suite as part of this skill by default — assume it has already
been run when relevant. If the user asks for it explicitly, run
`cd pipeline && .venv/bin/python -m pytest -q` in the background (~4 minutes) and read it
before uploading, not after.

## 2 · Pick the run-weekly mode — default, do not ask

**Run `--skip-extract --skip-classify` unless the invocation says otherwise.** Do not stop
to ask; the operator asked for a publish, and the default mode is the one that touches
nothing outside this machine.

| mode | flags | needs | costs | when |
|---|---|---|---|---|
| **Re-aggregate only — the default** | `--skip-extract --skip-classify` | nothing | nothing | anything that does not need newer StatsBot activity |
| Refresh data | `--skip-classify`, via **§2a** | university VPN (production MySQL) | nothing | only when asked |
| Full weekly run | *(no flags)*, via **§2a** | VPN + Azure OpenAI | per new message | only when asked |
| Publish an existing reviewed document | `--from FILE` | nothing | nothing | only when asked |

**Extract and classify remain opt-in, and the default is what makes not asking safe.** It
publishes the corpus as it already stands: no VPN, no Azure OpenAI spend, no write of any
kind toward the source. The three other modes each have a real precondition or a real
per-message cost, so none of them may be inferred from "go live". Take them only when the
operator names them: a mode in the invocation, "refresh the data", "full run", "update to
the latest week", or "publish that reviewed file". "Bring the dashboard up to the latest
complete week" means a **full weekly run**, because new messages without labels would be
missing from Topics.

**Say which mode is running, before running it,** in one line: re-aggregate only,
`--skip-extract --skip-classify`, **does not pull in newer StatsBot activity — the corpus
is whatever the last extract left**. Not asking removes the moment the operator would have
noticed the corpus is stale, so the statement has to replace it. If `data_through_week`
turns out to be older than the operator plausibly expects, say so rather than shipping
past it.

Remember constraint 5: extract is strictly read-only against the live StatsBot DB, and
`--skip-extract` is the flag that avoids needing it at all.

## 2a · Refreshing data: extract, then the roster, then classify

**Do not use `run-weekly` alone to refresh.** It extracts and aggregates in one go, so
anyone who registered since the last roster refresh is aggregated before they have a
program level. Their sessions are filed as `unknown`, and their signups are not split by
level. The roster refresh reads membership from production, so it has to run *after* the
extract and *before* the aggregate. That ordering is the reason this procedure exists.
Run every step from `pipeline/`, in this order:

```bash
# 1. VPN: production MySQL reachable? A socket check only: no query, nothing printed.
.venv/bin/python -c "import socket; from statsboteval_pipeline.config import ExtractSettings as S; s = S(_env_file='.env'); socket.create_connection((s.statsbot_db_host, s.statsbot_db_port), 5).close(); print('source reachable')"

# 2. Back up the corpus. Extract and classify write into it in place.
cp data/corpus.duckdb data/corpus-pre-$(date -u +%Y%m%d).duckdb

# 3. Extract only (read-only source, constraint 5).
caffeinate -dims .venv/bin/python -m statsboteval_pipeline.cli extract --corpus data/corpus.duckdb

# 4. Roster: give a program level to anyone new. The records dir sits outside the repo;
#    STUDENT_STATUS_CSV in .env points into it.
R="$(dirname "$(grep '^STUDENT_STATUS_CSV=' .env | cut -d= -f2- | tr -d '"')")"
uv run --with openpyxl python -I "$R/derive_student_status.py" "$R"      # dry run, counts only
#    If it reports `new:` rows, keep the current CSV, write, and import:
cp "$R/student_status.csv" "$R/student_status_$(date +%F).csv" && chmod 600 "$R/student_status_$(date +%F).csv"
uv run --with openpyxl python -I "$R/derive_student_status.py" "$R" --write
.venv/bin/python -m statsboteval_pipeline.cli import-status --corpus data/corpus.duckdb   # must say 0 unmatched

# 5. Full run only: is the classifier still the model this label version was built on?
DEPLOYED="$(az cognitiveservices account deployment show -n statistics-tutor -g Lehrprojekt \
  --deployment-name "$(grep '^AZURE_OPENAI_DEPLOYMENT=' .env | cut -d= -f2- | tr -d '"')" \
  --query "join('@', [properties.model.name, properties.model.version])" -o tsv)"
TAG="$(grep '^CLASSIFIER_MODEL_TAG=' .env | cut -d= -f2- | tr -d '"')"
[ "$DEPLOYED" = "$TAG" ] && echo "classifier matches $TAG" || echo "STOP: deployed $DEPLOYED, labels say $TAG"
```

Then aggregate as in §3, with the mode's flags. For a full run that means no flags: its
extract finds nothing new, and it classifies, assigns themes, and aggregates.

- **Step 1 fails (timeout):** the VPN is not connected. Ask the operator to connect it. The
  failed extract writes nothing; check with `cmp` against the backup if in doubt.
- **Step 4 prints `no-list-match`:** a registrant is on no roster list and becomes `staff`
  (the July 2026 rule). Report the count. Any other unmatched count means a roster problem,
  so stop.
- **Step 4 at the start of a semester:** new students arrive with new lists. Without them,
  first-years fall to `staff`. Follow the semester roster refresh in
  `docs/runbooks/classification.md` first. A new **full snapshot** of enrolled students also
  updates `pipeline/cohort_totals.json` (reach), via `derive_cohort_totals.py`. Never
  publish an estimated total.
- **Step 5 mismatch:** stop. A different model under the same label version breaks D-41.
  The fix is a new label version and a full re-classify, which is the owner's call.
- Never print a row of a roster list or the status CSV. Counts only (the sheets are
  mostly headerless, so row 1 is a student).

## 3 · Review, then publish that document

The human gate (D-37) is the point of this step. Aggregate to a file first and *read it*:

```bash
cd pipeline && caffeinate -dims .venv/bin/python -m statsboteval_pipeline.cli run-weekly \
  --corpus data/corpus.duckdb <mode flags> \
  --out data/aggregates-review-$(date -u +%Y%m%d).json
cd .. && python3 infra/scripts/review_aggregates.py pipeline/data/aggregates-review-YYYYMMDD.json
```

`review_aggregates.py` fetches what is live, saves that copy next to the candidate, and
compares the two. Two things must come out identical: every semester other than the
anchor, and every week already published. Exit 1 means something moved that a weekly
refresh does not move on its own. That is a stop until you can explain it (a roster
correction relabelling past sessions, for example); it is not automatically a bug.

Exit 0 is necessary but not sufficient. Read the moving windows it prints (all-time, the
anchor semester and its Recent slices) and explain each change to the operator before
uploading. Usual causes:
- the new weeks' messages;
- a level crossing the N=3 floor in either direction;
- the Recent slices shifting forward.

An unexplained change is a stop, not a footnote.

Then publish exactly what was reviewed:

```bash
infra/scripts/04_publish_production.sh --from pipeline/data/aggregates-review-YYYYMMDD.json
```

The script re-runs the publish guard on those bytes, refuses anything whose
`data_provenance` is not `production`, uploads the immutable blob plus `latest.json`
(contract §9), and curls the live URL back.

## 4 · Deploy the bundle, if code changed

```bash
infra/scripts/02_deploy_app.sh
```

Builds the dashboard with pnpm (`pnpm-lock.yaml` is the lockfile — not npm), stages
`app/ + schema/ + static/`, and zip-deploys for Oryx to build server-side. Takes a few
minutes; the first request afterwards is a cold start.

Do **not** set `NEXT_PUBLIC_DATA_SOURCE=fixture` in the environment when building for
deploy — it inlines the synthetic fixture into the bundle at build time and the live site
would serve fake numbers. If a dev shell has it exported, unset it first.

## 5 · Verify like a reader, not like a script

```bash
curl -sf https://statsboteval.azurewebsites.net/healthz
curl -sf https://statsboteval.azurewebsites.net/api/v1/aggregates | jq '{schema_version, data_provenance, data_through_week}'
```

Then open the page and look at the thing that changed. `healthz` says the process boots;
it says nothing about whether the new tab renders. If Chrome tools are available, screenshot
the affected tab and put the path in the reply.

Cache: the API holds the blob for `CACHE_TTL_SECONDS` (default 300), so a fresh publish can
take up to 5 minutes to appear. Do not diagnose a stale read before that has elapsed. Wait
for it in the background (`caffeinate -dims bash -c 'until …; do sleep 15; done'`, with
`run_in_background`), then check that the served document equals the reviewed file.

## 6 · Record it

A publish is a fact about the project, so leave a trace:

- Append to `docs/decisions.md` if this go-live decided something (a first, a rollback, a
  gate closing). Routine republishes do not need an ADR.
- After a data refresh, update the status paragraph in `CLAUDE.md`: the live blob name,
  `data_through_week`, and the corpus scale (students and messages, read from the corpus
  read-only).
- Commit and push whatever the run produced (scripts, docs, regenerated artifacts).
- Report the blob names, the live schema/provenance, and what a reader should now see.

## Rollback

The blob is versioned and immutable, so rolling back data is a republish of an older
document: `04_publish_production.sh --from <that file>`. Rolling back code is
`02_deploy_app.sh` from an earlier commit. A label-version rollback is different again —
point `CLASSIFIER_LABEL_VERSION` / `--classification-version` at the older version and
re-aggregate; no re-classification (see CLAUDE.md).
