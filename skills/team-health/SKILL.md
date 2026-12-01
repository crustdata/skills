---
name: team-health
display-name: Team Health
category: more
icon: heart-pulse
summary: "Check a startup's team: headcount trend, who joined and left by team, senior exits, tenure and open roles."
sample-prompts:
  - "Check Retool's team health over the last 12 months"
  - "Is the team at vanta.com healthy? Show joiners vs leavers by function and any senior departures"
  - "Before our board meeting: headcount trend, attrition and leadership turnover at mercury.com, with a one-line verdict"
description: >
  One company in, a small team-health dashboard out: the 12-month headcount trend, people who joined vs left by
  function (engineering, sales, marketing and more), senior departures (directors, VPs and C-level) with where they
  went, average tenure, open roles, and one plain verdict line where every clause is a number. Use for investor due
  diligence, portfolio monitoring, pre-investment checks, board prep, competitor teardowns, attrition and churn
  analysis, leadership turnover, "is this startup healthy", "who left X" or "is X hiring or shrinking".
---

# Team Health

Input: one company (a domain is best). Output: a PNG dashboard, the numbers behind it, a one-line verdict and the
cost.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools used: `crustdata_company_search_db_v2`,
`crustdata_company_enrich_v2`, `crustdata_people_search_db_v2` and `crustdata_job_search`. Arguments go inside
`params`. Add `format: "json"` to every search; people pages that return careers also pass `truncate: false`.
Python 3 with a local Chrome, Chromium or Playwright for the PNG (optional; without one the dashboard is written as
HTML).
Pass `user_query` (the user's request, verbatim) on every call that accepts it; `crustdata_credit_costs` and
`crustdata_credits_check` take no params.

## Credits and stops

At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates; never quote prices
from memory. Estimate a call as rate × rows (+ premium groups): people search bills its premium groups
(experience, education, skills, professional_network and so on) per result, once for filtering and again for
returning; company search bills headcount, funding and followers the same way. Use the rate card's numbers.
`limit: 0` counts, aggregations and empty results are free. `spent` is the sum of each response's
`credits.spent_this_call` (or the `_credits: spent X this call` footer for tools that only report there), never a
formula.

Before each step, estimate its cost from the rates and skip the step if it would take `spent` past `maxCredits`
(default 10). List every skipped step in `stops`.

- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session. A 403 on the endpoint itself: skip that step and say it isn't on
  the account.
- 402 (`stopped: "out_of_credits"`): out of credits. Stop, deliver what was found, and say what it spent.
- 429: wait and retry once. 5xx: retry once, then report the gap and carry on.
- A 403 on a step's endpoint: add the step to `noAccess`, skip its tile, render the rest, and say in one line which
  part is missing and to ask the Crustdata contact to enable it.

## 1 · Find the company, then ask

Strip the domain to its host (no `https://`, no `www.`, no path, lowercase).
`crustdata_company_search_db_v2` with `filters: {"field": "basic_info.primary_domain", "type": "=", "value":
"retool.com"}`, `sorts: [{"field": "headcount.total", "order": "desc"}]`, `fields: ["crustdata_company_id",
"basic_info.name", "basic_info.primary_domain", "basic_info.logo_permalink", "headcount.total"]`, `limit: 1`. The
returned `primary_domain` must equal the domain. If it doesn't, or nothing comes back, ask for the right domain;
never guess.

The estimate, by step, from the rates: the enrich rate for the headcount series; the people-search rate × 32 rows
for the counts (free when 0); × up to 25 rows for senior departures; × up to 40 for the joiner sample; × up to 100
for the tenure sample; the job-search rate × 8 for open roles; plus the experience premium group, filtered on in
almost every people call (each sample is capped at the matching count, so small companies cost less). Then ask,
in one message:

> Retool (407 people). The full check costs about <estimate> credits: <a> for the headcount series, <b> for joiner
> and leaver counts, <c> for senior departures, <d> for two samples (internal moves, tenure), <e> for open roles.
> Go ahead, or cap it?

If the prompt gave a budget, skip the question and use it as `maxCredits`.

## 2 · Pull

`X` is the company id. `months` is 12 unless asked. `cut` is today minus `months` × 30.44 days (`YYYY-MM-DD`). `T` is
`{"field": "assessment.authenticity.tier", "type": "=<", "value": 1}` (verified profiles only). The senior levels
are `Director`, `Vice President`, `CXO`, `Owner / Partner`. Two filter shapes, each an outer `and`:

- `J(extra)` (joined in the window): an inner `and` of `experience.employment_details.company_id` `=` X,
  `experience.employment_details.start_date` `=>` cut and the extra leaves; then `T`.
- `L(extra)` (left in the window): an inner `and` of `experience.employment_details.company_id` `=` X,
  `experience.employment_details.end_date` `=>` cut and the extra leaves; then
  `{"field": "experience.employment_details.current.company_id", "type": "not_in", "value": [X]}` (not there now,
  so internal moves are not counted as leaving); then `T`.

The inner `and` makes company, date and level match the same job entry. For example `L()` for Retool:

```json
{"op": "and", "conditions": [
  {"op": "and", "conditions": [
    {"field": "experience.employment_details.company_id", "type": "=", "value": 1234},
    {"field": "experience.employment_details.end_date", "type": "=>", "value": "2025-11-30"}]},
  {"field": "experience.employment_details.current.company_id", "type": "not_in", "value": [1234]},
  {"field": "assessment.authenticity.tier", "type": "=<", "value": 1}]}
```

1. **Headcount series** (the enrich rate). `crustdata_company_enrich_v2` with `crustdata_company_ids: [X]` and `fields:
   ["basic_info.name", "basic_info.logo_permalink", "basic_info.year_founded", "headcount.total",
   "headcount.timeseries", "funding.total_investment_usd", "funding.last_round_type",
   "funding.last_fundraise_date"]`. The company is at `[0].matches[0].company_data`. `headcount.timeseries` is
   weekly `{date, employee_count}`. Drop readings with no count and readings before today minus (`months` + 1) ×
   30.44 days. Keep the last reading in each calendar month as `{month: "YYYY-MM", n}`, sorted by month.
2. **Counts** (32 calls, rate × 1 row each, free when 0). `crustdata_people_search_db_v2` with `fields:
   ["crustdata_person_id"]`, `limit: 1`; read `total_count`. Make them in parallel if the client allows.
   - `current`: an `and` of `experience.employment_details.current.company_id` `=` X and `T`.
   - `seniorNow`: an `and` of (an inner `and` of `experience.employment_details.current.company_id` `=` X and
     `experience.employment_details.current.seniority_level` `in` the four levels) and `T`.
   - `joiners`: `J()`. `leavers`: `L()`.
   - one `L()` per senior level, with `experience.employment_details.seniority_level` `=` the level.
   - one `J()` and one `L()` per function, with `experience.employment_details.function_category` `=` it:
     Engineering, Sales, Marketing, Customer Success and Support, Operations, Product Management, Finance, Human
     Resources, Research, Arts and Design, Legal, Consulting.

   Skipped or failed measurements are `null`, including dependent metrics. Skip calls whose required inputs are unknown.
3. **Senior departures** (up to 25 rows). `L()` with `experience.employment_details.seniority_level` `in` the four
   levels, `limit: 25`, `truncate: false`, `fields: ["basic_profile.name",
   "experience.employment_details.current.name", "experience.employment_details.current.title",
   "experience.employment_details.current.crustdata_company_id", "experience.employment_details.current.start_date",
   "experience.employment_details.past.name", "experience.employment_details.past.title",
   "experience.employment_details.past.crustdata_company_id", "experience.employment_details.past.seniority_level",
   "experience.employment_details.past.start_date", "experience.employment_details.past.end_date"]`.
   `total_count` is `seniorLeft`. Per person, from the `past` entries at X with a start date: the one with the
   latest end date gives `title`, `seniority` and `left` (end date, `YYYY-MM-DD`); `tenure` is years from the
   earliest start there to that end, one decimal; `next` is the `current` role with the earliest start on or after
   that end month, as `{title, company}`, else null. Drop people with no title there. Sort by `left`, newest first.
4. **Joiner sample** (up to 40 rows). `J()` with `limit` = the smaller of 40 and `joiners`, `truncate: false`, `fields:
   ["experience.employment_details.current.crustdata_company_id", "experience.employment_details.current.start_date",
   "experience.employment_details.past.crustdata_company_id", "experience.employment_details.past.start_date"]`. A
   promotion opens a new job entry, so a joiner with any entry at X (current or past) that started before `cut` is
   an internal move. `internalShare` = internal moves / people returned, two decimals (`joinerSample` is the number
   returned). Skip when `joiners` is 0 (share 0).
5. **Tenure** (up to 100 rows). The `current` filter, same four `fields` as step 4, pages of `limit: 25` (bigger pages
   with full careers run to megabytes), passing `next_cursor` until you have the smaller of 100 and `current`, or a
   page comes back empty. Per person: years from the earliest start at X (current or past; a promotion does not
   reset it) to today. Drop negatives. `tenure` = `{sample, avg, median, over2}`: average and median (the middle
   value of the sorted list, index floor(n/2)) to one decimal, `over2` the percent with 2+ years, rounded.
6. **Open roles** (up to 8 rows). `crustdata_job_search` with `filters: {"op": "and", "conditions": [{"field":
   "company.basic_info.crustdata_company_id", "type": "=", "value": X}, {"field": "metadata.date_added", "type":
   "=>", "value": <today minus 60 days>}]}`, `fields: "title,category"`, `limit: 8`.
   Read flat `job_listings[].title`; `open` = `{total: total_count, since, titles}`.

## 3 · Compute the verdict

Use only known inputs and nonzero denominators. Omit unsupported verdict clauses and bars; with no supported
verdict, use `"Insufficient data"` and `tone: "unknown"`. Health labels also require their inputs to be known.

- `joined` = round(`joiners` × (1 − `internalShare`)). Per function, `joined` is scaled the same way and `left` is
  the raw count. `byFunction` keeps functions with any joiner or leaver, sorted by joined + left, biggest first.
- `first` and `last` are the first and last points of `series`. `change` = 100 × (last − first) / first, one
  decimal. `attrition` = round(100 × left / average of first and last); with no series, use `current`.
- `seniorShare` = round(100 × seniorLeft / (seniorNow + seniorLeft)).
- `check`: `seriesNet` = last − first, `indexNet` = joined − left. `mismatch` is true when they differ by more than
  the larger of 25 and 30% of `last`.
- Trend: `Shrinking` if change is −5% or worse, `Growing` if +10% or more, else `Flat`. Leaders leaving
  (`bleeding`) when seniorShare is 30% or more.
- `tone`: `warning` if change is −5% or worse or bleeding; `healthy` if change is +10% or more, attrition under 25%
  and not bleeding; else `mixed`.
- `verdict`: the trend (plus " and losing its leaders" when bleeding), a colon, then these clauses joined by
  commas: "headcount down 10.5% in 12 months (455 to 407)"; "176 left vs about 95 joined"; "32 directors and above
  left, 6 of them C-level" (C-level is the CXO leaver count, counted, never named). End with "Still hiring: 16
  roles posted in the last 60 days." or "No new roles posted in the last 60 days." Leave out a clause whose numbers
  are missing.
- `headline`: the dates only, "Nov 2025 to Nov 2026" (month of `cut` to this month). The verdict goes in the report
  to the user, never as a public headline about a named company.
- `cTitlesInSample`: which of CEO, CFO, CTO, CPO, CMO, CRO, COO appear in the senior sample's titles.
- Under 20 people at the company: counts are small; say so and leave `byFunction` empty.

## 4 · Check, then render

- `check.mismatch: true` means the headcount series and the person index disagree by a lot. Say so, and lead with
  the person-index numbers. A drop of 70%+ in a month is a data break, not a layoff: never put it in the verdict.
- Before a name goes on an image, check the move on the open web (press release, the new company's site). Put the
  one you could confirm in `highlight` as `{text, sources}`. Profile-only moves stay in `senior`, with surname
  initials ("Todd G."), and are not drawn.
- Check the headcount trend against one outside source if you can (Revelio Labs, press about layoffs) and write
  what you checked, with URLs, in `notes`.

Save the result as `result.json` in this shape (render.py reads `company.name`, `company.logo`,
`window.months`, `headline`, `series`, `byFunction`, `seniorByLevel` and `highlight.text`; the rest is for the
report):

```json
{
  "verdict": "Shrinking: headcount down 10.5% in 12 months (455 to 407), 176 left vs about 95 joined, ...",
  "headline": "Nov 2025 to Nov 2026", "tone": "warning",
  "company": {"id": 1234, "name": "Retool", "domain": "retool.com", "logo": "https://...", "headcount": 407},
  "window": {"from": "2025-11-27", "to": "2026-11-27", "months": 12},
  "series": [{"month": "2025-11", "n": 455}, {"month": "2026-11", "n": 407}],
  "change": -10.5, "joined": 95, "left": 176, "joinedRaw": 173, "internalShare": 0.45, "joinerSample": 40,
  "attrition": 41,
  "byFunction": [{"fn": "Sales", "joined": 21, "left": 52}, {"fn": "Engineering", "joined": 26, "left": 47}],
  "seniorByLevel": {"Director": 19, "Vice President": 6, "CXO": 6, "Owner / Partner": 2},
  "cTitlesInSample": ["CFO", "CRO"],
  "verifiedNow": 380, "seniorNow": 60, "seniorLeft": 32, "seniorShare": 35,
  "senior": [{"name": "Todd G.", "title": "Chief Revenue Officer", "seniority": "CXO", "left": "2026-10-01",
    "tenure": 0.9, "next": {"title": "Chief Revenue Officer", "company": "Valerie Health"}}],
  "highlight": {"text": "Among them the CFO, ... now CFO at Peregrine", "sources": ["https://..."]},
  "tenure": {"sample": 100, "avg": 2.5, "median": 2.3, "over2": 56},
  "open": {"total": 16, "since": "2026-09-28", "titles": ["Head of Legal"]},
  "check": {"seriesNet": -48, "indexNet": -81, "mismatch": false},
  "notes": "Checked: ... with URLs",
  "spent": 8.1, "estimate": 8.2, "maxCredits": 10, "stopped": null, "noAccess": [], "complete": true, "stops": []
}
```

`byFunction` uses the function names as returned (render.py shortens Customer Success and Support, Product
Management, Human Resources, Arts and Design). Unavailable counts are `null`. Then:

```bash
python3 scripts/render.py result.json team-health.png
```

The dates as the only subtitle. Then three columns, each labelled as what it is: profiles on record over the
window, joined vs left for the top 4 teams, and senior departures in our data counted by level, with the one name
you confirmed on the web. Average tenure goes in the report. Open the PNG at about 750px wide before sending it.
Without a shell, give the numbers as text.

## 5 · Report

The image, then the verdict line as written, then two lines: which teams lost the most people, and average tenure
and open roles. Mention where senior people went only for moves you confirmed. Name any skipped or no-access part
in one line. End with the cost as the sum of `spent_this_call`: `Used N credits.` No advice the numbers can't back ("they will miss their plan"): state
the numbers.

## Example

`examples/retool.json` and `.png` (Nov 27, 2026), Nov 2025 to Nov 2026: profiles on record went from 455 to 407
(down 10.5%), 176 left and about 95 joined, sales lost 52 and gained 21, engineering lost 47 and gained 26, and 32
directors and above left in our data (6 C-level, 6 VPs, 19 directors). 16 roles posted in the last 60 days, average
tenure 2.5 years. Checked on the web: Revelio Labs also has Retool down about 12%, and the CFO of 5 years became CFO
of Peregrine in Jul 2026. 8.1 credits.
