---
name: talent-poaching
display-name: Talent Poaching
category: recruiting
icon: magnet
summary: "A company and a team in: its people ranked by tenure signals, each with a plain reason."
sample-prompts:
  - "Who should we try to hire away from Klarna's engineering team? Rank them by tenure signals."
  - "Find the account executives at Personio in Munich ranked by tenure signals. Max 5 credits."
  - "Rank the data scientists at Spotify in Stockholm by tenure signals, and tell me why for each."
description: >
  Talent poaching, competitor talent mapping and passive candidate targeting for recruiters: give a company (name
  or website) and a function (engineering, sales, product, data, design), optionally a city or country, and get
  the company's people in that function ranked by tenure signals. Signals: 2 to 4 years at the
  company, the same title for 3 years or more (stalled promotion), a lead of their team or office who left in the
  last 12 months (manager departure), and the company's headcount shrinking. Each person gets a plain reason line,
  and a ranked list image with faces and years in the same role. Layoff news is searched and shown as headlines, never
  scored on its own. Counts first, shows the credit estimate, asks for a budget, stops hard at maxCredits. Use for
  "who can we poach", "hire away from", "recruit from competitor", "tenure signals at",
  "passive candidates at", "competitor talent".
---

# Talent Poaching

Input: a company and a function. Output: its people in that function, ranked by tenure signals,
each with a reason, and a PNG of the top five.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools: `crustdata_company_search_db_v2`,
`crustdata_people_search_db_v2` and `crustdata_web_search_v2`, and `crustdata_credit_costs` (free, no params) for
this account's rates. Every call puts its arguments inside `params`; the two searches also pass `format: "json"`,
people searches `truncate: false`. Each answer carries `credits.spent_this_call` (or a `_credits: spent X this
call` footer): add them up as `spent`. Companies come back in `companies`, people in `profiles`, each
with `total_count` and `next_cursor`. Python 3 and Chrome, Chromium or Playwright for `scripts/render.py`;
without a browser the list comes out as a self-contained HTML file.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once for this account's rates. Never quote prices from
  memory. Name the billed parts in every estimate:
  - `perPerson`: people search's per-result rate plus the premium groups it filters on or returns (`experience`
    and `professional_network` here), each billed once for filtering and again for returning.
  - `perCompany`: company search's per-result rate plus the premium groups it returns (`headcount` here).
  - `perWebSearch`: web search's rate (billed per started block of results).
- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't ask for it again this session. 403 on an endpoint itself (`no_access`) or 402
  (`out_of_credits`): see "No access, out of credits". 429: wait and retry once. 5xx: retry once, then report the
  gap.

## 1 · Read the request

| Field | Example | Notes |
|---|---|---|
| `domain` or `company` | `"klarna.com"` | the website is safest; a name can match several companies |
| `titles` | `["Engineer", "Developer"]` | words in the current title that define the function. Sales: `["Account Executive", "Sales"]`, data: `["Data Scientist", "Data Engineer", "Analyst"]` |
| `label` | `"engineering"` | the function in plain words, used in the reason lines |
| `city` or `country` | `"Berlin"` | optional |
| `pool` | `150` | profiles to read (max 500) |
| `layoffCheck` | `true` | one web search for layoff news, `perWebSearch` |

## 2 · Company and count (one company row and one person row billed)

1. **Company** (`perCompany`). `crustdata_company_search_db_v2` with `{filters: {field: "basic_info.primary_domain",
   type: "=", value: domain}, sorts: [{field: "headcount.total", order: "desc"}], limit: 1, fields:
   ["crustdata_company_id", "basic_info.name", "basic_info.primary_domain", "basic_info.logo_permalink",
   "headcount.total", "headcount.growth_percent"], user_query: "<the user's request>"}`. With a name instead, filter
   `basic_info.name` `=` the name. No row: ask for its website. Keep `crustdata_company_id` as `cid`, and
   `headcount.growth_percent["6m"]` and `["12m"]` (percent, can be decimals).
2. **Count** (`perPerson`). `crustdata_people_search_db_v2` with `{filters, limit: 1, fields:
   ["basic_profile.name"], user_query: "<the user's request>"}`.
   The filter is an `and` of: an inner `and` of `experience.employment_details.current.company_id` `=` cid and an
   `or` of `experience.employment_details.current.title` `[.]` each title word (the inner `and` keeps both on the
   same current job); then `basic_profile.location.city` `=` city (or `basic_profile.location.country` `=`
   country) when given; `{field: "assessment.authenticity.tier", type: "=<", value: 1}`;
   `{field: "professional_network.connections", type: "=>", value: 100}`. `total_count` is `total`.

`pool` is min(total, the `pool` field, 500). Estimate: pool × `perPerson` + 50 × `perPerson` (the leads who left)
+ `perWebSearch` (the news search, unless `layoffCheck` is false).

Then ask once, unless the prompt already gave a budget:

> 913 people work in engineering at Klarna. Reading 300 of them (300 × `perPerson`), plus the leads who left
> (50 × `perPerson`) and one news search (`perWebSearch`), costs about <estimate> credits. All 913 would be about
> <estimate for 913>. How many do you want me to read?

If `total` is 0, say so and suggest wider title words.

## 3 · Pull and rank

`maxCredits` defaults to the estimate. Check it before every paid call.

1. **People.** The same filter, pages of up to 50 (fewer on the last page, so you stop at `pool`), passing
   `next_cursor` back as `cursor`, with these fields:

   ```json
   ["crustdata_person_id", "basic_profile.name", "basic_profile.profile_picture_permalink",
    "basic_profile.location.city", "social_handles.professional_network_identifier.profile_url",
    "experience.employment_details.current.name", "experience.employment_details.current.title",
    "experience.employment_details.current.start_date", "experience.employment_details.current.crustdata_company_id",
    "experience.employment_details.current.employment_type",
    "experience.employment_details.past.title", "experience.employment_details.past.start_date",
    "experience.employment_details.past.crustdata_company_id"]
   ```

   Before each page, if `spent` + page size × `perPerson` would pass `maxCredits`, stop with `stopped: "maxCredits"`.
2. **Leads who left**, only if nothing stopped and 50 × `perPerson` still fits: `crustdata_people_search_db_v2` with
   `{limit: 50, fields: ["basic_profile.name", "basic_profile.location.city",
   "experience.employment_details.past.title", "experience.employment_details.past.end_date",
   "experience.employment_details.past.crustdata_company_id"]}` and an `and` of: an inner `and` of
   `experience.employment_details.company_id` `=` cid, an `or` of `experience.employment_details.title` `[.]`
   Manager, Head, Director, Lead, VP, an `or` of the same field `[.]` each title word, and
   `experience.employment_details.end_date` `=>` 12 months ago; then `assessment.authenticity.tier` `=<` 1. Per
   person, keep the first past entry at cid that ended in the last 12 months with Manager, Head, Director, Lead or
   VP as a word in the title: its title, end month (`YYYY-MM`) and the person's city. A 402 here stops the run; a
   403 or any other error after one retry: rank without this signal and say so.
3. **Layoff news**, only if `layoffCheck`, nothing stopped, and `perWebSearch` still fits: `crustdata_web_search_v2`
   with `{query: "<company> layoffs job cuts", sources: ["news"], start_date: <unix seconds, 12 months ago>,
   user_query: "<the user's request>"}` (one `perWebSearch`; keep `sources` to `["news"]`). Results carry no date
   field, so `start_date` keeps them to the last 12 months; when a snippet names an older date, drop it. Keep up to
   3 results whose title has the company name and a layoff word (layoff, lay off, job cuts, cut ... jobs,
   redundancies, downsizing) and does not say reversed or rehiring: `{title, url, month}` (month from the snippet
   date when there is one, else the search month).

Freelancers, contractors (including "via <agency>"), interns and students are removed, as are profiles below
authenticity tier 1 or with under 100 connections. For each person:

- Skip duplicates (`duplicate`), and anyone with no current entry at cid. The current job is the current entry at
  cid with the latest start.
- Drop titles with intern, internship, student, trainee, apprentice, working student or werkstudent
  (`junior_or_intern`), and titles or `employment_type` with freelance, contract, self-employed, consultant or
  "via" (`freelance`).
- **Tenure** counts from the earliest start at cid (current or past entries); **years in title** from the current
  job's start. Years are days ÷ 365.25.
- **Team words** of a title: its words of 3+ letters, lowercase, minus seniority and generic words (senior, sr,
  staff, principal, lead, manager, head, director, vp, of, and, the, for, engineering, software, engineer,
  developer, team, tech, technical, competence, accountable, chapter, architect, full, stack, l3, l4, l5) and the
  function's own title words.

The score is out of 100, every part in `parts`:

- **tenure** 30: 2 to 4 years at the company (15 for 18 to 24 months or 4 to 5 years)
- **stalled** 25: the same title for 3 years or more (15 for 2.5 years)
- **lead_left** 20: a departed lead's title shares a team word with theirs ("Payments"); 10 when, failing that, a
  lead in the same city left instead
- **company** 25: headcount down 5% or more over 6 or 12 months (the lower of the two); 15 when shrinking at all
  by 2% or more over either window

Each person has a `reason`, joining what applies: "3.2 yrs at Klarna", "same title for 3.2 yrs", "<lead title
before any | or (> left 2026-04" or "a Stockholm engineering lead left 2026-04", "Klarna headcount down 2%" (the
drop rounded, at least 1). With none: "<tenure> yrs at Klarna, no movement signal yet". Never add a reason the
data does not show. `chips` mirrors it: `{tenure (bool), stalled (bool), lead_left (the lead line or null),
company (the headcount line or null)}`.

Sort by score, then by how close tenure is to 3 years. Layoff headlines are shown as links for the user to read;
they do not change the score, because a headline can be old, a rumour or a reversal.

## 4 · Show the list

Save the result as `result.json` with these keys:

- `company`: `{id, name, domain, logo, headcount, growth_6m_pct, growth_12m_pct}`; `label` (the function in
  plain words); optional `subtitle` for the image
- `function` (the title words), `where`, `total`, `pool`, `fetched`, `kept`, `dropped` (`{junior_or_intern,
  freelance, duplicate}`), `spent`, `maxCredits`, `stopped`, `say`, `complete`, `cost: {count, pull, total}`
- `signals`: `{shrinking, growth_6m_pct, growth_12m_pct, layoffs: {headlines: [{title, url, month}]} or null,
  leads_left_12m, leads: [{title, left, city}]}`
- `ranked`: the top 25, each `{id, name, photo, url, city, title, since (YYYY-MM), tenure_years, in_title_years,
  chips, reason, score, parts: {tenure, stalled, lead_left, company}}`, years with 2 decimals

Then:

```bash
python3 scripts/render.py result.json poach.png
```

Give the image and a table of the ranked list: name, title, city, years at the company, years in the title, the
reason, score, profile link. The image cuts surnames to an initial.

Do not tell the user when or how to reach out; give the signals and the numbers.

## No access, out of credits

- 403 on people search itself, `stopped: "no_access"`: say people search is not on the plan, with `say: "People
  search is not on your plan, so nothing was searched. Ask your Crustdata contact to enable it."`. A 403 that
  names one field instead: drop that field, re-run once, carry on, and say which field was unavailable.
- 402, `stopped: "out_of_credits"`: rank what was read and say what it spent.
- `stopped: "maxCredits"`: the list is ranked from fewer people than planned; say so.

## 5 · Say what it cost

One line at the end: `Used N credits.`, N being `spent` (the sum of every `credits.spent_this_call`).

## Example

Klarna, engineering. 913 people, 300 read, 269 ranked (31 contractors removed). Klarna's headcount is down 2% over
6 and 12 months, and 34 engineering leads left in the last 12 months. Top of the list: engineers with 3.2 to 3.7
years at Klarna, the same title the whole time, and an engineering lead in their city who left in 2026. Cost:
0.06 count + 11.02 pull = 11.08 credits.
