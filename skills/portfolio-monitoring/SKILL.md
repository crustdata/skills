---
name: portfolio-monitoring
display-name: Portfolio Monitoring
category: more
icon: briefcase-business
summary: "Portfolio domains in, what changed out: headcount trend, exec hires and departures, new rounds, job openings."
sample-prompts:
  - "What changed at sierra.ai, harvey.ai, elevenlabs.io, mistral.ai and clay.com in the last 90 days?"
  - "Give me a portfolio update for my companies and set up alerts for new rounds and exec changes: linear.app, attio.com, vercel.com"
  - "Which of these companies lost or hired an executive this quarter: notion.com, perplexity.ai, harvey.ai?"
description: >
  Portfolio monitoring for investors: a list of portfolio company domains in, a dashboard out with one row per
  company showing a 1-year headcount sparkline, new funding rounds, executive hires and departures (who, from where,
  to where) and new job postings in the window, then an optional Crustdata watch that alerts on new rounds, new
  C-level hires and headcount changes. Use when someone asks for a portfolio update, portfolio tracking, portfolio
  alerts, "what changed at my companies", leadership changes, executive moves, hiring spikes or funding news
  across a list of companies.
---

# Portfolio Monitoring

Input: a list of company domains and a window (default the last 90 days). Output: a PNG dashboard, the JSON behind
it, and an offer to turn it into alerts.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools used: `crustdata_company_search_db_v2`,
`crustdata_people_search_db_v2`, `crustdata_job_search` and, for alerts, `crustdata_watch_create` (preview first)
and `crustdata_watch_runs`. Arguments go inside `params`. Add `format: "json"` to every search. Web search for the
round check. Python 3 with a local Chrome, Chromium or Playwright for the PNG (optional; without one the dashboard
is written as HTML).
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

`maxCredits` defaults to 6. Before each company, check that `spent` + the people-search rate × (2 × perList + 2)
rows (+ premium groups) stays within `maxCredits` (`perList` defaults to 15). If not, keep that company's headcount
row without moves and add a line to `stops`.

- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session. A 403 on the endpoint itself: skip that step and say it isn't on
  the account.
- 402 (`stopped: "out_of_credits"`): out of credits. Stop, deliver what was found, and say what it spent.
- 429: wait and retry once. 5xx: retry once, then report the gap and carry on.
Deliver the companies done so far and say in one line why the rest is missing, with the credits spent.

In the filters below, `E.` is `experience.employment_details.` and `GATES` (verified profiles only) is
`{"field": "assessment.authenticity.tier", "type": "=<", "value": 1}` and
`{"field": "professional_network.connections", "type": "=>", "value": 100}`.

## 1 · Count and ask

Strip each domain to its host (no `https://`, no `www.`, no path, lowercase) and dedupe. Resolve them all in one
call: `crustdata_company_search_db_v2` with
`filters: {"field": "basic_info.primary_domain", "type": "in", "value": [<domains>]}`, `limit` = 3 × the domains
(at most 100), `fields: ["crustdata_company_id", "basic_info.name", "basic_info.primary_domain",
"basic_info.logo_permalink", "headcount.total", "headcount.growth_percent", "funding.last_round_type",
"funding.last_round_amount_usd", "funding.last_fundraise_date", "funding.total_investment_usd",
"metadata.growth_calculation_date"]`. Keep the row with the biggest `headcount.total` per domain. Domains with no
row are `missing`. Estimate from the rates: `spent` + found × people-search rate × (2 × perList + 2) rows (+ the
experience and professional_network premium groups filtered on and returned); that is the worst case, usually less.
Then, in one message:

> All 5 found. The update costs at most <estimate> credits. Go ahead? What's your cap?

Name any `missing` domain and ask for the right one. Skip the question if the prompt already set a budget.

## 2 · Pull

Window start `since` is `YYYY-MM-DD` (default today minus 90 days). Per company, one after another:

1. **Headcount trend (no call).** Five points from the company row's `headcount.growth_percent`: for `12m`, `6m`,
   `3m` and `1m`, `v = round(headcount / (1 + growth / 100))` with `m` = -12, -6, -3, -1, then `{m: 0, v:
   headcount}`. `m` is a number, never a string. A missing growth value gives `v: null`. `trendBreak` is true when
   a point is under 0.6 × the point before it (a fall of more than 40% is a source change, not layoffs; seen on
   Ramp and Cursor in November 2026). Then count live profiles: `crustdata_people_search_db_v2` with
   `E.current.company_id = <id>`, `limit: 1`, `fields: ["crustdata_person_id"]`. Its `total_count` is
   `profilesNow`; otherwise `profilesNow` is `null`.
2. **New round (no call).** `newRound` is true when `last_fundraise_date` is on or after `since` and the round type
   does not contain `secondary` (a secondary sale is not new money).
3. **Exec hires.** `crustdata_people_search_db_v2`, `limit: perList`, `fields: ["basic_profile.name",
   "basic_profile.profile_picture_permalink", "experience.employment_details.current",
   "experience.employment_details.past"]`. The company, the start date and the seniority sit in ONE inner `and`
   group, so all three must match the same job:

   ```json
   {"op": "and", "conditions": [
     {"op": "and", "conditions": [
       {"field": "experience.employment_details.current.company_id", "type": "=", "value": 664000},
       {"field": "experience.employment_details.current.start_date", "type": "=>", "value": "2026-08-31"},
       {"field": "experience.employment_details.current.seniority_level", "type": "in", "value": ["CXO", "Vice President"]}]},
     {"field": "assessment.authenticity.tier", "type": "=<", "value": 1},
     {"field": "professional_network.connections", "type": "=>", "value": 100}]}
   ```

   Its `total_count` is `hiresTotal`. Each profile carries its full career (about 10 KB), so a page of 15 is about
   150 KB. If the client truncates, use `limit: 5` and follow `next_cursor` until `perList` rows or an empty page.
4. **Exec departures.** The same call, with the inner `and` group on the whole career: `E.company_id = <id>`,
   `E.end_date => <since>` and `E.seniority_level in ["CXO", "Vice President"]`. Its `total_count` is
   `departuresTotal`.
5. **Jobs (free).** `crustdata_job_search` with `filters: {"op": "and", "conditions": [{"field":
   "company.basic_info.crustdata_company_id", "type": "=", "value": <id>}, {"field": "metadata.date_added", "type":
   "=>", "value": "<since>"}]}`, `aggregations: [{"type": "count"}]`, `limit: 0`. `total_count` is `jobs`. On an
   error set `jobs: null` and add a line to `stops`.

Seniority tags are noisy ("Clay Coach" is tagged CXO), so apply these rules to the returned profiles:

- **Exec title.** The title reads like an exec (chief, CEO, CTO, CFO, COO, CRO, CMO, CPO, CISO, CIO, VP, SVP, EVP,
  vice president, head of, president, general manager, founder) and not like intern, advisor, adviser, board,
  investor, volunteer, fellow, coach, assistant, chief of staff, "office of", business partner, or "to the CEO /
  CRO / CFO / COO / CTO / founder".
- **Hire.** A `current` row at this company that started on or after `since` with an exec title. Its `from` is the
  job (past or current, not this one) with the latest start before this one. If that job was at the same company,
  it is a promotion: `promoted: true`, `from: null`, `fromLogo: ""`. Otherwise `from` is its `name` and `fromLogo`
  its `company_profile_picture_permalink`.
- **Departure.** The person has no `current` row at this company, and a `past` row there with an exec title ended
  on or after `since` (take the latest). People who moved inside the company are not departures. `to` is their
  current job with `is_default` true, else the latest started, skipping the junk titles above; `toLogo` is its
  `company_profile_picture_permalink`.
- `date` is the start date (hire) or end date (departure) as `YYYY-MM-DD`.

Check `complete`, `stops` and `missing` before you report.

## 3 · Check the rounds, then render

Check every new round on the web before it goes on the dashboard. Correct the amount or date from the source, and
drop a label the press does not use (Harvey's "Series H" appears only in one tracker, so the card says "$550M, Sep
2026").

Save the result as `result.json` in this shape (render.py reads `since` and, per company, `name`, `logo`,
`newRound`, `round`, `roundAmount`, `hires`, `departures`, `spark`, `growth` and `trendBreak`):

```json
{
  "since": "2026-08-31",
  "companies": [{"id": 664000, "domain": "attio.com", "name": "Attio", "logo": "https://...", "headcount": 206,
    "growth": {"3m": 6.7, "6m": 17.0, "12m": 48.2},
    "spark": [{"m": -12, "v": 139}, {"m": -6, "v": 176}, {"m": -3, "v": 193}, {"m": -1, "v": 206}, {"m": 0, "v": 206}],
    "trendBreak": false, "profilesNow": null,
    "round": "series_b", "roundAmount": 52020932, "roundDate": "2025-08-26", "newRound": false,
    "hires": [{"name": "...", "face": "https://...", "title": "VP of Engineering", "date": "2026-09-01",
      "from": "Snyk", "fromLogo": "https://...", "promoted": false}],
    "hiresTotal": 1,
    "departures": [{"name": "...", "face": "https://...", "title": "CFO", "date": "2026-10-01", "to": "Stripe",
      "toLogo": "https://..."}],
    "departuresTotal": 1, "jobs": 3}],
  "missing": [], "watch": null, "stopped": null, "spent": 0.12, "estimate": 2.0, "maxCredits": 6,
  "complete": true, "stops": []
}
```

`round` is the raw `last_round_type` (`series_b`, `seed`, ...). Every company needs at least one non-null `v` in
`spark`.

```bash
python3 scripts/render.py result.json portfolio.png
```

One line per company (up to six): logo, name, ONE plain event (a new round first, else the most senior exec move,
for example "New CFO from Adyen") and a one-year headcount sparkline with its 12-month growth (dashed and without a
number on a `trendBreak`). No faces or names of people on the image; the full list of moves goes in the report.
Images are inlined, so the HTML stands alone. Without a shell, give one line per company as text.

## 4 · Report

The image, one line per company with something new, one line for the quiet ones, then the cost as the sum of
`spent_this_call`: `Used N credits.`

## 5 · Turn it into alerts (Crustdata watch)

Offer this after the report. A watch re-checks the companies daily and notifies on change; creating it is free,
and the first run is a free baseline. A watch tracks one field, so there are three, one per signal:

| Watch | `track` |
|---|---|
| New rounds | `{"field": "funding.milestones", "type": "added"}` |
| New C-level | `{"field": "people.cxos", "type": "added"}` |
| Headcount moves | `{"field": "headcount.total", "type": "changed"}` |

Preview each one for free with `crustdata_watch_create`: `entity_type: "company"`, `mode: "entity"`,
`entities: {"crustdata_company_ids": [<ids>]}`, the `track` above, `config: {"trigger": {"type": "interval",
"every_hours": 24}, "refresh_frequency_days": 30, "max_results_per_run": 100}`, `notifications: []` and
`preview: true`. A preview creates nothing. Read `response.can_create`, `response.resolved` and
`response.credits.per_notification`, and put them in `watch` as `{rounds, execs, headcount}`, each
`{body, resolved, perNotification, canCreate}`.

Show the user the price per notification from the preview (never quote one from here or from memory). Only after an explicit yes,
send the same call with `preview: false`, adding `notifications: [{"type": "webhook", "url": "..."}]` (or
`{"type": "slack", "webhook_url": "..."}`) if the user gave one. Without a channel the watch is pull-only: read its
results with `crustdata_watch_runs`.

## Example

`examples/portfolio-5.json` and `examples/portfolio-monitoring.png` (Aug 27 to Nov 27, 2026):

- **Sierra:** raised $1.75B and hired a CFO from Pinterest.
- **Harvey:** raised $550M and hired a Chief Research Officer from Microsoft AI.
- **ElevenLabs:** hired a CFO from Adyen.
- **Mistral:** raised $3.49B and lost its CISO.
- **Clay:** raised $115M and lost its Head of GTM Engineering to Anthropic.

Every round was checked on the web. 4.5 credits.
