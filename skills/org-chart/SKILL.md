---
name: org-chart
display-name: Org Chart
category: sales-gtm
icon: network
summary: "A company and a team in, its leaders by level out: most senior leader, VPs and directors, with faces."
sample-prompts:
  - "Build the org chart of Vanta's sales team, top leader down to directors."
  - "Who runs engineering at ramp.com? Show me the leaders two levels down."
  - "Map the marketing leadership at datadoghq.com with names, titles and photos."
description: >
  Org chart and leadership map for one department at one company, for account mapping, multi-threading and
  stakeholder mapping in enterprise sales. Takes a company domain and a function (Sales, Engineering, Marketing,
  Product Management, Finance) and returns its leaders by level from current titles: the function's top leader (CRO, CTO,
  CMO, SVP), the VPs under them, and the directors and heads under each VP, with names, titles, start dates and
  photos from verified profiles. Counts the people first, shows the credit estimate, asks for a budget and stops
  hard at maxCredits. Use for "org chart", "who runs sales at", "decision makers at an account", "account mapping",
  "buying committee", "leadership team", "who reports to the CRO".
---

# Org Chart

Input: one company domain and one function. Output: a PNG org chart, the people behind it, and one line of findings.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools used: `crustdata_company_identify_v2`,
`crustdata_autocomplete_person_v2`, `crustdata_people_search_db_v2` and `crustdata_web_search_v2` (the check
before sharing). Arguments go inside `params`. Add `format: "json"` to every search. Python 3 with a local Chrome,
Chromium or Playwright for the PNG; without one the chart comes out as a self-contained HTML file.
Pass `user_query` (the user's request, verbatim) on every call that accepts it; `crustdata_credit_costs` and
`crustdata_credits_check` take no params.

Shorthand below: `C.` is `experience.employment_details.current.`. `GATES` is two leaves, verified profiles only:
`{"field": "assessment.authenticity.tier", "type": "=<", "value": 1}` and
`{"field": "professional_network.connections", "type": "=>", "value": 100}`. `FIELDS` is
`["basic_profile.name", "basic_profile.profile_picture_permalink",
"social_handles.professional_network_identifier.profile_url", "experience.employment_details.current"]`.

## Credits and stops

At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates; never quote prices
from memory. Estimate a call as rate × rows (+ premium groups): people search bills its premium groups
(experience, education, skills, professional_network and so on) per result, once for filtering and again for
returning; company search bills headcount, funding and followers the same way. Use the rate card's numbers.
`limit: 0` counts, aggregations and empty results are free. `spent` is the sum of each response's
`credits.spent_this_call` (or the `_credits: spent X this call` footer for tools that only report there), never a
formula.

Never start a page that would pass `maxCredits` (default 6). The per-row cost is the people-search rate plus the
premium groups filtered on and returned.

- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session. A 403 on the endpoint itself: skip that step and say it isn't on
  the account.
- 402 (`stopped: "out_of_credits"`): out of credits. Stop, deliver what was found, and say what it spent.
- 429: wait and retry once. 5xx: retry once, then report the gap and carry on.

On a stop (402, an endpoint not on the plan, or an error after the retry), set
`stopped: {step, reason, status, message, notice}` with `reason` `not_on_plan`, `out_of_credits` or `error`, and
`notice` one plain line saying so. Deliver what came back, say `notice` in one line, and give `spent`.

## 1 · Count, then ask (credit guard)

1. **The company (free).** `crustdata_company_identify_v2` with `domains: [domain]`. Take the match whose
   `basic_info.primary_domain` equals the input (lower-cased, no `www.`), else the one with the biggest
   `employee_count_range`. Keep its `crustdata_company_id` (`CID`), `basic_info.name` and
   `basic_info.logo_permalink`. No match: say no company has that domain and stop.
2. **The function (free).** `function` is a stored `function_category` value. Check it with
   `crustdata_autocomplete_person_v2` (`field: "experience.employment_details.current.function_category"`,
   `query: "Sal"`). Common values: `Sales`, `Engineering`, `Marketing`, `Product Management`, `Finance`.
3. **Count.** Two `crustdata_people_search_db_v2` calls, each `limit: 1`, `fields: ["basic_profile.name"]`. Read
   `total_count`.
   - `LEADERS`: one `and` group of `C.company_id = CID`, `C.function_category = <function>`,
     `C.seniority_level in ["CXO", "Vice President", "Director", "Experienced Manager", "Entry Level Manager"]`
     and `GATES`. Its count is `managers_and_up`.
   - The same group without the seniority leaf. Its count is `people_in_function`.

   Estimate from the rates: people-search rate × (`managers_and_up` + 10) rows (+ the experience and
   professional_network premium groups filtered on and returned). If `people_in_function` is 0, say no one in that function was found
   and stop. If only `managers_and_up` is 0, say the function has no managers or leaders on record; run only the
   top-seat search in step 2 (Sales, Engineering, Marketing, Product Management) before you stop.

Then ask in one message: "Vanta has 419 people in Sales, 150 of them managers or above. Pulling those 150 costs
about <estimate> credits. Go ahead, and what is your cap? Default: up to 6 credits." Skip the question if the prompt
already gave a budget. For functions with over 1,000 managers, offer `limit`, and warn that a cut list can miss
leaders.

## 2 · Pull

1. **Top seats** (Sales, Engineering, Marketing, Product Management only). C-level titles are often filed under
   another function, so search them by title. `crustdata_people_search_db_v2` with an `and` of
   `C.company_id = CID`, an `or` of `C.title (.) <title>` for each title, and `GATES`. `limit: 10`,
   `fields: FIELDS`. Titles: Sales: Chief Revenue Officer, Chief Sales Officer, Chief Commercial Officer, Chief
   Business Officer. Engineering: Chief Technology Officer, SVP Engineering. Marketing: Chief Marketing Officer.
   Product Management: Chief Product Officer.
2. **Leaders, page by page.** `crustdata_people_search_db_v2` with `filters: LEADERS`, `fields: FIELDS`, `limit` =
   the smallest of 100, what is left of `limit` (default 400) and `floor((maxCredits - spent) / per-row cost)`. Pass
   `next_cursor` back as `cursor`. Stop when that number is 0, `fetched` reaches `managers_and_up`, `next_cursor` is
   null, or a page comes back empty (`next_cursor` is still set on the last page). `fetched` is the number of leader rows pulled;
   `complete` is `fetched >= managers_and_up`.

Then build the chart from current titles only:

- **One row per person.** Dedupe by profile URL (else name), top-seat rows first. Per person use their `current`
  entry at `CID` with the highest rank. No entry at `CID`: skip.
- **Rank from the title.** 5: chief, CEO, CRO, CSO, CTO or president (not vice president). 4: SVP, EVP, senior or
  executive vice president, GM or general manager. 3: VP or vice president. 2: head of, or director. 1: manager or
  lead. 0: drop.
- **Removed.** Assistant, business partner, chief of staff, "to the" CEO, CFO, CRO, CMO, CTO, COO, CPO, SVP or VP,
  adviser, board, investor, intern, fellow and recruiter titles. A rank-1 title that is an IC role: account manager
  or executive, partner or partnerships manager, program manager, enablement, operations, RevOps, success manager,
  channel sales manager, product manager, captain, assistant, intern, associate. A top-seat row stays only if the
  title really is that seat (Sales: chief revenue, sales, commercial, business or customer officer, CRO, CCO, or a
  president of sales, revenue or field; Engineering: CTO or an SVP/EVP of engineering; Marketing: CMO; Product
  Management: CPO). The fuzzy title search also returns "Executive Assistant to the CRO".
- **Levels.** Sort by rank, then earliest start. `root` is the first. Level 2 is everyone else at the next rank
  down, at most 6. Level 3 is the rank right below level 2, or two below if that rank is empty.
- **Lines (inferred).** Reporting lines are not public. Give each person a scope: region (EMEA: Europe, UK, DACH,
  Nordics, Benelux, France, Germany; APAC: Asia, Pacific, Japan, ANZ, Australia, India; Americas: NAMER, North
  America, LATAM, US, Canada), `channel` for channel, alliance or partner, `development` for sales development, SDR
  or BDR, plus any other title word over two letters that is not a level, function or filler word. Place each
  level-3 leader under the level-2 leader sharing the most scope words (a shared `channel` counts 3). No shared
  word: under the first level-2 leader with no scope. Still nothing: `unplaced`. Say it is inferred when you
  report, and never present it as a confirmed chart.
- **Check before you share.** Profiles can be stale. Confirm the top leader and each VP on the web (company site,
  press, event speaker pages) with `crustdata_web_search_v2` before an org chart leaves the team. If a C-level
  seat was vacated recently, say who is most senior now rather than inventing a CRO.

If `complete` is false, say the chart covers the first `fetched` of `managers_and_up` people.

## 3 · Render

Save the result as `result.json` in this shape (render.py reads `company`, `domain`, `logo`, `function`, `root`,
`level2` and `by_level`):

```json
{
  "company": "Vanta", "domain": "vanta.com", "cid": 123, "logo": "https://...", "function": "Sales",
  "people_in_function": 419, "managers_and_up": 150, "fetched": 150, "complete": true, "kept": 52,
  "by_level": {"C-level": 0, "SVP": 1, "VP": 4, "Director / Head": 8, "Manager": 39},
  "root": {"name": "Kelly Bray", "title": "SVP, Global Sales", "face": "https://...", "url": "https://linkedin.com/in/...", "since": "2023-04"},
  "level2": [{"name": "Chris Sander", "title": "VP Sales, EMEA", "face": "https://...", "url": "https://...", "since": "2022-01",
    "scope": ["emea"], "reports": [{"name": "...", "title": "Director, EMEA", "face": "", "url": "", "since": "2024-02"}]}],
  "unplaced": [], "managers": 39, "stopped": null, "notice": null, "spent": 4.62
}
```

`by_level` counts kept people per rank, with exactly these keys. `managers` is the rank-1 count.

```bash
python3 scripts/render.py result.json org-chart.png [--public]
```

The most senior leader, then up to five VPs in a row, with faces, and one grey line for how many directors and
managers sit below them. It is grouped by level, not drawn as a tree, because reporting lines are not public.
Directors are named in the list you report, not on the image. `--public` keeps only VPs with a real photo, for
anything shared outside the team. Images are inlined, so the HTML stands alone. Without a shell, give the levels as
a list.

## 4 · Report

The image, then a short list: each leader with title and profile URL. One line on shape (for example "four VPs
split by region plus channel; APAC has a head but no VP"). Then the cost as the sum of `spent_this_call`:
`Used N credits.` Offer emails for these people as the opt-in step below.

## Contacts (opt-in)

Business emails for the leaders on the chart are a separate step, run only on the user's yes.

1. Check access first, free, in parallel: `crustdata_account_endpoints_v2` with
   `path: "/batch/person/contact/enrich"` and with `path: "/person/contact/enrich"`. If neither returns
   `status: "enabled"`, skip contacts and tell the user contact enrichment isn't on their plan.
2. Price it from `crustdata_credit_costs`: the business-email rate per matched person (unmatched people are free;
   `verified: true` adds the verified surcharge). Ask, for example: "Find work emails for these 13? Up to
   <rate × 13> credits."
3. On yes, `crustdata_batch_person_contact_enrich` with `professional_network_profile_urls` and
   `fields: ["business_email"]`. If it returns a `batch_id` without results, fetch them with `crustdata_get_batch`;
   never resubmit, because that bills again. The batch call reports its spend as an estimate (often 0) and bills when the job finishes, so count it as matched people × the contact rate from `crustdata_credit_costs`. If batch isn't enabled or returns a 403, use
   `crustdata_people_contact_enrich` with `fields: ["contact.business_emails"]`.
4. Show each email as returned, with its status. Never drop an email because its domain differs from the
   company's; add a note if you like. Add what the step spent to `spent`.

## Example

`examples/vanta-sales.json` and `.png`, run 27 Nov 2026: Vanta Sales, 419 people, 150 managers or above.
Kelly Bray (SVP, Global Sales) at the top; VPs Eric Martin, Julie Martin (Americas), Chris Sander (EMEA) and
Bill Fitzgerald (Channel and Alliances); eight directors under them; 39 managers. Cost 4.62 credits.
