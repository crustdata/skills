---
name: funding-signals
display-name: Funding Signals
category: sales-gtm
icon: banknote
summary: "Companies in your market that just raised, with amount, lead investor, headcount and 1-2 likely buyers each."
sample-prompts:
  - "Which US AI startups at seed to Series B raised in the last 30 days? Show the biggest 10 with amount, lead investor and headcount, max 2 credits."
  - "Find UK fintechs that closed a Series A or B in the last 60 days and the CTO or VP Engineering at each."
  - "List German B2B software companies with 20 to 300 people that raised this month, then find the Head of Sales at the top 5."
description: >
  Funding signals and post-funding outreach for sales and GTM teams: companies that just raised money, found by sector
  (AI, fintech, healthtech, B2B software, developer tools), region (US, UK, Germany), stage (seed, Series A, B, C) and a
  time window (last 7, 30 or 90 days). Returns each round with the amount, date, round type, lead investor when known,
  all investors, headcount and total raised, ranked by size, with a funding board image of logos and amounts. Every
  amount passes a sanity check (round bigger than total raised, out of range for the stage, or millions per employee
  is dropped and named) and can be checked against the round history. Finds 1-2 likely buyers per company by title
  (CTO, VP Engineering, Head of Sales, CFO) and business emails only on request. Counts first, asks before spending,
  stops hard at maxCredits. Use for "who just raised", "recently funded companies", "funding alerts", "post-funding
  outreach", "companies that raised a Series A", "new rounds in my market", "fresh budget".
---

# Funding Signals

Input: a sector, a region, a stage and a window. Output: the companies that raised in that window, biggest rounds
first, with the amount, lead investor and headcount, 1-2 likely buyers at each and a funding board image.

A company that just raised has new budget and a plan to spend it. This skill finds them while the news is fresh.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode): `crustdata_credit_costs`,
`crustdata_autocomplete_company_v2`, `crustdata_company_search_db_v2`, `crustdata_company_enrich_v2`,
`crustdata_people_search_db_v2`, and for opt-in emails `crustdata_account_endpoints_v2`,
`crustdata_batch_person_contact_enrich`, `crustdata_get_batch` and `crustdata_people_contact_enrich`. Every call
puts its arguments inside `params` and passes `format: "json"` where the tool takes it. `crustdata_credit_costs`
and `crustdata_credits_check` take no params.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates; never quote prices
  from memory. Estimates below are "rate × rows (+ premium groups)": the tool's per-result rate times the rows, plus
  any premium group the call filters on or returns, as the rate card prices them.
- `spent` is the sum of `credits.spent_this_call` from each response (or the `_credits: spent X this call` footer).
  Never a formula. Counts with `limit: 0`, aggregations and empty results are free.

Chrome, Chromium or Playwright for the PNG;
without one the board comes out as an HTML file.

## 1 · Read the brief

| Field | Example | Notes |
|---|---|---|
| `categories` | `["Artificial Intelligence (AI)"]` | the sector, as stored. Check values with `crustdata_autocomplete_company_v2` (`field: "taxonomy.categories"`, free) |
| `industries` | `["Software Development"]` | optional, instead of or with categories |
| `country` | `"USA"` | ISO-3 (`GBR`, `DEU`, `FRA`) |
| `rounds` | `["seed","series_a","series_b"]` | |
| `days` | `30` | the window |
| `minHeadcount`, `maxHeadcount` | `10`, `500` | optional; a floor of 10 keeps out one-person shells |
| `limit` | `10` | companies to show, at most 50 |
| `titles` | `["CTO","VP Engineering","Head of Engineering"]` | the buyer, from what the user sells |

## 2 · Count (one row at the company-search rate)

`crustdata_company_search_db_v2` with `limit: 1`, `fields: ["basic_info.name"]`, `user_query: "<the user's request>"`,
`sorts: [{"field": "funding.last_round_amount_usd", "order": "desc"}]` and these filters (leave out a leaf the brief
doesn't set; the upper date bound keeps out rounds dated in the future):

```json
{"op": "and", "conditions": [
  {"field": "funding.last_fundraise_date", "type": "=>", "value": "<today minus days, YYYY-MM-DD>"},
  {"field": "funding.last_fundraise_date", "type": "=<", "value": "<today>"},
  {"field": "funding.last_round_type", "type": "in", "value": ["seed", "series_a", "series_b"]},
  {"field": "taxonomy.categories", "type": "in", "value": ["Artificial Intelligence (AI)"]},
  {"field": "basic_info.industries", "type": "in", "value": ["Software Development"]},
  {"field": "locations.country", "type": "=", "value": "USA"},
  {"field": "headcount.total", "type": "=>", "value": 10},
  {"field": "headcount.total", "type": "=<", "value": 500}]}
```

`total` is `total_count`. The `pool` to pull is min(total, max(3 × limit, 30), 100): more than the list, so the bad
rounds can be removed and the list still fills. Estimates, from `crustdata_credit_costs`: pull = company-search rate ×
pool (+ the `funding` and `headcount` groups it filters on and returns, if priced); lead investors = company-enrich
rate × limit; buyers = people-search rate × limit × (perCompany + 1) (+ the `experience` and `professional_network`
groups, filter and response each).

Ask once, unless the prompt already gave the numbers:

> 60 US AI startups at seed to Series B raised in the last 30 days. Pulling the 30 biggest rounds to show 10 costs
> about N credits (rate × 30). Lead investors cost the enrich rate per company and buyers the people-search rate per
> profile, both optional. How many companies, and what is the most you want to spend?

If `total` is 0, say so and suggest one way to widen (a longer window, a neighbouring stage, no headcount floor).

## 3 · Pull and check every amount

Same tool, `filters` and `sorts`, with `fields: ["crustdata_company_id", "basic_info.name",
"basic_info.primary_domain", "basic_info.logo_permalink", "basic_info.year_founded", "revenue.acquisition_status",
"locations.city", "locations.state", "headcount.total", "funding.last_round_type", "funding.last_round_amount_usd",
"funding.last_fundraise_date", "funding.total_investment_usd", "funding.investors"]`. Page size is the smaller of 100
and what is left of `pool`; pass `cursor: next_cursor` for the next page and stop when there is none. Each company
bills the company-search rate (plus priced premium groups). `maxCredits` defaults to the count plus the pull
estimate. Never start a page that would pass it.

Then drop, and list in `dropped` as `{name, reason}`, any round that can't be right:

- the company is acquired (`revenue.acquisition_status` is `acquired`): reason `acquired`
- the round is bigger than total raised by more than 1%: `round larger than total raised`
- out of range for the stage: pre-seed over $10M, seed over $40M, Series A over $150M, Series B over $400M, Series C
  over $800M: `Series A of $1000M is out of range`
- a round over $15M at more than $3.5M per current employee, for companies with 5 or more people (a $1B Series A at a
  12-person company is a data error): `$56M at 14 people`

Amounts in reasons are in whole millions. Say how many were dropped and why. Never put a dropped round on the image.

Shape each kept company as `{id, name, domain, logo, city, founded, headcount, round, amount_usd, date,
total_raised_usd, investors}`:

- `round` is the label for `funding.last_round_type`: `pre_seed` Pre-seed, `seed` Seed, `series_a` Series A,
  `series_b` Series B, `series_c` Series C, `series_d` Series D, `series_e` Series E; any other value stays as it is.
  Never show a raw enum such as `series_b`.
- `city` is city and state joined with ", ". `investors` keeps the first 4.
- Keep the biggest-round-first order. The first `limit` kept companies are `companies`; the rest go in `more` as
  `{name, round, amount_usd, date}`.

## 4 · Lead investors (opt-in, company-enrich rate per company)

Ask first: "Lead investors for the top 5? The enrich rate × 5, N credits." Without this step, show `investors` from the pull and write
"lead not checked".

`crustdata_company_enrich_v2` with `domains` (5 per call) and `fields: ["basic_info.primary_domain",
"funding.milestones", "funding.last_round_amount_usd", "funding.last_fundraise_date"]`. It bills the enrich rate per
match, and a domain that matches two companies is billed twice. Send only as many domains as fit: floor((maxCredits −
spent) / enrich rate).
Stop before a call that would pass the cap.

For each match, take the rounds in `funding.milestones` that are not funds (`is_fund` false). Use the one dated on
`last_fundraise_date`, else the newest. Its `lead_investors` (a comma-separated string) is the lead: copy it to `lead`
on the company. Two records of the same round must agree: when the milestone `amount_usd` and
`last_round_amount_usd` are within 10% of the larger one, set `amount_check: "verified"`; otherwise `"amounts
differ"` (the board leaves it off; the table shows the amount with that note). No milestone: `"no round history"`.

Before an amount goes on a public image, also check it on the web (a press release or a funding round-up) and record
the links in `notes`.

## 5 · Buyers (opt-in, cheap) and emails (opt-in)

Ask first unless the prompt asked for buyers. One `crustdata_people_search_db_v2` call per company, one after another,
`limit` = perCompany + 1 (perCompany is 1 or 2, default 2), `fields: ["basic_profile.name",
"basic_profile.profile_picture_permalink", "social_handles.professional_network_identifier.profile_url",
"experience.employment_details.current"]`, filters: an `and` of `experience.employment_details.current.company_id`
`=` the company `id`, an `or` of `[.]` leaves on `experience.employment_details.current.title` (one per buyer title),
`assessment.authenticity.tier` `=<` 1, `professional_network.connections` `=>` 100. Each profile returned bills the
people-search rate (`P`, plus priced premium groups). Search only as many companies as
floor((maxCredits − spent) / ((perCompany + 1) × P)) allows; if that is fewer than the list, say
"The budget covered N of M companies."

For each person use the entry in `experience.employment_details.current` whose `crustdata_company_id` is this
company (else one whose title matches a buyer title, else the first).
Drop titles with assistant, intern, advisor, former or ex-. Sort by the order of `titles` (a whole-word match, case
ignored; no match goes last). Keep perCompany. Each buyer is `{name, title, photo, url}`.

Emails, only for the buyers the user picks, never the whole list:

1. Access first, free: `crustdata_account_endpoints_v2` with `path: "/batch/person/contact/enrich"` and with
   `path: "/person/contact/enrich"`, in parallel. If neither returns `status: "enabled"`, skip contacts and tell the
   user contact enrichment isn't on their plan.
2. Price it from `crustdata_credit_costs`: the business-email rate per matched person (unmatched people are free;
   `verified: true` adds 0.5). Ask, for example: "Find work emails for these 6 buyers? Up to <rate> × N credits,
   charged only for people matched." Send only as many URLs as `maxCredits` covers at that rate.
3. Batch first: `crustdata_batch_person_contact_enrich` with `professional_network_profile_urls`, `fields:
   ["business_email"]` and `user_query`. If it returns a `batch_id` without results, fetch them with
   `crustdata_get_batch` (free); never resubmit, because that bills again. The batch call reports its spend as an estimate (often 0) and bills when the job finishes, so count it as matched people × the contact rate from `crustdata_credit_costs`. If batch isn't enabled or returns a 403,
   fall back to `crustdata_people_contact_enrich` with `fields: ["contact.business_emails"]` (up to 100 URLs a call).
4. Show each email as returned, with its status. Never drop an email because its domain differs from the company's;
   add a note if it does.

## Errors

- 403 that names a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session.
- 403 on the endpoint itself (`not_on_plan`): skip that step, say so in one line (ask your Crustdata contact to
  enable it), and carry on with what is left.
- 402 (`out_of_credits`): stop, deliver what came back, say why in one line and give `spent`.
- 429: wait, then retry once. 5xx: retry once, then report the gap and continue.

Per step, everything found so far is kept:

- Contact data not on the plan (neither contact endpoint enabled, or a 403 on both): "Emails aren't on your plan, so
  the list comes without them. Ask your Crustdata contact to enable contact data."
- People search not on the plan (403 on buyers): the companies and the board without the buyer column.
- Company enrich not on the plan (403 on leads): investors from the search, lead not checked.
- Company search not on the plan (403 on count or pull): say so and stop.

Set `stopped` to the reason (`no_access`, `out_of_credits` or `maxCredits`), else null; `complete` is true only
when nothing stopped.

## 6 · Show it

Save the result as JSON with these keys:

- `brief`: `{categories, industries, country, rounds, days, since, headcount: [min, max]}`
- `total`, `pool`, `fetched`, `kept`, `dropped`, `spent`, `maxCredits`, `stopped`, `complete`
- `companies`: each `{id, name, domain, logo, city, founded, headcount, round, amount_usd, date, total_raised_usd,
  investors}` plus `lead` (string), `amount_check` and `buyers` when those steps ran
- `more` (the rest, `{name, round, amount_usd, date}`) and `more_count` (how many rounds are in the list but not in
  `companies`, so the board's "+N more" is right)
- `cost`: `{count, pull, leads, buyers, emails, total}`
- optional `title` and `input_label` (the subtitle, e.g. "US · AI · seed to Series B · last 30 days")

Then:

```bash
python3 scripts/render.py result.json board.png
```

The board shows at most 5 rounds that have a `logo` and an `amount_usd` and whose `amount_check` is `verified` (or
not set): logo, company, round and the first lead investor, and the amount. Buyers go in the table.

Give the image and a table of every company: name, round, amount, date, lead investor, investors, headcount, total
raised, buyers with profile links. State the numbers; no advice the data can't back.

## 7 · Say what it cost

One line, each part the sum of that step's `spent`: `Used N credits (companies A, lead investors B, buyers C).`

## Example

A live run on 27 Nov 2026: US companies in the AI category, seed to Series B, 10 to 500 people, last 30 days.
60 rounds; the 30 biggest pulled; 4 dropped as implausible (Mirendil's $1B Series A at 12 people, 42AI's $63M seed,
Mosaic Intelligence Labs' $47M seed, Fragment's $56M at 14 people). Top 8: Model ML $250M (General Atlantic and QED),
Traversal $120M, Rox $100M, Linq $90M, Daylight Security $80M, Kalepa $75M, Tutor $75M, LanceDB $57.5M. All 8
amounts matched the round history and press reports. Buyers: the CTO or Head of Engineering at all 8.
Cost: 0.93 search, 18 lead investors (9 records), 0.27 buyers = 19.2 credits.
