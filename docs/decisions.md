# Decision log

ADR-style, newest at the bottom. Record significant choices and reversals here.

## 2026-06-10 — founding session (planning round with Claude Code)

**D-01 · Separate repo.** StatsBotEval lives in its own repo, not inside the StatsBot repo.
The projects share *data, not code* — the only coupling is the shape of two MySQL tables,
documented in `source-data-dictionary.md`. Drivers: different publication destinies (thesis
code public/citable vs production university app), different people (co-authors don't need
prod-app access), different lifecycles (active thesis development vs maintenance mode),
tooling cleanliness, GDPR hygiene (clonable without the prod app). Accepted costs: extra
clone; manual data-dictionary sync on schema changes.

**D-02 · Repo scope = whole framework.** Milestone 1 (dashboard) and milestone 2 (ML
analysis) share this repo and the local data layer. Repo named `statsboteval`, matching the
abstract/thesis brand.

**D-03 · Weekly batch, not real time.** The abstract's "real time" is reinterpreted as a
weekly refresh — educators check week over week; bounded classification cost; no live
connection to defend.

**D-04 · Local corpus / cloud aggregates split.** Forced by the consent addendum
("password-protected local storage medium"): the pseudonymized corpus stays local; Azure
receives only privacy-floored aggregates. Supersedes the earlier in-session idea of an Azure
Postgres research DB. See `ethics/data-handling.md`.

**D-05 · Pseudonyms = HMAC(uid, secret pepper).** Stable across runs without a stored mapping
table; erasure = recompute + delete. Pepper custody to be fixed (open question).

**D-06 · Local corpus DB = Postgres in Docker.** Mirrors the health-research-agent-api
pattern (compose, lazy init); real SQL for aggregation; volume on the protected disk.

**D-07 · Versioned classification labels.** Import the team's labels as `bergmann-v1`; our
automated pipeline writes `statsboteval-v1`. Dashboard reads one configured version; overlap
doubles as a validation set. Classification is in milestone 1, phased: Phase A descriptive
dashboard first, Phase B classification pipeline.

**D-08 · Conversation = `started` session.** StatsBot's app-native grouping (one "new chat"
click). Derived sessionization can be added later for comparability with the Bergmann study's
student+time reconstruction.

**D-09 · Privacy floor from day one.** Every published aggregate suppresses cells covering
fewer than N students (working N = 5; confirm against ethics protocol) — applied locally at
aggregation time, making the public cloud side structurally non-identifying.

**D-10 · Publish path = file to Azure Blob.** The pipeline uploads one versioned aggregates
file; the API reads it. No cloud database; "refresh" = a new file version; history retained.

**D-11 · Stack = Angular SPA + FastAPI on Azure.** Follows the health-research-agent-api
deployment pattern (FastAPI, Docker, env switching). Matches existing skills (Angular daily in
StatsBot; FastAPI/Azure in health-research-agent-api) and produces a thesis-grade artifact.

**D-12 · No auth in the feedback phase.** Dashboard is public by URL to ease feedback —
acceptable because only privacy-floored aggregates exist cloud-side. Revisit before wide
circulation; auth designed to be added later.

**D-13 · Dashboard UI in English.** German can be added via Angular i18n if educators ask.

**D-14 · Docs in repo.** Abstract as Markdown + canonical PDF; consent addendum PDF + extracted
constraints; source data dictionary; Bergmann framework reference; this log; open questions.
The ZID presentation (3.9 MB ODP) is linked, not committed. No data files, ever.

**D-15 · Repo is public on GitHub.** Published at https://github.com/lakhi/statsboteval for
thesis reproducibility. The committed PDFs are public-facing documents already (the abstract
is a conference submission; the consent addendum is shown to every student at registration).
The no-data-in-git rule (D-14, `ethics/data-handling.md`) is what makes public visibility safe.

## 2026-06-12 — decision review session (full D-01…D-15 re-validation with Claude Code)

All founding decisions were re-examined with rationale. Twelve stand unchanged; the entries
below record the changes, plus two new facts that reshaped the plan: direct MySQL access to
the production DB exists, and milestone 1 build order was chosen.

**D-16 · Bergmann framework reference is local-only until their study is published.**
(Amends D-14/D-15.) `docs/bergmann-framework.md` distills the team's work-in-progress study
document and contains unpublished results (validation MCCs, rater scores, descriptives,
theme counts) — publishing them in a public repo before the team's paper was an oversight.
Removed from git history (`git filter-repo`, force-pushed 2026-06-12; repo had no forks),
kept locally, excluded via `.gitignore`. Restore to the repo after their publication.

**D-17 · Local corpus DB = DuckDB.** (Supersedes D-06.) The workload is single-writer,
weekly-batch, scan-and-aggregate — embedded OLAP territory, not client–server OLTP. DuckDB
makes the corpus one file on the FileVault-encrypted disk (the cleanest reading of the
consent's "password-protected local storage medium"), removes the Docker-daemon dependency
from every local run, and hands query results zero-copy to pandas for milestone 2. Plain
numbered `.sql` migrations replace alembic. D-06's "pattern reuse" rationale actually
belongs to the cloud deployment (FastAPI/Docker/Azure), which is unaffected — cloud-side
StatsBotEval has no database at all (D-10).

**D-18 · API-tier rationale corrected; aggregates blob is private.** (Amends D-11/D-10.)
The strongest reason for the FastAPI tier is not skill match but that it is the future
**auth boundary** (D-12 plans auth later; a static-SPA-reads-blob design would need the API
retrofitted then anyway) and the stable contract while the blob format evolves. Accordingly
the blob is kept private with the API reading via connection string — more restrictive than
D-10's public-by-URL allowance; only the dashboard URL is public.

**D-19 · Milestone 1 build order = walking skeleton.** Chosen over pipeline-first and
dashboard-first: define the aggregates contract, push one synthetic metric end-to-end
through pipeline → blob → API → SPA deployed on Azure early, then widen metric by metric.
Retires deployment/integration risk first and produces a demo URL for team feedback from
the start. Plan: `docs/plans/2026-06-12-milestone-1-phase-a.md`.

**D-20 · Weekly extract = scripted direct-MySQL pull with in-flight pseudonymization.**
(Refines D-03/D-05; resolves the export-capability open question.) A direct MySQL
connection to the production DB exists, so the extract is scripted: incremental by
`history.id` watermark, HMAC applied in-flight — raw identifiers flow from MySQL through
memory into the pseudonym and are never persisted locally. The corpus is therefore fully
reproducible from the source DB until the mid-2027 export deadline, which also lowers the
stakes on pepper rotation (worst case: re-ingest).

## 2026-06-19 — Bergmann materials review

**D-21 · Bergmann source-of-truth hierarchy.** (Refines D-16.) The team's work-in-progress
results manuscript is the canonical source for every Bergmann-derived fact in this repo; the
OSF Stage-1 registered-report PDFs are an earlier, superseded artifact (they predate the final
model, sample, and production-codebook decisions) and must not be relied on for those details.
The reconciliation, the verbatim coding prompts, and the canonical-source pointer all live in
the git-ignored local docs `bergmann-framework.md` and `bergmann-prompts.md` (kept local per
D-16). Two open handover items remain (message join key; bachelor/master mapping source); the
exact prompts and OSF review are now closed (`open-questions.md`).

## 2026-07-02 — Bergmann Stage-2 release review

**D-22 · Bergmann canon = the public Stage-2 OSF/Zenodo release.** (Supersedes D-21's
working-doc canon.) On 2026-06-30 the team published the PCI RR **Stage 2 Full Manuscript
(final)** and a complete "Stage 2 - R Code and Data" folder (coded dataset, final theme
lists, production inductive prompts, analysis scripts) at https://osf.io/v8ydk/, plus the
raw 1,400 chat messages on Zenodo (https://doi.org/10.5281/zenodo.20827020, open access).
The working Google Doc — the draft of this manuscript — is retired as a source. All local
Bergmann docs were re-reconciled against the release; corrections of record: 182 users (not
192), study window 2025-03-15→2025-06-30, bachelor onboarding 2025-05-16, delivered labels
are 300 human-consensus + 1,100 GPT-5 rows. The former handover items (coded dataset, join
key = `history.id`, theme lists) resolved themselves via the public release; the remaining
Bergmann asks are narrower (`open-questions.md`). **Flag for next decision review:** D-16
keeps `bergmann-framework.md` local "until their study is published" — the results are now
public on OSF/Zenodo but the paper awaits formal PCI RR recommendation; decide whether the
doc returns to the public repo now or after recommendation.

## 2026-07-02/03 — decision review session (full D-01…D-22 re-validation with Claude Code)

All decisions re-examined with rationale ahead of Phase A implementation. The architecture
stands; the one change is the dashboard frontend (below). Micro-decisions confirmed along
the way: published time bucket = ISO week (Mon–Sun), daily granularity stays internal;
conversation-count views carry a footnote that the credit UI nudges chat fragmentation
(D-08); corpus label tables will record per-row provenance (`human_consensus` vs `gpt5`)
for the `bergmann-v1` import; classifier policy is quality-first on the consented Azure
OpenAI EU platform (`open-questions.md`).

**D-16 flag resolved: `bergmann-framework.md` stays local.** Reviewed against the public
Stage-2 release: restoring the doc to the public repo gains nothing concrete (no Phase A
dependency), so it remains local-only until the team's paper is formally
recommended/published — D-16's original wording already covers this; no amendment needed.

**D-23 · Dashboard frontend = Next.js (static export), mirroring agent-ui.** (Amends D-11;
touches D-13.) D-11's frontend rationale ("Angular daily") is stale — development is now
agent-driven rather than hand-fluent, which changes the optimization target. What survives
of D-11 is pattern reuse, and for the frontend that now points at
`~/Developer/uni-studAsst-projects/ai_agents_ws/agent-ui` (Next.js 15 + React + Tailwind +
Radix, a working deployed example) exactly as health-research-agent-api anchors the API
tier. Drivers: agentic-coding fluency (React's training-data density, post-hooks idiom
stability vs Angular's recent API churn, single-file component locality), the owned
reference implementation, and the richer React charting ecosystem. Static export
(`output: 'export'`) keeps the deployment shape a plain static bundle — no Node server.
Backend (FastAPI), deploy pattern, and the D-18 auth boundary are unchanged; D-13
(English-only) unchanged, future German via next-intl instead of Angular i18n. Accepted
cost: framework split vs StatsBot's Angular — fine because the repos share data, not code
(D-01).

## 2026-07-05 — aggregates-contract design session (D-19 gate, with Claude Code)

**D-24 · Working privacy floor lowered to N = 3.** (Amends D-09's working value; the rule
and its local application point are unchanged.) Project-owner call during the
aggregates-contract brainstorm: at the current cohort scale (~182 users in the Bergmann
window), N = 5 suppresses a large share of fine-grained cells — the hour×weekday heatmap
especially. k = 3 is the recognized lower bound in statistical-disclosure-control practice
(k = 5 the conservative default). The published file declares `privacy_floor_n` in its
metadata, so no reader hardcodes the value: if the ethics confirmation (go-live gate,
`open-questions.md`, unchanged) later forces 5, that is a pipeline config change plus
republish, not a schema change. Slightly widens the accepted repeated-releases residual
risk (`ethics/data-handling.md`), same reasoning applies.

Sequencing note (recorded in the Phase A plan): local real-data ingest and validation are
pulled forward — the go-live gates bind the first cloud publish, not local development.
The public demo switches from synthetic to real aggregates as soon as the three gates
(pepper custody, floor confirmation, architecture nod) close; synthetic fixtures remain
the permanent basis for tests/CI, and every published file self-labels via a
`data_provenance` metadata field. Gate ownership clarified in the same session: all three
go-live gates (pepper custody, floor N, architecture sign-off) are project-owner decisions
checked against the governing documents and recorded with a date; Daniel is the erasure
contact per the consent addendum, not the gate decision-maker.

**D-25 · Aggregates contract v1 locked.** (Closes the D-19 contract gate; honors the
2026-07-02/03 pinned inputs.) Full spec: `docs/aggregates-contract.md`. Key choices:
explicit tagged cells (`ok`/`suppressed` discriminated union; suppressed cells carry no
value field — sub-floor numbers structurally cannot leak); the floor always tests distinct
contributing students, never value magnitude; complete ISO weeks only; the client never
re-aggregates — every displayed (metric × window) is its own pre-aggregated floored cell,
so the viewable windows are part of the contract (one registry: semesters by the
Thursday-membership rule, `all_time`, `trailing_4`); footnotes as a referenced registry;
`label_versions` as a domain→version map (pluralizes the pinned `label_version`; D-07's
one-active-version-per-domain made structural); metadata additions `timezone` and
`data_provenance`; blob protocol = immutable versioned blobs + atomically overwritten
full-copy `latest.json` under a major-version prefix (`v1/`); additive-only evolution
within a major. Phase B extends the same file (new `topics` section +
`label_versions.classification`).

## 2026-07-05 — Part 2 thin-slice planning session (with Claude Code)

**D-26 · Deployment shape: one Container App; the API serves the dashboard.** The Next.js
static-export bundle (D-23) is baked into the FastAPI Docker image and served by the same
process (`/api/v1/*` + static files). Grounds: same origin (no CORS), a single deploy
path, and the API remains the sole future auth boundary (D-18) covering data and UI
together when D-12 revisits auth. Accepted cost: dashboard-only changes rebuild the image
(script-driven, minutes). Azure setup: new dedicated resource group in **Sweden Central**
(EU residency; matches the operator's existing infra region), ACR + Container Apps
environment + one storage account (private `aggregates` container) provisioned via Bicep
and az-CLI scripts following health-research-agent-api's deployment-plan pattern. CI/CD
(GitHub Actions) deliberately deferred until the deployment shape is stable.

**D-27 · Chart library = Recharts behind a thin wrapper.** Chosen over ECharts at the
implementation point the Phase A plan reserved. Grounds: everything certain in the Phase A
metric set is trend lines + histogram bars at trivial data sizes; the contract's
suppressed-cell rendering (distinct marker, "< N students", never drawn as 0) is a custom
React component, which declarative Recharts makes natural; a native heatmap type is no
longer a requirement because the hour×weekday heatmap's educator value is an open scoping
question (`open-questions.md`) and, if built, a 7×24 CSS-grid component beats a chart-lib
heatmap for bespoke suppressed-cell styling anyway. The thin wrapper keeps the library
swappable.

Phase B re-scoped in the same session: the Leonardo handover is no longer a gate —
building the classification pipeline is on us (see the reframed section in
`open-questions.md`); Part 2 implementation is followed by Phase B planning, not blocked
on external input.

**D-28 · Reference patterns audited, not cloned (amends D-26's machinery; D-23/D-27
stand).** Owner directive: health-research-agent-api and agent-ui anchor *what works*,
not *what we copy*. API hosting: Azure **Container Apps survives the audit** (scale-to-
zero fits a weekly-updated, low-traffic dashboard; compute sits inside the free grant;
cold starts are seconds) against App Service B1 (always warm but ~€13/mo) and F1 (free
but Python apps unload on idle and cold-start slowly — bad first impression on an
educator's demo link). The reference *machinery* is dropped: no Bicep (three resources;
az-CLI scripts are the reproducible record), no hand-managed ACR pushes or local Docker
builds (`az containerapp up --source` builds the image in the cloud), no GitHub Actions
(already deferred). Storage auth: **managed identity + RBAC** cloud-side (no secret in
the deployed app); connection strings exist only for local Azurite and ad-hoc in the
operator's publish script via `az`. Running cost ≈ ACR Basic ~€5/mo + storage cents.
Dashboard: scaffold on **latest stable create-next-app defaults** (App Router, React 19,
Tailwind v4, TS) rather than agent-ui's module list; no Radix/shadcn preinstalled —
primitives added on demand. The exact chart catalog is deliberately deferred until the
E2E slice is live (owner call, `open-questions.md`); thin-slice visuals are provisional
plumbing that must only prove the ok/zero/suppressed rendering distinction.

**D-29 · Interim thin-slice hosting = App Service Linux F1 (zip deploy); Container Apps
deferred until the provider is registered.** D-26/D-28's Container Apps deploy turned out
to require a one-time, subscription-scope provider registration (`Microsoft.App/register/
action`) that the operator's RG-scoped Contributor role on MOPS cannot perform — confirmed
via both CLI and portal (the portal renders the create wizard but ARM denies at submit).
Registration was requested from the subscription admin (2026-07-06, expected ~a day).
Rather than wait or pay for B1 (~€13/mo), the thin slice ships on the free tier: the same
tree the Dockerfile builds (`app/` + `schema/` + `static/` + generated `requirements.txt`)
is zip-deployed with Oryx building server-side; the blob connection string lives in an app
setting (encrypted at rest — managed-identity RBAC also needs rights the operator lacks).
This *reverses D-28's on-merits rejection of F1 under changed constraints*, accepting its
weaknesses knowingly: idle unload with slow cold starts, and a daily CPU quota that a
single crash-looping deploy can exhaust (both were hit on first deploy; root cause was
wwwroot-absolute paths — Oryx runs the app from a random `/tmp` extraction, so
`SCHEMA_PATH`/`DASHBOARD_DIST` are relative). Acceptable while the URL's audience is the
operator; migrate to Container Apps (script preserved at commit `2fd5f1e`, ~15 min) once
registration lands and before the link is shared with the team. Demo URL:
<https://statsboteval.azurewebsites.net>.

## 2026-07-06 — Phase B planning session (with Claude Code)

**D-30 · Phase B classification pipeline inputs fixed.** Plan:
`docs/plans/2026-07-06-phase-b-classification-pipeline.md`. Owner decisions taken this
session:
- **Scope:** the 13 Bergmann deductive binary categories **plus** methods (21) and software
  (9) theme *assignment* against the frozen public lists. The complex inductive sets
  (non-statistical interaction, capability request, declarative statement) are deferred.
- **Classifier model:** pin **gpt-5-mini** (2025-08-07) on Azure OpenAI **Data Zone
  Standard**, Sweden Central (GDPR EU residency; owner verifies deployability in the
  portal). Escalate a category — or the whole run — to **gpt-5.1** only if validation
  exposes a weak category. Ranking rationale: this is short-text binary/theme
  classification where mini-tier reasoning models already saturate quality, and absolute
  cost is tens of euros at our corpus size, so value dominates; `gpt-chat-latest`
  (unversioned) and `model-router` (nondeterministic) are disqualified for reproducibility;
  gpt-5.2/5.3/5.4-mini and the `-chat` variants are **not** offered in Data Zone Standard in
  Sweden Central (verified via `az cognitiveservices model list`) so they fail the residency
  requirement. Replicating Bergmann's exact classifier is explicitly **not** a goal (owner).
- **Prompt design:** **consolidated multi-label** prompt (all 13 categories in one call per
  batch), departing from Bergmann's one-category-per-prompt. ~13× fewer calls; the
  category→call grouping is config so a fragile category can be split out later without a
  rewrite. Recorded as a validation caveat (a per-category MCC gap now conflates model
  **and** prompt-structure differences from their pipeline).
- **Validation:** run `statsboteval-v1` on the **public** 1,400-message dataset (Zenodo raw
  + OSF `full_dataset.csv`) and compute per-category MCC against `bergmann-v1`, using the
  300 human-consensus rows as ground truth. This needs **no production corpus and no
  go-live gate** — pure public data. Themes are produced but not MCC-scored (Bergmann
  validated themes by expert similarity, not MCC).
- **Contract:** `topics` enters the existing aggregates file **additively** — a new
  categorical-distribution shape (multi-label counts, not the numeric `Histogram`) plus a
  `label_versions.classification` key → **minor bump to schema 1.1.0** under the unchanged
  `v1/` blob prefix (honors contract §8/§10). 1.0.0 documents stay valid; 1.0.0 readers
  ignore `topics`.
- **Sequencing:** Phase B is built **before** Phase A Parts 3–4 (thesis core, fully
  unblocked, de-risks the classifier). Code + validation are developed on synthetic
  fixtures + public data (no gate); running classification over the real corpus and
  publishing real topics is gated with Part 4.
- **Bergmann materials stay local (reaffirms D-16):** prompt texts, frozen theme lists, the
  validation dataset, and the validation report are git-ignored until the team's paper is
  formally recommended/published.

**D-31 · Migrate the thin slice from App Service F1 to Container Apps (supersedes D-29's
interim).** The subscription admin registered `Microsoft.App` in MOPS (confirmed
2026-07-06: `az provider show -n Microsoft.App` → `Registered`), removing D-29's blocker.
Owner directive: migrate to Container Apps and delete the F1 app/plan, restoring the
D-26/D-28 target shape (scale-to-zero within the free grant, seconds-not-unload cold starts,
no crash-loop CPU quota) before the demo link is shared with the team. **Two constraints the
preserved `2fd5f1e` script does not yet reflect, found during migration prep:** (1) resources
live in the shared **`Lehrprojekt`** RG (operator has no RG-create rights — HEAD `config.sh`),
not the `statsboteval-rg` the old script names; (2) D-29 also recorded that the operator
lacks `Microsoft.Authorization/roleAssignments/write`, so the managed-identity + RBAC blob
read in the old script may still fail — if so, Container Apps keeps the **connection-string
secret** app-setting approach (Container App secret) rather than managed identity, pending a
separate grant. Migration execution was **blocked this session by an Azure CLI identity
mismatch** (`az account show` = operator `lakhia92@`, but ARM calls presented a stale token
for `akshay.lakhi@` with no role on the RG); it proceeds once the operator re-authenticates.
Demo URL will change from `*.azurewebsites.net` to `*.<region>.azurecontainerapps.io`.

## 2026-07-07 — Dashboard redesign session (with Claude Code)

**D-32 · Dashboard redesigned: educator-question tab IA, registry-driven window filter,
"academic instrument" design tokens.** (Commit `017c137`; supersedes the thin-slice
single-page layout, D-28's provisional chart included.)
- **Tab per educator question**, ordered by owner priority: **Topics** (Phase B teaser
  panel until `sections.topics` ships) · **Adoption** (`usage_context`) · **Engagement**
  (`sessions` + `tokens` merged — both are depth proxies answering one question; a
  deliberate deviation from the contract's one-section-per-view sketch) · **Timing**
  (`temporal_usage`) · **Language** (`language`). Panels open with the question set as a
  display headline; sections absent from a publish render an explicit "not in this data
  release yet" state (invariant 5), so views light up as the pipeline widens with no
  dashboard change. Tab + window selection sync to URL query params (shareable views).
- **The date filter is a window picker, not a date-range control.** Options are the
  published windows registry verbatim (semesters newest-first, trailing, all-time);
  default = the semester with the latest `coverage.through`, falling back to `all_time`;
  "(in progress)" derives from coverage vs. membership, no client date math. Free ranges
  are excluded by contract invariant 4: `per_window` metrics are key lookups, weekly
  series are sliced client-side to window coverage (display selection, never
  re-aggregation). Placed above the tab row, right-aligned — visibly scoping every tab.
- **Design tokens** (light-only v1): STIX Two Text for display headlines only (numbers
  and chart text stay in IBM Plex Sans; Plex Mono for identifiers); Vienna blue
  `#0063a6` as UI accent and data slot 1, `#1baf7a`/`#eda100` as the further language
  series (categorical palette validated for CVD/contrast; the sub-3:1 slots are relieved
  by legend + the always-visible language totals table). A unified **suppression
  grammar**: gray baseline marks (trends, histograms), 45° gray stipple (heatmap), "—"
  (tiles) — suppressed ≠ zero ≠ absent everywhere. Registry footnotes render as
  APA-style †/‡ table notes on each card; every chart carries a collapsible data-table
  twin (accessibility + citability).
- **Dev fixture**: `dashboard/dev-fixtures/` holds a seeded generator emitting a
  schema-validated synthetic document (all Phase A sections, four windows, all three
  cell states); `NEXT_PUBLIC_DATA_SOURCE=fixture pnpm dev` serves it with no API running
  (the branch is tree-shaken out of production builds). Suppression in the fixture is
  driven by distinct-student counts, mirroring the pipeline's floor semantics.

## 2026-07-07 — Phase B re-scope to real data (with Claude Code)

**D-33 · Phase B runs on real data end-to-end; emergent-theme generation enters scope
(amends D-30; plan re-scoped in place).** Owner decisions taken this session:
- **Inductive scope widened.** D-30 had deferred all inductive work beyond frozen-list
  assignment; the redesigned Topics tab (D-32) promises "emergent themes — the struggles
  and question patterns no codebook anticipated", and the owner directed that Phase B
  deliver that, not a frozen-list stand-in. Phase B therefore adds our own **two-stage
  inductive pass over our corpus** (mirroring Bergmann's generate→synthesize method):
  generate candidate codes per message batch → synthesize into a theme list → **operator
  review** → freeze as versioned theme set **`statsboteval-themes-v1`** → assign the
  corpus against it (multi-label). Corpus-wide, not conditioned on Bergmann's eight
  category sets — for the dashboard the direct question is "what do students ask about",
  and the deductive 13 are kept for structure/comparability anyway. Frozen method (21)
  and software (9) assignment is **retained** (cheap, Bergmann-comparable).
- **Data-derivation rule for generated themes:** the synthesized theme list is *derived
  from real chat text*. It stays git-ignored local like the Bergmann materials; theme
  labels enter a published aggregate **only after operator review** confirms they are
  short, generic, and non-identifying (generation prompts instruct this; the review is a
  named runbook step, not a code path).
- **Extract pulled forward from Phase A Part 4.** Recon queries (Task 1), the direct-MySQL
  extract with in-flight HMAC pseudonymization (Task 2), and the Bergmann-descriptives ETL
  correctness check (Task 3) open the re-scoped plan. Production DB confirmed reachable
  from the owner's machine over Uni Wien VPN; connection params received 2026-07-07
  (git-ignored `pipeline/.env`; password never enters chat or repo).
- **Erasure runbook joins Phase B** as a precondition of the first real publish (once real
  aggregates are public, an erasure request must be executable end-to-end). The
  `run-weekly` cadence wrapper stays with Phase A Parts 3–4 (operational convenience, not
  a publish precondition).
- **Dashboard task retargeted at the D-32 tab IA:** the Topics work replaces the
  `TopicsTab` teaser via a new categorical-distribution cell primitive obeying the
  established cell-state and footnote grammar; `dev-fixtures` gains a synthetic `topics`
  section so FE work needs no pipeline run.
- **Azure OpenAI provisioning is an in-plan task** (Sweden Central, Data Zone Standard,
  gpt-5-mini deployment in MOPS), closing D-30's "confirm deployability" item.
- **Phase B now ends with the first real-data publish** — Phase A sections included, the
  synthetic banner retired — under the gates closed by D-34.

**D-34 · Go-live gates closed (pepper custody · privacy floor N=3 · architecture
sign-off).** All three were owner decisions (ownership clarified 2026-07-05); recorded
here as taken 2026-07-07:
- **Pepper custody:** generate once, 256-bit (`python -c "import secrets;
  print(secrets.token_hex(32))"`). Primary copy: `PSEUDONYM_PEPPER` in the git-ignored
  `pipeline/.env` on the encrypted local volume. Backup: one copy in the owner's password
  manager — same custody class as the corpus medium's password. Interlock: the corpus
  stores a SHA-256 fingerprint of the pepper at first ingest and every extract run checks
  it, so a wrong/rotated pepper fails loudly instead of silently forking pseudonyms.
  Rotation = regenerate + full re-ingest (source DB remains available until mid-2027,
  D-20); the pepper is destroyed with the corpus per the data-lifecycle deadlines
  (`docs/ethics/data-handling.md`). Losing the pepper would break erasure (pseudonyms
  become unrecomputable) — hence the mandatory backup copy.
- **Privacy floor N = 3 confirmed** (promotes D-24's working value to the decision). The
  consent addendum and ethics protocol state no explicit minimum cell size; k = 3 is the
  smallest floor at which no published cell can single out an individual and the
  two-student mutual-inference case (each knows the other's contribution) is excluded.
  N = 5 would suppress substantially more at semester-week granularity (bachelor cohort:
  63 students, sparse early weeks) for no articulable requirement. Residual differencing
  risk across windows is structurally limited by the fixed windows registry (contract
  invariant 4 — no free date ranges); accepted and noted.
- **Architecture sign-off recorded:** the owner approves the consented architecture for
  real data — local pseudonymized DuckDB corpus on an encrypted volume; transient
  classification of chat text via Azure OpenAI EU Data Zone Standard (consented practice,
  never persisted cloud-side); only privacy-floored aggregates published to Azure Blob
  behind the publish guard. Gates close at the decision level; the first real publish
  additionally requires the plan's operational preconditions (recon done, descriptives
  check passed, erasure runbook in place).

## 2026-07-09 — program-level label recon (with Claude Code)

**Finding (no decision) · Bergmann `Status` (bachelor/master) is recoverable for the study
window via a verified `history.id` join; origin + full-cohort coverage remain open.**
Prompted by needing per-student program level for StatsBotEval. Confirmed the label is *not*
in the production DB, *not* in the MethodsHub Moodle participant view, and *not* inferable
from `Matrikelnummer` (leading digits = enrollment year). Then established that the public
OSF Stage-2 `full_dataset.csv` carries per-message `Status` (`Bachelorstudent`/
`Masterstudent`/`Other`) keyed on `ID`, and **verified the join end-to-end against the live
DB** (read-only, over VPN): 1,400/1,400 `ID`s resolve to `history` rows, `started` matches
1,400/1,400 exactly, and `history.id → student_id` reproduces 63 BA / 105 MA / 14 Other =
182 students / 584+776+40 = 1,400 messages with zero per-student Status conflicts. So for
the 2025-03-15→06-30 study window the label needs no coordinator handover. Durable details
recorded in `bergmann-framework.md` (join-keys section) and `source-data-dictionary.md`;
the residual open item (origin/derivation of `Status`, coverage for the full ~443-student
cohort, consent-compatibility beyond the published window) is tracked in `open-questions.md`
and was put to Leonardo/Daniel by email 2026-07-09. No decision changed; the OSF dataset
stays git-ignored local (D-16/D-30) — it contains chat text.

## 2026-07-17 — extract validated; go-live re-sequenced (with Claude Code)

**D-35 · Extract validated against the public Bergmann dataset; formal Task 3 module
skipped as satisfied.** The Phase B plan gated the first real publish on a
Bergmann-descriptives ETL check (Task 3). Its substance was delivered 2026-07-17,
stronger than specified: joining the public OSF Stage-2 `full_dataset.csv` (`ID` →
`messages.history_id`), **all 1,400/1,400 rows match the corpus** on `prompt_tokens`,
`completion_tokens`, and `started`, and every published reference statistic reproduces
exactly — token medians (BA 113.5, MA 611.5), messages-per-chat (1.8/1.4, 2.5/2.1),
users by Status (63/105/14). The exact operationalizations (their token metric =
`prompt_tokens` median; the user-typology rules, incl. R-code quirks) were pinned from
the published R scripts and recorded in `bergmann-framework.md` ("Exact
operationalizations"), with the dataset cached git-ignored at
`pipeline/data/reference/full_dataset.csv`. Decision: the "descriptives check passed"
precondition is **satisfied**; the tested `check-descriptives` module is not built now
(it was a one-time ETL check, per Phase A Part 3's own wording) and can be formalized
later if a future re-extract raises doubt.

**D-36 · Re-sequenced to "go-live first, Topics later"** (amends D-33's sequencing; new
plan `docs/plans/2026-07-17-go-live-first.md`). Rationale: the owner's near-term
objective is the deployed dashboard on real data; the five Phase A tabs need **no
classification** (Language was always designed as local `lang-heuristic-v1`, lingua-py),
and the Topics tab renders its designed "not in this release yet" state (contract
invariant 5), so publishing without `topics` is a planned condition, not a compromise.
The blocker was never Task 3 or labels but the unbuilt Phase A Part 3 aggregation (thin
slice covers one of five sections, all-time window only). The new plan = windows
registry + full Phase A sections + labels table (Phase B Task 4, shared infra) +
language heuristic + `run-weekly` + erasure runbook (Phase B Task 17, publish
precondition) + gated first real publish. Phase B Tasks 5–16/18–19 (classification,
themes, topics, Azure OpenAI) resume unchanged after go-live.

**D-37 — First real-data publish (go-live).** The dashboard serves production data as
of 2026-07-17: blob `v1/aggregates_2026-W28_20260717T195040Z.json` (+ `latest.json`),
built from the corpus extracted through 2026-07-14, published axis 2025-W09 →
2026-W28 (72 complete weeks; `axis_start = 2025-03-01` clips the Jul 2024–Feb 2025
pilot traffic, which stays corpus-only), floor N=3, `data_provenance: "production"`
(the synthetic banner retires itself). Go-live preconditions all held: gates closed
(D-34), extract validated (D-35), erasure runbook + CLI in place (GL6), publish guard
green. Operator review of the document produced one change before upload: the
session-duration histogram publishes robust stats only (median/IQR, no mean/sd) —
resumed chats span days under the (student, `started`) session key and made the mean
meaningless (441 min, sd 6,404). The GL7 verification also caught that the deployed
bundle was still the pre-D-32 thin-slice dashboard; redeployed with the five-tab
bundle the same day. Headline first real numbers: 379 active students all-time,
3,521 messages, 1,521 sessions; languages 1,840 de / 1,446 en / 235 undetermined;
user classes 176 one-time / 17 monthly / 186 sporadic.

## 2026-07-18 — Phase B resumption session (with Claude Code)

**D-38 · Phase B resumes in two stages; classification joins the weekly cadence.**
(Amends the finish line of D-33 — the first real-data publish it named is already live
per D-37; the Phase B plan is updated in place, owner call, rather than re-issued.)
Owner decisions taken this session:
- **Staged topics publish.** Stage 1 = deductive (13 categories) + frozen method/software
  themes, validated on the public dataset (Task 19), aggregated and published with
  `emergent_themes` omitted — a state the 1.1.0 schema and Topics tab already design as
  valid and rendered (invariant 5). Stage 2 = the emergent-theme pass (generate →
  operator review → freeze `statsboteval-themes-v1` → assign) and a republish. Grounds:
  the generate→review→freeze loop is the slowest, operator-bound piece; the dashboard's
  first tab shouldn't wait on it.
- **`run-weekly` chains `classify`** (and `assign-themes` once a reviewed theme set
  exists) with a `--skip-classify` escape hatch mirroring `--skip-extract`. Grounds: the
  classification runner is idempotent by `(history_id, label_version)`, the weekly
  increment costs cents, and without this weekly publishes would serve stale topics next
  to fresh Phase A sections.
- Also recorded in the plan's "Resumption deltas": classification runs corpus-wide under
  `axis_start` (published windows clip at aggregation — no design change); theme-set
  regeneration (v2) is a per-semester operator-review question out of Phase B scope;
  Task 18 re-verifies the Data Zone Standard Sweden Central model catalog at
  provisioning time (D-30's check ages).

**D-39 · Program-level status enters the corpus (consent confirmed; usage-time
modality).** (Closes the open-questions "bachelor/master mapping — residual" item;
adds Phase B Task 21.)
- **Consent:** Leonardo confirmed in writing (2026-07-18) that the program-level
  linkage is in line with the ethics approval — Daniel performed the same linkage last
  year to produce the anonymous dataset behind the published paper. Program-level
  segmentation is unblocked for this project.
- **Source & coverage:** the owner's roster-list derivation (parallel session; 8
  program Excels outside the repo, u:account uid ↔ `students.uid` join) labels
  **550/550 corpus users with zero unknowns**: 298 MA / 170 BA / 36 BA→MA
  transitioners / 46 staff (36 no-list + 10 Doktorat). Validated against Bergmann's
  OSF `Status`: 180/182 agree; the 12 disagreements are transitioners, correct under
  usage-time semantics.
- **Modality: compact per-student row, resolved at usage time** — `student_status
  (pseudonym PK, status, ma_start_semester NULLABLE, provenance)`, with
  `status_at(session)` resolving transitioners by comparing the session's `started` to
  the Master Beginnsemester's calendar start (S → Mar 1, W → Oct 1; owner rule
  2026-07-17, session-level so a session never straddles statuses). Chosen over a
  per-(student, semester) row table because the source facts are exactly "one static
  label + at most one transition boundary" — semester expansion would store derived
  redundancy and invent rows for semesters without enrollment evidence. Staff
  sub-levels (PhD vs no-list-match) collapse to `staff` (owner: focus is students);
  `provenance` keeps the distinction locally.
- **Handoff & hygiene:** the roster session delivers a git-ignored **uid-keyed** CSV
  (`uid,status,ma_start_semester,source`); `import-status` pseudonymizes in flight
  (extract.py discipline — identifiers never persisted); `erase-student` covers the
  new table; the roster snapshot is refreshed + re-imported each semester.
- **Per-status split ships in Stage 1 (owner, same day):** `by_status`
  (bachelor/master/staff, `unknown` only when non-empty) enters the 1.1.0 schema in
  Task 13, aggregation in Task 14 (session-level `status_at` resolution; every cell
  floored independently), and the Topics tab as a segmented control in Task 15;
  Task 21 + a real `import-status` run precede Task 20a. Follow-ups (owner accepted
  the recommendations): the roster CSV is **produced in the roster-derivation
  session** (validated list semantics live there; this repo only imports — no
  re-derivation from summaries) and stays **uid-keyed** (single-hasher invariant —
  only extract/import ever map uid→pseudonym; survives pepper rotation, unlike a
  pre-hashed file; spot-checkable against the rosters).
- **Ethics check & custody (owner request, same session):** verified against the
  primary documents — EK 01548 approval (2026-05-05, "no ethical objection … as
  proposed") and the consent addendum's linkage clause. The uid-keyed CSV preserves
  the approval: the pseudonymization promise attaches to *chat histories* (the corpus
  keeps it); program level is enrollment-type data, the approved linkage category; an
  identified intermediate is inherent to any linkage and matches the study leader's
  own confirmed practice; the keying choice is internal data-handling, not a content
  amendment requiring re-submission. **Custody: the CSV lives outside the repo tree**,
  beside the roster Excels (one identifier custody point; the repo tree stays
  identifier-free tree-wide; importer reads `STUDENT_STATUS_CSV` from
  `pipeline/.env`). Lifecycle: deleted with the corpus end-2027; **erasure also
  removes the student's CSV row** (else re-import restores it). Full rules:
  `docs/ethics/data-handling.md` §program-level.

## D-40 — 2026-07-19: Classifier runs on the existing DZS gpt-5-mini deployment (gpt-5.4-mini rejected on data-zone grounds)

- **Context:** for the first real-data classification run (Task 20a), the owner
  deployed `gs-statsboteval-5.4-mini` (gpt-5.4-mini `2026-03-17`) on the shared
  `statistics-tutor` Azure OpenAI resource (MOPS / Lehrprojekt RG, Sweden Central)
  and pointed the pipeline at it.
- **Finding:** that deployment is **GlobalStandard** — inference may route to any
  Azure region worldwide. Consented practice (consent addendum; D-30/D-34) allows
  sending chat text only to **EU data centers**, i.e. Data Zone Standard (or an
  EU-regional Standard) deployment. Checked via `az cognitiveservices model list`:
  `gpt-5.4-mini` offers **no DataZoneStandard SKU in any EU region** (Sweden
  Central, West Europe, France Central, Germany West Central all list only
  GlobalStandard / provisioned tiers). There is no consent-compliant pay-as-you-go
  path for gpt-5.4-mini today.
- **Decision:** classification uses a **DataZoneStandard gpt-5-mini `2025-08-07`**
  deployment — exactly the model+version D-30 pinned (`classifier_model_tag =
  gpt-5-mini@2025-08-07`, label version `statsboteval-v1`). The gs- deployment
  stays untouched (owner may delete it or keep it for non-chat-text use); only
  synthetic connectivity probes were ever sent through it.
- **Amendment (same day, owner):** the run started on the resource's existing
  `statsbot_gpt-5-mini` deployment; the owner then created the dedicated
  **`statsboteval-5-mini`** deployment (same model+version+SKU) so the eval never
  competes with the production app's quota, and the pipeline switched mid-run.
  Identical model+version ⇒ the label version and provenance tag are unaffected.
- **Revisit:** if Azure later ships a DZS SKU for gpt-5.4-mini (or the Task 19
  validation argues for a stronger model), re-run under a **new** label version —
  never mix models within one (see `docs/runbooks/classification.md`).

## D-41 — 2026-07-19: Task-19 model decision — gpt-5-mini at reasoning effort "low", consolidated prompt

- **Validation (minimal effort, consolidated prompt):** average MCC **.57** on the
  300 human-consensus messages — well under the Bergmann GPT-5 reference (.79),
  with heavy under-detection on Specific Method (.26), Reference to Prior
  Content (.38), Instruction Given (.44), Question Posed (.47).
- **Attribution trial** (read-only, consensus subset only): effort "low" with the
  consolidated prompt lifted the average to **.72**; Bergmann-shaped
  per-category prompts at minimal effort did **not** help (average .57,
  Instruction Given collapsing to .18 on 183 false positives). The gap was
  effort, not prompt shape.
- **Decision:** production classification runs gpt-5-mini `2025-08-07` at
  **reasoning effort "low"** with the consolidated multi-label prompt
  (`CLASSIFIER_REASONING_EFFORT`, default "low"); format-deviation retries
  climb low→medium→high. The earlier minimal-effort `statsboteval-v1` labels
  were **deleted and the corpus fully re-classified** under the new setting —
  one label version never mixes inference settings.
- **Recorded caveats:** residual gap vs the reference (.72 vs .79) reflects the
  smaller model plus the consolidated prompt; weakest categories are Reference
  to Prior Content (.21 — isolated-message coding is inherently hard for it),
  Specific Method (.53), Declarative Statement (.60 — its codebook block is the
  interim Table-1 reconstruction, flagged for Leonardo). **Note (2026-07-27):
  these three per-category figures are from the attribution trial, not from the
  shipped classifier.** The full re-classification's final report
  (`pipeline/data/validation-report-2026-07-19.txt`, average .71 per D-42) scores
  them .344 / .567 / .574 — this list understates the shipped labels. Escalation options if
  these matter downstream: bigger model (gpt-5.1-mini+ if a DZS SKU exists) as
  `statsboteval-v2`, or per-category calls at low effort for fragile categories.

## D-42 — 2026-07-19: First topics publish (Phase B Stage 1 live)

- Published `v1/aggregates_2026-W28_20260719T110150Z.json` (+ `latest.json`), schema
  **1.1.0**, provenance `production`, data through 2026-W28 (extract skipped — VPN
  down; 14-Jul corpus, same call as D-37). Corpus snapshot: 550 students / 4,419
  messages; 3,521 messages inside the published axis.
- Topics content: 13 deductive categories + 21 frozen method themes + 9 software
  themes across all five windows; `emergent_themes` intentionally absent until
  Stage 2 (D-38); `by_status` = bachelor/master/staff (550/550 roster match, no
  `unknown`), 131 sub-floor cells suppressed at N=3.
- Classifier: `statsboteval-v1` = gpt-5-mini `2025-08-07`, DZS deployment
  `statsboteval-5-mini`, reasoning effort "low" (D-41); final validation average
  MCC **.71** on the 300 human-consensus messages (report: git-ignored
  `pipeline/data/validation-report-2026-07-19.txt`).
- Dashboard bundle redeployed (Topics tab live) at
  <https://statsboteval.azurewebsites.net>.

## D-43 — 2026-07-19: Emergent themes published (Phase B Stage 2 complete)

- Ran the two-stage inductive pass over the full corpus (4,419 messages): stage 1
  produced 7,459 candidate codes (5,347 distinct; 29 messages uncodable), stage 2
  synthesized a 15-theme draft — **operator-reviewed and approved unchanged**
  (D-33 privacy control; no identifying content found) and frozen as
  **`statsboteval-themes-v1`** (`reviewed_at` stamped, set immutable).
- Assignment wrote explicit 0/1 `emergent_theme` rows for all 4,419 messages
  under `statsboteval-v1`, provenance `gpt-5-mini@2025-08-07#statsboteval-themes-v1`
  (same model + settings as D-41 — one label version, one configuration).
  Most-assigned: regression modeling (695), test selection (689), model
  specification (630); least: multiple comparisons (99).
- Republished `v1/aggregates_2026-W28_20260719T131356Z.json` (+ `latest.json`):
  `emergent_themes` now renders on the Topics tab with `theme_set_version`
  stamped; 250 emergent cells published, 50 suppressed at N=3. No dashboard
  redeploy needed — the card shipped in Task 15 and lit up on data alone.
- Novel signals vs Bergmann's frozen lists: "Study design and analysis planning"
  and "Reporting, writing, and presentation" — help-seeking beyond method/tool
  mentions. A future regeneration (new data or prompt change) mints
  `statsboteval-themes-v2` with its own review; published sets are immutable.

## D-44 — 2026-07-19: Topics tab presentation revision; schema 1.2.0 adds emergent-theme descriptions

- **Owner-directed Topics tab redesign** (same day as D-42/D-43 go-live): emergent
  themes promoted to the top-left card and the deductive card renamed
  **"Bergmann-style Deductive Categories (for validation)"**, moved last — the tab
  now leads with the data-driven answer to its question. Rows show the full
  label on its own line over a full-width bar carrying the share of the view's
  messages (multi-label, so shares don't sum to 100%); each card caps at 7 rows
  ("+ N more" points at the data table, which gains a Share column); the emergent
  card's Note explains the generate→synthesize→operator-review→freeze method
  (D-33/D-43); the per-card †/‡ registry footnotes de-duplicate into one
  tab-level "Notes (all cards)" block; every row gets a hover/focus tooltip
  stating how the number was arrived at (count, window/status slice, classifier
  version, theme set, multi-label caveat, or the privacy-floor explanation for
  suppressed cells).
- **Schema 1.2.0 (additive minor bump, contract §8/§10):** optional
  `TopicItem.description`, published only for `emergent_themes` items and sourced
  from the frozen `theme_sets` table, so tooltips can show each theme's reviewed
  one-line definition. 1.1.0 documents stay valid; until the next publish the
  live document simply renders tooltips without definitions.
- **Deductive definitions are deliberately NOT published** although the owner
  asked for definitions in tooltips: the codebook definition texts are
  unpublished Bergmann research material (D-16 — names public, definitions
  local-only until their paper is formally recommended). The deductive tooltip
  cites the codebook as source instead; revisit when D-16's condition lifts.
  Method/software theme names are treated as self-describing.
- Rollout: FE redeploy (D-26 image rebuild) + re-aggregate/republish from the
  existing corpus; before that publish, the operator glances over the 15 emergent
  descriptions as now-public text (same D-33 review discipline as the labels).

## D-45 — 2026-07-28: Classifier configuration re-tuned; `statsboteval-v2` at batch_size 10

- **Problem.** `statsboteval-v1` scores average MCC **.71** on the 300 Bergmann
  human-consensus messages (D-42), below the Bergmann GPT-5 reference (.79). A 20-arm
  grid (2 models x batch_size {50,25,10,5} x reasoning_effort {low,medium}, plus
  replicates and a codebook A/B) located the cause: **`batch_size = 50` was inherited,
  never validated for our prompt.** Bergmann fixed 50 under a one-category-per-prompt
  design where a 50-message call asked for 50 decisions; D-30's consolidated prompt made
  each call ask for **650** while keeping the batch size. Evidence:
  `pipeline/data/classifier-grid-2026-07-28.txt` (git-ignored per D-16).
- **Method.** Every arm classified all 300 messages through the production
  `build_deductive_prompt` / `parse_deductive` / `_complete_parsed` path. The *scoring*
  was split (seed 2026) into tune-150 / holdout-150 — selection read the tune half only
  and the holdout was unsealed once, after the configuration was fixed. Splitting scoring
  rather than messages preserves n=300 per-category resolution. This also repairs the
  methodological gap in D-41, whose effort choice was selected on the same 300 messages it
  reported. Harness validated: the incumbent arm reproduces the shipped .71 (scores .717).
- **Finding 1 — batch size and reasoning effort are one resource.** Re-expressed as
  reasoning tokens per message, the grid collapses onto a single curve: b10/low
  (135 tok/msg → .795) and b50/medium (145 → .787) share no settings, only a budget.
  The interaction is sub-additive (independent effects would predict .873; observed .824).
- **Finding 2 — the curve saturates near 210 tok/msg and then decays.** Past saturation
  more reasoning makes both models *worse* (5-mini .824→.813, 5.4-mini .783→.772).
  On fixed-codebook annotation, over-reasoning is an active harm: the model deliberates
  into defensible-but-wrong labels where a literal codebook reading would have scored.
  This is why the answer is a *budget*, not "the most capable model".
- **Finding 3 — grouping noise is configuration-dependent.** b25/medium moved **.030**
  between two orderings of the same 300 messages; b5/medium moved .005. "Batch 25 is
  stable" (measured .005 at *low* effort on 2026-07-27) does **not** hold at medium. Every
  contender was therefore replicated; Stage 1's apparent winner did not survive its own
  replicate and was dropped.
- **Finding 4 — the codebook correction is a null.** The Declarative Statement block in
  v1 is our paraphrase (only its `Full` line is Bergmann's). Bergmann's actual text was
  located in the Stage-1 OSF folder, `/Human Rating/Coding Instruction/Coding
  Instruction.ods` — never missing, only unlooked-for; the README's "missing from the
  public prompt file" is true of the *prompt* file only. Predicted to fix
  declarative_statement's 63-FN-vs-8-FP under-detection; measured effect **disagreed in
  sign across two configurations** (-.039 and +.019 on that category). **Adopted on
  provenance grounds only** — Bergmann's text over text we invented — with no performance
  claim. Caveat: it is the *pilot* codebook while our other 12 categories match the
  *production* prompts; the `Full` line is identical across both, suggesting no revision,
  but that is inference (flagged for Leonardo).
- **Finding 5 — batch 5 and batch 10 are statistically indistinguishable at low effort.**
  b10/low replicated at .824 against its original .795 (spread .029); b5/low is .825/.813
  (mean .819, spread .013). The selection-criterion gap is **+.009**, inside both spreads.
  Since no accuracy difference is measurable, the choice falls to operational robustness:
  **`batch_size = 10` adopted** (owner, 2026-07-28) — 442 calls instead of 884 and ~1.6 h
  instead of ~3.1 h for a full corpus pass, halving the exposure of a multi-hour unattended
  run to the transient failures that interrupted this work twice (an overnight laptop-sleep
  stall and two network drops). Batch 5's only edge is a slightly tighter spread
  (.013 vs .029), which does not justify doubling the failure surface.
- **Decision.** `statsboteval-v2` = gpt-5-mini `2025-08-07`, DataZoneStandard deployment
  `statsboteval-5-mini`, reasoning effort **`low`**, seed 20260718 — all unchanged — with
  **`batch_size` reduced from 50 to 10**, and Bergmann's Declarative Statement block. Expected
  average MCC ~**.82–.84** (holdout-150: .841 vs the incumbent's .755). Adoption plan:
  `docs/plans/2026-07-28-statsboteval-v2-adoption.md`. `batch_size` is not currently
  configurable (`step.run_classification` takes the `BATCH_LIMIT` default) — that is task 1.
- **Recorded caveats.** The holdout half proved systematically easier (higher in 16/20
  arms, mean +.024), so its absolute value is optimistic for this split and tune/holdout
  numbers must never be compared across arms. n=2 per replicated configuration — enough to
  reject unstable configurations, not enough for a confidence interval. Wall-clock times
  from arms run overnight are invalid (the laptop cycled into Maintenance Sleep on
  battery). The batch-size finding is validated for the **deductive** pass only; theme
  assignment shares the batching but has no MCC ground truth (D-30), so the change applies
  there unmeasured.
- **Human ceiling, for interpreting all of the above.** Bergmann Stage-2 Table E1 reports
  each human coder's MCC against the 300-message consensus; where both read 1.00 the
  category was single-coded and the figure is tautological. Only five categories were
  genuinely double-coded, mean **.84** — but inflated, since each coder is scored against
  a consensus they helped produce. The un-inflated estimate is Table 1's pilot
  Krippendorff alpha from seven independent coders, mean **.48** on those five. The true
  human-human ceiling lies in **[.48, .84]**. Notably
  `reference_to_a_prior_content` reaches .543 under v2 against an independent-human alpha
  of **.56** — the pipeline's worst category is now at approximately the level at which
  independent human coders agree with each other, and the residual gap to Bergmann's .71
  is substantially the difference between one isolated judgement and two coders who
  discussed it.
- **SHIPPED 2026-07-28 — outcome on the full corpus.** All 4,419 messages re-classified
  under `statsboteval-v2`; `statsboteval-v1` retained as baseline and rollback path.
  Measured average MCC **.823** (v1: .714, **+.109**), inside the predicted .82–.84 and
  above the Bergmann GPT-5 reference of .79. **No category regressed.** Largest gains:
  `declarative_statement` .574→.801, `greeting_expression` .681→.892,
  `reference_to_a_prior_content` .344→**.551** (vs the .543 the grid predicted and the
  .56 independent-human alpha — at the human ceiling, as anticipated). Report:
  `pipeline/data/validation-report-v2-2026-07-28.txt` (git-ignored).
  **Attribution caveat:** batch size and codebook changed together in v2, so
  `declarative_statement`'s +.227 cannot be split between them from this run. The
  isolated A/B (finding 4) measured the codebook effect as a null disagreeing in sign,
  so the gain is attributed principally to batch size; the codebook remains adopted on
  provenance grounds, with no performance claim, exactly as recorded above.
- **Published 2026-07-28 19:53Z** as `v1/aggregates_2026-W30_20260728T195307Z.json` +
  `v1/latest.json`; the live API serves `label_versions.classification = statsboteval-v2`,
  schema 1.2.0 unchanged, no dashboard redeploy. `statsboteval-v1` retained in the corpus.
- **Topics effect of v2, and the one finding that needs stating.** Compared against a v1
  document regenerated *the same day* (comparing to the 2026-07-19 published doc would
  have confounded the label version with the calendar: `data_through_week` advanced W28 →
  W30, moving the emergent cell count 300 → 270 on its own). Holding the calendar
  constant: theme-set membership identical, **mean rank movement 0.9, 8/15 themes
  unchanged, max movement 5**, and suppressed emergent cells improve **43/270 → 39/270**
  — v2 makes the Topics tab slightly richer, consistent with D-47's floor reasoning.
  v2 assigns **21% more** emergent labels corpus-wide (6,664 → 8,064), with per-theme
  growth clustering +3.8%..+37.7% (median +16.5%) — **except `Hypothesis formulation and
  testing`, which grew +76.5% (328 → 579) and rose from rank 10 to 5**, double the
  next-highest rate.
  **This is unresolvable with the evidence available and is published as a caveat, not as
  a validated improvement.** The batch-size change is measured only against the deductive
  categories, where the 300 human-consensus messages give ground truth; the emergent pass
  has none (Bergmann validated themes by expert similarity, not MCC — D-30), so the change
  was applied there blind by design. A +76.5% shift is equally consistent with v2 correctly
  recognising hypothesis-framing that v1 missed and with batch-size noise in an unvalidated
  pass. Sampling the newly-labelled messages would be the natural check but requires reading
  chat text, which is consented for transient processing on Azure OpenAI EU only. **Revisit
  if** an expert-similarity validation of the theme pass is ever run (it would also close
  D-30's open comparison), or if the next semester's data reproduces the same outlier.
- **Correction to the cost/duration estimate in this decision and its plan.** Both said
  "442 calls, ~1.6 h" for a full corpus pass. That counted the **deductive call only**.
  `classify_corpus` piggybacks the method- and software-theme passes onto every batch
  (`THEME_PASSES`), so 442 batches issue **~1,326 calls**. Measured: ~34 s/batch,
  **~4.2 h** wall clock. The separate emergent `assign-themes` pass is one call per batch
  and runs at ~6 s/batch (~45 min). Budget future re-classifications by batches × 3, and
  read the grid's `$/corpus` column as a deductive-only figure likewise.

## D-46 — 2026-07-28: gpt-5.4-mini rejected on evidence (supersedes D-40's residency grounds)

- **Context.** D-40 rejected gpt-5.4-mini because it offered **no DataZoneStandard SKU in
  any EU region**, making it consent-incompatible, and named the revisit condition: "if
  Azure later ships a DZS SKU for gpt-5.4-mini... re-run under a new label version."
- **The condition is now met.** Verified 2026-07-27 via `az cognitiveservices model list`:
  `gpt-5.4-mini 2026-03-17` lists `DataZoneStandard` in Sweden Central. The operator
  deployed `statsboteval-5.4-mini` (DZS, capacity 1005) on the shared `statistics-tutor`
  resource. **The residency objection is obsolete.**
- **Rejected anyway, on measured performance.** In the D-45 grid gpt-5.4-mini lost **all
  six** matched (batch, effort) comparisons to gpt-5-mini: +.165, +.054, +.058 at low and
  +.004, +.052, +.045 at medium. Its ceiling is ~**.78** against gpt-5-mini's ~**.82**, and
  below the Bergmann GPT-5 reference (.79). It is **not budget-starved** — adding reasoning
  past 230 tok/msg made it *worse* (.783 → .772), the same saturation-and-decay seen in
  gpt-5-mini. It also costs 2.5–3x more per corpus.
- **Methodological note that made the comparison valid.** Reasoning-effort labels are
  **not comparable across models**: at `low`, gpt-5.4-mini spends 4.5 reasoning tokens per
  message where gpt-5-mini spends 39. Comparing the two at equal effort *label* compares
  them at unequal thinking budgets and would have produced a meaningless 17-point gap.
  Capturing `response.usage` per call is what made the comparison interpretable — the
  production `ClassifierClient.complete()` discards it, which is fine for production but
  means any future model comparison must re-instrument.
- **Interpretation.** This is short-text multi-label annotation against a fixed codebook,
  where the winning behaviour is faithful instruction-following, not reasoning. Newer
  reasoning-optimised models are tuned for the opposite. **Do not assume a newer or larger
  model improves this task** — measure it, at matched token spend.
- **Decision.** Classification stays on gpt-5-mini `2025-08-07`. The
  `statsboteval-5.4-mini` deployment may be deleted; only the 300 public Bergmann
  consensus messages were ever sent through it (consented practice, DZS/EU). Revisit only
  if a future model is measured to beat gpt-5-mini at matched reasoning-token spend.

## D-47 — 2026-07-28: Emergent theme set reviewed in depth; `statsboteval-themes-v1` stays frozen unchanged

- **Why revisited.** D-43 records the 15-theme set as "operator-reviewed and approved
  unchanged", but that approval was made under time pressure. Ahead of the v2
  re-classification (D-45) the owner asked for a proper review, since regenerating themes
  is cheapest to do *before* a re-classification (one pass, one republish). Evidence:
  `pipeline/data/theme-regeneration-trial-2026-07-28.md` (git-ignored).
- **Two hypotheses tested and both refuted** (useful negative results):
  - *Stage-1 `batch_size = 10` would produce a less fragmented candidate vocabulary.*
    **No.** On 500 messages, batch 10 vs 50: uniqueness 79.4% vs 87.0%, hapax 86.8% vs
    89.9% — marginally *better*, not worse, and the apparent collapse in cross-call
    vocabulary overlap (0.28 vs 1.20 per call pair) is an artefact of vocabulary size per
    call (1.3% vs 1.5% as a share). The D-45 batch-size finding does **not** transfer to
    candidate generation, whose per-call load is ~85 short codes against the deductive
    pass's 650 binary decisions — it was never in the overloaded regime. The one real
    difference: batch 10 emits 29% more codes per message (2.08 vs 1.61).
  - *The 85%-hapax candidate vocabulary is lexically fragmented and can be consolidated by
    normalising word order and stopwords.* **No.** 5,347 → 5,176 distinct codes (**-3%**).
    The fragmentation is **semantic**, not lexical; consolidating it would need embeddings
    or an LLM canonicalisation pass. Side benefit: because normalisation was nearly a
    no-op, the chunked-synthesis arm's difference is attributable to chunking alone.
- **The current method is reproducible.** Re-synthesising from the raw 5,347 codes produced
  17 themes of which **13 map one-to-one onto the frozen 15** — `statsboteval-themes-v1`
  was not an unlucky draw, which matters for what is already published.
- **Coverage audit.** A targeted gap analysis over all 5,347 candidate codes (16 chunks,
  each proposal required to name the codes it covers, so support is counted rather than
  asserted) yielded 12 candidate additions. **The strongest carries 82 code instances =
  1.10%; all twelve together 6.6% — so the frozen 15 cover ~93% of coded content.**
  Rejections were principled, not arbitrary: *Conversational and logistical messages* (58)
  is interaction style, not topic, and is already measured by the deductive categories
  (`greeting_expression`, `politeness_expression`, `english_input`/`german_input`,
  `capability_request`); *T-distribution and t-test concepts* (36) and *Correlation
  specifics* (32) sit at specific-method granularity where the set is deliberately at
  method-family level; *Post-hoc analyses* (28) is explicitly inside theme 9.
- **The privacy floor is what settles it.** A theme's dashboard value is not its corpus
  share but whether its cells survive `floored_count()` at N=3, and cells are published per
  window x status. A 0.4%-support theme is ~24 messages corpus-wide, ~1.6 per cell across
  5 windows x 3 status groups — suppressed essentially everywhere (D-43 already reports 50
  of 300 emergent cells suppressed). **Under a privacy floor each additional low-support
  theme makes the Topics tab emptier, not richer.** Only the top candidate
  (*Psychometrics and measurement*, 82, ~112 merged with *Dimension reduction*) had any
  prospect of publishing outside `all_time`.
- **Decision: no change.** `statsboteval-themes-v1` remains frozen and published as-is; no
  `statsboteval-themes-v2` is minted. D-43's approval is now backed by a substantive review
  rather than a time-constrained one. Also avoided: a Topics-tab comparability break, and
  mixed theme-set provenance (15 from the D-33 generate→synthesize method plus N from a
  coverage audit) that the thesis would have had to explain.
- **Consequence for D-45.** Candidate regeneration is **not** a prerequisite for the v2
  adoption; the two are independent. v2 re-runs `assign-themes` against the unchanged
  frozen set, exactly as its plan already specifies.
- **Revisit when** new data plausibly shifts the distribution — a new semester's corpus, per
  D-38's per-semester question — or if *Psychometrics and measurement* grows enough to clear
  the floor. The gap analysis is cheap to re-run (~16 calls, minutes) and its script is the
  reusable artefact.

## D-48 — 2026-07-29: Dashboard header speaks educator vocabulary; the date range follows the window filter

- **Why.** The header line was written in pipeline vocabulary and was **document-scoped**
  (`Data through 2026-07-26 (2026-W30), from week 2025-W09`) while the window picker two
  inches to its right is **window-scoped**. Selecting "Summer semester 2026" therefore drew
  charts ending 28 Jun 26 underneath a line claiming data through 26 Jul 26. ISO week ids
  and RFC-3339 timestamps are pipeline identifiers; the audience for this page is educators.
- **New copy.** Eyebrow `StatsBotEval · University of Vienna` (was `University of Vienna ·
  StatsBot`); `<h1>` `Educator Dashboard`; subtitle `Based on student–GenAI interactions
  data from StatsBot (between 02 Mar 26 – 28 Jun 26)`; footer `generated 28 Jul 2026` (was
  the raw `2026-07-28T19:53:07.135948Z`). Year width differs on purpose: `YY` in the inline
  range, `YYYY` for the standalone footer date.
- **Range dates come from `coverage`, not from `start_date`/`end_date`.** Semester windows
  publish nominal boundaries (Mar 1 – Jun 30 / Oct 1 – Jan 31, `windows.py:40–44`), but
  `all_time` and `trailing_4` publish **no dates at all**, and nominal dates would *lie for
  an in-progress semester* — Winter 2026/27 opened in November would advertise "through
  31 Jan 27", months before that data exists. `coverage` is the one date source every window
  kind has, and `build_windows` has already clipped it to `[first_week, data_through_week]`,
  so a window's end date can never run past the data. It is also the range that matches what
  is actually plotted, since every series is week-bucketed.
- **Week→date math is dashboard-side, and this partly supersedes an aggregates-contract
  stance.** `docs/aggregates-contract.md` justified `data_through_date` as existing "for
  display without ISO-week math in TS". A window-scoped range cannot be served that way
  without new contract fields, a schema bump, a full manual operator run and a republish —
  disproportionate for a copy change, and it would couple two deploys. So `isoWeekMonday`
  now lives in `dashboard/src/lib/format.ts`, in UTC throughout, mirroring `week_monday` in
  `contract.py`. The duplication is pinned by a checkable identity on real data:
  `isoWeekSunday(data_through_week)` must equal `data_through_date`, which the Python side
  already validates. Rejected alternative kept on record: publish `from_date`/`through_date`
  on `Coverage` — the right move if a *second* consumer ever needs window dates.
- **`Intl` cannot express the requested format.** Verified across locales: every English
  locale rendering a 3-letter month reorders it month-first (`Sep 29, 25` — en-US, en-CA,
  en), and every day-first English locale spells September `"Sept"` (`29 Sept 25` — en-GB,
  en-IE, en-AU). Day-first + 3-letter month is not an English CLDR pattern, so the month
  table is hardcoded — which also makes output identical across browsers rather than
  dependent on the viewer's ICU data. `formatGeneratedDate` still uses `Intl`, but only via
  `formatToParts` to read calendar fields in `doc.timezone`.
- **`generated_at` is rendered Vienna-local, not UTC.** The document buckets everything
  Vienna-local and `data_through_date` is a Vienna-local Sunday. Since `run-weekly` is a
  manual operator run (often evening), a UTC render would print the wrong day for anything
  after ~22:00 UTC — checked: `2026-01-31T23:30:00Z` → `01 Feb 2026`.
- **The privacy floor moved rather than being deleted.** The request replaced the subtitle
  *and* the `privacy floor N ≥ 3` chip. N=3 is a consent-driven control (D-24), so it was
  relocated into the footer beside the other provenance metadata, tooltip text unchanged and
  still driven by `doc.privacy_floor_n` — never hardcoded, per the field's own contract note.
- **Scope.** Dashboard-only: `Dashboard.tsx` and `format.ts`. No API, pipeline, contract,
  schema or republish. `data_through_date`, `data_through_week` and `first_week` are no
  longer rendered anywhere; the picker still marks unfinished windows via `isInProgress`.

## D-49 — 2026-07-30: Trends tab — pipeline-selected period comparisons, ranked by usefulness rather than significance

- **What shipped.** A sixth dashboard tab answering *"how is usage changing over time?"*
  with at most five pipeline-selected findings per window, drawn from the measures behind
  all five existing tabs. Schema **1.2.0 → 1.3.0**, additive (the regenerated schema is
  +285 / −0 lines), same `v1/` blob prefix — a 1.2.0 reader ignores the section
  (invariant 5) and an old document under the new dashboard renders `SectionPending`, so
  deployment is safe in both directions.
- **The pipeline selects; the dashboard renders.** Invariant 4 decides most of this, but
  the binding reason is that real hypothesis tests need per-student observations, and
  those exist **only locally** (constraint 1). Floored aggregates cannot be tested. The
  relevance tier that drives the ordering is deliberately not published — publishing it
  would invite the client to re-sort.
- **Ranking is usefulness-first; significance is a gate, not an ordering** (owner,
  2026-07-29). The audience is a statistics educator or a StatsBot evaluator, so the tab
  surfaces what could change a teaching or tooling decision, not what has the smallest
  p-value. Findings sort by a pinned relevance tier with effect size only as the
  tie-break *within* a tier. This reversed the original plan's exclusion of method and
  software themes: *which statistical methods students ask about* is the most actionable
  signal this dashboard carries, and excluding it while ranking `Politeness Expression`
  inverted the stated priority. Topics accordingly gets 3 of the 5 slots.
- **Census framing, settled in-house.** These are all StatsBot users, not a sample, so
  the tests are framed as a guard against over-reading noise rather than inference to a
  population. No external sign-off is sought or required for any StatsBotEval decision.
- **Benjamini–Hochberg over one family per window**, chosen for simplicity: per-tab
  families would hold a topic finding and a language finding to different standards in
  the same list. The two-tier evidence marker (`robust` = BH-adjusted p < .05,
  `indicative` = unadjusted only) is the release valve, so a strict family cannot starve
  the tab — it changes how confidently findings are labelled.
- **Pinning discipline, split deliberately.** Relevance tiers were pinned *before* any
  dry run — they are a judgment about pedagogy, and nothing in the data informs them.
  Magnitude thresholds were pinned from **one** recorded dry run against the real corpus
  (2026-07-30, `preview-trends`), per measure family, not iteratively tuned. Families are
  separate because a shares threshold sized for language (40–60%, where 5 pp is ordinary)
  is unreachable for an individual topic theme (2–8%); a single threshold would have
  gated out exactly the tier-1 measures the ranking promotes.
- **`volume_rate` and `people_rate` are separate families**, found by the first dry run:
  a single `rate` family with `min_n = 30` conflated event counts (thousands per semester)
  with people counts (tens), which permanently gated `active-students-per-week` — a
  measure that never has 30 "observations" by construction.
- **Three empty states, not one.** "No earlier period", "nothing was testable"
  (`insufficient_data`) and "tested and flat" are different claims. Roughly a third of
  the year is break weeks and `trailing_4` sits in them for months, so without the
  distinction the tab would assert all summer that a comparison ran and came back flat.
  The calibration run confirmed this empirically: 62 of 69 `trailing_4` candidates fail
  the privacy floor in the July break. Stability is never published as a positive
  finding — absence of evidence through a noise gate is a weaker statement than it looks.
  A window where no candidate is even *defined* (every measure undefined on a side, e.g.
  a current period with no messages) reports `insufficient_data` too, not "flat" — caught
  in review, unreachable on today's corpus, and pinned by a test so the two paths for
  "nothing was testable" cannot diverge.
- **The floor is satisfied by absence here, not by a marker.** Findings publish derived
  floats and have no suppressed state; sub-floor candidates are dropped before
  publication. Legitimate because a rendered "we found a shift but cannot say what"
  carries no information, unlike a suppressed count whose position and neighbours do. A
  publish-time walk asserts no `n_students` anywhere in the outgoing bytes is below the
  floor, and a property test asserts no generated corpus yields a sub-floor finding side.
  Consequence, accepted: a measure falling to exactly zero publishes nothing.
- **No operator review gates a publish.** Titles are template-generated from pinned
  measure names, so no finding text derives from chat content and D-33's review
  discipline does not apply.
- **The delta is not colored by valence.** Almost nothing here has a good direction — a
  rising German share is neither better nor worse — so direction is carried by an arrow
  and a sign rather than by green/red, which would editorialize a measurement.
- **Known limitation, deferred.** Emergent and method themes are independent taxonomies
  over the same messages, so one real shift can occupy two of the three topics slots (the
  calibration run showed exactly this for assumption-checking in 2026S). Not a
  correctness fault — two taxonomies agreeing is corroboration — but it costs slot
  diversity. A per-label-family sub-cap is the fix if it proves annoying in practice.
- **Also deferred:** Cochran–Armitage trend test for trajectories (endpoint test in v1),
  same-elapsed-weeks clipping for in-progress semesters (per-week rates chosen instead),
  and `by_status` trend splits (suppression-heavy at this corpus size).
- **Incidental fix, recorded because it changed published output:** `seed_synthetic` never
  ran language detection, so every synthetic corpus was 100% `undetermined` and the
  dev-fixture Language tab was empty. It now runs the real local heuristic, as the real
  pipeline does before aggregation.

## D-50 — 2026-07-30: Adoption tab answers "who came back" and "which level"; schema 1.4.0

**Context.** A read-through of the Adoption tab (owner + assistant, 2026-07-30) found the
numbers correct but under-specified for the educator reading them: "Messages 986" does not
say a message is one exchange; "New registrations 119" counts accounts created, of which
32 never sent anything; "Active students" silently includes the 46 roster-labeled staff;
and the tab could not distinguish a returning student from a first-time one. Meanwhile
program level had existed in the corpus since D-39 but was wired into **Topics only** — an
inconsistency across tabs rather than a deliberate boundary.

**Decision.** Publish four additions under **schema 1.4.0** (additive minor; 1.3.0 is live)
and relabel the tab.

- **`usage_context.by_status`** — active students and messages per program level, reusing
  D-39's usage-time resolution. §13's "cohort-wide only" is thereby *partly* reversed for
  Adoption, as §13 itself anticipated ("would arrive as additive dimensions inside
  sections"). Per-course segmentation stays out — `students.lv` does not exist in prod.
- **`new_users` / `returning_users`** — the retention pair, partitioning `active_students`.
- **`new_registrations_active`** — of the window's signups, those who also wrote in it.
  `new_registrations` keeps its name (renaming a published field is a major break) and the
  tab renders the pair as "New signups: N signed up / M sent at least 1 msg".
- **`user_classes.frequent`** — Bergmann's fourth flag, published as a **sub-count of
  monthly**, not a fourth class.

**Why each of those is a pipeline change and not copy.** Invariant 4: `totals` feeds the
KPI tiles and is never client-summed. A dashboard deriving "returning" as
`active − new` would be subtracting two floored cells with no knowledge of how many
students back the difference — the floor tests *distinct contributing students*, so a
derived cell can bypass it. Three of the seven requested items (the message caption, the
class rules in the note, the "Bergmann et al. (2026)" wording) genuinely were copy and are
copy.

**`frequent` is a subset, and finding that out changed the design.** The plan initially had
it as an exclusive fourth class checked before monthly. Fetching the actual OSF script
(`30_Analysis Step 3 - Table K1 & subgroup analysis.R`, verified 2026-07-30) showed the
typology is **five independent indicator flags**, not an ordered if-else:

```r
one_time_user   <- ifelse(all(span_days < 3) & all(timedif <= 24), 1, 0)
frequent_user   <- ifelse(all(diffs < 14) & span_days > 30, 1, 0)
occasional_user <- ifelse(all(diffs < 30) & span_days >= 30, 1, 0)   # the paper's "monthly"
sporadic_user   <- ifelse(all(one_time_user==0) & all(occasional_user==0), 1, 0)
```

`all(diffs < 14) & span > 30` implies `all(diffs < 30) & span >= 30`, so every frequent user
is also an occasional one. Making it exclusive would have quietly redefined our `monthly`
away from their `occasional_user` the first time a frequent user existed. n = 0 in their
data and in all four of our windows, so no published number moves — the failure would have
been invisible until it mattered. `one_time` / `monthly` / `sporadic` do partition and still
sum to `active_students`; `frequent` is rendered dimmed and last, labeled "frequent (of
monthly)".

**The retention baseline reads behind `axis_start`.** `first_seen` is built from every
corpus message, including the 2024/25 pilot months that no chart shows, because a student
who wrote in November 2024 is not a new user in 2025S. Cost: with the alternative
(axis-scoped) baseline, 2025S would read 190 new / 0 returning; with this one it reads
150/38. For `all_time`, "returning" necessarily means "was active before 2025-03-01" — the
55-student pilot cohort — which `retention_definition` states.

**Signup activation is window-scoped on both sides.** "Sent at least 1 msg" counts messages
inside the same window, not ever. The "ever" variant differs by only ~3 students per
semester but would make a *published historical window change value on republish* — an
unwanted property for a thesis artifact.

**The retention pair needs complementary suppression — found in review, not in design.**
`new + returning = active_students` with all three published is the one shape where
per-cell flooring is not enough: rendering the `trailing_4` window showed "Active users 4 /
3 new / — returning", i.e. the withheld cell recoverable by subtraction. Fixed in
`aggregate.py`: if either side is sub-floor, **neither** is published. A measured zero is
`ok(0)` and never triggers it (invariant 2). The dev-fixture generator carries the same rule
so the fixture cannot show a shape the pipeline cannot emit.

**Open, larger than this decision: differencing exposure elsewhere.** The same subtraction
argument applies wherever a published total and its published parts leave exactly one part
suppressed — `topics.by_status` message counts against the all-students group (live since
1.1.0 / D-39), and `usage_context.by_status` messages, which sum to `totals.messages`.
Deliberately **not** changed here: it predates this decision, touches Topics' floor
reasoning (D-24, D-47), and warrants its own review rather than a side effect of an
Adoption relabel. Flagged to the owner 2026-07-30; `open-questions.md` if it is not taken up
promptly.

**Accepted overlap.** Program level resolves per session, so a BA→MA transitioner active on
both sides of their semester boundary is counted under both levels: 6 students all-time,
zero in any semester window. The owner accepted the duplication over a tie-break rule
(2026-07-30); `status_multi` states it, and messages still partition exactly.

**"Active students" → "Active users".** The tile includes the 46 roster-labeled staff
(faculty pre/postdocs — Bergmann's "Other"), which the new program-level table now makes
visible. Renaming was chosen over filtering: they are real users of the tool, and Bergmann
kept them as a third category.

**Consequences.**
- Status resolution moved out of the topics block into `read_corpus_view`, so Adoption's
  split no longer depends on whether Phase B labels exist. Synthetic roster seeding moved
  out of `seed_synthetic_labels` into `seed_synthetic` for the same reason.
- A re-aggregate + republish is required for any of this to appear; the numbers themselves
  did not change, only what is published about them.
- Bergmann replication strengthened incidentally: our 2025S window reproduces their
  63 bachelor students exactly, and 111/12/67 user classes against their published
  12 monthly / 67 sporadic / 56.6 % one-time.
- Still deferred: their `one_time_project_user` flag (subset of sporadic, 77 all-time),
  sessions-per-student and weeks-active distributions, and the registration→first-use lag
  (median 0 days — it would only confirm there is no onboarding friction).

## D-51 — 2026-07-30: `go-live` skill; production publish script; D-50 live on schema 1.4.0

**Publish record.** The D-50 Adoption work went live the same day: blob
`v1/aggregates_2026-W30_20260730T114248Z.json` (+ `latest.json`), schema 1.4.0,
`data_provenance: "production"`, axis 2025-W09 → 2026-W30, floor N=3, labels
`statsboteval-v2` / `lang-heuristic-v1`. Mode: **re-aggregate only**
(`--skip-extract --skip-classify`) — the presentation change moved no numbers, and mixing a
data refresh into it would have meant reviewing two things at once. The corpus extract
watermark therefore stays at 2026-07-14; the next refresh run picks that up. The bundle was
redeployed in the same session, which a schema bump requires: an older bundle ignores new
fields silently, which reads as "my change didn't deploy".

**Two gaps this exposed, both closed.**

1. **There was no production publish script.** `infra/scripts/` had
   `03_publish_synthetic.sh` and nothing for real data, so every real publish since D-37 has
   been an ad-hoc `AZURE_STORAGE_CONNECTION_STRING=$(az …) run-weekly --upload` typed from
   memory. Added `04_publish_production.sh`, same credential posture (D-28: connection
   string fetched ad hoc, never written to disk), plus two guards the ad-hoc form lacked: it
   **refuses a document whose `data_provenance` is not `production`**, and it curls the live
   URL back afterwards.
2. **`run-weekly --upload` cannot publish the document you reviewed.** It re-aggregates, so
   the uploaded bytes are a second, freshly computed document — normally identical, but not
   provably so (a run crossing an ISO-week boundary changes the axis). The script's
   `--from FILE` mode loads a reviewed document, re-runs the publish guard on those exact
   bytes, and uploads them. The D-37 review gate now means what it says.

**The `go-live` skill** (`.claude/skills/go-live/SKILL.md`) is the first skill in this repo.
It encodes the operator knowledge that was previously only in `infra/README.md` and one
person's head: the data/code split and why a schema bump needs both; the F1
`QuotaExceeded` state that no amount of redeploying fixes; the 5-minute API blob cache, so a
stale read is not diagnosed too early; that `NEXT_PUBLIC_DATA_SOURCE=fixture` inlines the
synthetic fixture at *build* time and must never be set for a deploy build; and that the
dashboard's lockfile is pnpm's.

**Extract and classify are opt-in, never implied** (owner, 2026-07-30). The skill must ask
which `run-weekly` mode to use and fall back to `--skip-extract --skip-classify` when the
operator does not choose, stating in the question that the default publishes the corpus as it
stands and pulls in no newer StatsBot activity. Grounds: the two opt-in modes each carry a
precondition the operator may not have met (VPN to the production DB) or a real cost
(per-message Azure OpenAI), so neither may happen by accident — and silence must not read as
"refresh everything", which is discovered only afterwards, from the numbers.

**Incidental fix:** `scripts/e2e_local.sh` advertised
`next dev` + `NEXT_PUBLIC_API_BASE` for eyeballing the page locally. That cannot work in a
browser — the API sets no CORS headers, because same-origin (API serves the built bundle,
D-26) is the only shape it ships in. `curl` against the API works, which is how the stale
recipe survived. Corrected to the build-and-serve recipe, which was verified end to end.

## D-52 — 2026-07-30: Trailing window anchors on the real extraction watermark, not wall-clock `now`

**The bug.** `read_corpus_view`'s axis boundary (`data_through_week`, and therefore
`trailing_4`/`all_time`/current-semester coverage) was derived from `datetime.now()` at
aggregate time, not from when data was actually last extracted. Reported by owner from the
live dashboard: the "Last 4 weeks" filter showed 29 Jun – 26 Jul, but the corpus's last real
message is 2026-07-14. Any aggregate run without a fresh extract immediately beforehand —
today's Adoption-tab iteration, `erase-student` — silently advanced the axis to whatever week
preceded wall-clock `now`, publishing the intervening weeks as `ok(0)` "measured zero" cells
that were never actually measured (invariant 2's reasoning assumes extraction just ran; that
assumption held for `run-weekly` alone).

**First attempt rejected by the test suite, which is exactly what it's for.** Capping
`through` at `min(now-derived week, last message's week)` looked like the fix, but it breaks
the legitimate case invariant 2 exists for: `test_hand_computed_document` extracts a corpus
that really is empty in its trailing week (extraction covered it, found nothing), and that
week must still publish as `ok(0)`. From message rows alone, "extraction covered this week and
found zero" and "extraction never reached this week" are indistinguishable — `now` was the
only signal telling them apart, and only `run-weekly` (extract immediately followed by
aggregate) earns the right to use wall-clock `now` for that.

**The real fix:** persist a `last_extracted_at` watermark in corpus `meta`, written by
`extract_new_rows` even on a quiet run (a quiet run is what proves the week was actually
checked). `read_corpus_view` now anchors the axis on that watermark, falling back to the
passed `now` only when a corpus has never been through a real extract (every synthetic
fixture and test corpus). `generated_at` (the publish instant) is untouched — only the
data-boundary calculation moved. `extract_new_rows` gained an optional `now` parameter so
`run-weekly` can pass one shared timestamp into both the extraction watermark and
`build_aggregates`.

**Renamed** the `trailing_4` window's label from "Last 4 weeks" to "Last Avl. 4 weeks" (owner)
— it tracks the last 4 weeks *for which data is available*, not the last 4 calendar weeks,
and the old label read as a promise the axis didn't keep whenever extraction lagged.

**Publish record.** Republished the corpus unchanged: blob
`v1/aggregates_2026-W30_20260730T135726Z.json` (+ `latest.json`), schema 1.4.0,
`data_provenance: "production"`, axis 2025-W09 → 2026-W30, floor N=3. Mode: **re-aggregate
only** (`--skip-extract --skip-classify`) — this fix moves no numbers today, since the real
corpus has no watermark yet (this run is what will eventually get one) and so still falls
back to `now`. Diffed the reviewed document against the prior publish before uploading:
the only field that changed anywhere in the document was `trailing_4.label`. No code deploy —
the label is entirely data-driven (`WindowPicker.tsx` renders whatever `label` the API
returns), so no dashboard/API bundle needed rebuilding.

Filed as an idea-level follow-up (issue #3): once a real extraction records the first
watermark, revisit whether extraction lag should be surfaced more visibly in the UI, rather
than only silently capping the axis.

## D-53 — 2026-07-30: Engagement tab measures students, not just sessions; schema 1.5.0

**Context.** A read-through of the Engagement tab (owner + assistant, 2026-07-30) found it
answering only half its own question. Every card binned *sessions* — messages per session,
session duration, reply length — so the tab could say how a conversation went but not how
much any student used StatsBot, or whether they ever came back. The three obvious
per-student distributions had already been flagged as deferred in D-50's consequences.
Two smaller problems came up in the same pass: "IQR 1–3" is methods vocabulary on a page
written for educators reading as administrators, and the tab said *session* while its own
footnote and the whole Trends tab said *conversation*.

**Decision.** Publish a new **`per_student`** section under **schema 1.5.0** (additive minor;
1.4.0 is live), withdraw the `tokens` section, and rebuild the tab around five cards.

- **`sessions_per_student` / `weeks_active_per_student` / `messages_per_student`** — the
  same `Histogram` primitive as `sessions`, but one observation per student. Bin edges reuse
  the session ruler (1 · 2–3 · 4–7 · 8+) for the first two; messages per student needs a
  wider one (1–2 · 3–5 · 6–10 · 11–25 · 26+) because a student's total spans an order of
  magnitude more than a session's.
- **`tokens` removed.** Completion tokens measure the model's verbosity, not the student's
  engagement — a tall bar there reads as "deep engagement" and means "GPT-4o was wordy".
- **Card order** (owner set the first two, the rest by weight): conversations per student ·
  conversation length · weeks active per student · messages per student · messages per
  conversation. The Bergmann-comparable turn count goes last: it is the measure most
  inflated by the `chat_fragmentation` caveat, and it is kept for comparability (their
  1.8/2.5) rather than for what it tells an educator.
- **Vocabulary unified on *conversation*** (D-08's unit) in every card title; field names
  keep `session`.
- **"IQR p25–p75" renders as "middle 50%"**, with the term on hover so a number here can
  still be matched to the thesis text. Display-only: `p25`/`p75` are unchanged in the
  document.

**Why these three had to be published rather than derived.** Invariant 4. An educator (or a
dashboard) dividing `totals.messages` by `totals.active_students` gets a mean and nothing
else — and on this data the mean and the median disagree sharply: 2026S is mean 7.5 against
median 5, because a long tail of heavy users pulls it. The skew *is* the finding, and no
arithmetic on published totals recovers it.

**What the real corpus says** (2026S, 132 active students, verified against the corpus
2026-07-30): conversations per student 52 · 42 · 27 · 11 with a maximum of 21 and median 2;
weeks active 66 · 55 · 11 · 0, i.e. **half the cohort wrote in exactly one week**; messages
per student 35 · 33 · 30 · 31 · 3, median 5, mean 7.5. The one-week half is what the tab
now says out loud.

**"Tried it" vs "adopted it" is stated, not left to the reader.** The weeks-active card
draws its single-week bin in a lighter tint of the accent (never gray — gray is
suppression), and leads with the sentence "66 of 132 students (50%) wrote in only one week".
That sentence is one published cell divided by another, which is the display math invariant 4
allows. It deliberately never states the complement: "students who came back" would be
`n_total` minus the bins, and a subtraction across bins is exactly how a suppressed bin's
value gets recovered. Both the sentence and the note are suppressed-safe — in a window where
the single-week bin falls under the floor, neither renders.

**Weeks, not days.** Days-active separates the middle of the distribution better (2026S:
55 · 53 · 22 · 2 against 66 · 55 · 11 · 0) but the ISO week is the unit the whole document
is built in (invariant 3), and "came back in three different weeks" is the adoption
sentence an educator wants. Days remain additive if the finer resolution is ever needed.

**Accepted: the differencing residual, declined secondary suppression.** These bins
partition the students that `n_total` counts, so `n_total` minus the published bins recovers
what the suppressed ones hold — exactly, when only one bin is suppressed, and there the
recovered number is a *student count*, the very quantity the floor protects. (Live example
at the time of writing: `trailing_4` weeks-active, 24 students, 23 in the single-week bin.)
The standard remedy is secondary suppression — never leave exactly one suppressed cell under
a published total. The owner declined it as over-engineering for a cohort-wide teaching
dashboard: the leak is bounded at 1–2 students, the floor stays per-cell here as everywhere
else, and the cost (a nearly empty chart in every short window) is real. Pinned by
`test_per_student_bins_floor_on_their_own_count` so the behaviour is deliberate rather than
accidental. This joins the differencing exposure D-50 left open for `by_status`.

**Removing a published section is treated as a minor bump.** §10 forbids removals within a
major version; `tokens` is withdrawn anyway, and §10 now carries the one narrow exception
that licenses it: an *optional section no reader renders* may go, because invariant 5 already
required every reader to tolerate its absence, and archived documents that still carry it
keep validating (readers ignore unknown fields — the exported schema sets no
`additionalProperties: false`, checked before deciding). Removing a *field from a section
that stays* is still a major break. `completion_tokens` remains in the corpus, so the view
can return additively.

**Consequences.**
- `_Message` no longer carries `completion_tokens`; `read_corpus_view` stopped selecting it.
  Extraction still stores it — reinstating reply length is aggregation-only work.
- Requires a re-aggregate + republish **and** a bundle redeploy: a schema bump needs both, or
  the deployed dashboard silently ignores the new section (D-51).
- Still deferred: Bergmann's `one_time_project_user` flag, days-active, and a Trends
  candidate for the per-student measures (the pool still compares only session medians).

**Publish record (D-53).** Went live the same day: blob
`v1/aggregates_2026-W30_20260730T151834Z.json` (+ `latest.json`), schema **1.5.0**,
`data_provenance: "production"`, axis 2025-W09 → 2026-W30, floor N=3, labels
`statsboteval-v2` / `lang-heuristic-v1`. Mode: **re-aggregate only**
(`--skip-extract --skip-classify`) — the corpus watermark stays at 2026-07-14, and mixing a
refresh into a schema change would have meant reviewing new numbers and a new tab at once.
Reviewed before uploading by diffing every `usage_context.totals` against the previous
publish: identical in all five windows, which is the claim this change makes about itself.
Bundle redeployed in the same session, as a schema bump requires (D-51): between the blob
upload and the deploy, the live site served 1.5.0 data to a 1.4.0 bundle, which renders the
withdrawn `tokens` card as "not in this data release yet" — harmless for the few minutes it
lasted, but it is why the two halves belong in one sitting.

`04_publish_production.sh` threw a `JSONDecodeError` in its own verify step: its second
`curl -sf` (the aggregates read, right behind the healthz request that wakes the F1 app from
idle) returned nothing, and the heredoc parsed an empty body. The upload itself had already
succeeded — re-curling immediately returned schema 1.5.0. Cosmetic, but the script would
read better if the verify curl retried once after a cold start instead of failing loudly
about a publish that worked.

## D-54 — 2026-07-30: Timing tab — dayparts replace the hour grid, semester rhythms overlay, week axis reads in months; schema 1.6.0

**Context.** An audit of the Timing tab found four problems: "Messages per week" never said
that one message is one *exchange* (a `history` row holds both `sent` and `received`),
"Active students per week" stated neither its ≥ 1-message rule nor the fact that it double-
counts across weeks, the 168-cell heatmap was being eaten by the privacy floor, and the
x-axis read `W10`, which no educator parses as "early March".

**The heatmap was the right chart at the wrong granularity.** 7 × 24 = 168 cells is too
fine for this corpus, and the stripes read as a privacy feature rather than a design
mistake. Non-empty cells suppressed, per published window: all_time 28/138, 2025S 40/122,
**2025W 52/84 (62%)**, 2026S 45/111.

The first fix considered was to publish the two *margins* (an hour profile and a weekday
profile), which barely suppress at all. **Testing killed it.** The weekday × daypart
interaction is real and is exactly the pedagogically interesting part — observed ÷
expected-under-independence over the published axis gives chi-square 159 on 18 df (critical
28.9), with **Saturday 00–06 at 3.75×**, Sunday evening 1.61×, against Friday evening 0.54
and Monday 0.69, and Wednesday small hours 0.28. Sunday's *daily total* is unremarkable
next to Friday's; the entire story is *when* on Sunday. Margins would have erased it.

So the grid stays and its hour axis coarsens to the dayparts: 7 × 4 = 28 cells, suppressing
2/28 all-time and 3/21 in 2025W. What is lost is the fine hour peak (11:00) becoming
"morning". Accepted.

**Four equal six-hour blocks, not six uneven ones — the owner's call, and it caught a real
defect.** The drafted registry used 2–8 hour blocks (06–09, 09–12, 12–14, 14–18, 18–22,
22–06). Bar length reads as intensity, so unequal bins invert the finding: that scheme puts
09–12 at 1,010 messages against 14–18 at 1,560, which says "afternoons are far busier",
while the per-hour rates are 337 and 390 — and the 2-hour midday block, *the shortest bar on
the chart*, is the densest period of the day at 408/h. Equal widths make the bars comparable
with no per-hour normalization. They also won on every other axis measured: least
suppression of any scheme tried (7 × 6 equal, 7 × 6 uneven, 7 × 8 all worse), a sharper
interaction, and no block wrapping midnight — which deleted a validator, a footnote clause
and a test case, because 00–06 starts the day instead of continuing the previous one.

**The dayparts registry ships in the document**, beside `windows` and `footnotes` (§6.3).
Same reason footnote texts do: a definition is versioned with the numbers it governs, and
the dashboard holds no daypart definitions of its own — labels and boundaries both come
from the blob. `_daypart_of` is a scan rather than `hour // 6`: the division is only correct
while every block is six hours wide, and that is a display property of today's registry,
not a law.

**Semester overlay renders under All-time only.** Re-indexing each semester to teaching week
answers "does the end-of-term surge repeat, and when?" — 2025S ramps to a week-17 peak of
218 messages, 2026S peaks at week 14 with 167. Nothing else on the dashboard asks that;
Trends compares *aggregates* between periods, not *shapes within* them. The chart cannot
honour the window picker, so rather than sit there ignoring a filter every neighbouring card
obeys, it renders only under `all_time` and is absent otherwise — the picker's meaning stays
exact. Deliberately not a `WindowGap`: that component says "not available for this window",
which would frame a design decision as missing data.

`semester_week` indexes the window's **full** Thursday-rule membership, not the covered
subset — this is the load-bearing line. Indexing on coverage would slide any semester whose
opening weeks are off-axis one week left and silently misalign every comparison the overlay
exists to make. Pinned by `test_semester_profile_indexes_full_membership_not_coverage`.
Both `messages` and `active_students` are published (cohorts differ in size — 2025S 165
active students vs 2026S 117 — so the latter is the size-robust read); the dashboard plots
messages, and a toggle is now a dashboard change rather than another schema bump.

**Week axis: month anchors, with Monday dates below 8 points.** `MMM-W#` was rejected on
measurement: **9 of the 24 months in 2025–26 hold five ISO weeks** (April 2026 and May 2025
among them, both on screen), the Monday and Thursday rules disagree on boundary weeks
(2026-W14 is `Mar-W5` or `Apr-W1`), `Mar-W1` repeats unqualified across years on the
74-week all_time axis, and going from 3 to 6 characters makes recharts drop *more* ticks
than today. The hierarchical axis — coarse unit named once at its boundary, fine unit
positional — is what every serious time-series axis does. Thursday rule for month ownership,
matching `windows.py:_semester_of`; the year rides on January and on the first tick, which
is what disambiguates the two `Mar`s. Short windows fall back to `02 Mar` on every tick
because a 4-week window need not contain a month boundary, and an axis with no labels is
worse than one with four. Tooltip and data table gained the exact range
(`W23 · 01–07 Jun 2026`), so precision moved rather than disappeared.

**Consequences.**
- `activity_heatmap` is still published and no longer rendered (~840 unread cells across
  five windows). It is a required field of a section that stays, and §10 forbids removing
  that within a major version — the 1.5.0 exception covers whole optional sections only.
  Also the rollback path.
- Requires a re-aggregate **and** a bundle redeploy in the same sitting (D-51).
- `TrendChart` now sets `interval={0}` / `minTickGap={0}`: the formatter already decides
  which weeks carry a label, and letting recharts thin them again would drop month anchors
  at random.
- Deferred, not rejected: **intra-session turnaround** (median 3.0 min, IQR 1.4–8.3, stable
  across both semesters — students read and re-ask in about three minutes, which is lookup
  rather than study). It is a session-depth measure and belongs beside Engagement's duration
  histogram. Also rejected: return latency (re-measures `user_classes`/`weeks_active`) and
  signup→first-message, which is degenerate — **364 of 443 students wrote within an hour of
  registering**, so Adoption's "signed up" and "sent at least 1 msg" tiles are near-identical
  by construction rather than by onboarding success.

**Publish record (D-54).** Went live the same day: blob
`v1/aggregates_2026-W30_20260730T213152Z.json` (+ `latest.json`), schema **1.6.0**,
`data_provenance: "production"`, axis 2025-W09 → 2026-W30, floor N=3, labels
`statsboteval-v2` / `lang-heuristic-v1`, all-time 379 active users / 3,528 messages. Mode:
**re-aggregate only** (`--skip-extract --skip-classify`) — the corpus watermark stays at
2026-07-14, because a schema-and-presentation change must not move a number and mixing a
refresh in would mean reviewing new numbers and a redesigned tab at once (the D-53 lesson).

The review gate was that claim, checked mechanically: every pre-existing section
(`usage_context`, `sessions`, `per_student`, `language`, `topics`, `trends`),
`temporal_usage.weekly`, and `activity_heatmap` in all five windows came back
**byte-identical** to the previous publish. Only the three new 1.6.0 blocks differ.
Bundle redeployed in the same sitting as a schema bump requires (D-51), and the deployed
chunk was verified to carry the new card titles rather than trusting the deploy's own
success message.

`04_publish_production.sh` threw the same cosmetic `JSONDecodeError` in its verify step
that D-53 recorded — the aggregates curl right behind the healthz wake-up returns an empty
body on a cold start, and the heredoc parses it. The upload had already succeeded; a
re-curl five seconds later returned 1.6.0. **Second occurrence, so it is systematic rather
than bad luck**: the verify curl should retry once after a cold start instead of failing
loudly about a publish that worked.

**One number in this ADR was corrected before the publish.** The exploratory figures were
measured with a hand-picked `axis_start` of 2025-02-24; `run-weekly` defaults to
**2025-03-01**, which excludes four days of week 09 — 3,528 published messages, not 3,552.
Every table in this entry and in the plan now quotes the built document.

## D-55 — 2026-07-31: Program level becomes a global filter; enrolled-cohort reach; Trends hidden; schema 1.7.0

Program level had been in the corpus since D-39 and wired into **Topics** (1.1.0) plus a
two-measure Adoption card (1.4.0). It was reachable only from a control *inside* the
Topics panel, one level at a time, so four of six tabs could not answer "and what about
the bachelors?" at all. Separately, every count on the page was an absolute with no
denominator: "66 active bachelor students" is unreadable without knowing whether that is
66 out of 100 or out of 2,000.

**Decided (owner, this session):**

- **The filter is global**, in the header bar beside the window picker, under two binding
  conditions: the header sentence names the active level, and every tab either honours the
  filter or says in words why its scope differs. Chosen over per-tab independent state
  after weighing both: per-tab granularity would leave the dashboard with no single
  "current view" to screenshot or link, and would silently falsify the cross-tab claims
  the copy already makes (Timing points at Adoption's Active users; Language divides by
  Adoption's message total). The comparison need that motivated per-tab state is served by
  faceting instead — see the level cards below. This follows the analytics-dashboard
  convention that scope controls are global, persistent and always visible, with view-local
  controls reserved for what only makes sense in that view.
- **All four levels** (bachelor, master, staff, unknown-when-present) plus *All users*
  last. **Bachelor is first and the default on the live public dashboard**, deliberately:
  the bachelor cohort is the primary audience. Because the default is a subset, naming it
  in the header is not decoration — it is what stops a reader who never touches the control
  from taking a subset for the whole.
- **A "By program level" card on every tab, under *All users* only.** Adoption compares
  counts and shares; Engagement compares medians and the tried-once share; Timing and
  Language compare within-level profiles; Topics gets an emergent-themes × levels matrix —
  the one comparison a filter-flip genuinely cannot substitute for, because fifteen themes
  across four levels is past what anyone holds across two clicks.
- **Three percentages, each naming its denominator in the column header.** Share of window
  (composition), within-level share (profile, so groups of very different size stay
  comparable), and reach (actives ÷ enrolled). Conflating them is the main failure mode;
  reach is a *student* measure and therefore never appears on a message-level card.
- **Adoption's "New registrations per week" chart is removed** (owner): a registration does
  not imply a message and the chart could not say so. The paired *New signups* tile stays —
  it shows "signed up" beside "sent at least 1 msg", which is the honest form of the same
  fact. Consequence: since a signup has no session, the D-39 usage-time rule cannot resolve
  its level, so that tile renders under *All users* only rather than showing an unscoped
  number under a level filter. No extension of the D-39 rule to `registered_at` was needed.
- **Trends is hidden, not deleted** — off the tab strip, still reachable at `?tab=trends`
  via a `hidden` flag on the tab registry. Its findings are pipeline-selected cohort-wide,
  so it renders under *All users* only.
- **Secondary suppression is deferred** (owner, explicitly). Messages partition exactly
  across levels and the window total is published, so wherever one level falls sub-floor
  while the others clear it, `bachelor = total − master − staff` recovers the suppressed
  cell. This is D-50's complementary-suppression shape generalised to a three-way
  partition. It is **latent, not live** — no window in the current corpus has a sub-floor
  status group — but expanding `by_status` across five sections multiplies the surface.
  The fix is standard practice (primary + secondary suppression: suppress the smallest
  published group in the partition too). Revisit when a publish first produces a sub-floor
  level group; `test_level_messages_sum_to_the_window_total` documents the arithmetic.

**Enrolled-cohort denominators.** Derived locally from the SSC-Psych roster Excels
(counts only; no identifier left the password-protected medium, and the lists stay outside
the repo per D-39 custody):

| window | BA enrolled | MA enrolled | BA reach | MA reach |
|---|---:|---:|---:|---:|
| 2025S | 2,011 | 1,469 | 63 → 3.1% | 112 → 7.6% |
| 2025W | 2,196 | 1,444 | 16 → 0.7% | 64 → 4.4% |
| 2026S | 2,012 | 1,455 | 66 → 3.3% | 58 → 4.0% |

The two combined snapshots (`nov_2025`, `mar_2026`) carry no program column; each uid is
typed against the union of the typed lists and, for a uid in both a BA and an MA list, by
**the same usage-time rule `resolve_status` applies in the pipeline**. Using a different
rule would put numerator and denominator on different definitions of "master". Untyped
residual 1.6%, excluded from both levels. Three independently-produced snapshots typed
through an independently-built union land within a few percent across 18 months, and the
pipeline's own numerators reproduce the reach table exactly — the cross-check that says
the method holds. The 2025W bachelor figure is a real finding, not noise: bachelors only
got access 2025-05-16 and statistics is a summer-semester subject.

Stored as **`pipeline/cohort_totals.json`, committed** — a handful of aggregate
institutional headcounts, needing no pepper and no corpus lock, diffable in the go-live
review gate. Chosen over a git-ignored CSV plus an import command and a corpus table.
`docs/ethics/data-handling.md` records the boundary: aggregate cohort sizes are
repo-eligible, the lists they come from are not. Published as a **top-level `enrollment`
block, outside `sections`** — it is not a measurement, never passes `floored_count`
because there is nothing to floor, and dressing an institutional headcount as a CountCell
would invite exactly that misreading. **Semester windows only**: all_time spans three
semesters of cohort turnover and trailing_4 is a rolling 4-week slice.

Both notes ride along wherever an enrolled total appears: provenance ("Enrolled totals come
from SSC-Psych records") and scope — *the totals include all enrolled bachelor/master
students, whereas only the first-year students take the statistics course; data for how
many first-year students take it across instructors is not available* (owner wording).
The second is load-bearing: an educator reading "3.3% of enrolled bachelor students"
against their own lecture hall would otherwise conclude the tool failed.

**Also in this bump — the summary-statistics `n` fix.** `StatCallout` printed
`n = 132 students · 414 sessions · median 2 · …` on session-level cards, where the median
is over **414 conversations** and the 132 is the floor's contributing-student count. A
reader binds the first number to *n*; in a thesis table that is an error. `n` now follows
the unit of observation (`n = 414 conversations, from 132 students`), the median names its
measured quantity, and the quantile definition (`quantile_type2`, R type 2 — why *Weeks
active* reads "median 1.5" on integer data) is stated on hover.

**Schema 1.7.0** (additive; a 1.6.0 document still validates and 1.6.0 readers ignore the
new fields): `by_status` on temporal_usage / sessions / per_student / language per-window
entries, `weekly_by_status` on temporal_usage and language, a widened
`usage_context.by_status` (sessions, new/returning, user_classes), and the `enrollment`
block. `activity_heatmap` is deliberately **not** split — unrendered since D-54 and 44 KB
per copy. Key validation moved to a single root-level walk (`_check_status_keys`) rather
than six copies of the validator `TopicsWindowEntry` has carried since 1.1.0.

Verified before publish: every cohort-wide number in the rebuilt production document is
**byte-identical** to the last published one, so the aggregation refactor changed shapes
and nothing else. Document grows 669 KB → 1.17 MB raw, **28 KB → 43 KB gzipped**.
Suppression under the split, measured on the real corpus at N = 3: bachelor and master hold
up in the windows that matter (2026S bachelor 5/28 daypart cells, 1/27 histogram cells,
0/5 summaries); staff degrades but stays legible; `trailing_4` has no bachelor activity at
all, which is why a `LevelGap` empty state ships with this change rather than after it.

**Post-review corrections (same day, before publish).** A code review of the working tree
found ten issues; all were fixed before committing. Three are worth recording because they
changed a decision rather than a line:

1. **Absence has two causes and they mean opposite things.** Each tab was asking "does my
   level slice exist?" and reading `undefined` as measured absence. But a section that
   publishes no `by_status` *at all* — a pre-1.7.0 document, which is exactly what was live
   and what a rollback restores — is a section that cannot answer, not one that measured
   nothing. Under the Bachelor default that made Timing, Engagement and Language each
   assert "nobody at this program level sent a message in this period", which is false.
   `sliceByLevel` now returns `{data, scoped}` or `null`: capability-absent falls back to
   the cohort-wide shape **and says so on screen** (`UnscopedNote`), and only a level
   missing from a split that *is* published renders `LevelGap`. Verified against the live
   1.6.0 blob and against the new document's real `trailing_4 × bachelor` gap.
2. **Within-level shares divide by the level's published message total, never by a sum of
   the cells being shown.** Summing breaks twice: one suppressed block makes the sum
   unusable and blanks the whole row, discarding publishable numbers; normalising to the
   surviving blocks instead would make them total 100%, which asserts the suppressed block
   is zero — worse than saying nothing. Dayparts and languages both partition messages
   exactly, so the published total is the honest denominator: published blocks show true
   shares, the row visibly falls short of 100%, and the shortfall is where the suppressed
   block went. This is what the card captions already promised.
3. **The semester overlay now says why it does not follow the filter**, matching the New
   signups tile. D-55's "honour the filter or say in words why your scope differs" was
   stated as binding above and then not met by the one card that most looks broken when it
   silently disappears.

The rest were smaller: `StatCallout` and the engagement data tables leaked the contract's
internal unit ("sessions") onto cards that say "conversation" everywhere else — fixed with
one display map at the render boundary rather than by renaming a published field;
`read_cohort_totals` now raises instead of silently publishing a document with no reach
figures; the level cards pass the footnotes their daggers point at; `?tab=trends` no longer
leaves the tab strip keyboard-unreachable or `aria-labelledby` pointing at a nonexistent
button; and two duplications collapsed (`STATUS_ORDER`/`STATUS_LABELS` now re-export from
`lib/levels.ts`; the cohort-wide temporal weekly block now goes through the same
`temporal_weekly()` helper every level uses — re-aggregation confirmed byte-identical
output).

**Published 2026-07-31.** Both halves: the aggregates blob (re-aggregate only —
`--skip-extract --skip-classify`, so the corpus stands as extracted 2026-07-14, data
through 2026-W30) and the app bundle, which a schema bump requires because an old bundle
ignores new fields silently. Review gate passed on headline totals identical to the
previous publish across all five windows. Live: schema **1.7.0**, provenance production,
`enrollment` covering 2025S/2025W/2026S, `by_status` present in all six sections.
Document 669 KB → 1.17 MB raw (28 → 43 KB gzipped).

`04_publish_production.sh` uploaded successfully and then raised on its own final
verification step — `curl -sf` returned empty on a cold start and the JSON parse failed on
nothing. The upload had already happened, so a reflexive re-run hit the immutable-blob
guard and refused, which is the guard doing exactly its job. Worth a follow-up: that last
curl should tolerate a cold start rather than turn a successful publish into a traceback.

## D-56 — 2026-07-31: Semester slice windows replace `trailing_4`; schema 1.8.0

**Status: live.** Plan:
`docs/plans/2026-07-31-semester-slice-windows.md`. Tracked as issues #8 (windows) and #9
(API compression).

**The problem.** `trailing_4` is anchored on the *axis*, which advances with extraction
whether or not anyone was in class. Measured on the live 1.7.0 document: the window holds
10 messages from 3 students, **all master** — so the default landing state of that filter,
under the default bachelor level (D-55), is a blank page. Language totals are suppressed in
every cell, and D-49's calibration already found 62 of 69 `trailing_4` trend candidates
failing the floor in the July break. D-52 renamed the label to "Last **Avl.** 4 weeks",
which described the problem accurately rather than fixing it.

**The replacement.** Every semester publishes two sub-windows — its last covered week and
its last (up to) four covered weeks — as a new `kind: "semester_slice"` carrying
`parent_window_id`. `TrailingWindow` is removed. Costs nothing in term time: during teaching
weeks the last four *axis* weeks are the last four *semester* weeks, so the windows are
identical to what `trailing_4` shows today; they diverge only across breaks, where the old
definition degraded to noise. Owner chose the per-semester form over anchoring only the
latest semester, so one term's closing weeks can be compared with another's.

Three consequences worth recording:

- **Labels are state-dependent**: `Latest` while a semester is in progress, `Final` once it
  has ended — the same week-set answers "how is it going" for a running term and "how did it
  close" for a finished one. The count in a label is the count the window actually holds
  (`Latest 3 weeks` early in term), because clamping four weeks down to two while still
  saying "4" is the exact failure that produced the "Avl." rename.
- **Window ids become permanently stable.** `?window=2026S.last1` names the same span
  forever once SS 2026 ends. `trailing_4` meant something different at every publish, so no
  shared link to it was ever reproducible — which matters for a thesis figure.
- **Reach extends to slices without touching the contract.** `_check_enrollment` keeps
  demanding semester ids, one institutional headcount per semester; the *reader* follows
  `parent_window_id` to find it. D-55's "no defensible denominator" reasoning applied to
  `all_time` and `trailing_4` because they span or straddle semesters — a slice lies
  entirely inside one, so the denominator is well defined. A `reach_window_scope` footnote
  states that reach in a slice is the share of the term's cohort active *in those weeks*.

**Trends knowingly goes out of sync — the divergence recorded here on purpose (owner).**
The tab is hidden (D-55), so no pairing rule for slices is decided. But `_pair_for`'s final
branch, written for `trailing_4`, computes a baseline from the axis tail (`axis[-8:-4]`);
slices falling into it would be compared against break weeks for months at a time, and
trends findings are published and floor-checked even though nothing renders them. Doing
nothing would therefore put *wrong comparisons into the document*, not merely leave a
feature unbuilt. So slices are **excluded from the trends pass entirely**: from 1.8.0 on,
the windows registry and `sections.trends.per_window` no longer cover the same set of
windows, and selecting a slice under `?tab=trends` renders the existing "no trends rollup is
published for this window" empty state, which is literally true. A test pins the exclusion
so the deferral cannot silently become an axis-tail baseline. **Whoever un-hides Trends must
decide slice pairing first**; the leading candidate is the same slice of the chronologically
previous semester, consistent with how semester windows already pair.

**A schema change can take the site down, and this one nearly did.** Found while
implementing: the API validates every blob it fetches against the schema it *ships with*
(contract §11), so removing `kind: "trailing"` from the window union made the currently
published 1.7.0 document invalid under 1.8.0 — verified against the real blob, which is
rejected at `windows[4]`. Deploying the bundle first would have 500'd until the upload
landed; uploading first 500s under the old API, which cannot parse `semester_slice`. There
was no safe order, and every previous bump had been additive enough that the question never
came up. Fixed by keeping `TrailingWindow` in the union as **deprecated and unemitted**,
and by making `short_label` **optional** on the two pre-1.8.0 kinds. Both are pinned by
`test_a_pre_1_8_0_document_still_validates`; `api/tests/fixtures/aggregates_synthetic.json`
is a 1.0.0 document that has been quietly asserting the same property all along. The
deprecated member comes out once no reachable blob holds one.

**Deploy order for this release is bundle-and-API first, then the blob** — the reverse of
the D-51 habit. Be precise about what the retention buys, because the asymmetry is easy to
misread: it makes the *deploy* safe, since the 1.7.0 document already in the blob keeps
parsing under the new API. It does **not** make a rollback free once the 1.8.0 blob is up —
a rolled-back 1.7.0 API cannot parse `semester_slice`, so reverting the code after
publishing means restoring the previous blob in the same move. Blobs are immutable and
versioned, so the old one is there; it is a step to remember, not a trap.

**Also in this change, isolated for revert:** the aggregates API ships **no compression** —
the live service returns 393 KB whether or not the client sends `Accept-Encoding: gzip`, and
there is no `GZipMiddleware` in `api/app/main.py`. The document gzips to 24.6 KB (6.3%).
The ADRs have been sizing this document by its gzipped figure for a while (D-55 records
"28 → 43 KB gzipped") while the service shipped it uncompressed the whole time. Six extra
windows would grow it 437 KB → ~670 KB, so the middleware lands here — as its own commit
against issue #9, touching only `main.py` and its test, because it is the one part that can
fail in a way local testing will not catch (App Service front-end behaviour).

**Publish record (D-56).** Went live 2026-07-31: blob
`v1/aggregates_2026-W30_20260731T214032Z.json` (+ `latest.json`), schema **1.8.0**,
`data_provenance: "production"`, axis 2025-W09 → 2026-W30, floor N=3, labels
`statsboteval-v2` / `lang-heuristic-v1`, all-time 379 active users / 3,528 messages. Mode:
**re-aggregate only** (`--skip-extract --skip-classify`) — the corpus stands as extracted
2026-07-14, because a schema change must not move a number and mixing a refresh in would
mean reviewing new numbers and a new window set at once (the D-53 lesson).

The review gate was that claim, checked mechanically: all seven sections came back
**byte-identical** to the previous publish across `all_time`, `2025S`, `2025W` and `2026S`.
Only the six new slice windows differ, and `trailing_4` is gone. Their totals:
2025S 72 students/612 msgs (final 4 weeks) and 18/218 (final week); 2025W 31/134 and 5/18;
2026S 54/385 and 22/86.

**Deployed bundle-first, blob-second** — the reverse of the D-51 habit, for the reason
recorded above. That order was also the first real test of the roll-forward fix, and it
held: with the 1.8.0 API live and the 1.7.0 blob still in place, `/api/v1/aggregates`
returned 200 and the page rendered. Under the originally-planned schema (TrailingWindow
deleted, `short_label` required) that same moment would have been a 500.

`GZipMiddleware` (issue #9) went out in the same deploy and is confirmed live:
`content-encoding: gzip`, 393 KB → **24.6 KB** on the wire. The 1.8.0 document is larger
uncompressed (384 → 667 KB), so the net effect on a reader is roughly a 10x reduction
against what was being served this morning.

**Two operational notes.** The API kept serving the previous document for ~7 minutes
after the upload — past its 300 s cache TTL — and an explicit `az webapp restart` was what
cleared it. Worth knowing before diagnosing a future publish as broken: the blob was
correct throughout (verified by downloading `v1/latest.json` directly), the deployed code
was correct throughout (gzip was already answering), and only the served response was
stale. Do not conclude "the upload failed" from a stale read; check the blob first.

**The publish script's final verification curl failed again**, exactly as recorded under
D-55 — `curl -sf` returned an empty body and the JSON parse raised on nothing, after the
upload had already succeeded. Ruled out the new middleware as a cause: that curl sends no
`Accept-Encoding`, so it is served uncompressed. This is the second occurrence of the same
cold-start flake and it should now be fixed rather than noted again (issue #10).

## D-57 — 2026-08-01: One "Recent" group replaces per-semester slice groups; still schema 1.8.0

**Reverses D-56 decisions 2 and 4, one day after they shipped.** Slices are published for
the **anchor semester only** — the one with the latest coverage — their labels lose the
`Latest`/`Final` state-dependence, and the picker returns to its pre-D-56 shape:
`Semesters` / `Recent` / `Everything`.

D-56 decision 2 read: *"slices are published for **every** semester, not only the anchor —
the whole point is comparing one term's closing weeks with another's."* Seen in use, that
comparison is not wanted. What it cost was visible immediately: the picker went from 5
options to 10, three of them repeating the same three words under each of three headings,
and the two lenses an educator actually asks for ("how did the last month go", "what
happened last week") stopped being one glance away. The owner's verdict on 2026-08-01 was
that the earlier flat picker simply read better, which it does.

**What is *not* reversed is the anchoring**, and that is the whole of D-56 worth keeping.
"Previous 4 weeks · SS 2026" still means four *teaching* weeks, chosen inside a semester
rather than off the axis tail. The reason `trailing_4` had to die — an axis-anchored
"recent" advancing into break weeks that held almost nothing — is untouched. D-56 was
right about the anchor and wrong about the fan-out.

**No schema change; still 1.8.0.** Nothing about the document's shape moves:
`SemesterSliceWindow`, `parent_window_id`, `semester_weeks` and `contract._check_windows`
all stand as built. What changes is *which* windows are emitted (data), two label strings
(data), and how the client groups them (display). `aggregates.gen.ts` was not regenerated.

`schema/aggregates.schema.json` does carry a **one-line diff, and it is documentation**:
pydantic exports a model's docstring as the JSON Schema `description`, and
`SemesterSliceWindow`'s docstring had to stop claiming that a slice id "is stable forever
once the semester ends" — true under D-56, false the moment only the anchor is sliced. No
property, `required` entry, type or discriminator changed. §10 governs fields, types and
meanings, so a corrected description is not a schema event and does not bump the version.
Worth knowing generally: **a docstring on a contract model is a published artifact**, and
the export guard is what says so out loud.

Consequently **both deploy orders are safe**, a first for this run of changes: bundle-first
briefly shows six correctly-labelled entries under `Recent`, blob-first briefly shows three
groups holding one item each. Neither is a 500, which is worth contrasting with the
deploy-order problem D-56 had to design around.

The distinction that makes this free: a *union of window kinds* is something a validating
reader cannot be lenient about, but *how many windows are in the registry* was never fixed
by the schema — every new semester already changes it. The registry is data that happens to
live next to the schema.

**Decisions taken (owner, 2026-08-01).**

1. **Anchor-only slicing.** Every semester stays individually selectable, as it always was;
   only the newest is sliced. The anchor follows the *data*, not the calendar — it is the
   last semester the axis reaches, so between a term opening and its first complete week
   being extracted, "recent" still points at the previous term. Pinned by
   `test_the_anchor_follows_the_data_not_the_calendar`, parametrised on the rollover table
   D-56 verified by simulation.
2. **State-free labels**, reversing D-56 decision 4. `Previous N weeks` and `Last available
   week` are true readings whether the term is running or finished, so the `Latest`/`Final`
   branch was buying a distinction the words already carry — and the picker marks the
   semester itself "(in progress)" regardless. The truthful-count rule is kept: three weeks
   in, the label says "Previous 3 weeks".
3. **Older slices are dropped from the document, not merely hidden.** 10 windows → 6;
   **667.0 KB → 461.5 KB** uncompressed, **33.4 KB → 26.7 KB** gzipped, measured on the two
   real documents (the plan's 461.6 was a pre-implementation estimate got by pruning the
   D-56 document, which keeps the longer `Final …` label strings). Windows nobody can
   select still cost review time at every publish.
4. **Sentence case** (`Previous 4 weeks`), matching `All time` and the card headings.

**Accepted regression: slice ids are stable in meaning but no longer in presence.** §6.1
promised *"a link to `?window=2026S.last1` resolves to the same span in every later
publish"*. It still names the same span wherever it appears, but once WS 2026 opens and
becomes the anchor, `2026S.last1` leaves the registry: `findWindow` returns undefined and
the dashboard falls back to its default. Signed off as the price of dropping cross-semester
slice comparison.

**`short_label` stays, unrendered — deliberately, and against the instinct to delete it.**
Nothing reads it once the picker's group headings are fixed and generic. But §10 makes
removing a field from a kind that stays a **major** break, so deleting it would cost a
2.0.0 and a new blob prefix to save sixty bytes. It is kept as the stem `label` is built
from, in the same *published, rendered nowhere* category §6.1 already accepts for
`semester_weeks`. Its declarations on `all_time` and `semester` stay too and simply stop
being emitted — which their `| None = None` tolerates by design. That optionality was added
at D-56 purely to survive a deploy gap; it turned out to be what let a later change delete
data with no schema event at all.

Deleted with the framing that needed them: `optionLabel` and `semesterOf` in
`lib/windows.ts` (the latter already dead — nothing outside the module imported it), the
per-semester `groupedWindows` body, the `running`/`word` branch in `windows.py::_slices`,
and the fixture's `isRunning` ternary.

**Publish record (D-57).** Went live 2026-08-01: blob
`v1/aggregates_2026-W30_20260801T100020Z.json` (+ `latest.json`), schema **1.8.0**,
`data_provenance: "production"`, axis 2025-W09 → 2026-W30, floor N=3, labels
`statsboteval-v2` / `lang-heuristic-v1`, all-time 379 active users / 3,528 messages —
identical to the D-56 publish, as intended. Mode: **re-aggregate only**
(`--skip-extract --skip-classify`); the corpus stands as extracted 2026-07-14, already
after SS 2026 ended, so the anchor and its slice weeks are the ones D-56 published.

The review gate held: all seven sections **byte-identical** for `all_time`, `2025S`,
`2025W`, `2026S`, `2026S.last4` and `2026S.last1`, with `enrollment` and `footnotes`
unchanged. The only differences are the four dropped windows and the two relabelled slices.
Document 667.0 KB → **461.5 KB**, 26.7 KB on the wire.

**Deployed bundle-first, blob-second**, matching D-56 — and the gap was the useful part.
With the 1.8.0 bundle live and the *ten-window* D-56 blob still in place,
`/api/v1/aggregates` returned 200 and the page rendered: the old ids resolved, and the
now-unemitted `short_label` fell back to `label` through the previous build's `optionLabel`.
The D-56 optionality did exactly what its comment said it would, in the one moment that
could have proved it wrong.

**Three operational notes.**

*No stale-read this time.* D-56 recorded the API serving the previous document for ~7
minutes past its 300 s TTL, needing an explicit `az webapp restart`. Here the new document
was live on the first check with no intervention. So the D-56 stall was not a standing
property of the cache — do not build a restart into the routine on the strength of one
occurrence.

*The publish script's final verification curl failed for the third consecutive release*
(D-55, D-56, now D-57): `curl -sf` returns an empty body and the JSON parse raises on
nothing, **after** the upload has already succeeded. The upload was verified correct by
downloading `v1/latest.json` directly and by querying the live API, both of which agreed.
This has now cost three publishes a false alarm and should stop being noted and start being
fixed (issue #10). Note for whoever does: it is not the gzip middleware — that curl sends no
`Accept-Encoding` and is served uncompressed.

*Generated artifacts drift silently where nothing guards them.* `schema/aggregates.schema.json`
has an export guard (`test_schema_export.py`) and it caught the docstring change
immediately. `dashboard/src/lib/aggregates.gen.ts` is generated from that same schema, has
no guard, and is even excluded in `eslint.config.mjs` — so it kept the falsified "stable
forever" sentence until review caught it by reading. A drift guard on `gen:types` output
would close the gap; until then, regenerating it belongs in the checklist for any change
that touches a contract docstring.

## D-58 — 2026-08-01: Adoption's note dissolves into its cells; the tabs lead with Adoption; still schema 1.8.0

**A copy, placement and ordering change, published as data.** Nothing about the document's
*shape* moves — `SCHEMA_VERSION` stays `1.8.0`, `aggregates.gen.ts` is not regenerated,
`schema/aggregates.schema.json` is untouched. What changes is four footnote **texts**, one
newly minted footnote **id**, which ids each window's `usage_context` totals reference,
and where the dashboard renders them. Same stance as D-57, one day later, for the same
reason: a footnote id is a key in an open `dict[str, Footnote]`, not a schema field.

### Why

Adoption's KPI row carried a 92-word APA `Note.` paragraph covering four unrelated
numbers — retention, signups, the roster rule, and the level overlap — under a four-tile
grid. A reader who wanted one of those four explained had to find their sentence inside
the other three, which is a reliable way to be read by nobody. The owner's framing on
2026-08-01: *"nobody is going to read such a lengthy note"*.

### Decisions

1. **The rewritten texts stay in the pipeline's `FOOTNOTES` registry** and travel in the
   blob, per contract §6.2 (caveats versioned *with the numbers they govern*). Rejected:
   hard-coding the new copy in `AdoptionTab.tsx`, which would have been one deploy instead
   of two, but would leave the blob shipping the long texts unread and stop archived
   documents from carrying the warnings actually shown beside their figures.
2. **Hybrid rendering.** One always-visible line per tile saying what the number means;
   provenance and scope caveats behind an `InfoTip` marker. Nothing that changes how a
   number should be *read* is hidden — the all-time retention caveat and the retention
   definition are both visible prose.
3. **A footnote renders whole, in exactly one place.** Visible-or-tip is a per-id decision
   in the tab. The dashboard never splits a published string into "first sentence visible,
   rest in the tip": that would make the rendering depend on the punctuation of data it
   does not own.
4. **The pilot passage goes; its all-time consequence becomes its own id.**
   `retention_definition` drops from 72 words to 27. `retention_all_time` is attached to
   `all_time` and nowhere else, **by the pipeline**, which is the side that knows the
   window kind. The dashboard renders whichever retention ids arrive and never branches on
   `win.kind` for text. Cost accepted knowingly: outside all-time the page no longer
   explains that first use is read from the whole recorded history (the D-50 baseline
   behind `axis_start`) — the word "first-ever" now carries it. The *behaviour* is
   unchanged; what left is the explanation of it.
5. **`status_multi` leaves the totals block** — it is about levels summing past the window
   total, which only the By-program-level card shows. **`status_rule` moves onto the
   Active-users tile only when a single level is selected**, which is when the headline
   count depends on the roster rule; under All users that card carries it, as before.
6. **Bergmann keeps his citation in the User classes card note**, now ending in
   `https://osf.io/v8ydk/overview`. The deck above it drops "Bergmann-comparable" for
   "frequency-based": the deck is read by educators, the citation belongs one level down
   where the definitions are.
7. **`chat_fragmentation` joins the usage-context totals** so the Sessions tile can say
   how its count should be read — it was already attached to the weekly sessions series,
   so this is placement, not a new claim.
8. **Tab order becomes a reading order**, reversing the 2026-07-07 "Topics first"
   editorial choice: Adoption → Engagement → Topics → Timing → Language. `VISIBLE_TABS[0]`
   is also the landing tab, so the dashboard now opens on cohort totals rather than on the
   topic distribution.
9. **The header's em-dash becomes "for"** — `…data from StatsBot for bachelor students` —
   because the level is the sentence's scope, and a dash renders it as a skippable aside.

### The link is a bare URL in the text, not a schema field

A published footnote is `{ text }` and nothing else, so a link has to be *recognised*
rather than marked up: `NoteText` splits on `https?://…` and emits an anchor, never
`dangerouslySetInnerHTML`. Rejected alternatives: (a) a typed `url` field on `Footnote` —
safe on the wire (the published JSON Schema sets no `additionalProperties: false`, so an
old API would not reject it) but a schema minor bump, a `gen.ts` regeneration and a
permanent contract field for one citation, and it would still render as a trailing link;
D-48 already set the precedent against contract fields for a copy change. (b) Matching the
phrase "Bergmann et al. (2026)" in the dashboard and linking that token — puts the anchor
exactly where it was asked for, but moves the URL dashboard-side (undoing decision 1) and
the link vanishes silently the day the sentence is reworded.

### The deploy gap is what shaped `footnoteText`

The house order is bundle first, blob second, so the new bundle runs for minutes against a
document with no `retention_all_time` key. `resolveFootnotes` falls back to rendering *the
id itself*, which is a fine diagnostic inside a Note paragraph and unacceptable as
standalone prose — it would print the literal string `retention_all_time` on the all-time
window. So `footnoteText(doc, id)` returns **null** on a miss and a tile with no text
renders no line; the fallback stays where it belongs. Blob first, bundle second is also
safe: the old bundle prints the new footnote as one more sentence in the paragraph it
already renders. Contract §6.2 now states the tolerance rule for readers generally.

### Test surface

`test_semester_window_matches_all_time_here` previously asserted `uc["2025S"] ==
uc["all_time"]`. Since the numbers really are identical here, that assertion is precisely
what a window-dependent footnote breaks — so it now compares numbers with the ids stripped
(`_numbers_only`) **and** pins both halves explicitly: `2025S` carries three ids,
`all_time` carries `retention_all_time`, the slice does not. Without the second half,
attaching the caveat to every window would still pass.

### Three review fixes, same day

- **`NoteText` covers both footnote renderers, not one.** `TopicsTab`'s tab-level "Notes
  (all cards)" paragraph also rendered `f.text` raw, so a footnote reaching Topics that
  ever gained a URL would have rendered it as dead text. Both renderers now go through
  `NoteText` and `ChartCard`'s comment names the other one instead of claiming to be alone.
- **The InfoTip marker is a 24×24 target** (WCAG 2.2 §2.5.8), not an 11 px glyph with
  preflight's zero padding. Touch is the exact case `focus-within` was chosen for, so
  shipping a target too small to tap would have undone the reason for the choice. Negative
  margins keep the optical position and stop the box opening up its line.
- **§10 and §6.2 no longer disagree** about what minting a footnote is. §10 lists "new
  footnotes" among the minor-bump-allowed changes; §6.2 says it is a data change that does
  not move `schema_version`. Both readings are defensible and D-58 takes the second, so
  §10 now points at §6.2 rather than leaving a reader who arrives there first with the
  opposite answer.

## D-59 — 2026-08-01: Repeated caveats come off five tabs; signups split by level; two donuts; schema 1.9.0

*Fifteen owner requests across every tab, in one change. Three families: caveats that
repeat themselves come off the page, three cards move to the top of their tab, and two
part-to-whole tables gain a figure. One of the fifteen turned out to need data the
pipeline was not publishing, which is what moves the schema.*

### The one that was not a copy change: signups per program level

D-55 wrote that `new_registrations` "is *not* here and will not be: a registration has no
session, so the usage-time rule does not reach it". The owner asked for it anyway, and on
inspection the sentence describes the **implementation** rather than the data — levels
were resolved by feeding a session's start timestamp to `resolve_status`, and a roster row
plus a registration date is all the rule actually needs.

A coverage probe against the production corpus (read-only, 2026-08-01) settled it:

| level at registration | registrants | of which never wrote |
|---|---|---|
| master | 298 | 42 |
| bachelor | 206 (36 transitioners) | 54 |
| staff | 46 | 11 |
| **no roster row** | **0** | — |

550 / 550 covered, and **131 of them never wrote a message** — the population the
usage-time rule structurally cannot see, and the reason splitting the pair is worth a
schema bump rather than a caveat.

1. **`status.status_at(row, date)` is the rule; `resolve_status` is one caller.** The
   Beginnsemester boundary now exists once, and a test asserts both doors answer the same
   at the same instant. Copying the comparison into `aggregate.py` would have been two
   answers waiting to diverge.
2. **The level is read at the registration date, not at usage time.** A student who signed
   up as a bachelor and later moved to master counts as bachelor here while their messages
   count as master — the same rule at a different instant, stated on the tile by the new
   `signup_level_rule` footnote. Emitted on `by_status` entries only: under All users no
   level is claimed and the sentence would be noise.
3. **Known edge, pinned rather than fixed:** `by_status` keys come from the window's
   *messages*, so a level that signed up and never wrote has no slice, and the published
   levels can sum to less than the window total. Manufacturing an all-zero level to carry
   a signup count would put a row of zeros on every by-level card on the dashboard.
   `test_signups_of_a_level_with_no_messages_are_not_published` fails the day that changes.

Schema **1.9.0** — two optional cells on `UsageContextByStatus`, additive under §10.

### Caveats removed, and why each was safe

| what went | where it was | why it can go |
|---|---|---|
| `status_rule` tip on Active users | Adoption, single level | Reverses **D-58 decision 6**, one day old. Three statements of one roster rule fit on a level-filtered screen; it survives on the By-program-level card, where levels are the subject rather than the scope. |
| `status_rule` on the four topic cards | Topics, single level | It rendered as a third symbol on every card, restating what the filter above them says. Removed **pipeline-side** so the document stops claiming a caveat nobody renders. The by-level card resolves it from the registry directly. |
| `daypart_definition`'s first two sentences | Timing, both daypart cards | Both cards print each block's hour range beside its own label (`Night 00–06`), and "Vienna local" is in the deck one line above. The blocks are still four **equal** six-hour bins — that invariant is about the cutting, not the sentence. |
| "the same student is counted again in every week…" | Timing, Active students per week | Explained an arithmetic nobody attempts (no reader sums a weekly line) at the cost of sending them to another tab. |
| the suppression key on two topic cards | Topics, methods + software | Their notes now carry list provenance instead, and the tick's meaning is still on its own row's hover ("withheld — not zero") and in the data table. |

### Added, because the page was missing a claim

**Where the fixed lists come from.** The 21 methods and 9 tools are Bergmann et al.'s
published Stage-2 theme tables; only the *assignment* is ours. `label_provenance` names the
classifier and says nothing about the list, so the cards read as our taxonomy — which
misattributes the comparison the cross-study validation rests on. Owner's wording, verbatim
on both cards.

**"How these labels were produced"**, collapsed, under the Topics deck: every card there
counts classifier decisions and only the emergent one said so. Collapsed rather than
visible because it is method, not caveat — the line D-58 drew.

### Two donuts, and the three rules they follow

Adoption's active users by level, and Language's message mix. Both are a small closed set
partitioning a published total, which is the only case a pie is the right form.

1. **All-or-nothing.** One suppressed category and there is no ring — a donut over the
   survivors asserts the withheld one is zero, the exact claim the floor exists not to
   make. Both callers fall back to their table.
2. **The legend carries the numbers.** Two of the four hues are below 3:1 on this surface
   (validated: `#1baf7a` 2.74, `#eda100` 2.11), which obliges visible labels or a table.
   The figure-carrying legend IS that relief — which is what lets Language collapse its
   table into the standard disclosure — and it answers the pie's real weakness, that
   angles cannot compare 50% against 44%.
3. **Adoption's denominator is the sum of the levels shown, not the window total.** A
   transitioner is counted under both levels, so the levels can exceed the window by a
   few and a ring drawn against the window would over-fill.

Palette: the house categorical set, re-validated for this use (lightness band, chroma
floor, CVD separation, normal-vision floor all pass). `unknown` / `undetermined` keeps the
muted gray — "no signal" is not an identity worth a hue, and it is deliberately excluded
from the categorical check it would fail.

### Reorderings

- **Adoption** leads with By program level, above the totals it decomposes (owner's call).
  The card renders under All users only, so the layout differs by filter.
- **Engagement** leads with Weeks active per student, revising D-53: it carries the tab's
  actual finding (`TriedVsAdopted`), and sat third.
- **Language** leads with By program level, then Totals, then the weekly chart.

Adoption's By-program-level card also drops its collapsible data table — its own figure is
already an accessible `<table>` with a caption, making it the one card on the dashboard
where the disclosure is the same numbers a third time. `showTable` defaults to true and no
other caller passes it.

### The review gate earned its keep: a floor bypass, caught before the first publish

Aggregating 1.9.0 for review showed six suppressed cells that were not suppressed at all.
Signups partition a window exactly — one registrant, one registration date, one level — so
publishing `totals.new_registrations` alongside three of four levels published the fourth
by subtraction: 2025W `45 − 43 = 2` staff, `2026S.last4` `33 − 31 = 2`, `2026S.last1`
`9 − 8 = 1`. Each is an exact student count of a group below the floor. The live 1.8.0
document has zero such cells; this change would have introduced the first.

The floor is a floor on **what a reader can learn**, not on what a cell literally holds —
which is why the `new_users`/`returning_users` pair has always been floored jointly.
`_joint_partition_floor` generalizes that from two cells to an n-way split: if one level's
cell is withheld, the measure is withheld on every level of that window, so the remainder
is a sum of unknowns.

Applied to every exactly-partitioning measure, not only the pair that exposed it —
`messages` and `sessions` have the same property, and the synthetic pipeline was already
producing a document with 173 recoverable messages. Cost on the production corpus today:
nothing (all six windows publish every level cell for all four measures). Cost after the
signup split: three short windows (2025W, both Recent slices) withhold the per-level
signup tile, where staff is a single registrant. All-or-nothing rather than secondary
suppression, because which cell secondary suppression sacrifices depends on the data — the
same level would appear and vanish between publishes for reasons no note on the page can
explain, and a reader comparing two windows would read that as behavior.

`publish._assert_no_recoverable_partition` is the backstop, blocking, in the guard rather
than in a test: this is a property of the bytes leaving the machine and it depends on the
data, so a document that is clean this week can trip next week on unchanged code.

### Deploy

Both halves. `daypart_definition`, the topics ids and `signup_level_rule` travel in the
blob, and the schema moves. `--skip-extract --skip-classify` — nothing here needs newer
StatsBot activity.

### Publish record — 2026-08-01

D-59 went live on **schema 1.9.0**, both halves, `--skip-extract --skip-classify` (no new
StatsBot activity pulled in; the corpus is still the 2026-07-28 extract, `data_through_week`
2026-W30).

- Reviewed document: `pipeline/data/aggregates-review-20260801-d59.json`; every pre-existing
  total and level cell **identical** to the 1.8.0 document it replaces, which is the whole
  claim of a presentation change.
- Blob: `v1/aggregates_2026-W30_20260801T192936Z.json` + `v1/latest.json`, identical bytes.
- Live: `schema_version` 1.9.0, `data_provenance` production.
- The publish script tracebacked *after* a successful upload on its verification curl
  (issue #10, unfixed — the curl does not decompress the gzipped response added in D-56).
  A second run then failed on the immutable-blob no-overwrite rule, which is how the first
  run's success was confirmed. Worth fixing before it costs someone a duplicate publish.

New on the live site: signups per program level on Adoption (withheld on 2025W and both
Recent slices, per the joint partition floor), donuts on Adoption's and Language's
part-to-whole cards, three reordered tabs, list provenance and a collapsed method note on
Topics, and five trimmed caveats.

---

## D-60 — 2026-08-01: The trend lines stop breaking; the day becomes a ring; Topics reordered

*Five owner requests, all display. No schema move, no re-aggregation — the published bytes
are the D-59 document, unchanged. Deploy is the bundle half only, the first change since
D-49 that does not need a blob.*

### Suppressed weeks are bridged, not cut

Since the first trend chart a suppressed week has been drawn as a hole in the line. The
owner's objection was aesthetic — "the lines look discontinuous, it doesn't look good" —
and the aesthetic complaint was pointing at a real failure. At this corpus size a semester
breaks into four stubs, and a broken line reads as *damage to the chart* rather than as a
statement about the data. It is at its worst on the semester overlay, whose entire purpose
is comparing curve **shapes**: a fragmented semester cannot be compared with an intact one.

**Nothing is disclosed by bridging.** The segment is a straight interpolation between two
cells that were already published; it is a rendering of the absence, not a reconstruction
of the withheld number. The floor is untouched, the blob is untouched, and the tooltip and
data table still say `suppressed` on the week itself. What a bridge can cost is
*interpretive*: a reader may take the bridging stroke for measured data.

So the bridge is **dashed**, which is the convention that denies it. Considered and
rejected: a plain solid connection. On the single-series Timing charts it would have been
survivable — the gray baseline marks stay, at the owner's explicit request, and they keep
saying which weeks are withheld. It fails on the multi-series charts, where dots are off by
design: solid bridges there would leave suppression with **no channel at all** — no gap, no
mark, and the note removed — and the chart would silently assert measured values. The dash
also does something no baseline mark can: it sits on the line that owns it, so on the
four-language chart it says *which* language was withheld. A shared mark on the zero line
could never disambiguate that.

Mechanism: two `<Line>`s on one `dataKey` — a dashed one with `connectNulls` under a solid
one with `connectNulls={false}`. The solid stroke covers the real segments exactly, so
dashes surface only across a gap. Recharts has no per-segment stroke API; this is the way
to get one. `needsBridge` is shared between `TrendChart` and `SemesterOverlay` so the two
cannot drift on what counts as a gap, and it skips the dashed twin where suppression is
only leading or trailing — there is nothing to bridge *to*, and two coincident strokes
fringe on subpixel boundaries wherever they are not needed.

Notes changed accordingly: "Gaps in a line are suppressed weeks" is gone (there are no
gaps), replaced by "A dashed segment spans a suppressed week". The three single-series
Timing cards keep their key and name both channels — mark and dash.

### The day becomes a ring

`When during the day` was four horizontal bars. Dayparts partition the window's messages
**exactly** (`aggregate.py` bins each message into one block; verified on the production
2026S bachelor slice, 6 + 134 + 258 + 115 = 513 = the published messages total, and again
on the synthetic all-time window, 5236 = 5236), which is precisely the case a part-to-whole
ring states better than anything else. It reads against the published messages total for
the window and level — never a client-side sum of the four cells (invariant 4).

The bars are **not deleted**. They are the correct rendering in two cases the ring cannot
handle honestly, and `DaypartFigure` picks between them:

- **A suppressed block** — all-or-nothing, as on every other ring here: a ring over the
  surviving three would show them as the whole day. Bars say "withheld" in place of one bar
  and keep the other three readable. On the corpus today this is the common case: only
  `all_time` publishes all four in the synthetic document, and the narrow Recent slices
  will not either.
- **No published messages total** for this window and level — no denominator, no shares,
  and summing the blocks to invent one is the re-aggregation invariant 4 forbids.

**The ring uses a sequential ramp, not the categorical palette.** `DaypartBars` has always
insisted the blocks are "an ordered sequence, not four identities", which is why the bars
take a single hue. A ring must fill four arcs, and four unrelated hues would assert exactly
the identity the bars refuse. A light-to-dark ramp in clock order is that same claim
rendered as color instead of as position, and the ring then reads as a clock face. The
objection to a ramp — that darker reads as larger — does not bite here: the angle carries
the count, and in every window we have the darkest block is not the largest. The steps are
~1.6x apart in luminance, which separates them under CVD as well as by hue.

The Mon–Fri / Sat–Sun strip survives under either figure. It is a *second* partition of the
same messages, published as two independently floored cells, and it is the one number a
reader would otherwise lose in the swap.

### Shares inside the arcs

Both donuts (Language totals, Adoption's level ring) now print each share inside its arc,
for slices with room — below ~8% the arc is shorter than the text. The legend is unchanged
and still carries every row, including the ones with no in-arc label; the arc label is
`aria-hidden` so a screen reader does not hear "83% 83%".

The constraint worth recording: **white is not readable on all four palette slots.**
Measured against white, the green is 2.9:1 and the amber 2.2:1; near-black gives 6.0:1 and
7.8:1 on the same two, while white is right on the accent (6.4:1) and the neutral (5.0:1).
The choice flips twice across four hues, so it cannot be a `fill="white"` at the draw site.
`lib/palette.ts` is the one table — `inkOn(fill)` — and it covers the daypart ramp too.
This is the failure mode that survives review: three of four slices look fine.

### Two smaller ones

- **Language card symmetry.** The grid was 2:3, and the donut card was also visibly
  *shorter* than its neighbour — `ChartCard`'s `<section>` sat inside a `col-span` wrapper,
  and the wrapper stretched while the section did not. Even split plus `h-full` on the card
  shell. The even pair is also what gives the ring room for its in-arc labels.
- **Topics order and title.** The deductive card moves from last to **second**, reversing
  the 2026-07-19 editorial call: the grid is two columns, so position 2 is top-right, and
  the pair a reader meets first becomes "what came out of the chats" beside "what a
  published study looked for" — the tab's actual argument. Title is now
  `Deductive Categories (for cross-study validation, from Bergmann et al. 2026)`, and the
  deck drops its second "Bergmann et al." — the attribution was being made twice in
  adjacent lines.

### Deploy

**Bundle half only.** Every string here lives in the dashboard, not in the footnote
registry, and no cell changes shape. `--skip-extract --skip-classify` if the blob is
refreshed at all; it does not need to be.

### Publish record — 2026-08-01

D-60 went live as the **code half only**, ~20:36 UTC. No blob was uploaded and none needed
to be: the live document is still D-59's `v1/aggregates_2026-W30_20260801T192936Z.json`,
schema 1.9.0, provenance production, `data_through_week` 2026-W30 (the 2026-07-28 extract).
Every string this change touches lives in the bundle, so re-aggregating would have minted a
new immutable blob with byte-identical content.

Verified beyond `healthz`, which only says the process boots — the nine served JS chunks
were fetched back and grepped:

- present: `A dashed segment spans a suppressed week`, `bridged by a dashed line`,
  `A dash in place of a count is suppressed`, the new deductive title and deck, and the
  daypart ramp's `#cfe1ef`;
- absent: `Gaps in a line are suppressed weeks`, `Bergmann-style Deductive`;
- absent: any inlined synthetic fixture (the `NEXT_PUBLIC_DATA_SOURCE=fixture` hazard in
  the go-live skill — the build ran with no `NEXT_PUBLIC_*` in the environment).

Not verified: the rendered page. No browser was connected to this session, so nobody has
yet *looked* at the ring, the bridged lines or the in-arc shares on production data. String
presence proves the deploy landed; it does not prove the figures draw.

Worth knowing when reading the live Timing tab: the ring appears only where all four
dayparts clear the floor **and** the window publishes a messages total. Windows with a
suppressed block fall back to the bars, so the card's form differs between windows by
design. On the synthetic document only `all_time` qualifies.

---

## D-61 — 2026-08-01: Language's Totals card loses its data table and stacks its legend

*A same-day follow-up to D-60, from looking at the live page. Display only, code half only.*

Three things were wrong with the card once it was on production data:

1. **The center caption collided with the arc shares.** The hole is 58% of the diameter —
   97px at the old 168px ring — and the caption was capped at 6.5rem (104px), so "messages
   in All time" ran out over the ring and into the new 41% / 52% labels. The cap is now
   derived from the ring's size rather than written as a constant, which is what keeps it
   fixed at any size.
2. **The card was mostly void.** D-60's `h-full` made the box match its taller neighbour
   without giving the contents any reason to fill it. `ChartCard fill` centers the figure
   in whatever height the row sets; the ring also grew (168 → 232px) now that the legend
   is under it rather than beside it, which is where the width came from.
3. **The collapsible data table was the numbers a third time.** Every other card has one
   because its figure is a picture and the table is the only text. Not this one: the
   donut's legend already carries label, count and share per language, and the no-ring
   fallback is a table outright. Same argument that dropped Adoption's level-card table in
   D-59, and the same test — remove the disclosure only where the card's *visible* figure
   is already the accessible text.

**The weekly chart on the same tab keeps its data table**, and that is not an oversight.
A line chart has no textual twin; its disclosure is the only place its values exist as
text, so removing it there would be a real accessibility regression rather than a
de-duplication. "Get rid of the data table" was read as scoped to the card in the
screenshot for exactly this reason.

`layout="stacked"` is a prop, not a new default. Adoption's ring sits in a card footer
under a wide table, where stacking would only make a tall card taller; the ring-beside-
legend arrangement is still right wherever the ring is one figure among several.

### Deploy

Bundle half only, again. Nothing here touches a cell, a footnote text or the schema.

### Publish record — 2026-08-01

D-61 went live as the code half only, ~21:0x UTC, second bundle deploy of the day. Blob
untouched: still `v1/aggregates_2026-W30_20260801T192936Z.json`, schema 1.9.0, provenance
production, `data_through_week` 2026-W30.

Verified by diffing the served JS chunks against the previous deploy's, which is stronger
than grepping one bundle for a string that might never have been there: the removed
disclosure's header array `["Language","Messages","Share"]` went 1 → 0, and `layout:
"stacked"` went 0 → 1.

Still not verified by a human or a browser in-session: how the card actually renders. The
two fixes that motivated this — the caption/arc-label collision and the void under the
figure — are both geometry, and geometry is the one class of change a string diff cannot
confirm. Look at it.

## D-62 — 2026-08-02: The two level cards become stacked columns; User classes leaves the page

*Owner's call, from looking at the live page. Display only, bundle half only — no schema
move, no cell changes, no footnote text touched.*

Four changes, three of them to how the same published numbers are drawn.

### 1. Language's "By program level" is a column chart

The table said Bachelor 83% / 10% / 0% / 6% across four columns and asked the reader to
hold three rows in working memory to compare them. Three 100%-stacked columns say the same
thing in one glance, and say one thing the table could not: **what is missing**. Staff's
row totalled 86% and the fourth cell was a dot; the column now stops at 86% with a striped
band on top.

The scale is the load-bearing decision. Each column is drawn against **that level's own
published messages total**, never against the sum of its four language cells. Rescaling to
the languages that survived the floor would make them total 100%, which asserts the
withheld one is zero — the claim the privacy floor exists not to make, and the one
`LanguageTab` had already refused in prose since D-55. A stacked column is the first form
on this dashboard that can *show* the remainder: `PieShare` has to refuse to draw at all in
the same situation, because a ring has no shape for "and this much is unaccounted for".

**This does not disclose anything new.** The floor tests distinct contributing students,
not values, and the document already publishes the level's message total alongside three of
its four languages — the subtraction was available in the JSON, and available on screen in
the table this replaces. What changes is that a reader now *notices* it, which is the
honest state of affairs rather than a new leak.

### 2. Adoption's "By program level" is two stacked columns, not a donut

Two, not one, and that is the point. The card holds two compositions — active users by
level, messages by level — and the sentence worth reading is the difference between them
(bachelor is 50% of the users and 52% of the messages). D-59's ring could only ever show
one. A single stacked column would also have been a one-bar bar chart, which is a stat tile
in a costume.

Denominator is the sum of the published levels, as the ring's was: a BA→MA transitioner is
counted under both levels (`status_multi`), so the levels can add up past the window total
and a column drawn against the window would overfill. All-or-nothing **per column** — one
withheld level and the survivors would fill it, asserting the withheld one is zero.
`messages` cannot reach that state (`_joint_partition_floor` withholds it on every level
once it is withheld on one), but `active_students` is exempt from that joint floor because
a transitioner counts under both levels, so it can, and that branch is what keeps the
figure honest.

**The numbers move into the disclosure**, which is what the owner asked for, and it costs
something real: D-59 called the ring's figure-carrying legend the relief channel obliged by
this palette's contrast (green 2.74, amber 2.11 against the card, both under 3:1). The
replacement relief is the share printed **inside each band** for every band with room, plus
a hover title per band, plus the data table. That is weaker than an always-visible legend
carrying counts, and it is a deliberate trade, not an oversight.

**Reach does not go into the disclosure.** It is a ratio against an outside denominator
(the enrolled cohort), so it belongs to no column, and under All users this card is the only
place it appears at all — under a single level the Active-users tile carries it. It rides
under the legend as a strip, the same idiom Timing's weekday/weekend pair uses for the same
reason: a second measure of the same subject that is not a share of the figure above it.

### 3. `ProgramLevelCard` gains a `figure`

Both cards keep the shared card rather than growing hand-built twins. Level order, level
spelling, the note, the footnote symbols and the data table all still come from one place,
and the data table is still generated from the same `columns` the figure is built from — so
the picture and its accessible twin cannot drift the way two hand-written renderings would.
A card with a `figure` always keeps its disclosure: D-59's `showTable={false}` was justified
by "the card's own figure is already an accessible `<table>`", which stops being true the
moment the figure is a picture. `LevelColumn.text` exists for the same reason — `textOf`'s
em dash was fine beside a visible table that had already shown the suppression mark, and is
wrong as the *only* rendering of a withheld number.

### 4. Topics' deductive title, and User classes

The title said `Deductive Categories (for cross-study validation, from Bergmann et al.
2026)` while the deck under it said "kept for cross-study validation" — D-60 moved the
citation up and left the purpose in both lines. The title keeps the citation; the deck keeps
the purpose.

**User classes is off the page**, not out of the pipeline. `user_classes` is still
aggregated, still published, still governed by `frequent ⊂ monthly` (D-50); the schema does
not move and no document changes. Restoring the card is a revert of this commit. What
happens to the measure itself is a separate decision, deliberately not taken here.

### The palette check

Run rather than reasoned, because a stacked column puts these hues in direct contact for
the first time (a table separated them with text, a ring with a 2px stroke and 90° of arc):

```
[PASS] Lightness band       all 4 inside L 0.43–0.77
[FAIL] Chroma floor         #6e6c66 reads gray
[PASS] CVD separation       worst adjacent #eda100↔#1baf7a ΔE 9.1 (protan)
[PASS] Normal-vision floor  worst adjacent ΔE 22.9
[WARN] Contrast vs surface  #1baf7a 2.74, #eda100 2.11 — relief required
```

Both marks are pre-existing properties of this palette and both are deliberate. The chroma
FAIL is the muted gray that Language gives *Undetermined* and Adoption gives *unknown* —
"no signal" is not an identity worth a hue (D-59), and giving it one to pass a check would
be the check corrupting the finding. The contrast WARN is the obligation `PieShare` has
carried since D-59, discharged here by in-band labels and the data table.

One finding is new. Under `--pairs all` the **gray↔accent-blue** pair is ΔE 14.7 in normal
vision, just under the 15 floor — it passes on the adjacent pairlist (22.9) because those
two are never neighbours in a stack: German sits at the baseline and Undetermined at the
top, two bands apart, and the same holds for bachelor and unknown on Adoption. The stack
order is fixed and identical in every column, so **position is a second identity channel**
here in a way it never was in the ring. Worth knowing if a future window ever publishes a
level card with only those two categories in it.

### Sizing

The column is 240px and a band is labelled at 14px or taller, i.e. from about 6% — which is
where the number came from: Language's Undetermined runs 6% in most windows, and a form
whose smallest real category falls one pixel under its own label threshold is a form that
was sized by guessing. Below that the share is in the data table row and in the band's
hover title, never smeared across a band too short to hold it. **The legend carries no
numbers** — it is shared by every column and cannot — which is exactly the D-59 trade named
above, not an oversight.

### Four fixes from the review, before publishing

1. **An undrawable column now names its own reason.** "No denominator", "every category
   withheld" and "every category a measured zero" are three different claims, and one
   caption served all three: a Language level with every language withheld rendered fully
   striped under the word "no total", contradicting the card's own suppression key, and a
   measured-zero group would have read as withheld — rule 3 inverted. Live windows hit the
   first case (`2026S.last4`, `2026S.last1`), which are the windows an educator opens first.
2. **`DataTable` keys its headers by position.** Adoption legitimately repeats "% of window"
   twice, and `showTable={false}` had meant that table was never built for this card;
   `showTable || figure` built it and React warned. The two headers are also disambiguated
   — `% of window (users)` / `% of window (messages)` — because in a disclosure that is now
   the card's only text channel, two identically-named columns are unreadable on their own.
3. **Adoption falls back to the shared table when a level is withheld**, exactly as Timing's
   daypart ring falls back to bars. A withheld level makes the sum of the published levels
   the wrong denominator for both columns at once, so the figure blanked and the levels that
   *were* published survived only inside a collapsed disclosure — in precisely the thin
   window where a reader needs them. No live window hits this today (zero Adoption
   suppression across all six), but a `last1` week will. `showTable={false}` rides along, so
   the fallback is D-59's card unchanged. Language needs no such fallback: its suppression is
   per cell, so the other columns still carry the finding.
4. **The hover unit is per column.** One `valueNoun` for the whole figure produced
   "Active users · Bachelor: 66 of the levels shown (50%)" — one noun cannot serve two
   columns whose units differ.

### Deploy

Bundle half only. Nothing here touches a cell, a footnote text or the schema.

### Publish record — 2026-08-02

D-62 went live as the **code half only**, 15:44 UTC. No blob uploaded and none needed: the
live document is still D-59's `v1/aggregates_2026-W30_20260801T192936Z.json`, schema 1.9.0,
provenance production, `data_through_week` 2026-W30 (the 2026-07-28 extract). Every string
this change touches lives in the bundle.

Verified by grepping the served JS chunks (1.1 MB, all `/_next/static/chunks/*.js`):

| string | count |
|---|---|
| `% of window (users)` / `% of window (messages)` | 1 / 1 |
| `for cross-study validation, from` | **0** |
| `Deductive Categories (from Bergmann` | 1 |
| `User classes` / `frequent (of monthly)` | **0 / 0** |
| `active users across the levels shown` (the donut's center caption) | **0** |
| `A striped band is a language withheld` | 1 |

Both cards were rendered on the real-shaped document during review (headless Chrome, the
extension is still not connecting), which is what caught the four defects fixed above. What
that pass did **not** cover is the four fixes themselves — but they are caption strings, a
React key, a fallback branch and a tooltip, not geometry. The one open question a browser
would settle is the void: both cards are full-width holding two or three 104px columns, and
widening them from 84px did not resolve it. Look at Adoption at All time.

### Publish record — 2026-09-02

Two gaps closed in one go-live.

**Undocumented, already live.** The Topics wording fix (`11366c2`, "kept" → "included" in
the Deductive Categories deck) shipped in a deploy at 2026-08-02T16:07:01 UTC — 74 seconds
after that commit — that was never recorded here. Confirmed retroactively by diffing the
served JS chunks: `"included for cross-study validation"` is present, `"kept for
cross-study validation"` is absent, and Azure's deployment log shows an active deploy at
that timestamp with no corresponding entry above it. Recording it now so this file stays
authoritative; no further action needed — it has been live for a month.

**D-63, this go-live.** Landing page defaults changed from `window=2026S&status=bachelor`
to `window=all_time&status=all` (`defaultWindowId` in `dashboard/src/lib/windows.ts`,
`defaultLevel` in `dashboard/src/lib/levels.ts`) — code half only, went live 2026-09-02
~15:39 UTC (commit `8210567`). No blob uploaded and none needed: the live document is
still D-59's `v1/aggregates_2026-W30_20260801T192936Z.json`, schema 1.9.0, provenance
production, `data_through_week` 2026-W30 — unchanged before and after this deploy
(`/api/v1/aggregates` read identically both times).

Verified by diffing served chunk hashes before/after deploy: exactly one chunk
(`1prjossukhy9p.js`, replacing `33zj_nsi7yjd8.js`) changed — the one carrying
`levels.ts`/`windows.ts` (confirmed present: `"All users"`, `"all_time"`) — consistent
with an isolated two-function edit and nothing else in the bundle moving. The Chrome
extension was not connected this session, so the resolved default query params were not
confirmed by opening the page; worth a manual check that the bare URL lands on
`?tab=adoption&window=all_time&status=all`.

## D-64 — 2026-11-18: WS 2026/27 refresh — a cumulative roster, the Psychotherapy master's counted as master, and no estimated reach

The first publish of a new semester since program level went global (D-55). It needed a
roster refresh, and it surfaced three questions about what a semester's lists can and
cannot be used for.

### What arrived, and what it is

Daniel's `StatsBot Liste.xlsx` (dated 2026-10-01) has four headerless sheets: Bachelor
Psy, Master Psy, Master PsyTh and PhD. Each row holds a matriculation number, a unet e-mail
and a u:account uid. It is an **intake list for WS 2026/27, not an enrollment snapshot.**
Four independent counts say so:
- it holds 503 bachelors, against about 3,500 students in every earlier full snapshot;
- 496 of those bachelors appear on no earlier list;
- every 2026W starter in Britta's July 2026 list is on it;
- her continuing students are absent, except bachelors who now appear as new masters.

Matriculation number and uid agree on all 998 hits shared with older lists, so the join
key holds.

### Decided (owner)

1. **The status table is cumulative. It records level at usage time and is never a
   current-enrollment snapshot.** A student who graduated or left keeps their row, because
   that row is what labels their past conversations. Deleting it would turn those
   conversations into `unknown` and quietly rewrite already-published semesters. "Students
   leaving" affects one number only, the enrolled-cohort denominator. The only path that
   removes a row is erasure. The importer was already upsert-only; the derivation now is
   too.
2. **The new Psychotherapy master's (from 2026W) is published as `master`, not as a fifth
   level.** It has about 40 enrolled students. A level that small would trip
   `_joint_partition_floor` (D-59) in most windows and withhold messages, conversations
   and signups on *every* level with it. Making it a level would also have meant a
   closed-key-set change across the contract, the dashboard and `EnrollmentEntry`, and
   StatsBot's own trial only stratifies bachelor/master. The subgroup stays recoverable
   locally: its rows carry a `psyth` tag in the CSV's `source`, mirrored in
   `student_status.provenance`. The `status_rule` footnote gains one sentence that names
   its own start ("From Winter semester 2026/27, master also includes …"). That keeps it
   true on earlier windows without a window-scoped attachment.
3. **No estimated reach. 2026W publishes without an `enrollment` entry** until a
   full-cohort WS 2026/27 snapshot exists. Owner, 2026-11-18: "I want accurate data."
   An intake list cannot be a denominator: dividing by new entrants would make 2026W reach
   incomparable with every published semester. A carry-forward estimate was built and then
   withdrawn before publishing: Britta's July roster plus the October intake, typed by the
   same rule. The folder cannot remove summer leavers, so the figure would have overstated
   the cohort. The dashboard already says "Reach needs an enrolled-cohort total. None is
   published for this semester yet." A full-cohort export like Nov 2025 / Mar 2026 has been
   requested from Daniel. When it arrives: `derive_cohort_totals.py --snapshot …`, add
   `2026W` to `cohort_totals.json`, then a re-aggregate-only publish.

### Method notes

- **The derivations now live beside the Excels, outside the repo:**
  `derive_student_status.py` (CSV) and `derive_cohort_totals.py` (enrolled totals, with
  `--verify`). Neither the July 2026 status CSV nor the D-55 totals had left a script
  behind. Both print counts only.
- **A BA→MA transitioner's master start is the FIRST episode of a pipe-separated
  Beginnsemester.** That is the rule that reproduces the published 2025W (2,196 / 1,444)
  and 2026S (2,012 / 1,455) totals exactly; "last episode" is off by 1–2 students. The
  status derivation uses the same rule, so numerator and denominator share one definition
  of "master" (D-55). No stored status row was affected.
- Bachelors on an October master sheet become transitioners from 2026W (master from
  2026-10-01). An earlier `ma_start_semester` is earlier evidence and is kept.
- Roster after this publish: 569 rows, 0 corpus students unmatched, 0 rows dropped, and
  every registrant since July typed against a list (none fell to `no-list-match`).

### Source-side facts found on the way

The production database also holds a `rag_`-prefixed copy of every table, plus
`rag_roster` / `rag_allocation_slot`. These belong to StatsBot's two-arm RAG trial, which
runs from the `rag-pilot` branch under its own URL and was still in test mode. StatsBot
`main` is unchanged since 2026-06-21, so the production tables carry no trial columns.
The extract names its two unprefixed tables and never reads the test stack. **Open before
the trial launches:** real trial traffic would land in `rag_history`, invisible to this
pipeline (recorded in `docs/source-data-dictionary.md`).

The classifier deployment was checked before each classification run: still
`gpt-5-mini` `2025-08-07`, DataZoneStandard, matching `CLASSIFIER_MODEL_TAG`. Its upgrade
policy is `OnceNewDefaultVersionAvailable`, though, so Azure could swap the model under
`statsboteval-v2` without notice (D-41). **Open:** pin it to no auto-upgrade, which needs
the owner's approval because it changes an Azure resource.

### Publish record — 2026-11-18

**Data half only**, from the reviewed document `aggregates-review-20261118-2026W.json`.
The full run was done in two parts:
- **2026-11-08:** extract and classification of 152 messages;
- **2026-11-18:** extract and classification of 9 more, plus the roster refresh.

Uploaded `v1/aggregates_2026-W46_20261118T174319Z.json` and `v1/latest.json`.
Schema **1.9.0** (unchanged), provenance production, `data_through_week` **2026-W46**,
labels `statsboteval-v2`. No dashboard or API code changed since the D-63 deploy, so no
bundle was built.

Review gate: **2025S, 2025W and 2026S are byte-identical to the previous live document in
every section**, overall and by level, along with their window definitions and enrolled
totals. That is the expected result: every change in this refresh acts only on
conversations from 2026-10-01 onwards. The only registry change is the `status_rule`
sentence. WS 2026/27 is now the anchor semester, and the Recent group is `2026W.last4` /
`2026W.last1`. Volumes are small, so the D-59 floor withholds most of its by-level cells,
and `2026W.last1` is withheld entirely. That is the floor working, not a defect.

**The publish script's "cold start" failure was a bug.**
`curl … | "$PY" <<'PY'` gives Python the heredoc as stdin, because the redirection
replaces the pipe. The program read its own source from stdin, and `json.load` then got an
empty stream. Every publish since D-55 therefore ended in a `JSONDecodeError` *after* a
successful upload. D-55 attributed it to an F1 cold start. The fix writes the response to
a temp file and passes the path, and the output line now says the API may still be
serving its cached copy.

### Publish record — 2026-11-21: 2026W reach, from a real snapshot

SSC-Psych sent a full WS 2026/27 snapshot: 3,567 bachelor and master students, with a header
row and no program column, in the same shape as the Nov 2025 snapshot. Before using it, we
checked it against the October intake sheets, matching on the matriculation number, uid and
e-mail separately:
- **All 503 bachelor and 319 master entrants are in it;**
- **no PhD or doctoral students are;**
- **only 15 of the 40 Psychotherapy entrants are,** and those appear through dual enrolment.

So the export had left the Psychotherapy master's out. On request, SSC-Psych sent that
programme's list separately: the same 40 students as the October sheet. 25 of them were not
already in the main export.

The two lists are **unioned** (`derive_cohort_totals.py --also`) and typed by the D-55 method
at 2026-11-01. The result is **2,112 bachelor and 1,470 master**. 10 students (0.3%) are on no
program list and are excluded from both levels. `--verify` still reproduces 2025W and 2026S
exactly.

Taking the union is what makes the ratio honest. Since D-64, the numerator counts the
Psychotherapy master's as `master`, so a denominator without it would have divided by a
narrower population than it counts. Today the difference is 25 students in the denominator
and none in the numerator, because every Psychotherapy student who has used StatsBot is in
both lists. The definition, however, has to match whether or not the numbers happen to
differ.

**Data half only**, re-aggregate only (`--skip-extract --skip-classify`; the corpus is
unchanged, through 2026-W46). Uploaded `v1/aggregates_2026-W46_20261121T131234Z.json` and
`v1/latest.json`. **The review gate found exactly two differing paths** from the live
document: `enrollment.per_window.2026W` (new) and `generated_at`. No usage cell, window or
footnote moved.

Reach is derived in the dashboard from published cells, so it appears only where the
active-user cell passed the floor:
- **master in 2026W:** 1.2%;
- **master in `2026W.last4`:** 0.5%;
- **no reach** wherever a level's active-user cell is withheld.

The "no estimated reach" rule from earlier in this record stands: this figure exists because
a real snapshot arrived.
