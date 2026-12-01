---
name: account-signals
display-name: Account Signals
category: sales-gtm
icon: radar
summary: "For each target account, the strongest dated buying signal of the last 30 days, who to contact and an opener."
sample-prompts:
  - "Which of these accounts had a sales buying signal in the last 30 days: glean.com, harvey.ai, sierra.ai, openai.com, perplexity.ai?"
  - "Check my 25 target accounts for new marketing leaders, funding and hiring spikes this month, and tell me who to email first."
  - "Buying signals for selling to engineering leaders at ramp.com, notion.com and vercel.com, with an opener for each."
description: >
  Account buying signals and trigger events for sales and account-based marketing. Takes a target account list (up
  to 25 domains) and the buying function you sell to (sales, marketing, engineering, data, security, finance,
  people, or your own title keywords) and returns the dated signals of the last 30 days for each account: new
  executive hires in that function, team growth in that function (people who joined in the window), a new funding
  round, a hiring spike for the function's roles (postings this window against the one before), and, opt-in,
  leadership posts about the problem space. Ranks the signals, picks the strongest per account, names who to
  contact (the new leader, or the most senior person in the function) and writes one opener line per signal.
  Counts first, asks for a budget, stops hard at maxCredits. Use for "buying signals", "trigger events", "intent
  signals", "why now", "new VP of Sales", "just raised", "hiring spike", "account prioritization", "who to reach out
  to this week", "signal-based selling".
---

# Account Signals

Input: up to 25 account domains, the buying function, optionally a one-sentence pitch.
Output: per account, the dated signals of the last 30 days, the contact and an opener; a PNG of the top 5.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode): `crustdata_credit_costs`,
`crustdata_company_identify_v2`, `crustdata_company_search_db_v2`, `crustdata_people_search_db_v2`,
`crustdata_job_search`, `crustdata_social_posts_v2` for the opt-in posts step, and for opt-in emails
`crustdata_account_endpoints_v2`, `crustdata_batch_person_contact_enrich`, `crustdata_get_batch` and
`crustdata_people_contact_enrich`. Every call puts its arguments inside `params`; the search tools also take
`format: "json"`. `crustdata_credit_costs` and `crustdata_credits_check` take no params.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates; never quote prices
  from memory. Estimates below are "rate × rows (+ premium groups)": the tool's per-result rate times the rows, plus
  any premium group the call filters on or returns, as the rate card prices them.
- `spent` is the sum of `credits.spent_this_call` from each response (or the `_credits: spent X this call` footer).
  Never a formula. Counts with `limit: 0`, aggregations and empty results are free.

Chrome, Chromium
or Playwright for the PNG; without one the chart comes out as a self-contained HTML file.

## Inputs and shared pieces

- `fn`: sales (default), marketing, engineering, data, security, finance or people; or the user's own `keywords`.
- `days`: the window, default 30. `since` is today minus `days`, `before` is today minus twice `days` (YYYY-MM-DD).
- `maxCredits`: the cap, default 10. `pitch`: one full sentence after the hook; default "Open to a quick look at
  how teams in that spot use us?".
- `KW`, the function's title words: sales: Sales, Revenue, GTM, Go-To-Market, Business Development, Commercial,
  Partnerships, RevOps; marketing: Marketing, Growth, Brand, Demand Generation, Communications; engineering:
  Engineering, Infrastructure, Platform, CTO, Software; data: Data, Analytics, Machine Learning, AI; security:
  Security, CISO, Trust, Risk; finance: Finance, CFO, Accounting, Controller, FP&A; people: People, Talent,
  Recruiting, HR, Human Resources.
- `TITLE` is `{op: "or", conditions: [...]}` with one `{field: "experience.employment_details.current.title", type:
  "[.]", value: <word>}` leaf per `KW` word.
- `GATES` are two leaves: `{field: "assessment.authenticity.tier", type: "=<", value: 1}` and `{field:
  "professional_network.connections", type: "=>", value: 100}`.
- Below, `current.` stands for `experience.employment_details.current.`. People calls use `fields:
  ["basic_profile.name", "basic_profile.current_title", "basic_profile.profile_picture_permalink",
  "social_handles.professional_network_identifier.profile_url", "experience.employment_details.current"]` (`PF`).

## 1 · Resolve, estimate, then ask (credit guard)

`crustdata_company_identify_v2` with `{domains: [...up to 25]}`. It is free. Per domain, take the match whose
`company_data.basic_info.primary_domain` equals the domain, else the first match. Keep `crustdata_company_id`, the
name and the domain. Domains with no match go in `not_found`.

Estimate, from `crustdata_credit_costs`: company-search rate × accounts (+ the `funding` and `headcount` groups it
returns, if priced), plus people-search rate × (accounts for the team-growth counts + up to 60 new leaders + up to
8 contact candidates per account) (+ the `experience` and `professional_network` groups these filters and fields
touch, filter and response each). Identify and the job counts are free. Ask in one message, for example: "6
accounts: about N credits for funding, new leaders, team growth, hiring and a contact at each. Reading the
contacts' recent posts is extra: the posts rate × up to 5 posts per account. Go ahead, and what is your cap?" Skip the question
if the prompt gave a budget. Then stop until the user answers.

## 2 · Pull

Before each call, work out its worst case (the tool's rate × `limit`, plus premium groups) and add it to `spent` so
far. If that would pass `maxCredits`, skip that call and every one after it.

1. **Funding.** `crustdata_company_search_db_v2` with `filters: {field: "crustdata_company_id", type: "in", value:
   ids}`, `limit: <accounts>`, `fields: ["crustdata_company_id", "basic_info.name", "basic_info.logo_permalink",
   "headcount.total", "funding.last_fundraise_date", "funding.last_round_type", "funding.last_round_amount_usd",
   "funding.investors"]`.
2. **New leaders.** `crustdata_people_search_db_v2` with `limit: 60`, `fields: PF`, filters an `and` of
   `current.company_id in ids`, `current.start_date => since`, an `or` of `current.seniority_level in ["CXO", "Vice
   President"]` and `current.title [.] "Head"`, `TITLE`, and `GATES`.
3. **Hiring** (free, counts only). Two `crustdata_job_search` calls for all accounts, with `limit: 0` and
   `aggregations: [{type: "group_by", field: "company.basic_info.crustdata_company_id", agg: "count", size: 25}]`.
   Filters: an `and` of `company.basic_info.crustdata_company_id in ids`, an `or` of `job_details.title [.] <word>`
   per `KW` word, and `metadata.date_added => since` (first call) or `=> before` and `=< since` (second call). Each
   bucket's `count` is `jobs` or `jobs_prev`; a missing bucket is 0.
4. **Team growth**, one call per account: `crustdata_people_search_db_v2` with `limit: 1`, `fields:
   ["basic_profile.name"]`, filters `current.company_id = <id>`, `current.start_date => since`, `TITLE`, `GATES`.
   `total_count` is `joined`.
5. **Contacts**, one call per account: `crustdata_people_search_db_v2` with `limit: 8`, `fields: PF`, filters
   `current.company_id = <id>`, `current.seniority_level in ["CXO", "Vice President"]`, `TITLE`, `GATES`.

## 3 · Build the signals

People rules:

- A person counts for an account only through the current job at that `crustdata_company_id`.
- Skip a job title that contains, as a whole word, intern, student, advisor, adviser, board, investor, mentor,
  ambassador, volunteer, freelance or contractor; that contains assistant or coordinator anywhere; or that does not
  hold one of the `KW` words as a whole word.
- Contact per account (`contact_default`): from the step 5 candidates, the best title. A title with Chief, CRO, CMO,
  CTO, CFO, CISO or President beats SVP, EVP or Senior Vice President, which beats VP, Vice President or Head. A
  photo breaks a tie. Keep `{name, title, face, url}`.

Signals, each `{type, date, strength, text, contact, opener}`:

| Signal | When | Strength | `text` |
|---|---|---|---|
| `new_leader` | a step 2 person passes the people rules; `date` is the job's start month (YYYY-MM); the contact is that person | Chief, any C-level title (CxO) or President 6; SVP, EVP, VP or Vice President 5; Head 3.5 | `New <title>` |
| `funding` | `last_fundraise_date >= since` and the round type does not contain secondary, post_ipo, debt or grant; `date` is the fundraise date | 4 | `Raised <amount> <round>`, plus `amount_usd` and `round` |
| `hiring_spike` | `jobs >= 5` and `jobs >= 2 × max(jobs_prev, 1)`; `date` is today | 3 + min(2, log2(jobs / max(jobs_prev, 1)) / 3), 2 decimals | `<jobs> <fn> roles posted in <days> days, up from <jobs_prev>`, plus `jobs`, `jobs_prev` |
| `team_growth` | `joined >= 5`; `date` is today | 2 | `<joined> people joined <fn> in <days> days`, plus `joined` |
| `post` (opt-in) | see step 6 | 1 | `Posted about <word>` |

Funding, hiring and team-growth signals use `contact_default`; with no contact they get `contact: null` and
`opener: null`. Amounts: `$1.75B` (billions to 2 decimals, trailing zeros dropped), `$200M` (whole millions), or no
amount under $1M. Round labels: `pre_seed` pre-seed, `seed` seed, `series_a` to `series_g` Series A to Series G,
`series_unknown` or anything else "round".

Openers are a factual hook, the contact's first name, then the pitch. No claims the data cannot back:

- new leader: `Congrats on the new role as <title> at <company>, <first>. <pitch>`
- funding: `Congrats on the <amount> <round>, <first>. <pitch>`
- hiring spike: `Saw <company> posted <jobs> <fn> roles in the last <days> days, <first>. <pitch>`
- team growth: `Saw <joined> people joined the <fn> team at <company> in the last <days> days, <first>. <pitch>`

Sort each account's signals by strength, then newest date. Sort accounts by their top signal the same way. Accounts
with no signal go in `quiet` (names only).

## Errors

- 403 that names a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session.
- 403 on the endpoint itself (`not_on_plan`): skip that step, say so in one line (ask your Crustdata contact to
  enable it), and carry on with what is left.
- 402 (`out_of_credits`): stop, deliver what came back, say why in one line and give `spent`.
- 429: wait, then retry once. 5xx: retry once, then report the gap and continue.

When a step is skipped or the run stops, deliver every signal already found. Set `stopped` to `{step, reason,
status, message}` and `notice` to the one-line reason.

## 4 · Render

Save the result as JSON with these keys:

- `since`, `days`, `function` (the `fn` name), `keywords` (`KW`), `accounts_checked`, `not_found` (domains),
  `with_signals`, `spent`, `stopped` (null if none), `notice` (null if none), `quiet` (names)
- `accounts`: ranked, only those with signals, each `{name, domain, logo, headcount, contact_default, counts:
  {joined, jobs, jobs_prev}, signals: [...]}`; each signal as in step 3 with `contact: {name, title, face, url}`

Then:

```bash
python3 scripts/render.py result.json signals.png [--public] [--prefer "Name A"]
```

Up to five accounts, one row each: logo and name, the strongest signal that has a contact and an opener, with its
type and date, and the contact's photo, name and title. The opener stays in the report (set SHOW_OPENER in
render.py to draw its hook). Accounts without a contact are left off the image. `--public` shows private people as
first name and surname initial. Before sharing, check each funding round and new role on the open web, keep the
source URLs with the result, and set `"exclude": true` on an account you cannot confirm.

## 5 · Report

The image, then a table per account: every signal with date, contact and the full opener, then the quiet accounts
in one line. End with `Used N credits.`, N being `spent`.

Emails for the contacts are a separate, opt-in step:

1. Access first, free: `crustdata_account_endpoints_v2` with `path: "/batch/person/contact/enrich"` and with
   `path: "/person/contact/enrich"`, in parallel. If neither returns `status: "enabled"`, skip contacts and tell the
   user contact enrichment isn't on their plan.
2. Price it from `crustdata_credit_costs`: the business-email rate per matched person (unmatched people are free;
   `verified: true` adds 0.5). Ask, for example: "Find work emails for these 5 contacts? Up to <rate> × N credits,
   charged only for people matched." Send only as many URLs as `maxCredits` covers at that rate.
3. Batch first: `crustdata_batch_person_contact_enrich` with `professional_network_profile_urls`, `fields:
   ["business_email"]` and `user_query`. If it returns a `batch_id` without results, fetch them with
   `crustdata_get_batch` (free); never resubmit, because that bills again. The batch call reports its spend as an estimate (often 0) and bills when the job finishes, so count it as matched people × the contact rate from `crustdata_credit_costs`. If batch isn't enabled or returns a 403,
   fall back to `crustdata_people_contact_enrich` with `fields: ["contact.business_emails"]` (up to 100 URLs a call).
4. Show each email as returned, with its status. Never drop an email because its domain differs from the company's;
   add a note if it does.

## 6 · Posts (opt-in)

Only after the user says yes. Per account, for the contact of its top signal (else `contact_default`), if there is
room for `maxPostsPerPerson` (default 5) more posts at that rate: `crustdata_social_posts_v2` with
`{professional_network_profile_url: <contact url>, limit: <maxPostsPerPerson>, user_query}`, billed per post at the
rate in `crustdata_credit_costs`. The first post
dated on or after `since` whose text names a `KW` word (or the user's topic) adds a `post` signal: strength 1,
`text` `Posted about <word>`, `excerpt` (first 200 characters), `url`, opener `Enjoyed your post on <word>, <first>.
<pitch>`. Then sort again.

## Example

`examples/sales-signals.json` and `.png`, run 27 Nov 2026, selling to sales leaders at six AI companies, last 30
days: Harvey posted 38 sales roles against 1 the month before; Sierra raised a
$1.75B Series F; OpenAI closed $11B. Every claim on the image has a source URL in the JSON. Cost 3.0 credits.
