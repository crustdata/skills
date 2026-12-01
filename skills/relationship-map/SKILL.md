---
name: relationship-map
display-name: Relationship Map
category: sales-gtm
icon: network
summary: "See which leaders at an account worked together before, where each came from, and who knows your customers."
sample-prompts:
  - "Map who knows who at Anthropic: which execs worked together before, and where did each come from?"
  - "Show me the internal alliances in Rippling's leadership team and the companies they came from."
  - "Relationship map for Figma's VPs, plus which of their ex-colleagues now work at notion.com and linear.app."
description: >
  Account relationship mapping and buying committee intelligence for sales, account executives and founders. Takes
  one account, pulls its C-level and VPs with their full work history, and finds which leaders worked together
  before: the same company with overlapping dates, with how long they overlapped. Shows internal alliances (the
  group that came from the same company), where each leader came from, the companies that feed the leadership
  team, and, if you give your customer domains, which of the leaders' ex-colleagues now work at your customers (a
  reference or a warm intro waiting to happen). Ties at companies over 50,000 people are not drawn, and investor,
  advisor, board and intern roles never count. Draws a cluster map: leaders as photos, a line between each pair
  who worked together, labelled with the company and the years. Counts first, asks for a budget, stops hard at
  maxCredits. Use for "who knows who", "relationship map", "org politics", "internal alliances", "buying
  committee", "power map", "account map", "where did the execs come from", "ex-colleagues at our customers".
---

# Relationship Map

Input: one account (domain), optionally your customers (up to 24 domains).
Output: the leaders, the pairs who worked together before, alliances, feeder companies, ex-colleagues at your
customers, and a PNG cluster map.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools used: `crustdata_company_identify_v2` and
`crustdata_people_search_db_v2`. Arguments go inside `params`. Add `format: "json"` to every search. Python 3 with a
local Chrome, Chromium or Playwright for the PNG; without one the map comes out as a self-contained HTML file.
Pass `user_query` (the user's request, verbatim) on every call that accepts it; `crustdata_credit_costs` and
`crustdata_credits_check` take no params.

## Credits and stops

At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates; never quote prices
from memory. Estimate a call as rate × rows (+ premium groups): people search bills its premium groups
(experience, education, skills, professional_network and so on) per result, once for filtering and again for
returning; company search bills headcount, funding and followers the same way. Use the rate card's numbers.
`limit: 0` counts, aggregations and empty results are free. `spent` is the sum of each response's
`credits.spent_this_call` (or the `_credits: spent X this call` footer for tools that only report there), never a
formula.

Never pass `maxCredits` (default 5): size each `limit` so the call fits what the cap leaves. The per-row cost is
the people-search rate plus the premium groups filtered on and returned.

- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session. A 403 on the endpoint itself: skip that step and say it isn't on
  the account.
- 402 (`stopped: "out_of_credits"`): out of credits. Stop, deliver what was found, and say what it spent.
- 429: wait and retry once. 5xx: retry once, then report the gap and carry on.

On a stop (402, an endpoint not on the plan, or an error after the retry), set
`stopped: {step, reason, status, message, notice}` with `reason` `not_on_plan`, `out_of_credits` or `error`, and
`notice` one line:

- `not_on_plan`: "This data is not on your Crustdata plan, so the run stopped there. Ask your Crustdata contact to
  enable it."
- `out_of_credits`: "Your Crustdata balance ran out, so the run stopped there. What was found so far is below."
- `error`: "A call failed, so the run stopped there. What was found so far is below."

Make no call after it. Deliver what came back, say `notice` in one line, and give `spent`.

## 1 · Count, then ask (credit guard)

`GATES` below is `{"field": "assessment.authenticity.tier", "type": "=<", "value": 1}` and
`{"field": "professional_network.connections", "type": "=>", "value": 100}`.

1. **The account and the customers, one call.** `crustdata_company_identify_v2` with `domains: [account,
   ...customers]` (up to 25). Per domain take the match whose `company_data.basic_info.primary_domain` is the
   domain, else the first match (anthropic.com comes back as claude.com). Keep the account's
   `crustdata_company_id`, `basic_info.name` and `basic_info.logo_permalink`. No match for the account: say so and
   stop. A customer with no match is skipped.
2. **Count.** `crustdata_people_search_db_v2` with `limit: 1`, `fields: ["basic_profile.name"]` and `LEADERS`:

   ```json
   {"op": "and", "conditions": [
     {"field": "experience.employment_details.current.company_id", "type": "=", "value": 4214},
     {"field": "experience.employment_details.current.seniority_level", "type": "in", "value": ["CXO", "Vice President"]},
     {"field": "assessment.authenticity.tier", "type": "=<", "value": 1},
     {"field": "professional_network.connections", "type": "=>", "value": 100}]}
   ```

   Default seniority is C-level and VP; add `"Director"` for a wider map. `total_count` is `leaders_total`. Plan
   `min(leaderLimit, leaders_total)` leaders (`leaderLimit` defaults to 80). Estimate from the rates: `spent` + plan
   × per-row cost, plus `customerLimit` (default 100) × per-row cost with customers.

Then ask in one message, for example: "Anthropic has 30 C-level and VP leaders. Mapping them costs about <estimate>
credits, plus up to <customer estimate> credits if I also check your customers for their ex-colleagues. Go ahead,
and what is your cap?" Skip the question if the prompt gave a budget.

## 2 · Pull and pair

`FIELDS` is `["basic_profile.name", "basic_profile.current_title", "basic_profile.profile_picture_permalink",
"social_handles.professional_network_identifier.profile_url", "experience.employment_details.current",
"experience.employment_details.past", "professional_network.connections"]`.

1. **Leaders, page by page.** `crustdata_people_search_db_v2` with `LEADERS`, `fields: FIELDS`, `truncate: false`,
   `limit:` the smallest of 5, what is left of the plan and `floor((maxCredits - spent) / per-row cost)`. Full work
   histories are about 10,000 characters a person: with `truncate` on, a 7-row page came back with 6 rows and all 7
   billed. If a result spills to a file, parse the file. Pass `next_cursor` as
   `cursor` until it is null or a page comes back empty (a cursor can come back on the last page). Stop when the
   limit works out to 0.
2. **Stints.** For each person, a stint is a `current` or `past` job that has a `start_date` and a name, at a real
   company (`crustdata_company_id` above 0) that is not the account. Skip employer names that are `-`, `null`,
   self-employed, freelance, stealth, confidential, private, independent, career break or sabbatical. Skip
   universities, colleges, schools, academies, clubs, councils, societies, hackathons, Y Combinator and Techstars.
   Skip roles whose title has intern, internship, student, trainee, volunteer, member, ambassador, fellow, investor,
   advisor, adviser, mentor, board, angel, scout or LP. Keep for each stint: company id, name, start, end (an open
   job ends today), title, `company_headcount_latest` and `company_profile_picture_permalink`.
3. **Leaders.** `title` is the current role at the account (else `basic_profile.current_title`), `joined` its start
   as `YYYY-MM`. Drop a leader whose title is one of the side roles above, or has club, ambassador, student,
   assistant, chief of staff, "office of", or "president of" (but never "vice president of": "Vice President of
   Sales" is a leader). "Claude Builder Club President" and "Executive Assistant to CEO" are not leaders, even when
   the data files them as C-level. `came_from` is the latest stint that
   has ended, as `{company, title, logo}` (never a string), or `null`.
4. **Pairs.** For every two leaders, compare each stint of one with each stint of the other at the same company id.
   Overlap is from the later start to the earlier end, in months (days / 30.44, rounded). Under 6 months does not
   count. Score: months (capped at 72) × size factor from the company's headcount (≤200 people 2.5, ≤1,000 1.8,
   ≤10,000 1.2, ≤50,000 0.7, larger 0.35, unknown 1), rounded to one decimal. Keep only the best-scoring company per
   pair, with `from` and `to` as `YYYY-MM` and `roles` as both titles then. Sort pairs by score, highest first.
5. **Alliances and feeders.** `alliances`: per shared company in `pairs`, every leader in a pair there; biggest
   group first, top 10. `top_feeders`: companies by how many leaders have a stint there (count each leader once per
   company), top 10.
6. **Ex-colleagues at your customers (only with customers).** Collect the company ids of the leaders' stints at
   companies of 20,000 people or fewer (at Google scale a shared employer says little), unique, up to 500. One
   `crustdata_people_search_db_v2` call with `fields: FIELDS`, `truncate: false`, `limit:` the smallest of 5,
   `customerLimit` and what the cap leaves (page with `cursor` as in step 1), filters:

   ```json
   {"op": "and", "conditions": [
     {"field": "experience.employment_details.current.company_id", "type": "in", "value": [<customer ids>]},
     {"field": "experience.employment_details.company_id", "type": "in", "value": [<leader stint company ids>]},
     {"field": "assessment.authenticity.tier", "type": "=<", "value": 1},
     {"field": "professional_network.connections", "type": "=>", "value": 100}]}
   ```

   Skip a person whose current title is a side role. Build their stints by the same rules and match them against
   every leader's stints: same company id, 6 months or more of overlap, company of 20,000 or fewer. Keep the
   best-scoring leader and company per person. Sort `at_customers` by score.

`fetched` is the number of leader profiles pulled (before the drops in step 3); `complete` is
`fetched >= leaders_total`.

## 3 · Render

Save the result as `result.json` in this shape (render.py reads `account`, `leaders`, `pairs` and the optional
`subtitle`; the rest is for the report):

```json
{
  "account": {"id": 4214, "name": "Anthropic", "domain": "anthropic.com", "logo": "https://..."},
  "leaders_total": 30, "fetched": 30, "complete": true, "spent": 1.83, "stopped": null, "notice": null,
  "subtitle": "Leaders who worked together before, and where each came from",
  "leaders": [{"name": "Rahul Patil", "title": "CTO", "joined": "2025-10", "face": "https://...",
    "url": "https://linkedin.com/in/...", "came_from": {"company": "Stripe", "title": "CTO", "logo": "https://..."}}],
  "pairs": [{"a": "Rahul Patil", "b": "Sasha de Marigny", "company": "Stripe", "cid": 631, "logo": "https://...",
    "headcount": 9000, "months": 40, "from": "2020-01", "to": "2023-05", "roles": ["CTO", "Head of Brand"],
    "score": 48.0, "verified": true, "span_label": ""}],
  "alliances": [{"company": "Stripe", "headcount": 9000, "people": ["Rahul Patil", "Sasha de Marigny"]}],
  "top_feeders": [{"company": "Stripe", "leaders": 4}],
  "at_customers": [{"name": "...", "title": "...", "customer": "Notion", "url": "https://...",
    "leader": "Rahul Patil", "company": "Stripe", "months": 30, "score": 36.0}]
}
```

```bash
python3 scripts/render.py result.json relationship-map.png [--public] [--pick "Name A,Name B"]
```

render.py draws only leaders with a `face`, and only pairs whose two leaders are in `leaders` with a face, at
companies of 50,000 people or fewer, with 6 months or more. A leader tied to everyone sits on top. Multiple groups
use separate columns with their ties listed below; height grows to fit. Up to four more senior leaders (chief,
CxO, president, founder) with a `came_from` also appear. At most 8 people and 6 ties. Before sharing,
check each drawn tie on the open web and set `"verified": false` on any you cannot confirm: once any pair carries
`verified`, only verified pairs are drawn. When public sources confirm both people worked there but do not date
both tenures, set `"span_label": ""` so the line shows the company alone, and keep the source URLs with the result.
`--public` shows private people as first name and surname initial (set `public_figure: true` on a leader to show
the full name). Without a shell, report as in step 4.

## 4 · Report

The image, then: the alliances in one line each ("Stripe: Rahul Patil, Sasha de Marigny, Hannah Pritchett"), where
each leader came from, and the ex-colleagues at your customers with the leader they know. If `complete` is false,
say how many of `leaders_total` were mapped. End with the cost as the sum of `spent_this_call`: `Used N credits.`
Offer emails for the leaders or the ex-colleagues as the opt-in step below.

## Contacts (opt-in)

Business emails for the leaders or the ex-colleagues are a separate step, run only on the user's yes.

1. Check access first, free, in parallel: `crustdata_account_endpoints_v2` with
   `path: "/batch/person/contact/enrich"` and with `path: "/person/contact/enrich"`. If neither returns
   `status: "enabled"`, skip contacts and tell the user contact enrichment isn't on their plan.
2. Price it from `crustdata_credit_costs`: the business-email rate per matched person (unmatched people are free;
   `verified: true` adds the verified surcharge). Ask, for example: "Find work emails for these 10? Up to
   <rate × 10> credits."
3. On yes, `crustdata_batch_person_contact_enrich` with `professional_network_profile_urls` and
   `fields: ["business_email"]`. If it returns a `batch_id` without results, fetch them with `crustdata_get_batch`;
   never resubmit, because that bills again. The batch call reports its spend as an estimate (often 0) and bills when the job finishes, so count it as matched people × the contact rate from `crustdata_credit_costs`. If batch isn't enabled or returns a 403, use
   `crustdata_people_contact_enrich` with `fields: ["contact.business_emails"]`.
4. Show each email as returned, with its status. Never drop an email because its domain differs from the
   company's; add a note if you like. Add what the step spent to `spent`.

## Example

`examples/anthropic-relationship-map.json` and `.png`, run 27 Nov 2026: Anthropic's 30 C-level and VP leaders.
CTO Rahul Patil, Chief Brand and Communications Officer Sasha de Marigny and Chief People Officer Hannah Pritchett
all came through Stripe; Hannah Pritchett and CPO Ami Vora both worked at Facebook (Meta). Lines are labelled with
the shared company only, because public sources do not date both tenures to the month. Every claim has a source
URL in the JSON. Cost 1.83 credits including a customer check on two domains. The example JSON leaves out the image URLs, because the repo's secret scan rejects their long hashes; the PNG shows the real images.
