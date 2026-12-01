---
name: executive-search
display-name: Executive Search
category: recruiting
icon: crown
summary: "A leadership brief in, a ranked slate out: leaders who already did the job, with the growth they ran as proof."
sample-prompts:
  - "Run an executive search: VP Engineering for a Series B fintech in Europe who has scaled a team from 30 to 150. Max 50 credits."
  - "Find Heads of Sales in the UK who grew a SaaS company from 50 to 300 people while they were there."
  - "Executive slate for a CFO at a Series C healthtech in Germany: people who took a company from Series A to C."
description: >
  Executive search and leadership recruiting from a brief: the role (VP Engineering, Head of Sales, CFO, CTO),
  the kind of company (fintech, SaaS, healthtech), the funding stage (Series A, B, C), the region and the growth
  the hire must have done before ("scaled a team from 30 to 150"). Returns a ranked slate of verified leaders who
  held that role at a similar company, each with evidence: company headcount when they joined and when they left
  (from headcount history), the funding stage at join and at leave, tenure, and their current role. Plus a slate
  image with faces, company logos and a "scaled X to Y" chip. Counts first, shows the credit estimate, asks for a
  budget, stops hard at maxCredits. Use for "executive search", "exec slate", "leadership hire", "who has scaled a
  team", "VP hire", "find a CTO who did it before", "C-level candidates", "retained search longlist".
---

# Executive Search

Input: a leadership brief. Output: a ranked slate of people who already did the job, each with proof, and a PNG
of the top five.

Reading a company's headcount history (company enrich, billed per company) costs far more than a profile, so the
skill counts first, asks, and only reads the history of the companies most likely to match.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools: `crustdata_people_search_db_v2`,
`crustdata_company_search_db_v2`, `crustdata_company_enrich_v2` and `crustdata_web_search_v2`;
`crustdata_credit_costs` and `crustdata_credits_check` (free, no params) for the rates and the balance. Every call
puts its arguments inside `params`; the two searches also pass `format: "json"`, people searches `truncate: false`.
Keep a running `spent` from each answer's `credits.spent_this_call` (company enrich prints its spend in a
`_credits: spent X this call` footer line instead: read it from there). People rows
come back in `profiles`, companies in `companies`, each with `total_count` and `next_cursor`. Python 3 and Chrome,
Chromium or Playwright for `scripts/render.py`; without a browser the slate comes out as a self-contained HTML
file.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once for this account's rates. Never quote prices from
  memory. Name the billed parts in every estimate:
  - `perPerson`: people search's per-result rate plus the premium groups it filters on or returns (`experience`
    and `professional_network` here), each billed once for filtering and again for returning.
  - `perCompany`: company search's per-result rate plus the premium groups it returns (`headcount` here).
  - `perHistory`: company enrich's rate per company.
  - `perWebSearch`: web search's rate (billed per started block of results).
- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't ask for it again this session. 403 on the endpoint itself: skip that step and say so (see
  "No access, out of credits"). 402: out of credits, stop. 429: wait and retry once. 5xx: retry once, then report
  the gap.

## 1 · Read the brief

Turn the prompt into these fields:

| Field | Example | Notes |
|---|---|---|
| `titles` | `["VP Engineering", "VP of Engineering", "Vice President of Engineering", "Head of Engineering"]` | the role and the titles that mean the same thing at a startup |
| `industries` | `["Financial Services", "Banking"]` | the employer's industry during the stint, as stored. "fintech" means these two |
| `continent` or `country` | `"Europe"` | where the person lives now |
| `fromHeadcount`, `toHeadcount` | `30`, `150` | the growth the brief asks for. No numbers in the brief: use 50 and 250 |
| `stage` | `"series_b"` | optional, the company stage in the brief |
| `pool` | `150` | profiles to read (max 300) |
| `companies` | `20` | companies whose headcount history is read (max 40) |
| `limit` | `15` | slate size |

## 2 · Count (one row billed)

Call `crustdata_people_search_db_v2` with `limit: 1`, `fields: ["basic_profile.name"]` and this filter. The title
and the industry sit in one inner `and` group, so they must match the same job:

```json
{"op": "and", "conditions": [
  {"field": "basic_profile.location.continent", "type": "=", "value": "Europe"},
  {"op": "and", "conditions": [
    {"op": "or", "conditions": [{"field": "experience.employment_details.title", "type": "[.]", "value": "VP Engineering"},
                                {"field": "experience.employment_details.title", "type": "[.]", "value": "Head of Engineering"}]},
    {"field": "experience.employment_details.company_industries", "type": "in", "value": ["Financial Services", "Banking"]},
    {"field": "experience.employment_details.company_headcount_latest", "type": "=>", "value": 90},
    {"field": "experience.employment_details.company_headcount_latest", "type": "=<", "value": 3000},
    {"field": "experience.employment_details.start_date", "type": "=>", "value": "2017-01-01"}]},
  {"field": "assessment.authenticity.tier", "type": "=<", "value": 1},
  {"field": "professional_network.connections", "type": "=>", "value": 100}]}
```

- One `[.]` leaf per title (`[.]` keeps the literal words; fuzzy `(.)` also returns CTOs and "Head of AI
  Engineering"). Leave out the industries leaf when the brief names none.
- Use `basic_profile.location.country` instead of continent when the brief names a country.
- The headcount floor is round(0.6 × `toHeadcount`); the ceiling is 3,000 unless the brief says otherwise.

`total` is `total_count`; `pool` is the smaller of `total` and the `pool` field (max 300); `companies` is the
smaller of the `companies` field (max 40) and `pool`. Estimate: pool × `perPerson` + pool × `perCompany` +
companies × `perHistory` (profiles, a size check per profile, and the headcount histories).

Then ask once, in one short message, unless the prompt already gave a budget:

> 1,367 people in Europe have held a VP or Head of Engineering title at a fintech. Reading 150 of them (150 ×
> `perPerson`), size-checking their employers (150 × `perCompany`) and reading the headcount history of the 20
> best-fitting companies (20 × `perHistory`) costs about <estimate> credits. Go ahead, or set a lower cap? 10
> companies would cost about <estimate with 10>.

If `total` is 0 or tiny, say so, spend nothing more, and suggest one concrete way to widen the brief (a second
title, a wider region, no industry). If the estimate is over half the balance (`account.credits` from
`crustdata_credits_check`), say so.

## 3 · Pull and rank

`maxCredits` defaults to the estimate. Check it before every paid call; a call that would pass it is not made and
`stopped` becomes `"maxCredits"`.

1. **Profiles.** Same tool and filter, pages of up to 50 (fewer on the last page, so you stop at `pool`), passing
   `next_cursor` back as `cursor`, with these fields:

   ```json
   ["crustdata_person_id", "basic_profile.name", "basic_profile.profile_picture_permalink",
    "basic_profile.location", "social_handles.professional_network_identifier.profile_url",
    "years_of_experience_raw",
    "experience.employment_details.current.name", "experience.employment_details.current.title",
    "experience.employment_details.current.start_date", "experience.employment_details.current.crustdata_company_id",
    "experience.employment_details.current.company_industries",
    "experience.employment_details.current.company_profile_picture_permalink",
    "experience.employment_details.current.is_default",
    "experience.employment_details.past.name", "experience.employment_details.past.title",
    "experience.employment_details.past.start_date", "experience.employment_details.past.end_date",
    "experience.employment_details.past.crustdata_company_id",
    "experience.employment_details.past.company_industries",
    "experience.employment_details.past.company_profile_picture_permalink"]
   ```

   Before each page, check that `spent` + page size × `perPerson` stays within `maxCredits`.
2. **Find the stint** in each profile. Dedupe people by `crustdata_person_id`. Look at current and past entries.
   Keep an entry when its title matches one of the brief's titles (case-insensitive; "VP" also matches "Vice
   President", and "VP Engineering" also matches "VP of Engineering", "VP, Engineering", "VP for Engineering"),
   it has a company id and a start date, its company name is not `-`, self-employed, freelance, stealth,
   confidential or independent, its `company_industries` share one of the brief's industries, and its title has
   none of interim, fractional, advisor, adviser, consultant, freelance, contract, board, investor, mentor,
   part-time. Merge matching roles at one company into one stint: earliest start, latest end, still current if
   any role is, the title of the latest role. People with at least one stint are `with_matching_stint`.
3. **Size check** (`perCompany` per company returned). `crustdata_company_search_db_v2` with
   `{field: "crustdata_company_id", type: "in", value: [<ids>]}`, `limit` = the number of ids (100 per call),
   `fields: ["crustdata_company_id", "basic_info.year_founded", "headcount.total"]`. Take every stint's company
   id, deduped, at most `pool` of them. These are `companies_screened`.
4. **Pick the companies.** Pre-score each stint: tenure 2+ years 2 (1.5+ years 1); started on or after
   2020-10-01 2 (else still there or ended after 2021-06-01, 1); founded 2012 or later 2; `headcount.total` now
   between 0.6× and 8× `toHeadcount` 2. Take stints scoring 4 or more, best score first, then longest, and collect
   their company ids until you have `companies`.
5. **Headcount history** (`perHistory` per company). `crustdata_company_enrich_v2` with `crustdata_company_ids` (10
   per call) and `fields: ["crustdata_company_id", "basic_info.name", "basic_info.logo_permalink",
   "basic_info.year_founded", "headcount.total", "headcount.timeseries", "funding.milestones.round_type",
   "funding.milestones.date"]`. Read `[].matches[0].company_data`. These are `companies_checked`.

Then prove the growth for every stint at a checked company. Use the `headcount.timeseries` points with an
`employee_count` above 0, oldest first.

- The history starts 2021 to 2023, depending on the company. A stint that ended before the first point: skip it.
- Headcount at join: the first point on or after the start. At leave: the last point on or before the end (today
  if current). No join point, or the join point is after the end: skip.
- `covered` is true when the join point is within 120 days of the start; else the stint is measured from the first
  data point, shown as "counted from <month>".
- Growth multiple: leave ÷ join (2 decimals).
- Stage at a date: the latest round on or before it whose `round_type` is pre_seed, seed, series_a to series_j,
  private_equity, ipo or post_ipo. Labels: Pre-seed, Seed, Series A..J, PE-backed, Public.

The score is out of 100, every part in `parts`:

- **growth** 40: round(40 × min(1, (multiple − 1) / (to ÷ from − 1))), floored at 0
- **fit** 20: join ≤ 3× `fromHeadcount` 10 (≤ 6×, 5) plus leave ≥ 0.7× `toHeadcount` 10 (≥ 0.4×, 5)
- **stage** 15, only when the brief names a stage: stage at join at or before it and stage at leave at or after
  it 15; only the leave stage at or after it 8; else 0
- **tenure** 15: 3 years or more 15 · 2 years 10 · 18 months 5
- **coverage** 10: `covered`

Keep the best stint per person. Rank only people with a growth multiple above 1; sort by score, then multiple.
People with no stint at a checked company go in `unchecked` (a count) and are never ranked or shown with made-up
growth.

## 4 · Check the stages before showing them

Funding rounds come from a database and can be wrong. Before the stages go on the image or in a table, check the
rounds of the top six companies with `crustdata_web_search_v2`: `{query: "<company> <round> funding", sources:
["news"], user_query: "<the user's request>"}`. Keep `sources` to `["news"]` so each search stays at one
`perWebSearch`; ask first if it is more than 10 searches. Set `stage_verified: {join, leave}` (true or false) on
each slate row's `evidence`; the renderer leaves out any stage that is not verified.

## 5 · Show the slate

Save the result as `result.json` with these keys:

- `brief`: `{text (the user's brief), titles, industries, where, from, to, stage}`; optional `title` and `short`
  override the image headline and subline
- `total`, `pool`, `fetched`, `with_matching_stint`, `companies_screened`, `companies_checked`, `slate_size`,
  `unchecked`, `spent`, `maxCredits`, `stopped`, `say`, `complete`, `cost: {count, pull, stage_check, total}`
- `slate`: the top `limit`, each `{id, name, photo, url, location, now: {title, company, logo, since},
  years_experience, score, evidence}`, where `evidence` is `{title, company, logo, start, end, current, years,
  headcount_join, headcount_join_date, headcount_leave, headcount_leave_date, covered, growth_multiple, stage_join,
  stage_leave, stage_verified, score, parts: {growth, fit, stage, tenure, coverage}}`. Months are `YYYY-MM`.

Then:

```bash
python3 scripts/render.py result.json slate.png
```

Give the image and a table of the full slate: name, the stint (title, company, dates), scaled from and to, stage
at join and leave, tenure, current role, score, profile link. The image cuts surnames to an initial.

## No access, out of credits

- 403 on company enrich: set `stopped: "no_access"` and `say: "Company headcount history isn't on your plan, so
  the slate comes without growth proof. Ask your Crustdata contact to enable company enrich."`. Give the people
  found with their stints and no growth numbers. (A 403 that names one field instead: drop that field, re-run
  once, and say which field was unavailable.)
- 403 on people search: say people search is not on the plan, and stop.
- 402: set `stopped: "out_of_credits"`, give what was ranked so far and what it spent.

## 6 · Say what it cost

One line at the end: `Used N credits.`, N being `spent` (the sum of every `credits.spent_this_call` and
`_credits` footer).

## Example

Brief: VP Engineering for a Series B fintech in Europe, has scaled a team from 30 to 150. 1,367 people matched,
150 read, 136 employers size-checked, 20 company histories read, 23 ranked. Top three: Head of Engineering at
RemotePass since April 2022 (30 to 134 people, Seed stage to Series B), VP of Engineering at Djamo (77 to 327,
Seed stage to Series B), Head of Engineering at Pomelo 2021 to 2023 (15 to 324). Cost: 0.03 count + 48.61 pull +
12 web checks = 60.64 credits.
