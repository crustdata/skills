---
name: hiring-intel
display-name: Hiring Intel
category: recruiting
icon: briefcase
summary: "A role and a city in: who is hiring for it right now, the pay in the posts and how long the jobs stay open."
sample-prompts:
  - "Who's hiring Product Managers in New York right now? Show the pay ranges in the posts."
  - "Which companies in London have open Data Engineer roles, and how long have the posts been open?"
  - "See who's hiring Account Executives in Berlin this month. Max 5 credits."
description: >
  Hiring intelligence and job market research for a role in a city: give a job title (Product Manager, Data Engineer,
  Account Executive, Nurse) and a city, and see every company with open job posts for it right now, the companies
  hiring the most, the salary ranges the posts show (pay transparency ranges parsed from the job description), how
  long the posts have been open, and the total number of open posts and companies. Plus a ranked bar chart image
  with company logos, a pay range strip per company and the totals. The count and the per-company breakdown are free;
  reading posts is billed per post at the account's job-search rate, capped by maxCredits. Use for "who is hiring", "open roles for", "job
  market for", "salary ranges for", "competing employers", "hiring demand in", "how long do jobs stay open",
  "recruiting market map", "comp benchmark from job posts".
---

# Hiring Intel

Input: a role and a city. Output: who is hiring for it now, how many roles each, the pay their posts show, how
long the posts have been open, and a chart.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode): `crustdata_credit_costs`, `crustdata_job_search`,
`crustdata_company_search_db_v2`. Every call puts its arguments inside `params` and passes `format: "json"`.
`crustdata_credit_costs` and `crustdata_credits_check` take no params.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates; never quote prices
  from memory. Estimates below are "rate × rows (+ premium groups)": the tool's per-result rate times the rows, plus
  any premium group the call filters on or returns, as the rate card prices them.
- `spent` is the sum of `credits.spent_this_call` from each response (or the `_credits: spent X this call` footer).
  Never a formula. Counts with `limit: 0`, aggregations and empty results are free.

Chrome, Chromium or Playwright for the PNG; without one
the chart comes out as a self-contained HTML file.

## 1 · Read the request

| Field | Example | Notes |
|---|---|---|
| `titles` | `["Product Manager"]` | words that must be in the job title; any one is enough. Add the common variants ("Product Owner") only if the user wants them |
| `city` | `"New York"` | the city as it appears in posts |
| `days` | `30` | a post counts as open if it was seen in the last N days |
| `companies` | `10` | how many of the top hiring companies to read post by post (max 25) |

The base filters, used by every call below:

```json
{"op": "and", "conditions": [
  {"op": "or", "conditions": [{"field": "job_details.title", "type": "[.]", "value": "Product Manager"}]},
  {"field": "location.city", "type": "=", "value": "New York"},
  {"field": "metadata.date_updated", "type": "=>", "value": "<today minus days, YYYY-MM-DD>"}]}
```

One `[.]` leaf per title inside the `or`.

## 2 · Count (free)

`crustdata_job_search` with the base filters, `limit: 0` and
`aggregations: [{"type": "group_by", "field": "company.basic_info.company_id", "agg": "count", "size": 1000}]`.
It costs nothing: the counts come back without reading any post.

- `total_posts` is `total_count`.
- `aggregations[0].buckets` has one bucket per company (`key`, `count`, `metadata.company_name`,
  `metadata.company_website_domain`). Skip buckets with an empty `key`. `companies_hiring` is how many are left.
- `top` is the first `companies` buckets, each `{id: key, name, domain, posts: count}`.
- Estimate, from `crustdata_credit_costs`: job-search rate × posts of the top companies, plus company-search rate ×
  number of top companies (the logos).

You can already answer "who is hiring most" from this. For pay and time open, ask once, unless the prompt gave a
budget:

> 1,370 Product Manager posts are up in New York, at 410 companies. Reading the 235 posts of the top 10 companies
> for pay ranges and time open costs about N credits (job-search rate × 235, plus the logos). Go ahead?

If `total_posts` is 0, say so and suggest a nearby city name or a broader title.

## 3 · Read the top companies' posts

`maxCredits` is the user's cap (default: the estimate). Each post read bills the job-search rate (`J`).

**Posts.** `crustdata_job_search` with the base filters plus
`{"field": "company.basic_info.company_id", "type": "in", "value": [<top ids>]}`, `compact: false` (keeps the
description), `truncate: false`, and
`fields: "crustdata_job_id,title,url,source,reposted_job,workplace_type,company_id,company_name,date_added,date_updated,description"`.
Job rows come back flat in `job_listings`, so `fields` takes these flat names. A field with no value is left out of
the row; read it as null. Page size is the smaller of 100 and
the posts still to read. Before each page, stop if spent + page size × `J` would pass `maxCredits`; then
`stopped` is `maxCredits`. Pass `cursor: next_cursor` for the next page; stop when there is none.

**Logos.** Only if no stop happened and the cap still has room for the company-search rate per id: `crustdata_company_search_db_v2`
with `filters: {"field": "crustdata_company_id", "type": "in", "value": [<top ids>]}`, `limit` = the number of ids,
`fields: ["crustdata_company_id", "basic_info.logo_permalink", "basic_info.name"]`. A company without a logo gets
`logo: ""`; the chart draws its initials instead.

Then apply these rules to the rows:

- **One role per company and title.** The key is company id plus the title lowercased with every run of
  non-letters and non-digits turned into one space. The same job listed on two sites is one role: keep the
  longest days open, the first pay found and every `source`. `read.duplicates` is posts minus roles.
- **Days open** is today minus `date_added`, in whole days. A reposted job starts again from its repost.
- **Pay** is a yearly range written in `description`. First drop "USD"/"EUR"/"GBP" right before a symbol and the
  words "/yr", "/year", "/annum", "per year", "per annum", "a year", "annually". Then take the first of these
  shapes that matches: "$150,000 - $200,000" (symbol or USD, EUR, GBP, CHF before each number), "140,000 - 295,000
  USD" (currency after), "from $136,000 ... up to $212,800" (at most 70 characters between). The separator is
  "-", "–", "—" or "to". "K" means thousands and carries to the other end if only one has it. Keep it only if both
  ends are 20,000 to 1,500,000, high ≥ low and high ≤ 3 × low. `$` is USD, `€` EUR, `£` GBP. Hourly pay, funding
  amounts and anything else are ignored. A company with no range in its posts shows "no pay in the posts"; never
  estimate one.
- **Per company** (only companies with at least one role): `open_roles`, `median_days_open`, `pay_low` (lowest
  low), `pay_high` (highest high), `pay_median_low`, `pay_median_high` (medians of the lows and highs),
  `with_pay`. Sort by open roles, then by posts. A median of an even count is the rounded mean of the middle two.
- **Overall `salary`**, in the most common currency among roles with pay: `currency`, `median_low`,
  `median_high`, `p10_low` (10th percentile of lows), `p90_high` (90th percentile of highs), `roles_with_pay`,
  `roles_read`. **`days_open`**: `median`, `over_30`, `over_60` (roles open more than 30 and 60 days).

## 4 · Show it

Save the result as JSON with these keys:

- `role` (the titles list), `city`, `days`, `label` (e.g. "Product Managers"), `total_posts`, `companies_hiring`
- `read`: `{companies, posts, roles, duplicates}`
- `companies`: a list, each `{id, name, domain, posts, logo, open_roles, median_days_open, pay_low, pay_high,
  pay_median_low, pay_median_high, with_pay}`
- `salary`, `days_open` as in step 3; `roles` (up to 60, each `{company_id, company, title, url, sources,
  reposted, workplace, days_open, pay}`)
- `spent`, `maxCredits`, `stopped` (null, `maxCredits`, `no_access` or `out_of_credits`), `say` (the one-line
  notice or null), `complete` (no stop and every post read), `cost: {count, pull, total}`

Then:

```bash
python3 scripts/render.py result.json hiring.png
```

The chart shows up to 6 companies that list pay, by open roles. Give the image and a table: company, open roles,
pay range, median days open. Say that the pay figures are what the posts list, from the companies that were read.

## Errors

- 403 that names a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session.
- 403 on the endpoint itself (`not_on_plan`): skip that step, say so in one line (ask your Crustdata contact to
  enable it), and carry on with what is left.
- 402 (`out_of_credits`): stop, deliver what came back, say why in one line and give `spent`.
- 429: wait, then retry once. 5xx: retry once, then report the gap and continue.

- `stopped: "no_access"` (403 on job search itself): job search is not on the plan. Say "Job postings aren't on
  your plan, so nothing was searched. Ask your Crustdata contact to enable job search." A 403 on the logo lookup
  only leaves the logos out (initials instead).
- `stopped: "out_of_credits"` (402): say "Out of credits, so the search stopped here." Show what was read and what
  it spent.
- `stopped: "maxCredits"`: fewer posts were read than planned; say pay and days open cover only those.

## 5 · Say what it cost

One line at the end: `Used N credits.`, N being `spent`.

## Example

Product Managers in New York, posts seen in the last 30 days: 1,370 posts at 410 companies (free count). The top
10 read post by post: 235 posts, 34 listed twice, 201 roles, pay shown in 158. JPMorganChase 41 roles (no pay in
the posts), Google 39 ($192k to $278k median range, 17 days open), Amazon Lab126 34, Stripe 19, AWS 16. Median pay
in the posts $181k to $240k, median 38 days open. Cost: 7.35 credits.
