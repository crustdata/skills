---
name: champion-tracking
display-name: Champion Tracking
category: sales-gtm
icon: user-check
summary: "Who changed jobs in the last few months, where they went, and whether the new company fits your ICP."
sample-prompts:
  - "Who left Salesforce in the last 6 months for a VP or C-level role somewhere else?"
  - "Here are 40 past champions. Who changed jobs since June, and do their new companies fit our ICP?"
  - "Track Datadog alumni who moved into leadership roles this quarter and grade their new companies."
description: >
  Champion tracking and job change alerts for sales and customer success. Takes past champions, customer contacts
  or users as a list of profile URLs, or a company whose alumni you track, and returns everyone who started a new
  job in the last N months: their old role, their new company and title, the start month, and a fit grade for the
  new company from headcount, 6-month growth and funding against your ICP. Removes internal promotions, board
  seats, advisory roles and communities. Counts first, shows the credit estimate, asks for a budget and stops hard
  at maxCredits. Use for "champion tracking", "job changes", "where did our champions go", "former customers who
  moved", "alumni in new roles", "warm accounts from job changers", "people who left a company".
---

# Champion Tracking

Input: a company domain (alumni mode) or a list of profile URLs (champions mode), plus a window in months.
Output: a PNG of from-to cards, the list behind it, and one line of findings.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode): `crustdata_credit_costs`,
`crustdata_company_identify_v2`, `crustdata_people_search_db_v2`, `crustdata_people_enrich_v2`,
`crustdata_company_search_db_v2`, and for opt-in emails `crustdata_account_endpoints_v2`,
`crustdata_batch_person_contact_enrich`, `crustdata_get_batch` and `crustdata_people_contact_enrich`. Every call
puts its arguments inside `params` and passes `format: "json"` where the tool takes it. `crustdata_credit_costs`
and `crustdata_credits_check` take no params.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates; never quote prices
  from memory. Estimates below are "rate × rows (+ premium groups)": the tool's per-result rate times the rows, plus
  any premium group the call filters on or returns, as the rate card prices them.
- `spent` is the sum of `credits.spent_this_call` from each response (or the `_credits: spent X this call` footer).
  Never a formula. Counts with `limit: 0`, aggregations and empty results are free.

Chrome, Chromium or Playwright for the PNG; without one the chart comes out as a self-contained HTML file.

Shared values:

- `months` defaults to 3. `since` is today minus `months × 30.44` days, as `YYYY-MM-DD`.
- `FIELDS` is `["basic_profile.name", "basic_profile.profile_picture_permalink",
  "social_handles.professional_network_identifier.profile_url", "experience.employment_details.current",
  "experience.employment_details.past"]`.
- `ED.` stands for `experience.employment_details.`. A filter leaf is `{field, type, value}`; a branch is
  `{op: "and" | "or", conditions: [...]}`.
- `maxCredits` defaults to 3.

## 1 · Count, then ask (credit guard)

**Alumni mode** (`domain`, `months`, `senior`):

1. `crustdata_company_identify_v2` with `{domains: [domain]}` (free). Take the match whose
   `company_data.basic_info.primary_domain` equals the domain (lowercase, no `www.`), else the first. Its
   `crustdata_company_id` is `CID`; keep its name and `logo_permalink` as `origin`. No match: say so and stop.
2. `crustdata_people_search_db_v2` with `limit: 1`, `fields: ["basic_profile.name"]` and `filters`, an `and` of:
   - an `and` of `ED.company_id` `=` `CID` and `ED.end_date` `=>` `since`;
   - `ED.current.start_date` `=>` `since`;
   - unless `senior` is false, an `or` of `ED.current.seniority_level` `in` `["CXO", "Vice President"]` and
     `ED.current.title` `[.]` `"Head"`;
   - `ED.current.company_id` `not_in` `[CID]` (still at the company is an internal move, not a champion move);
   - `assessment.authenticity.tier` `=<` 1 and `professional_network.connections` `=>` 100.

   It bills one row at the people-search rate; `total_count` is `total`. The estimate is people-search rate ×
   min(`limit`, total) (+ the `experience` and `professional_network` groups the filter and `FIELDS` touch, filter
   and response each), plus company-search rate × the new companies to grade (at most one per person, + the
   `headcount`, `funding` and `taxonomy` groups returned).

`senior: true` (the default) keeps only new roles at VP, Head or C-level; `false` keeps every move.

**Champions mode** (`profiles`, `months`): no call. `total` is the number of profiles; the estimate is the
`crustdata_people_enrich_v2` per-profile rate × total, plus company-search rate × total for the grading.

Then ask in one message, for example: "124 people left Salesforce for a VP or C-level role in the last 6 months.
Pulling them and grading their new companies costs about N credits (rate × rows from your rate card). Go ahead, and
what is your cap?" For a champions list: "40 profiles: the enrich rate × 40, about N credits. Go ahead, or start
with the first 10?" Skip the
question if the prompt already gave a budget.

## 2 · Pull

**Alumni mode.** `crustdata_people_search_db_v2` with the same `filters`, `fields: FIELDS`, pages of up to 100,
passing `cursor: next_cursor`, up to `limit` people (default 50). `P` is the per-person cost (people-search rate
plus priced premium groups) and `C` the per-company grading cost (company-search rate plus priced premium groups).
Keep `C × min(limit, total)` of `maxCredits` free for the company lookups: a page holds at most
`(maxCredits − spent − C × min(limit, total)) / P` people, and you stop at 0 or when there is no `next_cursor`.

**Champions mode.** `crustdata_people_enrich_v2` with `{professional_network_profile_urls: [up to 25], fields:
FIELDS}`, one call at a time, at most `maxCredits / (enrich rate + C)` profiles in all. Take
`matches[0].person_data` of each row. Each match bills the enrich rate; not-found and redacted rows are free.

**Keep only real moves.** For each person:

- The new job (`to`): a `ED.current` entry that started on or after `since`, whose company is not `CID`, whose
  `company_headcount_latest` is 10 or more, whose company name is not `-`, self-employed, freelance, stealth
  (anything starting with it), confidential, private, independent (anything starting with it), career break or
  sabbatical, and whose title does not contain advis, board, investor, mentor, member, volunteer, angel,
  ambassador, fellow, intern or student. Take the one marked `is_default`, else the latest start. None: drop.
- Alumni mode with `senior`: the new title must contain chief, a C-level acronym (CEO, CRO, CTO, ...), president,
  SVP, EVP, VP, vice president or head as a whole word. Else drop.
- The old job (`from`): the latest `ED.past` entry (at `CID` in alumni mode) that ended on or before the new start,
  at another company than `to`. None: drop.
- `from.until` and `to.since` are `YYYY-MM` (first 7 characters of the dates).

**Grade the new companies.** `crustdata_company_search_db_v2` with `filters: {field: "crustdata_company_id", type:
"in", value: <distinct new company ids, up to 100>}`, `limit: <number of ids>`, `fields: ["crustdata_company_id",
"basic_info.name", "basic_info.primary_domain", "basic_info.logo_permalink",
"taxonomy.professional_network_industry", "headcount.total", "headcount.growth_percent",
"funding.last_round_type", "funding.total_investment_usd"]`. `C` per company; send only as many ids as
`(maxCredits − spent) / C` allows. For each move set `to.logo` (the company logo, else the one from the job),
`to.domain`, `to.headcount`, `to.growth_6m` (`headcount.growth_percent.6m` **rounded to a whole number**, null if
missing), `to.round` (`seed` Seed, `series_a` Series A … `series_e` Series E, else empty) and `to.industry`.

The ICP is `icp`, by default `{minHeadcount: 50, maxHeadcount: 5000, minGrowth6m: 0}`, plus `industries` if the user
gave them. Fit grades:

- **strong**: inside the headcount band, in the industries (if given), and `growth_6m` 10 or more.
- **fit**: inside the band and industries, and `growth_6m` missing or at least `minGrowth6m`.
- **outside**: anything else.

`fit_reason`, first that applies: `size unknown`, `larger than ICP`, `smaller than ICP` (outside the band),
`other industry`, `headcount fell sharply` (growth below −40%: flag it rather than read it as real shrinkage, and
check it), `shrinking` (below `minGrowth6m`), `growing N%` (10 or more), else `in ICP band`.

Sort strong, fit, outside, then latest `to.since` first.

## Errors

- 403 that names a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session.
- 403 on the endpoint itself (`not_on_plan`): skip that step, say so in one line (ask your Crustdata contact to
  enable it), and carry on with what is left.
- 402 (`out_of_credits`): stop, deliver what came back, say why in one line and give `spent`.
- 429: wait, then retry once. 5xx: retry once, then report the gap and continue.

When a step is skipped or the run stops, deliver what came back. Set `stopped` to `{step, reason, status, message}`
and `notice` to the one-line reason.

## Check before you share

Profiles can be stale. Before a result leaves the team, confirm each move you show with `crustdata_web_search`
(the person's own post, a press note or the new company's team page; priced per query in `crustdata_credit_costs`). Keep unconfirmed moves
in the list, set `verified: false` on them, and leave them off the image; the renderer then shows only confirmed
moves.

## 3 · Render

Save the result as JSON with these keys:

- `origin`: `{name, logo, domain}` in alumni mode, null in champions mode
- `senior` (true only in alumni mode with `senior` not false), `since`, `months`, `icp`
- `total`, `fetched`, `complete` (`fetched >= total`), `moves_found` (number of moves), `fits` (moves not
  outside), `spent`, `stopped` (null if none), `notice` (null if none)
- `moves`: a list, each `{name, face, url, fit, fit_reason, from: {company, title, logo, until}, to: {company,
  cid, title, logo, since, domain, headcount, growth_6m, round, industry}}`, plus `verified` when checked

Then:

```bash
python3 scripts/render.py result.json champion-tracking.png [--public]
```

Five rows of moves into companies that fit, each with the person and old role, an arrow, the new company and role,
and one number: the new company's 6-month headcount growth. Then "+N more moves in the list". In champions mode the
title reads "Where your champions went". `--public` shows every person as first name and surname initial and keeps
only rows with a real photo and logo, for anything shared outside the team. Images are inlined, so the HTML stands
alone.

## 4 · Report

The image, then the full list (name, old title, new company, new title, start month, fit and reason, profile URL),
then one line: how many moved, how many into companies that fit. End with `Used N credits.`, N being `spent`.

Work emails for the people at fitting companies are a separate, opt-in step:

1. Access first, free: `crustdata_account_endpoints_v2` with `path: "/batch/person/contact/enrich"` and with
   `path: "/person/contact/enrich"`, in parallel. If neither returns `status: "enabled"`, skip contacts and tell the
   user contact enrichment isn't on their plan.
2. Price it from `crustdata_credit_costs`: the business-email rate per matched person (unmatched people are free;
   `verified: true` adds 0.5). Ask, for example: "Find work emails for these 6 people? Up to <rate> × N credits,
   charged only for people matched." Send only as many URLs as `maxCredits` covers at that rate.
3. Batch first: `crustdata_batch_person_contact_enrich` with `professional_network_profile_urls`, `fields:
   ["business_email"]` and `user_query`. If it returns a `batch_id` without results, fetch them with
   `crustdata_get_batch` (free); never resubmit, because that bills again. The batch call reports its spend as an estimate (often 0) and bills when the job finishes, so count it as matched people × the contact rate from `crustdata_credit_costs`. If batch isn't enabled or returns a 403,
   fall back to `crustdata_people_contact_enrich` with `fields: ["contact.business_emails"]` (up to 100 URLs a call).
4. Show each email as returned, with its status. Never drop an email because its domain differs from the company's;
   add a note if it does.

## Example

`examples/salesforce-6-months.json` and `.png`, run 27 Nov 2026: Salesforce alumni who started a VP or C-level
role since 28 May 2026. 124 matched; 17 were senior go-to-market or engineering leaders moving into companies of
100 to 5,000 people. The five on the image (Iterable CRO, Iterable SVP Customer Success, MNTN SVP Inside Sales,
LumApps Chief Customer Officer, ThoughtSpot VP EMEA Commercial) were each confirmed on the web; the links are in
`notes`. Search cost 4.56 credits.
