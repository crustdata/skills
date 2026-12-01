---
name: founder-research
display-name: Founder Research
category: more
icon: user-search
summary: "One startup in, its founding team out: past companies, exits, schools, experience and who backed them."
sample-prompts:
  - "Who founded sierra.ai? Show their careers, schools, and any companies they sold"
  - "Research the founding team of periodic.com: experience, schools, prior startups and investors"
  - "Are the founders of attio.com repeat founders, and who backed the company?"
description: >
  Founder research and founder due diligence for investors: one startup domain in, a team card out with every
  verified founder, years of experience, past companies as a timeline, which of those they founded and how each
  ended (acquired, IPO), schools and degrees, plus the company's investors, total raised and last round. Use when
  someone asks who founded a company, founder background, founding team diligence, repeat or serial founders,
  prior exits, founder pedigree, or "who backed them".
---

# Founder Research

Input: one company domain. Output: a PNG team card, the JSON behind it, and three lines of findings.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools used: `crustdata_company_search_db_v2`,
`crustdata_people_search_db_v2` and, only for acquirers, `crustdata_company_enrich_v2`. Arguments go inside
`params`. Add `format: "json"` to every search. Web search for the round check. Python 3 with a local Chrome,
Chromium or Playwright for the PNG (optional; without one the card is written as HTML).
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

Before each call, estimate its cost from the rates (search: rate × returned rows + premium groups; enrich: the
enrich rate per matched company) and skip it if it would pass `maxCredits` (default 2; raise it to cover acquirers,
which bill at the enrich rate per exit). Note each skipped step in `stops`.

- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session. A 403 on the endpoint itself: skip that step and say it isn't on
  the account.
- 402 (`stopped: "out_of_credits"`): out of credits. Stop, deliver what was found, and say what it spent.
- 429: wait and retry once. 5xx: retry once, then report the gap and carry on.
Deliver the team found so far and say in one line what is missing and why, with the credits spent.

## 1 · Count and ask

Strip the domain to its host (no `https://`, no `www.`, no path, lowercase).

1. **Company.** `crustdata_company_search_db_v2` with
   `filters: {"field": "basic_info.primary_domain", "type": "=", "value": "sierra.ai"}`, `limit: 3`, `fields:
   ["crustdata_company_id", "basic_info.name", "basic_info.logo_permalink", "basic_info.year_founded",
   "headcount.total", "funding.total_investment_usd", "funding.last_round_type", "funding.last_round_amount_usd",
   "funding.last_fundraise_date", "funding.investors"]`. Keep the row with the biggest `headcount.total`. No row:
   say no company has that domain and stop.
2. **Count.** `crustdata_people_search_db_v2`, `limit: 1`, `fields: ["crustdata_person_id"]`, filters (verified
   profiles only: big names attract fake co-founder claims):

   ```json
   {"op": "and", "conditions": [
     {"field": "experience.employment_details.current.company_id", "type": "=", "value": 1128961},
     {"field": "experience.employment_details.current.title", "type": "(.)", "value": "founder"},
     {"field": "assessment.authenticity.tier", "type": "=<", "value": 1},
     {"field": "professional_network.connections", "type": "=>", "value": 100}]}
   ```

   `total_count` is `founderProfiles`. Estimate: people-search rate × (min(found, 10) + 3 × maxFounders) rows (+ the
   experience and professional_network premium groups filtered on and returned), plus the enrich rate × maxFounders
   with acquirers (`maxFounders` defaults to 4). Then say, in one message:

> Sierra: 3 founder profiles. Pulling the team and checking their earlier companies costs about <estimate> credits.
> Naming who acquired each exit is <enrich rate> credits per exit. Go ahead, and include acquirers?

If the prompt already said yes or set a budget, skip the question. If the count is 0, say no verified founder
profile was found and offer the CEO or another domain. Never guess a founder.

## 2 · Pull

1. **Founders.** Same filters as the count, `limit` = min(found, 10), `truncate: false`, `fields:
   ["crustdata_person_id", "basic_profile.name", "basic_profile.profile_picture_permalink",
   "experience.employment_details", "education.schools", "years_of_experience_raw",
   "social_handles.professional_network_identifier.profile_url"]`.
2. **Keep the founding team.** Keep a person only if a `current` role whose `crustdata_company_id` is this company
   has a founder title ("founder", "co-founder", "founding CEO", "founding CTO"). Not a founder title: anything with
   assistant, "to the founder", "office of", "chief of staff", or "founding engineer / member / team / designer /
   account / sales / product / recruiter". Drop a founder role that starts more than two years after the founding
   year. Put every drop in `dropped` as `{name, why}`.
3. **Prior companies.** Take `past` roles plus other `current` roles, minus this company. Drop intern, student,
   trainee, apprentice, fellow, teaching or research assistant and summer roles; side roles (advisor, board,
   investor, mentor, angel, volunteer, venture partner, scout, lecturer, adjunct, entrepreneur in residence); and
   schools (a university, college, school, institute or academy, unless the title is a founder title). One row per
   employer (by company id, else by lower-cased name): first start, last end, the founder title if any, else the
   title of the latest role. Sort rows newest end first (an open role counts as today).
4. **Schools.** Skip high school and secondary. One row per school with its degrees (`degree, field_of_study`).
5. **Sort and cap.** CEO first, then by years of experience. Keep `maxFounders`; the rest go in `moreFounders`
   as a count.
6. **Exits.** Collect the company ids of every prior row with a founder title or a CEO, CTO, chief executive, chief
   technology or president title. `crustdata_company_search_db_v2` with
   `filters: {"field": "crustdata_company_id", "type": "in", "value": [<ids>]}`, `limit` = the number of ids,
   `fields: ["crustdata_company_id", "basic_info.logo_permalink", "basic_info.year_founded",
   "revenue.acquisition_status", "revenue.public_markets.ipo_date"]`. A CEO, CTO or president role that began no
   later than one year after that company's founding year counts as founding it (`founder: true`, `inferred:
   true`). Bret Taylor's FriendFeed and Quip both read "CEO". A founded company's `exit` is `"acquired"` when
   `acquisition_status` is `acquired`, else `"IPO <year>"` when it has an IPO date, else `null`. Fill a missing
   `logo` from the company row and set `founded` to its founding year.
7. **Acquirers (only if asked).** `crustdata_company_enrich_v2` with `crustdata_company_ids: [<acquired ids>]` and
   `fields: ["crustdata_company_id", "funding.acquired_by"]`. Billed at the enrich rate per match. The first `acquired_by` entry
   gives `acquirer` (its `name`) and `acquiredYear` (the year of its `date`).
8. **Backers.** The company row from step 1 gives `funding.investors`, the last round and total raised.

Then set each founder's `priorFounder` (rows with `founder: true`) and `exits` (rows with an `exit`). Check
`complete`, `stops` and `dropped` before you report.

## 3 · Check the round, then render

Check the last round and total raised on the web before they go on the card. Fix them from the source, or leave the
round out.

Save the result as `result.json` in this shape (render.py reads these keys):

```json
{
  "company": {"id": 1128961, "name": "Sierra", "domain": "sierra.ai", "logo": "https://...", "founded": 2023,
    "headcount": 900, "raised": 1635000000, "round": "Series F", "roundAmount": 1750000000,
    "roundDate": "2026-11-01", "investors": ["Benchmark", "Sequoia"]},
  "team": [{"id": 1, "name": "Bret Taylor", "face": "https://...", "title": "Co-Founder", "since": "2023-01",
    "years": 23, "url": "https://linkedin.com/in/...", "priorFounder": 2, "exits": 2,
    "schools": [{"school": "Stanford University", "logo": "https://...", "degrees": ["MS, Computer Science"], "end": 2003}],
    "prior": [{"company": "Quip", "cid": 123, "logo": "https://...", "title": "CEO", "start": "2012-06-01",
      "end": "2016-08-01", "founder": true, "inferred": true, "exit": "acquired", "acquirer": "Salesforce",
      "acquiredYear": "2016", "founded": 2012}]}],
  "moreFounders": 0, "dropped": [], "founderProfiles": 3, "stopped": null, "spent": 4.27, "estimate": 8.4,
  "maxCredits": 6, "complete": true, "stops": []
}
```

```bash
python3 scripts/render.py result.json founders.png
```

One column per founder (up to three): face, name, one line with years of experience and the main school, then up
to three past companies (founded ones first; only rows with a `logo` show) with one plain line each. Investors stay
in the report, not on the card. Images are inlined, so the HTML stands alone. Without a shell, give the findings as
text.

## 4 · Report

The image, then one line per founder (years, best-known prior role, exits), one line on backers, and the cost as
the sum of `spent_this_call`: `Used N credits.`

## Example

`examples/sierra.json` and `examples/sierra-founders.png` (Nov 27, 2026): Bret Taylor (23 years; co-founded
FriendFeed, acquired by Facebook in 2009, and Quip, acquired by Salesforce in 2016; Salesforce co-CEO; Stanford MS CS)
and Clay Bavor (21 years; Google VP Labs; Princeton BSE CS). Backed by Benchmark, Sequoia, Greenoaks, Lightspeed
and 8 more; Series F of $1.75B in November 2026, checked on the web. 4.27 credits with acquirers.
