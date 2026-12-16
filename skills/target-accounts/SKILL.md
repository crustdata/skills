---
name: target-accounts
display-name: Target Accounts
category: sales-gtm
icon: target
summary: "Every company that fits your ICP, ranked by growth, with headcount, last round and open roles."
sample-prompts:
  - "Find Series A and B devtools companies in the US whose headcount grew more than 20% in 6 months."
  - "Build a target account list: fintech companies in the UK with 50 to 500 people, ranked by growth."
  - "Which seed-stage AI infrastructure companies in Germany are growing and hiring fastest?"
description: >
  Target account list and ICP account search for sales and GTM teams. Takes an ideal customer profile (industry or
  category, headcount band, country, funding stage such as seed, Series A or Series B, and minimum 6-month
  headcount growth) and returns a ranked account list: each company's headcount, 6-month growth, last funding
  round and date, total raised, investors and open roles, plus a bubble chart and a ranked board. Counts the
  matches first, shows the credit estimate, asks how many accounts to pull and the budget, and stops hard at
  maxCredits. Use for "target accounts", "account list", "companies that match my ICP", "fast-growing companies
  to sell to", "TAM list", "who should we prospect next", "growing startups hiring".
---

# Target Accounts

Input: an ICP. Output: a ranked list, a PNG chart, and two lines of findings.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode): `crustdata_credit_costs`,
`crustdata_autocomplete_company_v2`, `crustdata_company_search_db_v2`, `crustdata_job_search`. Every call puts its
arguments inside `params` and passes `format: "json"` where the tool takes it. `crustdata_credit_costs` and
`crustdata_credits_check` take no params.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates; never quote prices
  from memory. Estimates below are "rate × rows (+ premium groups)": the tool's per-result rate times the rows, plus
  any premium group the call filters on or returns, as the rate card prices them.
- `spent` is the sum of `credits.spent_this_call` from each response (or the `_credits: spent X this call` footer).
  Never a formula. Counts with `limit: 0`, aggregations and empty results are free.

Chrome, Chromium or Playwright
for the PNG; without one the chart comes out as a self-contained HTML file.

## 1 · Turn the ICP into filters (free)

Resolve every categorical value with `crustdata_autocomplete_company_v2` (`{field, query}`) before using it; it
returns the exact values. A guessed value returns zero rows.

| ICP part | Input | Field |
|---|---|---|
| Category ("devtools") | `categories: ["Developer Tools","Developer APIs","Developer Platform"]` | `taxonomy.categories` |
| Industry ("fintech") | `industries: ["Financial Services"]` | `basic_info.industries` |
| Funding stage | `rounds: ["series_a","series_b"]` | `funding.last_round_type` (lowercase) |
| Location | `country: "USA"` (ISO-3) | `locations.country` |
| Headcount band | `minHeadcount: 20, maxHeadcount: 1000` | `headcount.total` |
| Growth | `minGrowth6m: 20` (percent) | `headcount.growth_percent.6m` |

Keep `minHeadcount` at 20 or more: growth on a six-person team is noise.

`filters` is `{op: "and", conditions: [...]}` with one leaf per ICP part given: `taxonomy.categories` `in`
categories, `basic_info.industries` `in` industries, `funding.last_round_type` `in` rounds, `locations.country` `=`
country, `headcount.total` `=>` minHeadcount (20 if not given) and `=<` maxHeadcount, `headcount.growth_percent.6m`
`=>` minGrowth6m. A leaf is `{field, type, value}`. `sorts`: `[{field: "headcount.growth_percent.6m", order: "desc"}]`.

## 2 · Count, then ask (credit guard)

`crustdata_company_search_db_v2` with `{filters, sorts, limit: 1, fields: ["basic_info.name"], user_query: "<the
user's request>"}`. It bills one row at the company-search rate; `total_count` is `total`.

Then ask in one message, with the estimate "company-search rate × rows (+ the `headcount` and `funding` groups this
filter and pull touch, if priced)": "47 companies match. Pulling all 47 costs about N credits. How many do you want,
and what is the most you want to spend? Default: the top 25 by growth, about M credits." Skip the question if
the prompt already gave a number or a budget. If `total` is 0, stop here and suggest one or two ways to widen the ICP.

## 3 · Pull

`crustdata_company_search_db_v2` with the same `filters` and `sorts` and `fields: ["crustdata_company_id",
"basic_info.name", "basic_info.primary_domain", "basic_info.logo_permalink", "basic_info.year_founded",
"revenue.acquisition_status", "locations.city", "locations.state", "headcount.total", "headcount.growth_percent",
"headcount.growth_absolute", "funding.last_round_type", "funding.last_round_amount_usd",
"funding.last_fundraise_date", "funding.total_investment_usd", "funding.investors"]`.

Each company bills the company-search rate plus priced premium groups (`C`). `limit` (how many, default 25, at most
500) and `maxCredits` (the cap, default 2) come from the user. Page size is the smaller of 100, what is left of
`limit`, and what is left of `maxCredits` divided by `C`; stop when it reaches 0. Pass `cursor: next_cursor` for the next page; stop when there is no
`next_cursor`. Never start a page that would pass `maxCredits`.

**Open roles** (free): `crustdata_job_search` with `{filters: {op: "and", conditions: [{field:
"company.basic_info.crustdata_company_id", type: "in", value: [ids]}, {field: "metadata.date_added", type: "=>",
value: "<60 days ago, YYYY-MM-DD>"}]}, limit: 0, aggregations: [{type: "group_by", field:
"company.basic_info.crustdata_company_id", agg: "count", size: <number of ids>}]}`, 100 ids per call. Each bucket's
`count` is that company's `open_roles`; a company with no bucket has 0.

Then shape each row:

- Drop rows whose `revenue.acquisition_status` is `acquired`.
- `growth_6m` is `headcount.growth_percent.6m` rounded to a whole number (0 if missing); `added_6m` is
  `headcount.growth_absolute.6m`.
- `round` is the label for `funding.last_round_type`: `pre_seed` Pre-seed, `seed` Seed, `series_a` Series A,
  `series_b` Series B, `series_c` Series C, `series_d` Series D; any other value stays as it is.
- `city` is city and state joined with ", ". Keep the first 3 investors.
- Rank by `growth_6m`, highest first.

If fewer rows came back than `total`, `complete` is false: say the list covers the top `fetched` of `total`.

## Errors

- 403 that names a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session.
- 403 on the endpoint itself (`not_on_plan`): skip that step, say so in one line (ask your Crustdata contact to
  enable it), and carry on with what is left.
- 402 (`out_of_credits`): stop, deliver what came back, say why in one line and give `spent`.
- 429: wait, then retry once. 5xx: retry once, then report the gap and continue.

When a step is skipped or the run stops, deliver what came back. Set `stopped` to `{step, reason, status, message}`
and `notice` to the one-line reason.

## 4 · Check before you show it

- Category tags are broad: read what each top company sells and drop the ones plainly outside the ICP before you
  share. Mark them `off_icp: true` in the result; the renderer leaves them off the image and out of the "+N more".
- For an image that leaves the team, source each shown account's last round with a URL and set `verified: true`
  on it (and `false` on the rest); the renderer then shows only verified accounts. Record the URLs in `notes`.
- Sanity-check money. A huge round at a tiny company is often a data error; check rounds you put on an image with
  `crustdata_web_search_v2` (priced per query in `crustdata_credit_costs`), or leave the amount out.

## 5 · Render

Save the result as JSON with these keys:

- `icp`: `{categories, industries, rounds, country, minGrowth6m, headcount: [min, max]}`
- `total`, `fetched`, `complete`, `spent`, `stopped` (null if none), `notice` (null if none),
  `open_roles_since` (the 60-days-ago date)
- `accounts`: a list, each `{name, domain, logo, city, headcount, growth_6m, added_6m, round, round_usd,
  round_date, raised_usd, investors, open_roles}`, plus `off_icp` and `verified` from step 4 when set

Then:

```bash
python3 scripts/render.py result.json target-accounts.png [--public]
```

The five fastest growers as a ranked list: logo, name, round type, size and open roles, and one bar for 6-month
growth, with "+N more in the list" under it. Round amounts stay in the table, not on the image. `--public` keeps only
accounts with a real logo. Images are inlined, so the HTML stands alone.

## 6 · Report

The image, then the list as a table (name, domain, headcount, 6-month growth, last round and date, open roles),
then two lines: the fastest grower and the one hiring hardest, with numbers. End with the cost: `Used N credits.`, N
being `spent`. Contacts at these accounts are a separate, opt-in step: hand the list to **buyer-outreach**, which
checks contact access first and prices the lookup from `crustdata_credit_costs`.

## Example

`examples/devtools-us-series-a-b.json` and `.png`, run 27 Nov 2026: US Series A or B companies in Developer Tools,
APIs or Platform, 20 to 1,000 people, growing 20% or more in 6 months. 47 matched; three (River AI, TerraFirma,
Arena) were tagged as developer companies but are not developer tools, so they are marked `off_icp` and left off
the image. Blitzy grew 124% (242 people, 42 open roles), Parallel Web Systems 93%, E2B 77%. Every round was checked
on the web.
Cost 1.44 credits.
