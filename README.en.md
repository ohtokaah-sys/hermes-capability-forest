> Translation of the full README. Chinese source: README.md (authoritative).

# hermes-capability-forest · capability map (evidence layer)

## What this is

One page per capability, answering four questions:

1. **What it can do** (the business problem + enforcement rules)
2. **What happens when it breaks** (failure modes, and whether a failure is loud or silent)
3. **What to change to move it to another Agent** (portability)
4. **Where the evidence is** (file / line number, or the corresponding plugin package)

A capability page is not a feature list; it is the working paper for why this system can be trusted.

## How to run it in 5 minutes

```bash
make ci               # the whole gate set: unit tests → baselines → index freshness → page-top summary → review deadline → Top10 → evidence ratio → links/sections/anchors
make evidence         # runs just "verifiable evidence ratio + public anchor list" (reads every item live; red means the prose has drifted from the artefact)
make summaries-check  # runs just the "10 minutes" summary block at the top of each page (exactly 3 lines per page, each line ≤40 characters, the ②-line fragment must appear in that page's body)
```

Expected last lines (measured 2026-12-15; the numbers move as pages are added or removed — always take the command's real output as authoritative, this page does not hard-code them):

```
OK 文档声明与实际一致（grandfather 0 条，stale 0）                                  ← last line of make ci
pass=3 fail=0 skip=0 of 3 checks                                                    ← the pass= line of make ci (not the last line)
OK evidence_ratio：比例行、正表、缺口表三者与仓库实物一致（含目标文件实物核对）        ← last line of make evidence
OK 摘要块闸：pages=46 blocks=46 max_chars=40（逐页 3 行，②片段全部在本页正文出现）    ← last line of make summaries-check
```

When the repo is cloned on its own with no sibling `qing-plugins`, the anchor item is handled as `SKIP` and **does not count as passing** — the definition and the measured real output live in one place, "How to run it when cloned on its own"; they are not restated here.

## What it can do

- **Judge whether this stuff is real**: the four columns of the catalogue table in `INDEX.md` (`public description / public implementation / runnable example / internal evidence`) put on the table the layer at which each capability's evidence stops; the gaps are in the numbers, not in adjectives.
- **Copy one design**: each page's `pattern` section (practice and its enforcement rules) plus its "failure modes" section can be lifted wholesale — read those two first, then decide whether the evidence is worth reading.
- **Move it to another Agent**: the "portability" section on each page plus the L0–L3 layers in `capabilities.layers.json` give you the list of points to replace, directly.
- **Re-run the check**: one `make ci` collapses "what the docs claim ↔ what the repo actually holds" into red/green; the derived views (`capabilities.index.json`, the INDEX Top10) are script-generated, and `--check` compares them byte for byte.

## What it cannot do (stated up front, before you read on)

- **`[内部]` (internal) anchors cannot be checked**: they point at a private deployment whose paths do not exist in the public repo; `make ci` skips them as `SKIP anchors` and they **do not count as passing** (counts as printed in the real output of `make anchors`).
- **This repo does not prove that a capability works**: the number of cases in `tests/` that directly assert a capability page's judgement **is still 0**; what `make ci` checks is summary blocks / anchors / sections / index consistency, not capability usability. The single runnable example is CM-01 (in this repo `examples/cm01/run.sh`, 10 accept/reject cases + 1 fail-closed probe, last line `SUMMARY cm01 pass=11 fail=0 of 11`; outside the repo, `quickstart/check.sh` with 5 cases + 19 assertions in `packages/destructive-gate/tests`).
- **No "consistent with the neighbouring repos" claim**: each repo's definitions are verified separately; the differences are in "Relationship to the other repos".
- **`/tmp` literals inside the repo**: the work tree still carries several lines of `/tmp` literals (usage examples in the headers of 5 scripts under `tools/`, the how-to text in the body of `capabilities/CM-21.md` and `CM-25.md`, and this README line itself; `tests/` has 0 hits), plus 1 more at `examples/cm01/cases.json:64` (a `.json` file, outside the scope of the command below). These are for demos and tests, not deployment dependencies — on the deployment side, `TMPDIR` is the whole story. Re-run:
  `git grep -c "/tmp" -- '*.md' '*.py' | awk -F: '{s+=$2}END{print s}'` → reads **9** right now (README self-counts 2: 1 in this paragraph's prose + 1 for the pattern string in the command; non-README 7); to exclude the README use `git grep -c "/tmp" -- '*.md' '*.py' ':!README.md'` → 7. The numbers move with the wording; always take the command's real output as authoritative.

## Where the evidence is

> **Verifiable evidence ratio (produced by the command, do not copy by hand)**: of 46 capabilities: 3 publicly verifiable / 43 internal evidence (anchor level: 9 "- 证据：" lines that do not carry [内部]).
> Definition = `python3 tools/evidence_ratio.py` (the same gate as inside `make ci`; if a number drifts it goes red immediately): page level — if every "- 证据：" line on a page carries `[内部]` ⇒ internal evidence; if at least one does not ⇒ publicly verifiable. The item-by-item anchor list is in [EVIDENCE_PUBLIC.md](EVIDENCE_PUBLIC.md): it takes anchors an outside reader can re-run unaided, and anchors that cannot be checked go into a separate "gaps" list stating that `[内部]` should be added.
> **"3 publicly verifiable" is a nominal definition — do not read it as "every claim on those 3 pages has been publicly proven"**: 3 = pages that have **at least one** public anchor; the other claims on those pages may still sit in the gap table, propped up by "should add `[内部]`". At present `CM-31` records 1 gap and `CM-40` records 3 gaps (`CM-01` has none); item by item in the gap table of [EVIDENCE_PUBLIC.md](EVIDENCE_PUBLIC.md); gap row count, read live: `python3 tools/evidence_ratio.py | grep '正表 .* 缺口 .* anchors_public'`.

- **The conclusion line**: the first line quoted in the block at the top of this section (produced by the command, compared verbatim by `make evidence` — copy it by hand and the gate goes red; `tools/evidence_ratio.py` searches the whole text for the line containing "条能力中：", so the section it sits in does not matter to the gate — but it appears in one place and nowhere else).
- **The item-by-item list**: [EVIDENCE_PUBLIC.md](EVIDENCE_PUBLIC.md) — the main table = anchors an outside reader can re-run unaided; the gap table = anchors that cannot be checked, plus where `[内部]` should be added; the row counts of the two tables must sum to the anchor-level total (the row-count identity gate in `tools/evidence_ratio.py`).
- **Machine-readable**: `capabilities.index.json` (derived view, generated by `make index`, freshness checked by `index-check`) + `capabilities.layers.json` (the human-judgement source for L0–L3).
- **The full gate**: `make ci` (anchors / links / sections / evidence ratio).

> **Desensitization notice**: this repo is a public subset. Identifiable details — household scenarios, client industries, intranet addresses, model and vendor designations, money amounts — have been replaced with category descriptions, and **not a single capability entry has been deleted**; the top of each page states what was replaced on that page.
> **The `[内部]` marker**: when an evidence anchor belongs to the private deployment it is written as `[内部] 路径:行号（私有部署，不公开核验）` — the structure is kept, and it does not point at a reachable path. Any path without `[内部]` can be checked directly in this repo or in `qing-plugins`.
> **English**: this repository is a desensitized public subset. Identities, client industries, internal addresses and model names are replaced by categories; the capability set itself is not trimmed. Anchors marked `[内部]` belong to a private deployment and are not publicly verifiable.
>
> **Public boundary (four parts · each neighbouring repo's definitions verified separately, with no claim of "consistency")**
> **Public**: the enforcement rules, failure modes, portability and evidence-anchor structure (desensitized filenames / line numbers) of every capability page. **Page counts are not copied by hand**: take `ls capabilities/*.md | wc -l` as authoritative.
> **Not public**: the source code and configuration of the private deployment, credentials, identifiable household and client details, intranet addresses and model / vendor designations, money amounts.
> **Reproducible**: the judgements in the entries can be moved straight onto your own Agent; three commands can be re-run — `make ci` (anchors / links / sections / evidence ratio), `make anchors` (checks non-internal anchors against `qing-plugins`; counts as printed in the `anchors=` real output) and `make citations` (checks the citation registry of the sibling `hermes-progressive-disclosure`: it looks for that public repo name first, then also accepts the local alias `pd-repo`).
> **Not reproducible**: the private implementations the `[内部]` anchors point at (the paths do not exist on this machine, and no path checking is done in-repo); pages marked 「机械」 (mechanical) have had a mechanical sensitive-word scan and nothing more — no page-by-page human read (page counts from the 「机械」 row of the sign-off table in INDEX.md; see "Public set and sign-off").

## How to read it

- If you just want to see which capabilities exist: read [INDEX.md](INDEX.md); capability pages are grouped by cluster (page and cluster counts as given by that file's table, not copied into this README).
- If you want to copy a design: read the **pattern** and **failure modes** sections of each page first, then decide whether the evidence is worth reading.
- If you want to verify: skip the ones carrying `[内部]`. The real output of `make anchors` is the definition — **the values below are just the current real output; after pages or anchors are added or removed, the command's last line governs**:
  `anchors=6  hit=6  missing=0  out_of_range=0  skipped_internal=13  content_checked=1  content_warn=0  content_skipped=2`,
  read the three numbers separately and **do not add them up**:
  - `anchors=6`: 6 anchors that do not carry `[内部]` and start with `packages/`, each checked for "target file exists + line number within the file's line count", and all of them found in the corresponding package in `qing-plugins`;
  - `skipped_internal=13`: 13 `packages/…` anchors that carry `[内部]`, skipped and not checked (**it is not** the case that all 13+6=19 were verified);
  - `content_checked / content_warn / content_skipped`: 3 of these carry `:N` and get an extra "content anchor" — the code symbol written in brackets on the same line (e.g. `_is_enabled()`) must appear within ±2 lines of the target line, otherwise it prints `WARN_CONTENT` (a warning, not red, so that the same symbol written in an adjacent block is not falsely struck); a line with no symbol counts as `content_skipped` and **does not count as passing**.
  - Workspace paths `<workspace>/…`: 17 in total, every one carrying `[内部]`; they are leads and are not path-checked; paths such as `skills/`, `scripts/`, `cron/` work the same way and belong to the private deployment. Counting is over the backticked anchors in `capabilities/*.md` (recompute: `grep -o '<workspace>' capabilities/*.md | wc -l` gives 18, minus 1 non-backticked anchor gives 17; locate that 1 with `grep -n '<workspace>' capabilities/*.md | grep -v '\[内部\]'`).
  Prerequisites for re-running: `make anchors` needs a sibling clone of `qing-plugins` (different layout: `make anchors QING_PLUGINS=/path/to/qing-plugins`); `make citations` is a cross-repo check and needs a sibling clone of `hermes-progressive-disclosure` — it looks for the public repo name `../hermes-progressive-disclosure` first, then falls back to the older local copy name `../pd-repo`, and errors out when neither exists; if the directory goes by neither name, use `make citations PD_REPO=/path/to/hermes-progressive-disclosure`. With the directory missing, both commands FAIL outright and print a clone hint (the Makefile recipe does `exit 1`, and `make` itself reports the failure as **RC=2** — measured: `make anchors; echo RC=$?` and `make citations; echo RC=$?` both return 2, not 1), with no traceback and no silent skip: no pass is handed out, and nothing masquerades as passing.

### Three reading paths: 5 / 15 / 60 minutes

Same repo, three reader budgets. Every token figure is a **rough estimate** — definition = the byte count from `wc -c` ÷ 4; a Chinese page actually runs about 1 token per 1–1.5 bytes, so real consumption comes out **higher** than this column, and it must not be used as a billing basis. **The byte column reports orders of magnitude, not hard-coded exact values**: all three rows count `README.md` itself in the denominator, so one changed line in the README moves the number. Rounding: bytes rounded to the nearest ten thousand by value, tokens likewise (thousand / ten-thousand, one decimal place). Iteration 8 copied an exact value by hand once (327823 in the 60-minute row) while the snapshot recomputed on the spot gave 327764 — 59 bytes apart, purely the drift you get after hard-coding. For exact values run the three commands below, do not copy the table.

| Path | What to read | Bytes (`wc -c`, rounded to the nearest ten thousand) | Rough token estimate (order of magnitude, ÷4) |
|---|---|---|---|
| 5 minutes | `README.md` + `INDEX.md` + `capabilities/CM-01.md` (the single page that has both a public implementation anchor and an out-of-repo runnable example — look at it first to see the shape) | ≈30k | ≈8k |
| 15 minutes | the 3 above + `capabilities/CM-33.md` (judgement-point-level consistency checking, the page with the densest depth points) + `capabilities/CM-38.md` + `capabilities/CM-40.md` + `capabilities.index.json` (machine-readable index) | ≈70k | ≈17k |
| 60 minutes | the 7 above + the remaining 42 capability pages (all 46 pages) + `tools/*.py` (8 scripts; the gates and the generators are all in there) | ≈330k | ≈82k |

Recompute (one command per path, no hand-copied numbers):

```bash
cat README.md INDEX.md capabilities/CM-01.md | wc -c                                             # 5 minutes
cat README.md INDEX.md capabilities/CM-01.md capabilities/CM-33.md \
    capabilities/CM-38.md capabilities/CM-40.md capabilities.index.json | wc -c                   # 15 minutes
cat README.md INDEX.md $(ls capabilities/CM-*.md) capabilities.index.json tools/*.py | wc -c      # 60 minutes
```

Every capability page additionally carries a fixed three-line "**10 minutes**" block at the top (what it solves / where the evidence is / what to change when switching stacks), and `make ci` has a gate guarding it: the block must be at the **top of the page** (after the title line and before the body's first `##` section — move it to the foot of the page or stuff it into some section and it goes red), it must be exactly 3 lines, each line ≤40 characters (**40 characters = the text after ①/②/③**: Chinese characters, punctuation and backticks each count as 1, **not counting** the `**10 分钟**：` prefix or the leading `①②③` markers), and the backticked fragment on line ② must appear verbatim in that page's body — so those three lines are not copy, they are an **index that has been checked mechanically**.

## Machine-readable index and portability layers

`capabilities.index.json` is a **derived view that must not be written by hand**: `tools/gen_capability_index.py` scans `capabilities/CM-*.md`, merges the layer from `capabilities.layers.json` and generates it (sorted by numeric id, indent 2, UTF-8 without BOM, no timestamps — re-running produces byte-identical output).

- If you change a capability page (title / depth-point status / evidence anchors) or change a layer → run `make index`, so that the index diff becomes part of the same commit.
- `make ci` contains an `index-check`: after regenerating, `git diff --exit-code capabilities.index.json`, and if it is not fresh it goes red — **the derived view must not drift from its source**; an index that stays in the working tree and never enters version control is red as well.
- Field definitions, one by one (if a page does not have it, write `null`; the script neither fills in nor guesses): `depth_points` = statistics over the page's "- 证据：…｜状态：…" lines, where `landed` counts 「已落地」 entries; `status_lines` = a categorical count of the status text on those lines; `evidence.public_anchors` = the number of anchors inside backticks that start with `packages/` and contain no ellipsis; `evidence.internal_anchors` = the number of anchors inside backticks that start with `[内部]`; `sign` = from `- 签字：X` on the page when present, otherwise from the 「处理」 column of the INDEX.md table, `null` when neither exists; `owner` / `review_due` = the reviewer and due date carried over unchanged from `capabilities.layers.json` (`YYYY-MM-DD`; **a missing field is red, with no default as a backstop** — a backstop would silently launder "nobody has claimed this" into "someone is responsible").
- Review deadline (`review-due-check`): an L3 「暂判未证」 (provisionally judged, unproven) entry does not just hang there because it cannot be judged — an L3 entry's `review_due` must be within **90 days** and L0–L2 within **180 days**; past due or outside the window is red across the board and prints the count of expired items plus the id list. The comparison date is **hard-coded to 2026-12-15** (a constant at the top of `tools/check_review_due.py`, it does not read the system clock), so a different day or a different machine reaches the same conclusion — which is what lets red/green serve as acceptance evidence.
- These numbers mean the same as the manual table in INDEX.md (measured 2026-12-15: 46/46 rows equal column by column; the last line of `python3 tools/gen_capability_index.py` is `landed=367/387`, consistent with the sum from INDEX.md).

`capabilities.layers.json` is a portability-layer mapping **judged by hand once**, and it is the single human source for layers (capability page bodies do not carry a layer, so that two places cannot each tell a different story):

| Layer | Meaning |
|---|---|
| L0 | Pure methodology: the deliverable is a textual judgement (process / checklist / rating method / way of writing); following the document is enough |
| L1 | Pure function + CLI: the deliverable is a piece of code that runs standalone, input in, conclusion out, attached to no host event point |
| L2 | Needs a hook runtime: the enforcement rules are portable, but "taking effect" depends on a host event point (before a tool call / before sending / after output / scheduled run / session entry) or a host tool (search / browser / model / delivery exit) |
| L3 | Bound to a specific runtime: correctness depends on a specific product surface (web front end / desktop shell / mobile client / gateway / channel protocol / tunnel / private service); **entries where the page shows a description and nothing more, and the layer cannot be judged, go here too, marked 「暂判 L3（未证）」** — better to over-estimate than to guess it down to L1 |

Layers are counted by "what has to be moved", not by "which local commands acceptance happens to use" (swapping the acceptance commands for another environment does not raise the layer). The judging definition is written layer by layer in the `rubric` of `layers.json`, and item by item in each `reason`; a `reason` that starts with 「暂判 L3（未证）」 is an entry that cannot be judged yet and is handled by over-estimating (recompute the count: `grep -c '"reason": "暂判 L3（未证）' capabilities.layers.json`; note the rubric contains the same wording once, so do not count with a grep that lacks `"reason"`), and once the runtime details arrive it should be re-reviewed as L1/L2.

The id set must be **strictly equal** to the capability pages: one missing (the page has it, the layers do not), one extra (the layers have it, the page does not), a layer value outside L0–L3, an empty `reason`, a missing `owner`/`review_due` or an illegal date, a page with no title line, a filename that disagrees with the id in the body — the generator exits non-zero every time and names the id / file (a missing source is not allowed to "come out green while counting one fewer"). Per-layer counts are on the script's last line, `layers[L0=… L1=… L2=… L3=…]`; this README does not copy them by hand.

## Public set and sign-off

| Item | Count |
|---|---|
| Capability pages, total | 46 |
| Signed off after a page-by-page human read | 13 |
| Mechanical scan CLEAN (no page-by-page human read) | 33 |
| Public total | 46 |

Counting definitions (**re-runnable; the numbers change as pages are added or removed — take the command's real output as authoritative**): page total `ls capabilities/*.md | wc -l`; human-signed / mechanical counted by rows of the INDEX.md table (`grep -cE '\| 人签 \|' INDEX.md` includes 1 summary-table row, so the actual page count = that number − 1; likewise for mechanical); depth-point sums `awk -F'|' '/CM-[0-9][0-9]/{gsub(/ /,"",$4);split($4,a,"/");l+=a[1];t+=a[2]} END{print "landed="l" total="t" missing="t-l}' INDEX.md`. The values in this table are the real output from 2026-12-13; where they conflict with the commands, the commands win.

Sign-off threshold (missing any one and it does not pass): `public.ok` + `public.signed` + a reader + the reading date + no sensitive words in the body (or a desensitization note already present). Pages containing household / client / intranet words get a page-by-page human read; the remaining pages pass after a mechanical scan comes out CLEAN — how many pages in each class is in the sign-off table above (not copied again here), and the index marks each entry `人签/机械` (human-signed / mechanical), the two never mixed.

## What changes every month

Refreshes of this repo are **manual**: regenerate from the source data → pass the desensitization sign-off threshold → push to `master`; the diff is that commit's change (pages added or rewritten, sign-off status changes, gap-count changes). A diff means the repo is still maintained; a long stretch with no diff will be noted on this line.

## Boundaries

- The capability pages here are a **subset of the capability list** (page counts in the table above, commands authoritative), not all of it; a further 558 components are covered by no capability page, a known gap (that number is taken from the private source before regeneration and cannot be recomputed inside the public repo: **not reproducible after desensitization**).
- The depth-point total, the landed count and the unimplemented count are summed from two columns of the INDEX.md table (command in the "Public set and sign-off" section; current real output `landed=367 total=387 missing=20`, commands authoritative) — the unimplemented ones are listed in each page's status, not hidden.
- Most capabilities are bound to the Hermes runtime; each page writes out its replacement points one by one.

## License

MIT, see [LICENSE](LICENSE).

## Relationship to the other repos

- Why it is designed this way: `hermes-qing`
- How it is implemented and tested: `qing-plugins`
- The numbers and methods of context engineering: `hermes-progressive-disclosure`

**Cross-repo definitions (with no claim of "consistency")**: the `wide_except` definition is enforced in `qing-plugins`'s `make ci` and nowhere else (authority = `except_reason`: a wide except carrying `# reason:` is allowed; the external `quality_selfcheck` requires 0, the trade-off is in its `KNOWN_LIMITS.md` KL-01). The `tools/*.py` in this repo are not wired to that gate (`grep -rn 'wide_except' . --include='*.py'` currently 0 lines). Differences between the two repos are verified case by case, never hard-coded: `make anchors` (against `qing-plugins`, real output `anchors=…`), `make ci` (this repo's anchors / links / sections / evidence ratio, real output `pass=…`), `make citations` (against the citation registry of the sibling `hermes-progressive-disclosure`).

## How to run it when cloned on its own

`make ci` runs under both layouts (read the `pass=` line for the result, **not the last line** — the last line is a conclusion sentence such as `OK 文档声明与实际一致…` / `OK 仓内检查通过…`; **SKIP does not count as passing**, it marks an item that was not checked):

- **With a sibling `qing-plugins`**: all three items run — anchor checking + links + section structure (an `evidence-check` evidence-ratio gate runs alongside; it reports its own `OK evidence_ratio…` line, does not feed the summary below and does not take up a `pass=` count). Measured real output `pass=3 fail=0 skip=0 of 3 checks` (the numbers on this page are produced by `make ci`, re-measured 2026-12-15);
- **This repo cloned on its own**: cross-repo anchors cannot be checked (the target repo is absent), so it prints `SKIP anchors（跨仓）: 未找到同级克隆 ../qing-plugins`,
  then runs links and section structure as usual; measured real output `pass=2 fail=0 skip=1 of 3 checks` — that item is SKIP and was **not** counted into pass, so do not read 2+1 as 3.
  Under that layout `anchors` is always SKIP and never counts toward pass; to genuinely check this item, get the target repo into a sibling position (or give its path explicitly) and re-run:

  ```
  git clone <qing-plugins remote> ../qing-plugins     # or skip the clone and point at the path directly
  make ci                                            # expect pass=3 fail=0 skip=0 of 3 checks
  make ci QING_PLUGINS=/path/to/qing-plugins         # same as above, for when the path is not a sibling
  make anchors                                       # list the anchors one by one (field and number definitions are in the single place "How to read it"; not copied again here)
  make anchors QING_PLUGINS=/path/to/qing-plugins    # for when you want just the anchors item and the target repo is not a sibling (measured, same as the line above)
  ```

  The `anchors=` figures are printed by `make anchors` and nowhere else; `make ci` does not print them (`make ci > out.txt; grep -n 'anchors=' out.txt` with no match is what confirms it).
  Cloned on its own with no sibling `qing-plugins`, a bare `make anchors` FAILs outright (real output `FAIL anchors: 找不到锚点目标仓 ../qing-plugins` + `make: *** [Makefile:54: anchors] Error 1`, command RC=2, measured 2026-12-15),
  it **hands out no pass and does not masquerade as passing** — which is why `make ci` records that item as SKIP rather than pass under that layout.
