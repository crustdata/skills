---
name: startup-growth-tracker
display-name: Startup Growth Tracker
category: more
icon: trending-up
summary: "The fastest-growing startups in a sector or city by 6-month headcount, fake growth removed, with last round."
sample-prompts:
  - "Which AI infra startups at seed to Series A grew headcount fastest in the last 6 months?"
  - "Show me the fastest-growing Series A fintech startups in London, with their last round"
  - "Which seed-stage climate startups in Berlin are scaling fastest, and are they hiring?"
description: >
  Startup growth tracker for investors and deal sourcing: a sector (in plain words) or a city plus a funding stage
  in, a ranked chart of the fastest-growing startups by 6-month headcount growth out. Every candidate is audited
  against the person index so growth made of fake profiles, ambassador title farms or tiny bases is removed, and
  each row shows the last funding round (checked on the web) and open job postings. Use when someone asks for
  breakout startups, fastest-growing or scaling companies, headcount growth leaders, hiring momentum, deal flow by
  growth, emerging startups in a sector or city, or "who is hiring fast in X".
---

# Startup Growth Tracker

Input: a sector (plain words) or a city, plus stages. Output: a PNG chart, the rows behind it, a drop log and the cost.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools used: `crustdata_company_search_db_v2`,
`crustdata_company_search_semantic`, `crustdata_people_search_db_v2` and `crustdata_job_search`. Arguments go inside
`params`. Add `format: "json"` to every search; people searches also pass `truncate: false`. Web search for the round
check. Python 3 with a local Chrome, Chromium or Playwright for the PNG (optional; without one the chart is written
as HTML).
Pass `user_query` (the user's request, verbatim) on every call that accepts it; `crustdata_credit_costs` and
`crustdata_credits_check` take no params.

## Inputs and defaults

`sector` (plain words, optional), `city` and `country` (ISO-3 like `"DEU"`, optional), `stages` (default
`["seed", "series_a"]`; values `pre_seed`, `seed`, `series_a`, `series_b`, and so on), `candidates` (default 50),
`audit` (default 10), `maxCredits` (default 12). Fixed: head count 20 to 500, 6-month growth 20% or more, starting
base 10 people or more, joiner sample 25.

## Credits and stops

At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates; never quote prices
from memory. Estimate a call as rate × rows (+ premium groups): people search bills its premium groups
(experience, education, skills, professional_network and so on) per result, once for filtering and again for
returning; company search bills headcount, funding and followers the same way. Use the rate card's numbers.
`limit: 0` counts, aggregations and empty results are free. `spent` is the sum of each response's
`credits.spent_this_call` (or the `_credits: spent X this call` footer for tools that only report there), never a
formula.

Before each call, estimate its cost from the rates and skip it if `spent` plus that cost would pass `maxCredits`.
Note each skipped step in `stops`, for example `"stopped before a <cost>-credit step: cap 12"`.

- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session. A 403 on the endpoint itself: skip that step and say it isn't on
  the account.
- 402 (`stopped: "out_of_credits"`): out of credits. Stop, deliver what was found, and say what it spent.
- 429: wait and retry once. 5xx: retry once, then report the gap and carry on.
Deliver what was ranked and say in one line what is missing and why, with the credits spent.

## 1 · Count and ask

Filters `F`, all in one `{"op": "and", "conditions": [...]}`:

- `funding.last_round_type` `in` the stages
- `headcount.total` `=>` 20 and `headcount.total` `=<` 500
- `headcount.growth_percent.6m` `=>` 20
- `revenue.acquisition_status` `=` `""` (not acquired)
- For a city: `locations.headquarters` `(.)` the city (`in` matches nothing on this field) and `locations.country`
  `=` the ISO-3 code.

`crustdata_company_search_db_v2` with `filters: F`, `fields: ["crustdata_company_id"]`, `limit: 1`. `total_count` is
`field`. Estimate from the rates: company-search rate × `candidates` rows (+ the headcount and funding premium groups
filtered on and returned), plus `audit` × the people-search rate × 27 rows (two counts and a 25-person joiner page,
+ the experience premium group). Then ask, in one message:

> 2,811 seed to Series A companies grew 20%+ in six months. I'll rank the 50 closest to AI infra and audit the
> top 10: about <estimate> credits. How many should I rank, and what's the most you want to spend?

If the prompt already gave a number or a budget, skip the question.

## 2 · Pull

1. **Candidates.** `FIELDS`: `crustdata_company_id`, `basic_info.name`, `basic_info.primary_domain`,
   `basic_info.logo_permalink`, `basic_info.year_founded`, `headcount.total`, `headcount.growth_percent`,
   `headcount.growth_absolute`, `funding.last_round_type`, `funding.last_round_amount_usd`,
   `funding.last_fundraise_date`, `locations.headquarters`, `metadata.growth_calculation_date`.
   - With a sector: `crustdata_company_search_semantic` with `query: <sector>`, `search_mode: "hybrid"`,
     `filters: F`, `fields: FIELDS`, `limit` = min(50, rows still needed), then `cursor: next_cursor` until you have
     `candidates` rows, a page comes back empty, or there is no cursor. Its `total_count` is always null.
   - Without a sector: `crustdata_company_search_db_v2` with the same `filters`, `fields` and `limit`, plus
     `sorts: [{"field": "headcount.growth_percent.6m", "order": "desc"}]`.
2. **Rank.** For each row: `to` = `headcount.total`, `from` = `to` minus `headcount.growth_absolute.6m`, `growth` =
   `headcount.growth_percent.6m` rounded to one decimal, `hq` = the last three comma parts of
   `locations.headquarters`, `asof` = the first 10 characters of `metadata.growth_calculation_date`. Sort by
   `growth`, highest first. Drop every row with `from` under 10 to `dropped` as
   `{name, growth, why: "base of N people"}` (1 to 39 people is +3,800% and means nothing).
3. **Audit** the ranked companies in order, one at a time, until `audit` companies pass or the next audit (its
   rate-based cost) would pass the cap. The person index is an independent count of the same people. `W` = `asof` minus
   183 days. Three `crustdata_people_search_db_v2` calls per company:
   - **current:** `filters: {"field": "experience.employment_details.current.company_id", "type": "=", "value":
     <id>}`, `fields: ["crustdata_person_id"]`, `limit: 1`. `total_count` is `current`.
   - **fabricated:** an `and` of that leaf plus `assessment.authenticity.tier` `=>` 2, same `fields` and `limit`.
     `total_count` is `fabricated`.
   - **joiners:** one `and` group of `experience.employment_details.company_id` `=` id,
     `experience.employment_details.start_date` `=>` W and `assessment.authenticity.tier` `=<` 1, with
     `fields: ["experience.employment_details.current.crustdata_company_id",
     "experience.employment_details.current.title", "experience.employment_details.current.start_date",
     "experience.employment_details.past.crustdata_company_id", "experience.employment_details.past.start_date"]`,
     `limit: 25`. Ask for these sub-fields only: whole employment entries carry long descriptions and a 25-person
     page runs to hundreds of KB. `total_count` is `verifiedHires`.
4. **Classify the joiner sample.** For each person, take their entries (current and past) whose
   `crustdata_company_id` is this company and that have a start date; skip the person if there are none. If the
   earliest start is before `W`, it is a promotion. Else, if no current entry is at the company, they are gone.
   Else it is a real hire: count its trimmed, lower-cased current title.
5. **Audit numbers**, each rounded to 2 decimals: `coverage` = current ÷ max(1, to); `fabricated` = fabricated ÷
   max(1, current); `topTitle` = the biggest title count ÷ real hires (0 with no real hires); `verifiedHires` from
   the joiners call; `sampled` = real + promotions + gone.
6. **Drop or keep.** Drop the company to `dropped` (`{name, growth, why}`) on the first rule that holds:
   - `fabricated` ≥ 0.10: `"N% fabricated profiles"`
   - `coverage` ≤ 0.5: `"only <current> of <to> people findable"`
   - 10 or more real hires and `topTitle` ≥ 0.4 (ambassador title farms): `"N% of joiners share one title"`
   - `verifiedHires` < 0.3 × (to − from): `"<verifiedHires> verified hires for +<to − from>"`

   The rest are `breakouts`, in rank order.
7. **Open roles** (free), one call for all breakouts: `crustdata_job_search` with
   `filters: {"field": "company.basic_info.crustdata_company_id", "type": "in", "value": [<ids>]}`, `limit: 0`,
   `aggregations: [{"type": "group_by", "field": "company.basic_info.crustdata_company_id", "agg": "count",
   "size": <number of ids>}]`. Each bucket's count is `openJobs`; a company with no bucket has 0. Zero is not proof
   of no hiring: say "no postings found".

`audited` = breakouts plus every drop that is not a `base of` drop. `asof` = the earliest `asof` among breakouts.
`complete` is true when `stops` is empty.

## 3 · Check the rounds, then render

Read the list before rendering. Drop anything off-sector by eye (semantic ranking pulls in neighbours: banking
software ranked for "AI infra") and add it to `dropped` with `why: "off-sector by eye: ..."`.

Check every last round you will show on the web. The round type, amount and date in the company record can be
wrong: in the November 2026 run, 2 of 9 rounds had the wrong type or date and one $870M "Series A" for a 33-person
company was unconfirmed. Correct a round from its source (`roundCheck` says which), show only the parts you
confirmed (`roundNote` for a label like "YC S23" when the amount is unclear), and drop a company whose round you
cannot confirm with `why: "round unconfirmed: ..."`. Add `label` (short title word, for example `"AI infra"`).

Save the result as `result.json` in this shape (render.py reads `label` or `sector`, `city`, `stages` and, per
breakout, `name`, `logo`, `round`, `amount`, `roundNote`, `from`, `to`, `growth`):

```json
{
  "sector": "AI infrastructure: GPU cloud, inference, model serving", "label": "AI infra", "city": null,
  "stages": ["seed", "series_a"], "field": 2811, "candidates": 50, "audited": 12,
  "breakouts": [{"id": 123, "name": "RadixArk", "domain": "radixark.ai", "logo": "https://...", "founded": 2025,
    "hq": "San Francisco, California, United States", "from": 15, "to": 66, "growth": 340.0, "round": "seed",
    "amount": 100000000, "roundDate": "2026-05-05", "roundNote": "", "roundCheck": "web: launch release, May 5 2026",
    "asof": "2026-11-25", "openJobs": 6,
    "audit": {"coverage": 1.03, "fabricated": 0.06, "topTitle": 0.35, "verifiedHires": 24, "sampled": 25}}],
  "dropped": [{"name": "River AI", "growth": 210.0, "why": "55% of joiners share one title"}],
  "asof": "2026-11-25", "stopped": null, "spent": 9.06, "estimate": 9.9, "maxCredits": 12,
  "complete": true, "stops": []
}
```

`breakouts` must have at least one row; with none, report the drops as text and skip the render.

```bash
python3 scripts/render.py result.json growth.png
```

Top six as a ranked bar chart: logo, name, one line with the round and head count, one bar. Images are inlined, so
the HTML next to the PNG stands alone. Without a shell, give the ranking as text.

## 4 · Report

The image, then one line on the top two, one line on what the audit removed, and the cost as the sum of
`spent_this_call`: `Used N credits.`

## Example

`examples/ai-infra-growth.json` and `examples/ai-infra-growth.png` (Nov 25, 2026): RadixArk +340% (15 to 66 people,
$100M seed, May 2026), Ornn +131% ($33M seed), 4Minds +118%, Shadeform +110%, Go.AI, Netris, GridCARE, Prime
Intellect. Removed: four that grew from 1 to 7 people, River AI (55% of joiners shared one title), Titan (banking
software) and TypeSafe AI (round unconfirmed). 9.06 credits.
