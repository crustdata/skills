---
name: crm-enrichment
display-name: CRM Enrichment
category: sales-gtm
icon: database-zap
summary: "Fill in industry, size, funding, HQ, title and seniority for every domain and contact in your CRM."
sample-prompts:
  - "Here's a CSV of our accounts with a contact per row. Fill in industry, headcount, funding, HQ, title and seniority."
  - "Enrich these 200 company domains with industry, company size, total funding and headquarters"
  - "Which fields can you fill for this account list, and what will it cost before you start?"
description: >
  CRM enrichment and data enrichment for account lists, lead lists and CRM exports. A CSV or list of company
  domains, optionally with a contact name or LinkedIn URL per row, goes in; the same rows come out with industry,
  company size (headcount range), total funding and last round, headquarters, job title and seniority filled in,
  plus a coverage bar per field and a list of every gap. Company enrichment, contact enrichment, firmographics,
  account data cleanup and CRM hygiene in one pass. Asks before spending and stops at a hard credit cap. Use when
  someone wants to enrich, fill in, append, clean up or complete CRM records, a HubSpot or Salesforce export, an
  account list or a lead list.
---

# CRM Enrichment

Input: rows of `{ domain, name?, linkedin? }`. Output: the filled rows, coverage per field, a list of gaps, a PNG.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools: `crustdata_company_search_db_v2`,
`crustdata_people_search_db_v2`, `crustdata_people_enrich_v2`, `crustdata_credit_costs` and
`crustdata_credits_check` (both free), and for the optional emails `crustdata_account_endpoints_v2` (free),
`crustdata_batch_person_contact_enrich`, `crustdata_get_batch` (free) and `crustdata_people_contact_enrich`. Put
every argument inside `params` and pass `format: "json"` to every search. A local Chrome, Chromium or Playwright
for the PNG (optional).

- Pass `user_query` (the user's request, verbatim) on every call that accepts it (`crustdata_credit_costs` and
  `crustdata_credits_check` take no params).
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates. Never quote prices
  from memory. Below, `<search rate>` is the per-result rate of company search and people search, plus the premium
  groups the call filters on or returns (people search bills `experience` and `professional_network` when filtered
  on or returned; company search bills `headcount`, `funding` and the like per its row), and `<enrich rate>` is the
  `crustdata_people_enrich_v2` per-profile rate.

**Credits.** Spend is the sum of each answer's `credits.spent_this_call`, kept in a running `spent`.
`crustdata_people_enrich_v2` has no `credits` block in its JSON: read its `_credits: spent X this call` footer
instead. Never a formula.

## 0 · Estimate and ask (free)

Clean each domain first: lowercase, no scheme, no `www.`, no path. Drop repeats. Count the rows, the distinct
domains, the contacts by name (a name and no LinkedIn URL) and the contacts by URL.

Worst case: `2 × domains × <search rate>` (one row, plus the retry) `+ contacts by name × <search rate> +
contacts by URL × <enrich rate>`. Tell the user in one message, with the rates filled in:

> 480 rows: 480 domains, 450 contacts by name, 30 by LinkedIn URL. Up to (960 + 450) × <search rate> +
> 30 × <enrich rate> credits. Run all of them, and what is the most you want to spend?

If the prompt already gave a row count or a budget, skip the question and use the budget as `maxCredits`. If the
estimate is over half the balance (`crustdata_credits_check`, free), say so.

## 1 · Pull

Before each call, skip it if its worst case (`<search rate>` per search row, `<enrich rate>` per URL) would take
`spent` past `maxCredits`, and set `stopped: "budget"`.

- **Companies: one call per domain.** Never one `in` over many domains: shared hosts list tiny pages on the same
  domain (four "Clay ..." pages sit on clay.com), so 10 domains returned 280 matches, and every row is billed.
  Calls for different domains can run in parallel. `crustdata_company_search_db_v2` with
  `filters: {field: "basic_info.primary_domain", type: "=", value: <domain>}`,
  `sorts: [{field: "headcount.total", order: "desc"}]`, `limit: 1`, `fields: ["basic_info", "headcount.total",
  "funding.total_investment_usd", "funding.last_round_type", "locations.headquarters",
  "taxonomy.professional_network_industry"]`, `user_query` (one row). No row, or a row whose `primary_domain` and `all_domains`
  (cleaned the same way) do not hold the domain: retry once with `basic_info.all_domains`, same shape. Still no
  match: the company fields stay empty.
- **Size** is the company's own range (`basic_info.employee_count_range`, e.g. 1001-5000). `headcount.total` counts
  every profile that lists the company, which reads 10x high for marketplaces (Airbnb hosts, Instacart shoppers);
  it goes in `profiles` only.
- **Contacts by name, one call each:** `crustdata_people_search_db_v2` with
  `filters: {op: "and", conditions: [{field: "basic_profile.name", type: "=", value: <name>}, {field:
  "experience.employment_details.current.company_website_domain", type: "=", value: <domain>}]}`,
  `sorts: [{field: "professional_network.connections", order: "desc"}]`, `limit: 1`,
  `fields: ["basic_profile.name", "basic_profile.profile_picture_permalink",
  "social_handles.professional_network_identifier.profile_url", "experience.employment_details.current",
  "professional_network.connections"]`, `user_query` (one row). Namesakes at one company: the better-connected one wins. No row
  means the contact left: the row says "not there now". Run `job-change-detection` to find where they went.
- **Contacts by LinkedIn URL:** `crustdata_people_enrich_v2` with `professional_network_profile_urls` (25 per call)
  and `fields: ["basic_profile", "experience"]`. Keep rows with `match_status: "matched"`, and match each back to
  its input on the handle after `/in/` (lowercased, without `/`, `?` or `#` and what follows), since the API echoes
  a normalised URL in `matched_on`. The profile is `matches[0].person_data`. `<enrich rate>` per match.

Search returns the same company and title fields as enrich for one search row instead of an enrich, so enrich runs
only where a LinkedIn URL is all there is.

**Fill each row.**

- `company` = `basic_info.name`, `logo` = `basic_info.logo_permalink`, `industry` =
  `taxonomy.professional_network_industry`, `headcount` = `basic_info.employee_count_range`, `profiles` =
  `headcount.total`, `funding` = `funding.total_investment_usd`, `last_round` = `funding.last_round_type`, `hq` =
  `locations.headquarters`.
- `title` and `seniority` (`title`, `seniority_level`) come from the current job whose `company_website` (cleaned)
  is the row's domain, the `is_default` one first; else the default current job, else the first.
  `face` = `basic_profile.profile_picture_permalink`. A row given by URL takes `contact` from `basic_profile.name`.
- Empty values are `null`. Never fill a gap by guessing.
- `coverage`: one entry `{field, found, of}` per field, in this order: industry, headcount, funding, hq (`of` = all
  rows), title, seniority (`of` = rows with a contact). `missing`: every empty cell as `"<domain>: <field>"`;
  title and seniority count only on rows with a contact.

**When a call fails**, still build the result from what came back:
- 402 (out of credits): stop everything, `stopped: "out_of_credits"`. Report what was filled and what it spent.
- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't ask for it again this session.
- 403 on the endpoint itself (`crustdata_people_enrich_v2` or `crustdata_people_search_db_v2` not on the plan):
  skip that step for the rest of the run, keep the company fields, `stopped: {"<tool>": "no_access"}`. Say:
  "Contact data isn't on your plan, so the rows come without titles. Ask your Crustdata contact to enable it."
- 429: wait, retry once. 5xx: retry once, then leave those cells empty and list them in `missing`.

## 2 · Optional: work emails (opt-in, never by default)

Only when the user asks for emails, and only after showing the filled table.

1. **Check access, free**: `crustdata_account_endpoints_v2` with `path: "/batch/person/contact/enrich"` and with
   `path: "/person/contact/enrich"`, in parallel. If neither returns `status: "enabled"`, skip emails and tell the
   user contact enrichment isn't on their plan.
2. **Price it** from `crustdata_credit_costs`: billed per matched person per contact type (business email here),
   unmatched people are free, `verified: true` adds its own rate per verified email. Ask: "Find work emails for
   these N contacts? Up to N × <business email rate> credits, charged only when one is found."
3. **Batch first**: `crustdata_batch_person_contact_enrich` with `professional_network_profile_urls`,
   `fields: ["business_email"]`, `user_query`. If it returns a `batch_id` without results, fetch them with
   `crustdata_get_batch`; never resubmit, because that bills again. The batch call reports its spend as an estimate (often 0) and bills when the job finishes, so count it as matched people × the contact rate from `crustdata_credit_costs`.
4. **Fallback** when batch isn't enabled or returns a 403: `crustdata_people_contact_enrich` with the profile URLs
   (up to 100 per call), `fields: ["contact.business_emails"]` (never the whole `contact` group) and `user_query`.
   The answer is `results[]` with `business_emails[].email`.

Show each email as returned, with its status. Never drop an email because its domain differs from the row's
domain; you may add a note that it does. Add the spend from each answer as above.

## 3 · Render

Save `result.json` in this shape, then run render.py:

```json
{"rows": [{"domain": "", "contact": "", "company": "", "logo": "", "industry": "", "headcount": "1001-5000",
   "profiles": 0, "funding": 0, "last_round": "", "hq": "", "title": "", "seniority": "", "face": ""}],
 "coverage": [{"field": "industry", "found": 10, "of": 10}], "missing": ["figma.com: funding"],
 "estimate": {"rows": 0, "domains": 0, "contacts_by_name": 0, "contacts_by_url": 0, "credits": 0},
 "spent": 0, "total": 0, "fetched": 0, "complete": true, "stopped": null}
```

`total` is the row count, `fetched` the rows with a company or a title, `complete` is false when anything stopped.

```bash
python3 scripts/render.py result.json crm-enrichment.png
```

One row per fully filled company: logo, name, domain, industry, HQ city and the size range. Rows with a gap are
left off the image. It shows the first rows and says how many more there are; always give the full table as CSV,
with the coverage per field and the gaps in the report. Images are inlined into the HTML. Without Chrome, Chromium or Playwright it
writes the HTML next to it; then give the table.

Before the image goes to anyone else, sanity-check the funding totals: they include every tracked round and can
count secondaries. Check any figure that looks out of line on the web, or leave it out.

## 4 · Report

The image, then one line per field under 100% with the reason, then `Used N credits.` (N = `spent`, the summed
`spent_this_call`). Never fill a gap by guessing.

## Example

`examples/ten-saas-accounts.json` and `.png`: 10 domains with a contact each, live on 27 Nov 2026. All 60 fields
filled. Used 0.60 credits.
