---
name: signup-autofill
display-name: Signup Autofill
category: more
icon: text-cursor-input
summary: "Turn a signup email into the name, job title, company, company size and industry your form can pre-fill."
sample-prompts:
  - "A user signed up with alex.rivera@yourcompany.com. What can I pre-fill on my signup form?"
  - "Give me a Node snippet that pre-fills company, size, industry and job title from a signup email"
  - "Pre-fill the signup form for these 20 emails and show what each one would get, under 2 credits"
description: >
  Signup form autofill and progressive profiling from one work email. A signup email in; out come the fields a
  signup or onboarding form can pre-fill: first name, last name, job title, seniority, company name, company
  domain, company size (employee range and headcount), industry, country and HQ. Ships a copy-paste Node.js
  backend snippet (built-in fetch, timeout and fallback to an empty form on any error) that calls the public
  Crustdata API, so product builders can cut signup form fields, shorten onboarding, raise conversion and
  enrich users at signup without an extra form step. Skips personal email (gmail, outlook), checks the person
  currently works at the email's company, and ignores shared hosts like notion.so. Use when someone asks to
  auto-fill or pre-fill a signup form, reduce form fields, enrich new users at signup, look up the company
  behind a signup email, or wants code for email-to-company enrichment in their app.
---

# Signup Autofill

Input: one or more signup emails. Output: the form fields to pre-fill per email, and a backend code snippet.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools: `crustdata_company_search_db_v2`,
`crustdata_people_search_db_v2`, `crustdata_credit_costs` (free), and `crustdata_person_identify` and
`crustdata_people_enrich_v2` only when the user allows the email lookup. Put every argument inside `params` and pass `format: "json"` to every search. Never
start a call whose worst case would take `spent` past `maxCredits`. A local Chrome, Chromium or Playwright for the
PNG (optional).

- Pass `user_query` (the user's request, verbatim) on every call that accepts it (`crustdata_credit_costs` takes no
  params).
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates. Never quote prices
  from memory. Below, `<company rate>` is the company search per-result rate; `<person rate>` is the people search
  per-result rate plus its premium groups (this search filters on `experience` and `professional_network` and
  returns `experience` and `professional_network`; each group bills once for the filter and again for the
  response); `<identify rate>` is the `crustdata_person_identify` rate per matched email; `<enrich rate>` is the
  `crustdata_people_enrich_v2` per-profile rate.
- Spend is the sum of each answer's `credits.spent_this_call`, kept in a running `spent`. Never a formula.
For the snippet in the user's app: Node 18+ and a Crustdata API key in `CRUSTDATA_API_KEY`.

## Which emails get which lookup

Lowercase and dedupe the emails, and drop invalid ones.

- **Free mail**: the domain's first label is one of gmail, googlemail, yahoo, ymail, hotmail, outlook, live, msn,
  icloud, me, mac, aol, proton, protonmail, pm, gmx, yandex, mail, zoho, hey, fastmail, qq, 163. No call, no cost.
  Only split `first.last@` into a first and last name.
- **Name tokens**: the local part without any `+tag`, split on `.`, `_` and `-`, keeping tokens of 2+ letters.
  Two or more tokens is `first.last@`; one is `first@`; none gets the company only.
- **Role mailboxes**: a local part (without `+tag`) of jobs, hello, info, sales, support, team, contact, careers,
  hr, admin, billing, noreply, no-reply or no_reply. They belong to no one person: look up the company, but skip
  the person search and the email lookup. In testing, jobs@stripe.com matched two strangers by name search and an
  ex-employee by email lookup, and every match was rightly rejected after it was paid for.

## 1 · Estimate (free) and ask only when it matters

Likely: `<company rate>` per work domain, plus `<person rate>` per `first.last@` email or `2 × <person rate>` per
`first@`. At most: `6 × <company rate>` per domain (3 rows, plus the retry), plus `3 × <person rate>` per
`first.last@` or `5 × <person rate>` per `first@`, plus `<identify rate>` + `<enrich rate>` per matched email when the email lookup is
allowed. Empty results are free.

- One to a few emails: say the estimate in one line, with the rates filled in, and go on, unless the user asked
  to be asked.
- A list: tell the user in one message and wait:

  > 40 emails: 36 work, 4 personal (skipped, free). Likely 36 × (<company rate> + <person rate>) credits, at most
  > <the worst case above>. Cap it at 5?

- If the prompt gives a budget ("under 2 credits"), use it as `maxCredits` and do not ask.

## 2 · Pull

Per work email, cheapest reliable path first.

1. **Company, one call per unique work domain** (calls can run in parallel). Never one `in` over many domains:
   squatter pages on big domains crowd small companies out of the answer, and every extra row is billed.
   `crustdata_company_search_db_v2` with `filters: {field: "basic_info.primary_domain", type: "=", value:
   <domain>}`, `sorts: [{field: "headcount.total", order: "desc"}]`, `limit: 3`,
   `fields: ["basic_info.crustdata_company_id", "basic_info.name", "basic_info.primary_domain",
   "basic_info.all_domains", "basic_info.logo_permalink", "basic_info.employee_count_range", "headcount.total",
   "taxonomy.professional_network_industry", "locations.country", "locations.headquarters"]`, `user_query`. No
   usable row: once more on `basic_info.all_domains`, same shape.

   Keep the first (biggest) row whose name (lowercased, letters and digits only) is 3+ characters and starts with the domain's
   first label, or the reverse. Else keep the only row. The domain must be in its `primary_domain` or
   `all_domains`. A shared host like `notion.so` (20 tiny workspaces, none called Notion) resolves to no company
   rather than a wrong one.
2. **Person, one call per email** (not for role mailboxes or emails with no name token).
   `crustdata_people_search_db_v2` with `fields: ["crustdata_person_id", "basic_profile.name",
   "basic_profile.profile_picture_permalink", "experience.employment_details.current",
   "professional_network.connections"]`, `user_query`, and `filters` an `and` of:
   - `experience.employment_details.current.company_id = <company id>` (no company:
     `experience.employment_details.current.company_website_domain = <domain>`)
   - `{field: "basic_profile.name", type: "(.)", value: <token>}` per name token: the first two for `first.last@`,
     the one for `first@`
   - `professional_network.connections => 100`

   `limit: 3` for `first.last@`, `limit: 5` for `first@`.
3. **Email lookup** (`<identify rate>` per match, far more than a search row) only when the user allows it, and only
   for emails step 2 could not place. Ask before turning it on. `crustdata_person_identify` with `emails:` up to 25
   per call. Its `person_data` has no work history or connections, and the lookup alone is not trusted: enrich every
   `matched` row's `social_handles.professional_network_identifier.profile_url` in one `crustdata_people_enrich_v2`
   call (same fields) and check that row for `professional_network.connections` 100 or more and the rules below.

**Pick the person.** The person's current row must be at that company id (or its `company_website` is the
domain), the `is_default` row first. Its title must not say intern, student, campus, ambassador, fellow, trainee,
apprentice, volunteer or advisor. For `first@`, the first word of the name must equal the token. Then the most
senior (CXO, then Owner / Partner, Vice President, Director, Manager or Entry Level Manager, Senior), then the most
connections. `match` is `"name in email"`, `"first name, most senior"` or `"email"`.

**Fill the form.** Person: `first_name` (first word of the name), `last_name` (the rest), `job_title`,
`seniority` (`seniority_level`), `face`. Company: `company_name`, `company_domain` (`primary_domain`),
`company_logo`, `company_size` (`employee_count_range`), `headcount` (`headcount.total`), `industry`, `country`,
`hq` (`locations.headquarters`). Fields it cannot fill stay `null`: the form leaves them for the user. Never guess a
value.

## 3 · Show it

Save `result.json` in this shape:

```json
{"results": [
   {"email": "", "personal": false, "prefill": {"first_name": "", "last_name": "", "job_title": "", "seniority": "",
    "face": "", "match": "name in email", "company_name": "", "company_domain": "", "company_logo": "",
    "company_size": "", "headcount": 0, "industry": "", "country": "", "hq": ""}, "filled": ["person", "company"]},
   {"email": "", "personal": true, "prefill": {"first_name": null, "last_name": null}}],
 "estimate": {"emails": 0, "work": 0, "personal": 0, "credits_likely": 0, "credits_max": 0},
 "spent": 0, "total": 0, "fetched": 0, "complete": true, "stopped": null}
```

`fetched` is the people placed plus the companies found.

- One email: `python3 scripts/render.py result.json signup-autofill.png` (before/after form) and list the fields.
  Without Chrome, Chromium or Playwright it writes the HTML; then list the fields.
- A list: a short table, email (masked: `•••@ramp.com`), name, title, company, size, industry.
- Give the snippet from `snippets/autofill.mjs` when the user builds this into an app (see below).
- End with one line: `Used N credits.`, N being `spent` (the summed `spent_this_call`).

## The snippet for the user's backend

`snippets/autofill.mjs` (Node 18+, no dependencies) makes the same two calls over the public API:

- `POST https://api.crustdata.com/company/search` and `POST https://api.crustdata.com/person/search`, headers
  `Authorization: Bearer $CRUSTDATA_API_KEY`, `x-api-version: 2025-11-01`.
- `AbortController` timeout per call (default 1,500 ms). Any 401/402/403/429, timeout or network error returns
  nulls, so signup never blocks on enrichment.
- Free mail is skipped before any call, and role mailboxes before the person call. Cost: one company row plus
  one person row per result (1 row for `first.last@`, up to 5 for `first@`), at the account's rates.

Tell the user: call it server side only (it holds the API key), cache by domain, and run it after the email
field loses focus, not on each keystroke.

## Errors and limits

- **403 naming a gated field**: drop only that field, re-run the call once, carry on, tell the user which field
  was unavailable, and don't ask for it again this session.
- **No access (403)** on a step's endpoint: skip that step and spend nothing more on it, `stopped: {"<tool>":
  "no_access"}`. Return what the other step found (usually the company fields) and say in one line: "Person lookup
  isn't on your plan, so only company fields were filled. Ask your Crustdata contact to enable it."
- **429**: wait, retry once. **5xx**: retry once, then leave those fields empty and say so.
- **Out of credits (402)**: stop, `stopped: "out_of_credits"`, return what was filled so far and what it spent.
- **Budget reached**: `stopped: "budget"`. Say how many emails were filled and offer to continue.
- **Personal email**: no lookup, no cost. Only a first and last name split from `first.last@` personal addresses.
- **No match**: the fields stay empty. Do not fill them from the domain name or a guess.
