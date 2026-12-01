---
name: competitive-landscape
display-name: Competitive Landscape
category: sales-gtm
icon: swords
summary: "Your company vs 3 to 5 rivals: team size, growth, sales vs engineering, open roles, funding, senior hires."
sample-prompts:
  - "Size up ramp.com against brex.com, mercury.com, airwallex.com and navan.com"
  - "Compare linear.app with asana.com, monday.com and clickup.com: who is hiring sales, who is hiring engineers?"
  - "Competitive landscape for gong.io vs outreach.io and salesloft.com, keep it under 3 credits"
description: >
  Your company domain and 3 to 5 competitor domains in, a side-by-side comparison grid out. For each company:
  verified team size and its change over the last 12 months, the team split by function (engineering, sales,
  marketing, customer success, product, operations), open job postings by function in the last 90 days (what they
  are investing in), funding checked on the web (last round, acquisition or IPO), and the senior people (VP, Head,
  Director, C-level) who joined from outside in the last 6 months, with where they came from. Use for competitive
  intelligence, competitor analysis, a battlecard, market landscape, benchmarking headcount and hiring against
  rivals, seeing whether a competitor is building sales or engineering, board-meeting competitor slides, and
  tracking competitor executive hires.
---

# Competitive Landscape

Input: your domain and 3 to 5 competitor domains. Output: a PNG comparison grid with logos, the numbers behind it,
and three short lines of findings.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools used: `crustdata_company_identify_v2`,
`crustdata_company_search_db_v2`, `crustdata_people_search_db_v2` and `crustdata_job_search`. Arguments go inside
`params`. Add `format: "json"` to every search. A web search tool to check funding (Crustdata
`crustdata_web_search_v2`, billed per the rate card, or the agent's own). Python 3 with a local Chrome, Chromium or
Playwright for the PNG (optional).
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

Before a people count, skip it if `spent` + the people-search rate × 1 row (+ premium groups) would pass
`maxCredits` (default 10); before a senior-hire pull, skip it if `spent` + that rate × 10 rows would. A skipped
count stays `null` (never 0) and sets `stopped: "credit_cap"`.

- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session. A 403 on the endpoint itself: skip that step and say it isn't on
  the account.
- 402 (`stopped: "out_of_credits"`): out of credits. Stop, deliver what was found, and say what it spent.
- 429: wait and retry once. 5xx: retry once, then report the gap and carry on.
- Give what was pulled as a partial grid on any stop, and say what it spent.
- `stopped: "credit_cap"`: some counts were skipped (they show as null). Say which companies are incomplete.
- `missing`: a domain matched no company. Ask for the right domain.

## 1 · Estimate first (free), then ask

Clean each domain: lowercase, no `https://`, no `www.`, no path. You need your domain and at least one competitor;
compare at most 6 competitors at a time. The estimate needs no call, only the rates: per company, the identify rate,
the company-search rate × 1 row, and the people-search rate × (10 count rows + up to 10 senior-hire rows), plus the
experience and professional_network premium groups filtered on and returned. Tell the user in one message, and
wait:

> Comparing 5 companies costs at most <estimate> credits (usually less). Checking each one's funding on the web
> adds <web-search rate> per query. Go ahead?

If the prompt already gives a budget, skip the question and use it as `maxCredits`. If the user gives only
competitor names, find their domains first and confirm them.

## 2 · Pull

`CUR.` stands for `experience.employment_details.current.`. `GATES` is two conditions, added to every people
search: `{"field": "assessment.authenticity.tier", "type": "=<", "value": 1}` and
`{"field": "professional_network.connections", "type": "=>", "value": 100}`.

Why people counts and not the profile's headcount: a company profile's headcount, growth and by-function numbers
can break (one run showed a company "shrinking 61%" while it grew, and function counts larger than the whole
company). Counts of verified people don't break that way.

1. **Companies.** `crustdata_company_identify_v2` with `{"domains": [you, ...competitors]}`. For each answer row,
   keep the match whose `basic_info.primary_domain`, or one of `basic_info.all_domains`, is the domain asked for
   (cleaned). Its `crustdata_company_id` is the id. No such match: the domain goes in `missing`. If none matched,
   stop.
2. **Profiles (company-search rate per row).** `crustdata_company_search_db_v2` with
   `filters: {"field": "crustdata_company_id", "type": "in", "value": [<ids>]}`, `limit` = the number of ids,
   `fields: ["crustdata_company_id", "basic_info.name", "basic_info.logo_permalink", "basic_info.year_founded",
   "basic_info.company_type", "funding.total_investment_usd", "funding.last_round_type",
   "funding.last_round_amount_usd", "funding.last_fundraise_date", "revenue.public_markets.stock_symbols",
   "revenue.acquisition_status"]`.
3. **Ten people counts per company (people-search rate × 1 row each).** `crustdata_people_search_db_v2` with `limit: 1`,
   `fields: ["basic_profile.name"]`, and filters `{"op": "and", "conditions": [<the condition>, ...GATES]}`. Read
   `total_count`. Run them in parallel (about 6 at a time). A count of 0 is a real 0, even when `remarks` says
   the condition removes every result (Attio has no one tagged `Product Management`).
   - `team`: `CUR.company_id = <id>`.
   - `joined`: an `and` of `CUR.company_id = <id>` and `CUR.start_date => <today minus 365 days>`.
   - `left`: an `and` of `experience.employment_details.company_id = <id>` and
     `experience.employment_details.end_date => <today minus 365 days>`.
   - one per function: an `and` of `CUR.company_id = <id>` and `CUR.function_category = <f>`, for `Engineering`,
     `Sales`, `Marketing`, `Product Management`, `Customer Success and Support`, `Operations`, `Finance`.
     Store them in `byFunction` under these exact keys: `Engineering`, `Sales`, `Marketing`, `Product`,
     `Customer success`, `Operations`, `Finance` (`Product Management` becomes `Product`, `Customer Success and
     Support` becomes `Customer success`).
4. **Open roles (free).** `crustdata_job_search` with `limit: 0`, filters an `and` of
   `company.basic_info.crustdata_company_id = <id>` and `metadata.date_added => <today minus jobDays>` (default 90),
   `aggregations: [{"type": "group_by", "field": "job_details.title", "agg": "count", "size": 500}]`.
   `total_count` is `posted`. Add each bucket's `count` to the function of its title (`key`), by the first rule
   that matches, as whole words, case-insensitive:
   - Sales: account executive, sales, SDR, BDR, business development, account manager, partnership(s), solutions
     consultant or engineer, revenue, channel.
   - Customer success: customer, support, onboarding, implementation, client success.
   - Marketing: marketing, growth, brand, content, communication(s), PR, event(s), demand, community, copywriter,
     social media.
   - Product: product manager, lead, owner, designer, management or marketing; design(er); UX; UI.
   - Engineering: engineer(ing), developer, SRE, DevOps, architect, scientist, machine learning, ML, AI, data,
     security, infrastructure, technical, software, platform.
   - Operations: finance, accounting, accountant, legal, counsel, recruit..., talent, people, HR, operations,
     compliance, risk, tax, payroll, office, assistant, treasury, controller, FP&A, audit, analyst.
   - Anything else: `Other`.
5. **Senior hires (up to 10 rows each).** `crustdata_people_search_db_v2` with `limit: 10`, `fields:
   ["basic_profile.name", "experience.employment_details.current", "experience.employment_details.past"]`, filters
   an `and` of `CUR.company_id = <id>`, `CUR.start_date => <today minus months × 30.44 days>` (months default 6),
   an `or` of `CUR.title (.) <w>` for each of VP, Vice President, Head of, Director, Chief, General Manager, CFO,
   CTO, CMO, CRO, COO, and `GATES`. `total_count` is `inSearch`. Keep a person in `fromOutside` only when:
   - their current role at this company (same `crustdata_company_id`) has VP, vice president, head of, director,
     chief, general manager, a C-level (CEO, CFO, ...), SVP or EVP in the title, and not assistant, associate
     director, intern or chief of staff;
   - their latest past job (by `end_date`, with a name) exists and is at another company (an internal promotion
     is not a hire);
   - that company's name does not hold their surname (longer than two letters): their own one-person company.

   Each kept hire is `{name, title, start: "YYYY-MM", from: <previous company name>}`, newest first.

Then per company: `before = team - joined + left` and `change12m = 100 × (team - before) / before`, one decimal
(null if any of the three is null or `before` is 0). An internal move counts once as joined and once as left, so
it cancels out.

## 3 · Check funding on the web

For each company, search the web for its latest round, acquisition or IPO. Set `funding.verified: true`,
`funding.line` (for example "$320M Series H at $11B", "Acquired by Capital One", "Public (NAVN), $923M IPO") and
`funding.when` ("Jun 2026"). Only this step sets `line` and `verified: true`. If a figure is only reported, not
announced, say "(reported)". If you can't confirm it, leave `verified: false` and no `line`: that column stays off
the image. Never draw an unchecked round.

## 4 · Render

Save the result as `result.json` in this shape (render.py reads these keys):

```json
{
  "you": "ramp.com", "missing": [], "spent": 3.15, "stopped": null,
  "companies": [{
    "domain": "ramp.com", "you": true, "id": 123, "name": "Ramp", "logo": "https://...", "founded": 2019,
    "type": "Privately Held", "ticker": null, "acquired": false,
    "team": 2079, "change12m": 26.1,
    "byFunction": {"Engineering": 437, "Sales": 374, "Marketing": 90, "Product": 80, "Customer success": 150,
      "Operations": 120, "Finance": 60},
    "openRoles": {"posted": 332, "byFunction": {"Sales": 120, "Engineering": 90, "Other": 12}, "since": "2026-08-30"},
    "funding": {"total": 1900000000, "lastRound": "series_e", "lastAmount": 500000000, "lastDate": "2026-10-01",
      "verified": true, "line": "$1.85B at $60B (reported)", "when": "Oct 2026"},
    "seniorHires": {"since": "2026-05-30", "inSearch": 6,
      "fromOutside": [{"name": "Jane Doe", "title": "VP Sales", "start": "2026-09", "from": "Stripe"}]}
  }]
}
```

`you` is true only on the first domain. `funding.total`, `lastRound`, `lastAmount` and `lastDate` come from the
profile in step 2; `verified`, `line` and `when` from step 3. The profile's round date can be stale or wrong
(folk showed a 2025 date for its 2021 seed): the web wins.

```bash
python3 scripts/render.py result.json landscape.png
```

One idea: you next to up to three competitors, four columns, yours highlighted. Four rows: verified team and its
12-month change, sales and engineering share of the team, jobs posted in 90 days (and the function with the most),
and the latest funding event. A column is drawn only when `team` and `openRoles.posted` are present and
`funding.verified` is true with a `line`; with more competitors, the rest go in the report. If no company passes,
render.py exits with "No company has a checked funding line and all four numbers": check funding first. Senior
hires go in the report, not on the image. Logos are inlined as base64. Open the PNG and check it at about 750px
wide. Without a shell, give the report as in step 5.

For a shared example image, also check each team size against public estimates and put the sources in the
example JSON's `notes`.

## 5 · Report

Give the image, then three lines with real numbers:

1. Size and growth: who is biggest and who grew fastest.
2. Where they invest: the function each one posts the most roles for, and who leans sales vs engineering.
3. Notable moves: funding events and the most senior outside hires.

End with the cost as the sum of `spent_this_call`: `Used N credits.` Private people in the report get a surname initial.

## Example

`examples/ramp-vs-fintech.json` and `.png`, run live in November 2026:

- Verified team: Navan 2,354, Ramp 2,079, Airwallex 1,991, Brex 1,386, Mercury 1,212. Airwallex grew fastest (+30%),
  Brex slowest (+8%).
- Navan leans sales (31% of the team), Mercury engineering (23% vs 7% sales). Airwallex posted 1,112 roles in 90
  days, 48% of them sales.
- Brex was acquired by Capital One (April 2026). Mercury raised a $200M Series D, Airwallex a $320M Series H.

The run cost 3.15 credits.
