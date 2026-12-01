---
name: signup-enrichment
display-name: Signup Enrichment
category: sales-gtm
icon: user-search
summary: "Who is behind every signup email: name, title, company size and funding, ranked by fit for sales."
sample-prompts:
  - "Here are this week's signup emails. Who are they, and who should sales call first?"
  - "Research these 50 trial signups: name, title, company size and last funding round"
  - "Rank our new signups by fit, companies of 50 to 2,000 people, and skip gmail addresses"
description: >
  Signup enrichment and lead enrichment for inbound leads, trial users and product signups. A list of signup
  emails goes in; for each work email the person (name, title, seniority, photo) and their company (size range,
  last funding round, logo) come out, with a fit score out of 100 and a Call first, Good fit or Later badge,
  ranked as a lead board. Lead scoring, inbound lead qualification, reverse email lookup and PLG signup research.
  Every match is checked against the email's company; free-mail addresses are skipped. Asks before spending and
  stops at a hard credit cap. Use when someone asks who signed up, who is behind a list of emails, which leads to
  call first, or wants to qualify or score inbound signups.
---

# Signup Enrichment

Input: signup emails, optionally an ICP size band `{ minHeadcount, maxHeadcount }` (default 50 to 5,000).
Output: ranked leads with a fit score, and a lead-board PNG.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools: `crustdata_company_search_db_v2`,
`crustdata_people_search_db_v2`, `crustdata_person_identify`, `crustdata_credit_costs` and
`crustdata_credits_check` (both free), and for the optional emails or phones `crustdata_account_endpoints_v2`
(free), `crustdata_batch_person_contact_enrich`, `crustdata_get_batch` (free) and
`crustdata_people_contact_enrich`. Put every argument inside `params` and pass `format: "json"` to every search.
Never start a call whose worst case would take `spent` past `maxCredits`. A local Chrome, Chromium or Playwright
for the PNG (optional).

- Pass `user_query` (the user's request, verbatim) on every call that accepts it (`crustdata_credit_costs` and
  `crustdata_credits_check` take no params).
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates. Never quote prices
  from memory. Below, `<company rate>` is the company search per-result rate plus the premium groups it returns
  (`headcount`, `funding`); `<person rate>` is the people search per-result rate plus its premium groups (this
  search filters on and returns `experience` and `professional_network`; each group bills once for the filter and
  again for the response); `<identify rate>` is the `crustdata_person_identify` rate per matched email.
- Spend is the sum of each answer's `credits.spent_this_call`, kept in a running `spent`. Never a formula.

## Which emails get which lookup

Lowercase and dedupe the emails, and drop invalid ones.

- **Free mail** is listed in `personal` and skipped: the domain's first label is one of gmail, googlemail, yahoo,
  ymail, hotmail, outlook, live, msn, icloud, me, mac, aol, proton, protonmail, pm, gmx, yandex, mail, zoho, hey,
  fastmail, qq, 163.
- **Name tokens**: the local part without any `+tag`, split on `.`, `_` and `-`, keeping tokens of 2+ letters.
  Two or more tokens is `first.last@`; one is `first@`.
- **Role mailboxes**: a local part (without `+tag`) of jobs, hello, info, sales, support, team, contact, careers,
  hr, admin, billing, noreply, no-reply or no_reply. Look up the company, but skip the name search and
  `crustdata_person_identify`: the lead keeps `match: "not found"`. Live, jobs@stripe.com was billed for an email
  lookup match and two name-search rows, and every result was rightly rejected.

## 0 · Estimate and ask (free)

Likely: `<company rate>` per work domain, plus `3 × <person rate>` per `first.last@` email or `5 × <person rate>`
per `first@`. At most: `2 × <company rate>` per domain, plus, per work email that is not a role mailbox,
`5 × <person rate> + <identify rate> + <person rate>` (every email taking the longest path). Empty results are
free. Tell the user, with the rates filled in:

> 120 emails: 104 work, 16 personal (skipped). Likely <likely> credits, at most <max> if every email needs the
> email lookup. Cap it at 20?

If the prompt already gave a budget, use it as `maxCredits`.

## 1 · Pull

Per email, cheapest reliable path first.

1. **Company, one call per unique work domain** (calls can run in parallel). Never one `in` over many domains:
   squatter pages on big domains crowd small companies out of the answer, and every extra row is billed.
   `crustdata_company_search_db_v2` with `filters: {field: "basic_info.primary_domain", type: "=", value:
   <domain>}`, `sorts: [{field: "headcount.total", order: "desc"}]`, `limit: 1`, `fields: ["basic_info",
   "headcount.total", "funding.total_investment_usd", "funding.last_round_type",
   "taxonomy.professional_network_industry"]`, `user_query` (one row). Keep it only when its `primary_domain` or `all_domains`
   holds the domain; else retry once on `basic_info.all_domains`, same shape. Size is the company's own range
   (`basic_info.employee_count_range`); the profile count overstates marketplaces 10x.
2. **Name search, one call per email.** `crustdata_people_search_db_v2` with `fields: ["crustdata_person_id",
   "basic_profile.name", "basic_profile.profile_picture_permalink",
   "social_handles.professional_network_identifier.profile_url", "experience.employment_details.current",
   "professional_network.connections"]`, `user_query`, and `filters` an `and` of:
   - `experience.employment_details.current.company_id = <company id>` (no company:
     `experience.employment_details.current.company_website_domain = <domain>`)
   - `{field: "basic_profile.name", type: "(.)", value: <token>}` per name token
   - `professional_network.connections => 100`

   **first.last@**: both tokens, `limit: 3` (up to 3 rows). Never fall back to the first name alone: in testing, a
   first.last address at a large AI lab once matched a different person with the same first name that way.
   **first@**: one token, `limit: 5` (up to 5 rows); the first word of the name must equal the token, then the most
   senior, then the most connections. Scored 5 points lower for the guess.
3. **Email lookup** for what is still unplaced: `crustdata_person_identify` with `emails:` up to 25 per call and
   `user_query` (`<identify rate>` per match). Take `matches[0].person_data` from each `matched` row. Then verify in one
   `crustdata_people_search_db_v2` call: an `and` of `{field: "crustdata_person_id", type: "in", value: [ids]}` and
   `professional_network.connections => 100`, same fields, `limit` = the number of ids. The lookup alone is not
   trusted: in testing it returned a former employee for a first-name address at a payments company, and a campus
   ambassador for one at a design-tool company.

**Rules for a match.** It must have a current row at the company id (or its `company_website` is the domain), the
`is_default` row first, whose title is not intern, student, campus, ambassador, fellow, trainee, apprentice,
volunteer or advisor. Seniority order: CXO, Owner / Partner, Vice President, Director, Manager or Entry Level
Manager, Senior. `match` is `"name in email"`, `"first name, most senior"` or `"email"`.

An email-lookup match with no current role there is kept only when the email has 2+ tokens and every token is in
the matched name: `match: "email, no current role there"`, title, seniority and since null. A stranger who once
held the address never appears.

Per lead: `name`, `face` (`profile_picture_permalink`), `url` (profile URL), `title`, `seniority`
(`seniority_level`), `since` (`start_date`, first 7 characters), `match`; and from the company `company` (name),
`logo`, `size`, `funding` (`total_investment_usd`), `round` (`last_round_type`), `industry`. Unplaced:
`match: "not found"`, person fields null.

**Fit score (100):**

- Seniority 40: CXO 40, Owner / Partner 36, Vice President 32, Director 24, Manager or Entry Level Manager 14,
  Senior 8, any other title 4, none 0.
- Size 30 when the company's range overlaps the band; 15 when it is near (low end ≤ 4 × max and high end ≥ min / 5);
  else 5; no size 0. Read the range as its two numbers ("1001-5000"), and "10001+" as 10,001 and up.
- Funded 20: last round `series_*` (not `series_unknown`), `post_ipo*`, `private_equity` or `secondary*`, or $10M+
  raised. Seed or angel 10. Else 0.
- Match certainty 10: 10 for a placed person with a seniority, 5 for `first name, most senior`, 0 with no
  seniority.
- Badge: Call first at 85 or more, Good fit at 70 or more, Later below. `why` joins, with " · ": C-level (or the
  seniority), "no current role there", "in size band" or "larger than band" / "smaller than band", "funded".
  Sort by score, highest first. Change the band with `icp` and say the band in the report.

**When a call fails**, still return the leads placed:
- 402 (out of credits): stop everything, `stopped: "out_of_credits"`. Report what was placed and what it spent.
- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't ask for it again this session.
- 403 on `crustdata_person_identify` itself: the email lookup is not on the user's plan. Skip that step; the name
  search results stand, `stopped: {"crustdata_person_identify": "no_access"}`. Say which emails stayed unplaced and
  why. A 403 on another tool's endpoint skips that step the same way.
- 429: wait, retry once. 5xx: retry once, then leave those leads unplaced and say so.

**Optional emails or phones** only on request, after the board:

1. **Check access, free**: `crustdata_account_endpoints_v2` with `path: "/batch/person/contact/enrich"` and with
   `path: "/person/contact/enrich"`, in parallel. If neither returns `status: "enabled"`, skip contacts and tell
   the user contact enrichment isn't on their plan.
2. **Price it** from `crustdata_credit_costs`: billed per matched person per contact type asked for (business
   email, personal email, phone), unmatched people free, `verified: true` adds its rate. Ask first with the worst
   case: leads × the rates of the types asked for.
3. **Batch first**: `crustdata_batch_person_contact_enrich` with `professional_network_profile_urls`, `user_query`,
   and `fields: ["business_email"]`, plus `personal_contact_info.personal_emails` or
   `personal_contact_info.phone_numbers` only when the user asked for those. If it returns a `batch_id` without
   results, fetch them with `crustdata_get_batch`; never resubmit, because that bills again. The batch call reports its spend as an estimate (often 0) and bills when the job finishes, so count it as matched people × the contact rate from `crustdata_credit_costs`.
4. **Fallback** when batch isn't enabled or returns a 403: `crustdata_people_contact_enrich` with the profile URLs
   (up to 100 per call), `user_query`, and `fields: ["contact.business_emails"]` (or the exact tier asked for,
   such as `contact.personal_emails`, `contact.phone_numbers`).

Show each email as returned, with its status. Never drop an email because its domain differs from the signup's
domain; you may note it.

## 2 · Render

Save `result.json` in this shape:

```json
{"leads": [{"email": "", "name": "", "face": "", "url": "", "title": "", "seniority": "CXO", "since": "2012-08",
   "match": "name in email", "company": "", "logo": "", "size": "1001-5000", "funding": 0, "round": "",
   "industry": "", "score": 95, "badge": "Call first", "why": "C-level · in size band · funded"}],
 "personal": ["someone@gmail.com"], "icp": {"minHeadcount": 50, "maxHeadcount": 5000},
 "estimate": {"emails": 0, "work": 0, "personal_skipped": 0, "credits_likely": 0, "credits_max": 0},
 "spent": 0, "total": 0, "fetched": 0, "complete": true, "stopped": null}
```

`total` counts every email, `fetched` the leads placed.

```bash
python3 scripts/render.py result.json signups.png
```

Shows the top 6 leads with masked emails and says how many more are in the CSV; send the full ranked list as CSV.
Images are inlined into the HTML. Without Chrome, Chromium or Playwright it writes the HTML; then give the ranked
table.

## 3 · Report

The image, then: how many to call first, the top two with one line on why, how many were personal or unmatched,
and `Used N credits.` (N = `spent`, the summed `spent_this_call`).

## Example

`examples/six-signups.json` and `.png`: six sample first-name work emails at public companies (not real signups and
not real addresses), run live on 27 Nov 2026. Dylan Field,
Karri Saarinen, Zeno Rocha and Guillermo Rauch score 95 (Call first); Patrick Collison and Brian Chesky 80
(Stripe and Airbnb are above the size band). Used 0.72 credits.
