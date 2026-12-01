---
name: market-map
display-name: Market Map
category: more
icon: layout-grid
summary: "Map any sector: its companies grouped into 4 to 6 sub-categories, with headcount, total raised and growth."
sample-prompts:
  - "Map the AI coding tools market"
  - "Market map of climate tech carbon removal startups, grouped by approach"
  - "Build a market map of vertical AI for legal: who are the players, how big are they and how much have they raised?"
description: >
  A sector in plain words in, a classic market-map image out: the companies in that market grouped into 4 to 6
  sub-categories, each company as a logo with its name and total funding raised, logo size hinting at headcount,
  plus 12-month headcount growth in the report. Every funding figure on the image is checked on the web first,
  acquired companies are removed. Use when someone asks for a market map, market landscape, competitive landscape,
  sector map, industry map, ecosystem map, category map, investment landscape or "who are the players in X", for
  venture capital deal sourcing, investment research, thesis work, due diligence, competitor mapping or a board slide.
---

# Market Map

Input: a sector, for example "AI coding tools". Output: a PNG market map, the rows behind it with sources, and the
cost.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools used: `crustdata_company_search_db_v2`
(anchors), `crustdata_company_search_semantic` (ranked search per category) and, for the funding check when you have
no web search of your own, `crustdata_web_search_v2`. Arguments go inside `params`. Add `format: "json"` to every
search. Python 3 with a local Chrome, Chromium or Playwright for the PNG (optional).
Pass `user_query` (the user's request, verbatim) on every call that accepts it; `crustdata_credit_costs` and
`crustdata_credits_check` take no params.

## Credits and stops

At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates; never quote prices
from memory. Estimate a call as rate × rows (+ premium groups): people search bills its premium groups
(experience, education, skills, professional_network and so on) per result, once for filtering and again for
returning; company search bills headcount, funding and followers the same way. Use the rate card's numbers.
`limit: 0` counts, aggregations and empty results are free. `spent` is the sum of each response's
`credits.spent_this_call` (or the `_credits: spent X this call` footer for tools that only report there), never a
formula. Web search bills per started 10 results at the rate card's web-search rate.

Before each call, estimate its cost from the rates and skip it if `spent` plus that cost would pass `maxCredits`
(default 15). Note each skipped step in `stops` as `stopped before a <cost>-credit step: cap <maxCredits>`.

- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session. A 403 on the endpoint itself: skip that step and say it isn't on
  the account.
- 402 (`stopped: "out_of_credits"`): out of credits. Stop, deliver what was found, and say what it spent.
- 429: wait and retry once. 5xx: retry once, then report the gap and carry on.
- A 403 on company search itself: company search is not on the plan. Say so in one line: "Company search isn't on
  your plan, so I can't build the map. Ask your Crustdata contact to enable it."
- If only the web check fails with 403, still render the map with the companies you could check another way, and
  say why the rest are missing.

`FIELDS` below is: `crustdata_company_id`, `basic_info.name`, `basic_info.primary_domain`,
`basic_info.logo_permalink`, `basic_info.year_founded`, `basic_info.description`, `headcount.total`,
`headcount.growth_percent`, `funding.total_investment_usd`, `funding.last_round_type`,
`funding.last_round_amount_usd`, `funding.last_fundraise_date`, `locations.headquarters`,
`metadata.growth_calculation_date`, `revenue.acquisition_status`.

## 1 · Plan the map, then ask (free)

Split the sector into 4 to 6 sub-categories a reader would recognise. For each, write:

- `name`: 2 to 4 words ("Coding agents").
- `query`: one plain sentence of what those companies do, used to rank companies by their description.
- `anchors`: 0 to 6 domains of the companies everyone expects there (`cognition.com`). Only names you are sure of.
  An anchor with no exact domain match in the data is dropped.

Estimate with no call, from the rates: company-search rate × (anchors + categories × 25) rows (+ the headcount and
funding premium groups returned), plus the web-search rate per company drawn for the funding check (up to 25).
Show the plan and the cost in one message, and wait:

> I'll map AI coding tools in 5 groups: editors, coding agents, app builders, code review and testing, code
> context. Anchors: Cognition, Lovable, Replit, CodeRabbit and 13 more. Finding the companies costs about
> <estimate> credits. Checking each funding figure on the web adds up to <web rate × 25> (free if I use my own web
> search). Go ahead?

If the prompt already gave a budget, skip the question. With a small budget, use fewer candidates per category
(`limit` 10 instead of 25) and skip the paid web check.

## 2 · Pull

1. **Anchors, one call for all.** `crustdata_company_search_db_v2` with
   `filters: {"field": "basic_info.primary_domain", "type": "in", "value": [<every anchor domain>]}`,
   `fields: FIELDS`, `limit:` 3 × the number of anchors, no `sorts`. No acquired filter, so a name the user expects
   never silently disappears: it comes back with `acquiredFlag`. The `in` lookup also returns rows whose
   `basic_info.primary_domain` does not match any anchor (other companies sharing an alias). Ignore those. Per
   anchor keep the row whose `basic_info.primary_domain` equals it exactly (case-insensitive); if two rows match,
   the bigger `headcount.total`. A popular domain can carry many alias rows (lovable.dev had 7), so if an anchor
   is still missing and `next_cursor` is set, look that anchor up alone with `"type": "="` and `limit: 3`. An
   anchor with no exact row is dropped: note `anchor <domain>: no exact match` in `stops`.
2. **One ranked search per category, one after another.** `crustdata_company_search_semantic` with
   `query:` the category's `query`, `search_mode: "hybrid"`, `limit: 25`, `fields: FIELDS` and filters that keep
   funded companies of 10+ people, so one-person projects stay out:

   ```json
   {"op": "and", "conditions": [
     {"field": "revenue.acquisition_status", "type": "=", "value": ""},
     {"field": "headcount.total", "type": "=>", "value": 10},
     {"field": "funding.total_investment_usd", "type": "=>", "value": 2000000}]}
   ```

   Check before each call that `spent` + the company-search rate × 25 rows (+ premium groups) stays within `maxCredits`.
3. **Place each company once.** Skip any domain in `exclude`. An anchor stays in the category it was proposed for.
   Any other company goes to the category where it ranked highest (its position in that category's results; the
   earlier category wins a tie).
4. **Shape each row.** `id` = `crustdata_company_id`, `name`, `domain` = `primary_domain`, `logo` =
   `logo_permalink`, `anchor` (true/false), `acquiredFlag` = `revenue.acquisition_status == "acquired"`, `founded` =
   `year_founded`, `hq` = the last comma part of `locations.headquarters`, `about` = the first 140 characters of the
   description, `headcount` = `headcount.total`, `growth12m` = `headcount.growth_percent["12m"]` to one decimal,
   `raisedData` = `funding.total_investment_usd`, `lastRound`, `lastDate`, `asof` = the first 10 characters of
   `metadata.growth_calculation_date`.
5. **Flag implausible funding.** Funding is implausible when `total_investment_usd / headcount.total` is over $25M
   ("$<M>M raised at <n> people"), or the last round is bigger than 1.01 × the total ("last round larger than total
   raised"). Then `raised` and `lastAmount` are null, `funding: "flagged"`, and `{name, why}` goes in `flags`.
   Otherwise `raised` = the total, `lastAmount` = the last round, and `funding` is `"unchecked"` (or `"none"` with no
   total).
6. **Sort** each category by headcount, biggest first. `toCheck` is every raise among the top `show` (default 5) of
   each category, biggest first, at most 25, as `{name, domain, raised}`.

## 3 · Read it, check it, then draw

The ranked search pulls in neighbours. Read every category and drop, by eye:

- acquired companies: check every `acquiredFlag` on the web (Cursor was bought by SpaceX in Jun 2026; Windsurf by
  Cognition). Drop them, and anything a single source says was acquired.
- incumbents that predate the sector, adjacent companies (DevOps, hosting, general AI) and off-sector ones
- implausible profiles: hundreds of people on a few million raised usually means a merged profile

Write the dropped domains into `exclude` and a reason per group into `excluded` (`{name, why, sources}`). A group
left with fewer than 3 companies is merged into its neighbour.

Then check every funding figure that will be drawn, on the open web: with your own web search if you have one, or
per company with `crustdata_web_search_v2`, `query: "<name> <domain> total funding raised"`, `sources: ["web"]`
(billed at the web-search rate, never past `maxCredits`). Read the first 4 `results` (`title`, `url`, `snippet`). Some `url`s come
back as google.com redirect links: cite the publisher named in the title, or open the page. Run the check after
the pull, as its own calls. For each company:

- the web agrees: keep it (`funding: "web"`)
- the web disagrees: draw the web figure in `raised`, keep the data figure in `raisedData`, explain in `note`
- the web only supports a floor: set `raisedLabel` ("$3B+")
- nothing found: leave that company off the image

Put the URLs on each company as `sources`, and a summary in a top-level `notes`. In the example, 7 of 19 figures
differed from the data (Poolside was $1.6B in the data, $626M in reports).

## 4 · Render

Save the result as `result.json` in this shape (render.py reads `title`, `subtitle`, `sector`, `show`, `exclude`,
and per category `name` and `companies` with `domain`, `logo`, `name`, `headcount`, `raised`, `raisedLabel`):

```json
{
  "sector": "AI coding tools", "title": "The AI coding tools market",
  "subtitle": "Logo size shows headcount · the number is total raised", "show": 5,
  "exclude": ["tricentis.com"],
  "excluded": [{"name": "Cursor", "why": "acquired by SpaceX (Jun 2026)", "sources": ["https://..."]}],
  "categories": [{"name": "Coding agents", "found": 12, "companies": [
    {"id": 123, "name": "Cognition", "domain": "cognition.com", "logo": "https://...", "anchor": true,
     "acquiredFlag": false, "founded": 2023, "hq": "United States", "about": "...", "headcount": 642,
     "growth12m": 129.0, "raised": 3000000000, "raisedData": 3896000000, "raisedLabel": "$3B+",
     "lastRound": "series_e", "lastAmount": 2000000000, "lastDate": "2026-09-08", "funding": "web",
     "asof": "2026-11-20", "sources": ["https://..."], "note": "data said $3.9B"}]}],
  "companies": 19, "flags": [], "toCheck": [], "asof": "2026-11-20", "notes": "...",
  "spent": 23.3, "estimate": 29.3, "maxCredits": 30, "stopped": null, "complete": true, "stops": []
}
```

```bash
python3 scripts/render.py result.json market-map.png
```

One group per category in a 2-column grid, the `show` biggest companies by headcount in each, logo size from
headcount, and under each logo its name and total raised (`raisedLabel` if set). A company in `exclude`, without a
`logo`, or without a raise is left off. Open the PNG at about 750px wide before sending it. Without a shell, give
the map as a table per category.

## 5 · Report

The image, then:

1. The biggest player in each category with its headcount and raise.
2. The fastest growers (12-month headcount growth).
3. What was removed (acquired, adjacent) and which funding figures were corrected.

End with the cost as the sum of `spent_this_call`: `Used N credits.`

## Example

`examples/ai-coding-tools.json` and `.png` (Nov 26, 2026): 19 companies in 4 groups. Lovable (1,189 people,
$930M+), Replit (738, $850M+) and Cognition (642, $3B+) lead; Emergent (+193%), CodeRabbit (+184%) and Cognition
and Replit (+129%) grew fastest in 12 months. Cursor (bought by SpaceX), Windsurf and four other acquired companies
were removed, plus 20 adjacent or off-sector candidates. 7 funding figures were corrected on the web. 23.3 credits:
4.3 for the map, 19 for the web check. The example JSON leaves out the image URLs, because the repo's secret scan rejects their long hashes; the PNG shows the real images.
