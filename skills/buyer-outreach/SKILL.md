---
name: buyer-outreach
display-name: Buyer Outreach
category: sales-gtm
icon: send
summary: "Describe your ideal customer, get buyers at the best-fit companies, their work emails and a draft for each."
sample-prompts:
  - "Find US devtools companies at Series A or B, the CTO or VP Engineering at each, and draft an email to each."
  - "Find buyers at fast-growing UK fintechs: Head of Payments or CFO, with work emails and a short first email."
  - "Target accounts for our security product, then the CISO at the top 10 and a draft that opens on a real signal."
description: >
  End-to-end outbound prospecting for sales teams: ideal customer profile to account list to buyers to contact
  data to outreach. Takes an ICP (industry or category, headcount band, country, funding stage, growth), finds the
  matching companies ranked by growth, finds one or two likely buyers at each by title (CTO, VP Engineering, Head
  of Platform, CISO, CFO, CRO), looks up their business emails, and drafts one short email per
  buyer that opens on a real signal from the data (a new round, a hiring push, headcount growth, a new role). Saves
  drafts to Gmail when connected, never sends. Counts first and asks before every paid step, with a hard credit cap.
  Use for "find buyers and reach out", "outbound list with emails", "prospect list", "who to email at these
  accounts", "account-based outreach", "write first emails to target accounts".
---

# Buyer Outreach

Input: an ICP and the buyer titles you sell to. The ICP is structured input, not a sentence: `categories`,
`industries`, `rounds`, `country`, `minHeadcount`, `maxHeadcount` and `minGrowth6m`. Turn a plain description into
those fields first. Output: a short list of buyers with masked-in-image emails, a draft email per buyer, a PNG, and
the cost of each step.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode): `crustdata_credit_costs`,
`crustdata_account_endpoints_v2`, `crustdata_autocomplete_company_v2`, `crustdata_company_search_db_v2`,
`crustdata_job_search`, `crustdata_people_search_db_v2`, `crustdata_batch_person_contact_enrich`,
`crustdata_get_batch`, `crustdata_people_contact_enrich`, and `crustdata_web_search` for checks. Every call puts its
arguments inside `params`; the search tools also take `format: "json"` (contact enrich has no `format` and returns
JSON). `crustdata_credit_costs` and `crustdata_credits_check` take no params.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates. Never quote prices
  from memory. Every estimate below is "rate × rows (+ premium groups)": the tool's per-result rate times the rows,
  plus any premium group the call filters on or returns, as the rate card prices them.
- `spent` is the sum of `credits.spent_this_call` from each response (or the `_credits: spent X this call` footer),
  per stage and in total. Never a formula. Counts with `limit: 0`, aggregations and empty results are free.

A Gmail connector with a create-draft tool is optional. Chrome, Chromium or Playwright for the PNG;
without one the image comes out as a self-contained HTML file.

## The flow

Describe your ideal customer → find matching companies → find the buyers → get contact details → draft outreach.
Run one stage per turn, so the user approves each paid step. Every stage has a `maxCredits` cap (default 2): never
start a call whose rate-based estimate could pass it.

### 1 · Accounts (company-search rate per company)

Resolve category and industry values with `crustdata_autocomplete_company_v2` (`{field: "taxonomy.categories" or
"basic_info.industries", query}`, free); a guessed value returns zero rows.

`filters` is `{op: "and", conditions: [...]}` with one `{field, type, value}` leaf per ICP part given:
`taxonomy.categories` `in` categories, `basic_info.industries` `in` industries, `funding.last_round_type` `in`
rounds, `locations.country` `=` country (ISO-3), `headcount.total` `=>` minHeadcount (20 if not given) and `=<`
maxHeadcount, `headcount.growth_percent.6m` `=>` minGrowth6m. `sorts`: `[{field: "headcount.growth_percent.6m",
order: "desc"}]`.

- **Count.** `crustdata_company_search_db_v2` with `{filters, sorts, limit: 1, fields: ["basic_info.name"],
  user_query}` (one row at the company-search rate). Ask: "47 companies match. Pull the top 25 by growth? That is
  <rate> × 25 (+ headcount and funding groups if priced), about N credits." and wait.
- **Pull.** The same tool with `fields: ["crustdata_company_id", "basic_info.name", "basic_info.primary_domain",
  "basic_info.logo_permalink", "basic_info.description", "revenue.acquisition_status", "headcount.total",
  "headcount.growth_percent", "funding.last_round_type", "funding.last_round_amount_usd",
  "funding.last_fundraise_date"]`. `limit` defaults to 25 (at most 500). Page size is the smaller of 100, what is
  left of `limit`, and what is left of `maxCredits` divided by the per-company cost (rate plus priced premium
  groups); stop at 0. Pass `cursor: next_cursor` for the
  next page; stop when there is none.
- **Open roles** (free). `crustdata_job_search` with `limit: 0`, `filters: {op: "and", conditions: [{field:
  "company.basic_info.crustdata_company_id", type: "in", value: [<up to 100 ids>]}, {field: "metadata.date_added",
  type: "=>", value: "<today minus 60 days>"}]}` and `aggregations: [{type: "group_by", field:
  "company.basic_info.crustdata_company_id", agg: "count", size: <number of ids>}]`. Each bucket `count` is that
  company's `open_roles`; no bucket is 0.
- **Shape.** Drop rows whose `revenue.acquisition_status` is `acquired`. Keep per account `cid`, `name`, `domain`,
  `logo`, `about` (first 200 characters of the description), `headcount`, `growth_6m` (6-month growth rounded to a
  whole number), `round` (label: `pre_seed` Pre-seed, `seed` Seed, `series_a` Series A, `series_b` Series B,
  `series_c` Series C, `series_d` Series D, else the raw value), `round_usd`, `round_date`, `open_roles`.

Read what each top company sells and drop the ones plainly outside the ICP.

### 2 · Buyers (people-search rate per profile)

Default buyer titles are for selling to engineering, in this order: Chief Technology Officer, CTO, VP Engineering,
Head of Engineering, Head of Platform, Head of Infrastructure. Use the user's own list when given
(`["CISO","Head of Security"]`, `["CFO","VP Finance"]`); its order is the ranking.

`crustdata_people_search_db_v2` with `filters: {op: "and", conditions: [{field:
"experience.employment_details.current.company_id", type: "in", value: [account cids]}, {op: "or", conditions: [one
{field: "experience.employment_details.current.title", type: "(.)", value: <title>} per buyer title]}, {field:
"assessment.authenticity.tier", type: "=<", value: 1}, {field: "professional_network.connections", type: "=>",
value: 100}]}`.

- **Count** with `limit: 1`, `fields: ["basic_profile.name"]`, and give the estimate: people-search rate × the pull
  (+ the `experience` and `professional_network` groups, which this filter and these fields touch, at their rate
  card prices, once for filtering and again for returning).
- **Pull** up to the smaller of `total_count`, 10 × the number of accounts, and 300, in pages of up to 100 with
  `cursor`, under the cap, `fields: ["basic_profile.name", "basic_profile.profile_picture_permalink",
  "social_handles.professional_network_identifier.profile_url", "experience.employment_details.current"]`.
- **Rank.** The fuzzy title search also returns "Executive Assistant to the CTO" and "Engineering Manager". Per
  person, look only at current jobs whose `crustdata_company_id` is one of the accounts. Skip any job title that
  contains (case-insensitive) assistant, chief of staff, staff to, office of, intern, advis, board, investor,
  recruit, coordinator, associate, executive partner, business partner, field cto, solutions, sales or customer.
  "Chief of Staff to the CTO" is not a CTO; a Field CTO sells, they do not buy. Then rank each remaining job by the
  first buyer title it holds as whole words (case-insensitive); no hit, no row. Take the person's best-ranked job.
- **Keep** the best `perAccount` (default 2) per account, best rank first: `cid`, `company` (the job's company
  name), `name`, `face` (photo URL), `url` (profile URL), `title`, `since` (job start, YYYY-MM). List the accounts
  with no buyer.

Show the buyers (name, title, company, since when) **before** any contact lookup.

### 3 · Contacts (billed per matched person, opt-in)

**Access first (free).** Call `crustdata_account_endpoints_v2` with `path: "/batch/person/contact/enrich"` and with
`path: "/person/contact/enrich"`, in parallel. If neither returns `status: "enabled"`, skip this stage and tell the
user contact enrichment isn't on their plan; the buyers and drafts still arrive.

**Ask with the price.** From `crustdata_credit_costs`: the business-email rate per matched person (unmatched people
are free; `verified: true` adds 0.5 per matched person). For example: "Find work emails for these 10 buyers? Up to
<rate> × 10 credits, charged only for people matched." Never send more URLs in total than `maxCredits` covers at
that rate. Business emails only; never ask for personal emails or phones.

**Look up.**

1. Batch first, if enabled: `crustdata_batch_person_contact_enrich` with `{professional_network_profile_urls: [...],
   fields: ["business_email"], user_query}`. It waits for the job. If it returns a `batch_id` without `results`,
   fetch them with `crustdata_get_batch` (`{batch_id}`, free); never resubmit, because that bills again. The batch call reports its spend as an estimate (often 0) and bills when the job finishes, so count it as matched people × the contact rate from `crustdata_credit_costs`. Each
   `results[]` row has `professional_network_url` and `business_email[]` as `{email, status}`.
2. If batch isn't enabled or returns a 403: `crustdata_people_contact_enrich` with
   `{professional_network_profile_urls: [...], fields: ["contact.business_emails"], user_query}`, up to 100 URLs per
   call. Each `results[]` row has `matched_on` (the profile URL), `match_status` and `business_emails[]` with each
   address and its status.

**Show emails as returned.** Keep every business email with its status (deliverable, catch_all, ...). Never drop an
email because its domain differs from the account's: the buyer's `email` is the first returned address. If its
domain is not the account domain (lowercase, `www.` stripped), keep it and add `email_note`, for example
"domain differs from e2b.dev", so the user can decide.

### 4 · Draft outreach (no credits, in the agent)

One short email per buyer: a subject, three or four plain sentences, a clear ask. The first line opens on one real
signal from the data, stated exactly as the data or a source shows it: a round with its size and month, open roles
from the job count, 6-month headcount growth, or a role started in the last six months. No flattery, no claims the
data cannot back. Leave `[your product]` and `[your name]` placeholders unless the user gave them.

If a Gmail connector with a create-draft tool is available, show the drafts and ask "Save these N as Gmail drafts?";
on yes, create one draft per buyer addressed to their email. Never send. Without Gmail, print the drafts.

## Errors

- 403 that names a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't ask for it again this session.
- 403 on the endpoint itself (`not_on_plan`): skip that step, say so in one line (ask your Crustdata contact to
  enable it), and carry on. Contact data is often plan-gated: on a 403 in stage 3, still deliver the buyers and the
  drafts without addresses.
- 402 (`out_of_credits`): stop, deliver what came back, and give `spent`.
- 429: wait, then retry once. 5xx: retry once, then report the gap and continue.

## Check before you share

Profiles can be stale. Before a list leaves the team, confirm each buyer's current title and each signal used in an
opener with `crustdata_web_search` (priced per query in `crustdata_credit_costs`). Mark confirmed rows `verified: true` and keep the links in
`notes`; the renderer with `--public` shows only verified rows with a real photo, logo and email.

## Render

Save the result as JSON with these keys:

- `icp`: an object `{categories, rounds, country, minGrowth6m, headcount: [min, max]}`. A string here breaks
  render.py.
- `accounts_total`, `stages` (`{accounts, buyers, contacts}`: credits per stage), `spent`, `notes` (optional)
- `rows`: one per buyer, each `{account: {name, domain, logo, headcount, growth_6m, round, round_usd, round_date,
  open_roles}, buyer: {name, title, face, email}, opener, draft: {subject, body}}`, plus optional `buyer.email_status`
  and `buyer.email_note`, and `verified` and `sources` when checked

Then:

```bash
python3 scripts/render.py result.json buyers.png [--public]
```

Five rows: account logo and name, buyer photo, name, title and masked email, and the opening line of the draft.
Emails are always masked on the image. Images are inlined, so the HTML stands alone.

## Report

The image, then a table (company, buyer, title, email, email status and note, opener), then the drafts, then one
line with the cost per step, each the sum of that stage's `spent`: `Used N credits (accounts A, buyers B, emails C).`

## Example

`examples/devtools-buyers.json` and `.png`, run 27 Nov 2026: US devtools at Series A or B (47 accounts), CTO and
engineering-head titles at 14 of them, business emails for 6 buyers. The five on the image (Blitzy, E2B, Vapi,
Greptile, Firecrawl, each co-founder and CTO) were confirmed on the web with their company's latest round. That run
dropped Sent because its CTO's only email was on another domain; the skill now keeps such an email and notes the
domain instead. Cost 8.28 credits.
