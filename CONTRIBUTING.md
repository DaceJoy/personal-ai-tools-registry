# Contributing to personal-ai-tools-registry

## Adding a new tool

### Admission: how a candidate is found and vetted BEFORE it gets a directory

An entry is written only after an intake grill, never from a search result. The procedure lives in
FamilyPAI and is not repeated here:

1. FIND: `~/.claude/skills/prior-art-sweep` steps 3-5 -- our own files first (this repo included),
   then `gh search repos ... --sort stars` AND the long tail (young repos read even at 0 stars).
2. VET: `FamilyPAI/docs/THIRD-PARTY-INTAKE.md` + `docs/INTAKE-RUBRIC.md`. Heading 1 (IDENTITY)
   RECORDS stars, owner type, release and licence from commands; heading 3 names the real file that
   does the work. Point the entry at that file with `verdict_source:`.
3. NEVER GATE ON SURFACE: stars, install counts and author obscurity are recorded, never alone a
   verdict (rubric rule 4). The `find-skills` thresholds of vercel-labs/skills (1K+ installs,
   distrust under 100 stars) were graded 2026-11-24 and deliberately NOT adopted for that reason.
4. NEVER INSTALL WITHOUT APPROVAL: no `-y` / skip-confirmation install flag, even where an
   upstream example shows one (household `security-before-action`).

Create a DIRECTORY `tools/<tool-id>/` holding two files. A single flat YAML file per tool is NOT the
shape -- this document described that until 2026-11-01 while all 11 live entries used the
directory form, so the one document a contributor reads first was the one place that
disagreed with every entry in the repo.

### `tools/<tool-id>/meta.yaml`

```yaml
tool_id: <unique-id>
display_name: <Human Name>
category: <category-id>        # must match a file in categories/
status: active | watch | deprecated | experimental
type: infrastructure | skill-pack | agent-framework | security | embedding

source:
  github: <url or null>        # null if no official GitHub repo
  github_gone:                 # only when upstream reads GONE (404): {url, since, evidence}; github
                               # becomes null so the daily probe reads NO_GITHUB instead of re-alarming
  docs: <url>                  # REQUIRED — official documentation
  docker: <image or null>
  pypi: <package or null>

relevance_to_personalai:
  use_case: "<one sentence>"
  phase: 1 | 2 | 3
  replaces_what: <tool-id or null>
  alternatives: []

install:
  hint: "<quick install command>"
  docs_url: <url>
  arm64_support: true | false | unknown

maintained_by: community-<who> | company | company-<name>
                               # values in live use: community-individual,
                               # community-baai, company, company-ibm, company-naver
upstream_fork: <url | household-mirror:<owner>__<repo>.bundle | null>   # deletion insurance; null = none needed.
                               # household-mirror = FamilyPAI scripts/repo-mirror.py archive (full history + binaries,
                               # weekly, kept when upstream is gone); a GitHub fork dies with a DMCA on the fork network
upstream_head: <sha or null>   # the commit this entry was last verified AGAINST (the PIN)
upstream_head_date: <date>     # that commit's date -- drift is measured from these two
last_verified: <date>          # after any entry change: python3 scripts/readme-table.py, commit README.md with it
runs_on:                       # where the household RUNS it; omit if installed nowhere. A new
  - at: "<host>: <how>, <version>" # upstream release raises an alarm only for entries carrying this
    probe: {kind: <pip|docker-container|docker-image|unit|path|skill>, host: <cc-host|lxc122|lxc130|lxc131>,
            name: <pkg|container|image|unit|path|skill>, version: "<x.y.z>"}  # version optional;
                               # pip also takes python: <abs path> / container: <name>. TYPED DATA, never a
                               # command: FamilyPAI registry-fact-probe.py runs it daily (06:08) and flags
                               # NOT_INSTALLED / VERSION_DRIFT; pre-commit refuses an item without a valid probe.
                               # (status: active is not that proxy -- 6 of 9 ran nowhere, 2026-11-23)
                               # REQUIRED when status: active (active = a service we run, rubric ADOPT);
                               # pre-commit scripts/check-status.py refuses an active entry without it
                               # (7 of 10 lacked it, 5 ran nowhere, 2026-11-30). watch + runs_on is legal.
harvested_elements:            # only for a HARVEST/ADOPT/PILOT verdict; omit otherwise
  elements:                    # element grain (FamilyPAI FIT-MATRIX.md); 32 of 83 entries carry the
                               # block but only 1 carries elements: (2026-11-29) -- add it on next touch
    - id: E<n>                 # the element id in the verdict file
      what: "<the element, one line>"
      disposition: "<REIMPLEMENT | DEPEND | ...>"
      closes: [N<nn>]          # FamilyPAI docs/NEEDS.md ids this element addresses -- the JOIN KEY:
                               # a second consumer finds the entry by need id, not by tool name.
                               # [] = no need named yet (say so; do not omit)
  verdict_file: "familypai:<path to the graded target file>"
  falsifier: "<the observation that would show the harvest failed>"
added_by: ecosystem-scout | initial-setup | manual
added_reason: "<why this tool was added>"
```

### `tools/<tool-id>/categories.yaml`

Detected categories, keywords and use cases for this tool. Written after reading the
upstream repo's contents, not guessed from its name. A third file, `comparison.yaml`
(side-by-side against alternatives), is optional -- no live entry has one yet.

## Adding a new category

Create `categories/<category-id>.yaml` following existing category files.
A category must have at least one `recommended: true` tool before being considered active.

## How entries are maintained

> [!WARNING]
> `ecosystem-scout` and `capability-auditor` are NOT IMPLEMENTED. They are named four times
> across this repo's docs and zero times in code -- no workflow, no cron, no script. Every
> entry below was written by hand at initial setup and nothing has reviewed them since.
> Measured 2026-11-01: all 11 entries sat at `last_verified: 2026-04-09` for 206 days, past
> this document's own 90-day flag, because the mechanism that was supposed to flag them was
> a sentence rather than a program. Treat the next two bullets as the intended design, not
> as a description of what runs.

- INTENDED: `ecosystem-scout` proposes new entries quarterly → `capability-auditor` reviews → merged here
- INTENDED: `last_verified` updated when a tool is reviewed

What ACTUALLY runs, as of 2026-11-01:

- `FamilyPAI/scripts/upstream-movement-feed.py`, weekly, appended to the existing lane-B cron
  line. It records every entry's upstream head SHA and date, compares them against the
  `upstream_head` pin in each `meta.yaml`, and measures how far behind each `upstream_fork` is.
  Actionable rows land in a snapshot feed read daily by `FamilyPAI/scripts/parked-trigger-watch.py`,
  which raises a YODO signal on transition. A re-verification pass is still a human session;
  what is automated is NOTICING that one is due.

> [!NOTE]
> DESIGN POINTER (not implemented): `FamilyPAI/MEMORY/WORK/20261030-230237_github-target-grill-
> and-source-repo-register/targets/T02-awesome-free-llm-apis.md` (HARVEST verdict, grilled
> 2026-11-01) found a sharper pattern than the feed above. `mnfst/awesome-free-llm-apis` runs a
> daily per-FACT probe (`agents/provider-sync.md`, `scripts/verify-providers.js`) that classifies
> each HTTP outcome as EVIDENCE or NOISE against a written table before editing any row, plus a
> separate `scripts/check-sources.js` pass that stores the exact quote used as proof of a prose
> claim (context window, pricing, feature list). `upstream-movement-feed.py` above answers "has
> the project moved"; it does not answer "is a specific claim inside a still-live entry still
> true" -- that is FamilyPAI's N04/N05/N15 (see that thread's `NEEDS.md`), still open. No code
> landed here for this note; it is a forward pointer, not a build.

- `status: deprecated` when a tool is no longer maintained or superseded. A fork of ours being
  stale is OUR failure, not upstream's, and is never grounds for deprecating an entry.
- Tools with `maintained_by: company*` are not forked (low deletion risk)
- Tools with `maintained_by: community*` that we RUN (`runs_on`) carry deletion insurance in `upstream_fork`: a
  household mirror (FamilyPAI `scripts/repo-mirror.py archive`, weekly, liveness row repo-mirror-archive-ok) or a fork in
  the parent PersonalAI account. The mirror survives a takedown that removes a whole GitHub fork network (W558, 2026-12-08).
  Creating that fork is not the end of the job: 5 forks were created 2026-04-08/16 and never
  pushed to again, while this README claimed "Fork sync is automated monthly". A fork protects
  against deletion; only the feed above protects against drift.
