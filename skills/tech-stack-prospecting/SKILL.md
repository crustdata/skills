---
name: tech-stack-prospecting
display-name: Tech Stack Prospecting
category: sales-gtm
icon: layers
summary: "Name a tool and your ideal customer, and get the companies that use it, split by size, fastest growing first."
sample-prompts:
  - "Find US companies with 200 to 5,000 employees that use Snowflake, fastest growing first"
  - "Which software companies in the UK use HubSpot? Split them by size, max 3 credits"
  - "List 100 fintechs that use Salesforce and grew their team 20% or more in the last year"
description: >
  A technology plus an ideal customer profile (country, company size, industry, growth) in, a prospect list out.
  Finds every company whose tech stack includes the tool (technographics), counts them by company size, ranks the
  fastest growing ones with size, industry, 12-month headcount growth and funding, and sets aside rows whose
  numbers look wrong. Use for technographic prospecting, finding companies that use a competitor's product,
  displacement campaigns, building a target account list from a technology, finding Snowflake, HubSpot,
  Salesforce, Segment or any other tool's customers, sizing a market by installed base, and account-based
  marketing lists.
---

# Tech Stack Prospecting

Input: a technology ("Snowflake", "HubSpot") and an ICP (country, company size, industries, minimum growth). Output:
a PNG with a ranked logo list, the full list behind it, and three short lines of findings.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools: `crustdata_autocomplete_company_v2` (free),
`crustdata_company_search_db_v2`, `crustdata_people_search_db_v2`, and `crustdata_job_search` for the optional web
check, plus `crustdata_credit_costs` (free). Put every argument inside `params` and pass `format: "json"` to every
search. A local Chrome, Chromium or Playwright for the PNG (optional).

- Pass `user_query` (the user's request, verbatim) on every call that accepts it (`crustdata_credit_costs` takes no
  params).
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates. Never quote prices
  from memory. Below, `<company rate>` is the company search per-result rate plus the premium groups the call
  filters on or returns (technographics bills on the filter side; `headcount`, `funding` and the like per its
  row); `<person rate>` is the people search per-result rate plus its premium groups (the cross-check filters on
  `experience` and `professional_network`).
- Spend is the sum of each answer's `credits.spent_this_call`, kept in a running `spent`. Never a formula.

## 1 · Count first, then ask

Turn the user's words into inputs: `tech`, `country` (full name, "United States"), `minHeadcount` (default 50),
`maxHeadcount`, `industries` and `minGrowth12m` (a percent) if they ask for growing companies. Resolve each
industry to an exact value with `crustdata_autocomplete_company_v2` on `taxonomy.professional_network_industry`
(free).

1. **Resolve the tool** (free; a guessed name returns nothing): `crustdata_autocomplete_company_v2` with
   `{field: "technographics.technologies.name", query: tech}`. It returns a list of names. Use the exact
   case-insensitive match, else the first, and keep the rest as `options`. Empty list: say no technology by that
   name is in the index and ask for another spelling.
2. **Count** (one row each, `<company rate>`): `crustdata_company_search_db_v2` with `{filters, fields:
   ["crustdata_company_id"], limit: 1, user_query}`, reading `total_count`. `filters` is an `and` of `technographics.technologies.name` `=` tool,
   `locations.country` `=` country, `headcount.total` `=>` minHeadcount and `=<` maxHeadcount,
   `taxonomy.professional_network_industry` `in` industries, `headcount.growth_percent.12m` `=>` minGrowth12m
   (leave out what was not given).
   - `total`: the whole match.
   - `segments`: once per size band (1-50, 51-200, 201-500, 501-1k, 1k-5k, 5k+), clipped to the ICP range. Skip a
     sliver under a quarter of its band ("200-200"). The first band starts at minHeadcount so the bands add up.
     Label it with the shown range ("200-500", "500-1k", "1k-5k", "5k+").
   - `growing`: once with `headcount.growth_percent.12m` `=>` 20.

   Estimate: `limit × <company rate> + 3 × verify × <person rate>`, with the rates filled in.

Tell the user in one message, and wait for the answer:

> 5,983 US companies with 200 to 5,000 people use Snowflake (2,290 small, 1,457 mid, 2,236 large; 721 grew 20%+).
> I'll rank the 50 fastest growing: about 50 × <company rate> + 30 × <person rate> credits. Go ahead, or a
> different number?

- If the prompt gives a number or a budget, skip the question and use it.
- Default: `limit` 50 companies, `verify` 10, `maxCredits` 5.
- If `options` shows a closer spelling ("HubSpot CRM" vs "HubSpot"), say which one you used.
- If `total` is 0, say so and suggest a wider size range, another country or another spelling.

## 2 · Pull

**Pull** the fastest growing: the same `filters` with `sorts: [{field: "headcount.growth_percent.12m", order:
"desc"}]`, `fields: ["crustdata_company_id", "basic_info.name", "basic_info.primary_domain",
"basic_info.logo_permalink", "basic_info.description", "basic_info.year_founded", "headcount.total",
"headcount.growth_percent", "taxonomy.professional_network_industry", "funding.last_round_type",
"funding.total_investment_usd", "funding.last_fundraise_date", "locations.country", "locations.headquarters"]`.
Pass `user_query`. Page size is the smaller of 100, what is left of `limit`, and what is left of `maxCredits`
divided by `<company rate>`; at 0,
stop with `stopped: "credit_cap"`. Pass `cursor: next_cursor` for the next page.

**Drop**, counted in `dropped`: names with "stealth", names that start with the tool's name (the vendor), and
descriptions with partner, consult, implementation, reseller or certified within 40 characters of the tool's name
(they list the tool because they sell it).

**Set aside**, with the reason in `setAside` (`{name, why}`): no domain ("no website"), a bit.ly, linktr.ee or
lnkd.in domain ("no real website"), a name with "|" ("a sub-page of a bigger company"), or 100%+ 12-month growth at
a company founded before 2019 (or unknown) with no round in the last 2 years (a profile merge, not hiring).

**Cross-check** the top `verify` kept companies with verified people, 3 counts each (one row, `<person rate>`, per
count). Each is `crustdata_people_search_db_v2` with `fields: ["basic_profile.name"]`, `limit: 1`, `user_query`,
reading `total_count`, and an
`and` that ends with `assessment.authenticity.tier` `=<` 1 and `professional_network.connections` `=>` 100:

- `team`: `experience.employment_details.current.company_id` `=` id
- `joined`: that plus `experience.employment_details.current.start_date` `=>` the date a year ago
- `left`: `experience.employment_details.company_id` `=` id and `experience.employment_details.end_date` `=>` the
  date a year ago

Stop before a count would pass the cap (`stopped: "credit_cap"`). On a 429, wait and retry that count once.

`before` = team − joined + left and `verified12m` = 100 × (team − before) / before, rounded. Set a company aside
when its profile growth and `verified12m` differ by more than max(100, verified12m) ("profile says +651%, verified
people say +12%"). `ranked` is the rest, highest `verified12m` first, each with `team` and `verified12m`.

Per company: `id`, `name`, `domain`, `logo`, `founded`, `industry`, `headcount`, `growth12m` and `growth6m`
(one decimal), `round`, `raised`, `lastRaise`, `country`, `hq`. `industries` counts the kept companies per
industry (`{name, n}`, biggest first).

## 3 · Render

One idea: the five fastest growers from `ranked` as a logo list. Each row: logo, name, what they do, and the
12-month team growth from verified people. Add `what` (two or three plain words, like "AI coding") to each company
after checking what it does. The size split, the industry mix and funding go in the chat report, not on the image.

Save `result.json` in this shape:

```json
{"tech": "Snowflake", "asked": "snowflake", "icp": {"country": "United States", "minHeadcount": 200,
   "maxHeadcount": 5000, "industries": [], "minGrowth12m": null},
 "total": 0, "segments": [{"label": "200-500", "n": 0}], "growing": 0, "fetched": 0, "dropped": 0,
 "setAside": [{"name": "", "why": ""}], "complete": false, "spent": 0, "stopped": null,
 "industries": [{"name": "", "n": 0}],
 "ranked": [{"id": 0, "name": "", "domain": "", "logo": "", "what": "AI coding", "industry": "", "headcount": 0,
   "growth12m": 0, "team": 0, "verified12m": 0}],
 "companies": [{"id": 0, "name": "", "domain": "", "logo": "", "founded": 2020, "industry": "", "headcount": 0,
   "growth12m": 0, "growth6m": 0, "round": "", "raised": 0, "lastRaise": "", "country": "", "hq": ""}]}
```

`complete` is true when every match was pulled. An optional `show` (a list of names) picks and orders the rows.

```bash
python3 scripts/render.py result.json tech-stack.png
```

Logos are inlined as base64. Open the PNG and check it at about 750px wide. Without Chrome, Chromium or
Playwright it writes the HTML; then give the table.

For a shared example image, check each company on the open web first: what it does, a public sign it uses the tool
(its own job post naming it, found with `crustdata_job_search` on `content.description`), and that the growth fits
public news. A rename or spin-out reads as growth and the verify gate cannot catch it. Leave off any company you
can't confirm, list the rest in `show`, and put the sources in `notes`.

## 4 · Report

Give the image, then three lines with real numbers:

1. The market: total companies, the size split, how many grew 20%+.
2. The top five by growth with headcount.
3. What was set aside and why, in one line.

Offer the full list as a CSV. End with `Used N credits.`, N being `spent` (the summed `spent_this_call`).

## Errors

- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't ask for it again this session.
- 403 on the endpoint itself: skip that step, `stopped: "no_access"`. Say in one line that this data isn't on the
  plan and spend nothing more on it. (A 403 on the people-search cross-check skips only the cross-check: say the
  growth is unverified.)
- 402: stop, `stopped: "out_of_credits"`. Give what was pulled as a partial list and say what it spent.
- 429: wait, retry once. 5xx: retry once, then report the gap and go on.
- `stopped: "credit_cap"`: say how many companies were ranked out of the plan.
- The tool name wasn't found: show the `options` and ask which one.

## Example

`examples/snowflake-us.json` and `.png`, run live in November 2026:

- 5,983 US companies with 200 to 5,000 people list Snowflake. 2,290 have 200 to 500 people, 1,457 have 500 to 1k,
  2,236 have 1k to 5k. 721 grew 20%+ in a year.
- Fastest growing, checked against verified people and the web: Blitzy +290%, TENEX.AI +245%, Serval +236%,
  Profound +222%, Reflection +211%.
- 17 of the 50 fastest growers were set aside as likely data errors, and 1 Snowflake partner was left out.

The run cost 2.55 credits.
