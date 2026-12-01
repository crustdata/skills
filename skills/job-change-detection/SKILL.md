---
name: job-change-detection
display-name: Job Change Detection
category: sales-gtm
icon: briefcase-business
summary: "Which CRM contacts no longer work at the company on file, where they went and when."
sample-prompts:
  - "Which of these CRM contacts no longer work at the company we have on file? Where are they now?"
  - "Check our 300 champions for job changes and tell me who moved where"
  - "Re-check this contact list: still there, moved, or left with no new role?"
description: >
  Job change detection and champion tracking for CRM contacts. A list of contacts (name plus company domain or
  name) goes in; for each one comes out still there, moved (new company, new title, when they left and when they
  started) or left with no new role, plus how many of N are stale. Job change alerts, stale contact cleanup,
  champion moves, contact data decay, CRM hygiene and "where did they go" in one pass. Board and advisory seats do
  not count as a job. Asks before spending and stops at a hard credit cap. Use for job-change checks, stale CRM
  contacts, champion tracking, lost-champion pipeline, or "where did X go".
---

# Job Change Detection

Input: `contacts: [{ name, company }]`, company as a domain (best) or a name.
Output: one status per contact, the stale count, a PNG.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools: `crustdata_company_search_db_v2`,
`crustdata_people_search_db_v2`, `crustdata_credit_costs` and `crustdata_credits_check` (both free), and for the
optional emails `crustdata_account_endpoints_v2` (free), `crustdata_batch_person_contact_enrich`,
`crustdata_get_batch` (free) and `crustdata_people_contact_enrich`. Put every argument inside `params` and pass
`format: "json"` to every search. A local Chrome, Chromium or Playwright for the PNG (optional).

- Pass `user_query` (the user's request, verbatim) on every call that accepts it (`crustdata_credit_costs` and
  `crustdata_credits_check` take no params).
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates. Never quote prices
  from memory. `<company rate>` is the company search per-result rate; `<person rate>` is the people search
  per-result rate plus its premium groups: this search filters on and returns `experience` and filters on
  `professional_network`, and each premium group bills once for the filter and again for the response.
- Spend is the sum of each answer's `credits.spent_this_call`, kept in a running `spent`. Never a formula.

## 0 · Estimate and ask (free)

Drop contacts without a name or a company. Count the distinct companies on file (lowercased) and the contacts.
Estimate: `companies × <company rate> + contacts × <person rate>` (one row each). Tell the user, with the rates
filled in:

> 2,000 contacts at 640 companies: about 640 × <company rate> + 2,000 × <person rate> credits. Run all, or the
> first 500?

If the prompt already gave a budget, use it as `maxCredits`.

## 1 · Pull

Before each call, skip it if its one-row rate would take `spent` past `maxCredits`; the contacts left are "not checked" and
`stopped: "budget"`.

1. **Each company on file, one call each** (calls can run in parallel). Never one `in` over many domains: squatter
   pages on big domains crowd small companies out of the answer, and every extra row is billed.
   `crustdata_company_search_db_v2` with `sorts: [{"field": "headcount.total", "order": "desc"}]`, `limit: 1`,
   `fields: ["crustdata_company_id", "basic_info"]`, `user_query`, and one filter:
   - a domain (cleaned: lowercase, no scheme, no `www.`, no path): `{"field": "basic_info.primary_domain",
     "type": "=", "value": "<domain>"}`
   - a name: `{"field": "basic_info.name", "type": "=", "value": "<name>"}`

   Keep `id` = `basic_info.crustdata_company_id`, `name`, `logo` = `basic_info.logo_permalink`, and the domain.
   No row: every contact there is "company not found".
2. **Each contact, one call each**: `crustdata_people_search_db_v2`, `limit: 1`,
   `sorts: [{"field": "professional_network.connections", "order": "desc"}]`, `fields: ["basic_profile.name",
   "basic_profile.profile_picture_permalink", "social_handles.professional_network_identifier.profile_url",
   "experience.employment_details.current", "experience.employment_details.past"]`, `user_query`. The exact name who **ever**
   worked there, by company id **or** website domain, verified profiles only (100+ connections):

   ```json
   {"op": "and", "conditions": [
     {"field": "basic_profile.name", "type": "=", "value": "Mike Krieger"},
     {"op": "or", "conditions": [
       {"field": "experience.employment_details.company_id", "type": "=", "value": <company id>},
       {"field": "experience.employment_details.company_website_domain", "type": "=", "value": "instagram.com"}]},
     {"field": "professional_network.connections", "type": "=>", "value": 100}]}
   ```

   Both keys are needed: instagram.com resolves to Meta, while Mike Krieger's role sits under Instagram. Without a
   domain on file, use the `company_id` leaf alone. No row means "not found".

"Not found" means no verified profile with that name ever worked there (Sam Altman's only OpenAI profile has
8 connections, so he would be "not found"). Do not guess for those.

**Compare** each profile:

- A role is at the old company when its `crustdata_company_id` matches, or its `company_website` (without
  `https://`, `www.` and the path) is the domain on file.
- Side roles never count: a title matching advisor, adviser, board member, board of, chair of the board, investor,
  mentor, angel (whole word), volunteer, trustee, lecturer, adjunct, reservist, or ending in "member".
  "Member of Technical Staff" is a job.
- A current non-side role there: `still there`, with `title` and `since` (its `start_date`, first 10 characters),
  the `is_default` one first.
- Otherwise the old role is the last real role there: current and past roles at the old company, side roles left
  out (unless every one is a side role), latest `end_date` first (no end date sorts first). So a later board seat
  is skipped. It gives `on_file` (its `name`), `old_logo` (`company_profile_picture_permalink`), `old_title` and
  `left_on` (`end_date`, first 10 characters).
- The new job is a current non-side role elsewhere with a company name, the `is_default` one first, then the
  newest `start_date`. With one: `moved`, with `new_company`, `new_logo`, `new_title` and `started`. Without:
  `left, no new role`.
- `stale` counts moved plus left. `checked` counts still there, moved and left.

**When a call fails**, still return the rest:
- 402 (out of credits): stop everything, mark the contacts left "not checked", `stopped: "out_of_credits"`. Report
  how many were checked and what it spent.
- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't ask for it again this session.
- 403 on `crustdata_people_search_db_v2` itself: people search is not on the user's plan. Skip that step, mark the
  rest "not checked", `stopped: {"crustdata_people_search_db_v2": "no_access"}`. Say so in one line and point them
  to their Crustdata contact. A 403 on company search itself: every contact is "not checked".
- 429: wait, retry once. 5xx: retry once, then mark that contact "not checked" and say so.

**Optional new work emails** for the movers, only on request:

1. **Check access, free**: `crustdata_account_endpoints_v2` with `path: "/batch/person/contact/enrich"` and with
   `path: "/person/contact/enrich"`, in parallel. If neither returns `status: "enabled"`, skip emails and tell the
   user contact enrichment isn't on their plan.
2. **Price it** from `crustdata_credit_costs` (billed per matched person per contact type, unmatched people free,
   `verified: true` adds its rate) and ask first with the worst case: movers × the business email rate.
3. **Batch first**: `crustdata_batch_person_contact_enrich` with their `professional_network_profile_urls`,
   `fields: ["business_email"]`, `user_query`. If it returns a `batch_id` without results, fetch them with
   `crustdata_get_batch`; never resubmit, because that bills again. The batch call reports its spend as an estimate (often 0) and bills when the job finishes, so count it as matched people × the contact rate from `crustdata_credit_costs`.
4. **Fallback** when batch isn't enabled or returns a 403: `crustdata_people_contact_enrich` with the profile URLs
   (up to 100 per call), `fields: ["contact.business_emails"]` and `user_query`.

Show each email as returned, with its status. Never drop one because its domain is not the new company's; you may
note it.

## 2 · Render

Save `result.json` in this shape, then run render.py:

```json
{"rows": [
   {"name": "", "on_file": "", "old_logo": "", "status": "still there", "face": "", "url": "", "title": "", "since": "2021-01-01"},
   {"name": "", "on_file": "", "old_logo": "", "status": "moved", "face": "", "url": "", "old_title": "",
    "left_on": "2024-09-01", "new_company": "", "new_logo": "", "new_title": "", "started": "2024-10-01"}],
 "stale": 0, "checked": 0, "estimate": {"contacts": 0, "companies": 0, "credits": 0},
 "spent": 0, "total": 0, "complete": true, "stopped": null}
```

`status` is one of `still there`, `moved`, `left, no new role`, `not found`, `company not found`, `not checked`.

```bash
python3 scripts/render.py result.json job-changes.png
```

The headline says how many of N changed jobs, then one row per mover: face, name, the company they left and where
they are now. Shows 6 movers and says how many more are
in the CSV; give the full list as CSV with name, company on file, status, new company, new title, left, started.
Images are inlined into the HTML. In a shared example, private people get a surname initial ("Hamid R.").
Without Chrome, Chromium or Playwright it writes the HTML; then give the CSV.

## 3 · Report

The image, then `X of N contacts have left`, the two moves that matter most to the user, and `Used N credits.`
(N = `spent`, the summed `spent_this_call`).

## Example

`examples/ten-crm-contacts.json` and `.png`: 10 public execs, live on 27 Nov 2026. 6 of 10 have left: Kevin Weil
(OpenAI → Warp Sciences), Keith Rabois (Founders Fund → Khosla Ventures), Mira Murati (OpenAI → Thinking Machines Lab),
Brian Niccol (Chipotle → Starbucks), Bret Taylor (Salesforce → Sierra), Mike Krieger (Instagram → Anthropic).
Used 0.57 credits.
