---
name: lookalike-companies
display-name: Lookalike Companies
category: sales-gtm
icon: copy
summary: "3 to 5 of your best customers in, a ranked list of similar companies out, with why each one matches."
sample-prompts:
  - "Our best customers are linear.app, vercel.com, retool.com, posthog.com and supabase.com. Find 20 companies like them, max 2 credits."
  - "Find lookalikes of ramp.com, brex.com and mercury.com in the US, 100 to 2,000 people, and tell me why each one matches."
  - "Here are 4 customers: gong.io, outreach.io, clari.com, apollo.io. Show me 30 similar companies we don't sell to yet, excluding salesloft.com."
description: >
  Lookalike companies and lookalike account lists from your best customers. Give 3 to 5 customer domains and the
  skill infers the profile they share (core categories such as Developer Tools or FinTech, industry, headcount band,
  headquarters country, 6-month headcount growth and funding stage), then ranks similar companies that are not in the
  list by what they do (a plain-language search built from the customers' own descriptions) inside that profile. Each
  lookalike gets a score out of 100 with its parts (what they do, shared categories, size, growth, stage) and match
  chips that say why it matched, plus an image with the seed logos on one side and the ranked lookalikes on the other.
  Shows the profile and the estimate before spending, stops hard at maxCredits. Use for "find companies like my
  customers", "lookalike accounts", "similar companies to", "ICP lookalikes", "expand my target account list",
  "account-based marketing list", "who else looks like our best customers".
---

# Lookalike Companies

Input: 3 to 5 customer domains. Output: the profile they share and a ranked list of similar companies that aren't on
the list, each with a score and the reasons it matched.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools: `crustdata_company_search_db_v2` (the seeds)
and `crustdata_company_search_semantic` (the candidates, ranked by what they do), plus `crustdata_credit_costs`
(free). Put every argument inside `params` and pass `format: "json"`. Chrome, Chromium or Playwright for the PNG;
without one the image comes out as an HTML file.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it (`crustdata_credit_costs` takes no
  params).
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates. Never quote prices
  from memory. `<row rate>` below is the per-result rate of these two searches plus the premium groups the fields
  return and the filters touch (`headcount` and `funding` here; each bills once for the filter and again for the
  response).
- Spend is the sum of each answer's `credits.spent_this_call`, kept in a running `spent`. Never a formula.

Both calls use these `fields`: `["crustdata_company_id", "basic_info.name", "basic_info.primary_domain",
"basic_info.logo_permalink", "basic_info.description", "basic_info.year_founded", "taxonomy.categories",
"taxonomy.professional_network_industries", "headcount.total", "headcount.growth_percent", "locations.country",
"locations.city", "funding.last_round_type", "funding.total_investment_usd", "revenue.acquisition_status"]`.

## 1 · Read the seeds

`domains`: 3 to 5 customer domains (2 is the minimum, 10 the maximum; more seeds blur the profile). Clean each:
lowercase, no scheme, no `www.`, no path. Optional: `limit` (lookalikes to show, default 20), `pool` (candidates to
rank, default 3× the limit, at least 40, at most 200), `country` (override the inferred one, or `null` for any
country), `exclude` (domains already in the CRM or already lost), `query` (your own words for what the customers
do, replacing the built one).

## 2 · Profile (one row per seed)

**Look up the seeds, one call per domain** (calls can run in parallel). Never one `in` over the domains: squatter
pages sit on the same domains (62 rows for linear, vercel and posthog), so a squatter can take a seed's slot.
`crustdata_company_search_db_v2` with `{"field": "basic_info.primary_domain", "type": "=", "value": "<domain>"}`,
`sorts: [{"field": "headcount.total", "order": "desc"}]`, `limit: 1`, the fields above and `user_query`. The
biggest company on the domain is the seed. `<row rate>` per seed found; a domain with no row is free. A domain with no row goes in `missing`. Fewer than 2 seeds found:
stop and say which were missing.

**Build the profile** from what at least half the seeds (2 minimum) share:

- `categories`: shared `taxonomy.categories`, minus generic tags (Software, Information Technology, Internet, SaaS,
  Technology, Enterprise Software, Software Development, B2B, Computer Software), most shared first, 6 at most.
- `core_categories`: those minus broad tags (Artificial Intelligence, Artificial Intelligence (AI), Machine
  Learning, Analytics, Apps, Mobile, Cloud Computing, Big Data, Data, Consulting), 4 at most. Broad tags sit on most
  companies today, so they count only as extra evidence, never as the core.
- `industries`: shared `taxonomy.professional_network_industries`, 3 at most.
- `headcount_band`: half the smallest seed's `headcount.total` (at least 10) to twice the largest.
  `headcount_median`: the middle seed (the upper one of two).
- `country`: the `locations.country` half the seeds share, unless the user gave one.
- `growth_6m_median`: the median `headcount.growth_percent.6m`, rounded. `stages`: every seed's
  `funding.last_round_type`.

Show the profile in one short message with the estimate (`pool × <row rate>`, filled in), and ask, unless the
prompt already gave the numbers:

> Your 5 customers are US developer tools and developer platforms with 234 to 1,029 people, growing about 15% in 6
> months. Ranking 60 lookalikes costs about 60 × <row rate> credits. How many do you want, and what is the most
> you want to spend?

If a domain is not found, say which one and go on with the rest. If the seeds share no category, stop before the
pull, set `stopped: "no_shared_profile"`, and say: "These customers share no category, so there is no single
profile to match. Which of them, or which trait, matters most?"

## 3 · Pull and rank

**Query**: "<core categories, or all categories when there is no core, joined by ', '> companies like <seed names>."
followed by each seed's `basic_info.description` (whitespace collapsed) cut to 160 characters. 1,200 characters at
most. The user's own `query` replaces it.

**Candidates**: `crustdata_company_search_semantic` with that `query`, `search_mode: "hybrid"`, `user_query`, the
fields above,
`limit` = the smaller of 100 and what is left of the pool, and these hard filters:

```json
{"op": "and", "conditions": [
  {"field": "headcount.total", "type": "=>", "value": <band low>},
  {"field": "headcount.total", "type": "=<", "value": <band high>},
  {"field": "revenue.acquisition_status", "type": "=", "value": ""},
  {"field": "basic_info.primary_domain", "type": "not_in", "value": [<seed domains and exclude>]},
  {"field": "locations.country", "type": "=", "value": "USA"},
  {"field": "taxonomy.categories", "type": "in", "value": [<core categories>]}]}
```

Leave out the country leaf when country is `null`, and the category leaf when there is no core. Rows come back in
rank order. Page with `cursor: next_cursor` (same query and filters) until the pool is full or `next_cursor` is
null. Before each page, stop if `spent + page size × <row rate>` would pass `maxCredits` (`stopped: "maxCredits"`).

**Score** each row out of 100, `i` being its position (from 0) and `rows` the number pulled:

- what they do 30 × (1 − i / rows)
- shared core categories 25 × min(1, core shared / min(2, core)); with no core, 25 × min(1, shared / min(3,
  categories))
- size 15 × max(0, 1 − |ln(headcount / seed median)| / ln 8); 0 without a headcount
- growth 15 when `growth_percent.6m` ≥ min(seed median, 10), 8 when positive, else 0
- stage 10 when `last_round_type` is one of the seeds'

Drop seeds and rows that share no category with the profile. Sort by score.

**Per lookalike**: `id`, `name`, `domain`, `logo`, `description` (first 200 characters), `headcount`, `country`,
`city`, `growth_6m` (rounded), `stage`, `categories_shared` (core tags first), `score` (rounded), `parts`
(`what_they_do`, `categories`, `size`, `growth`, `stage`), and `chips`: up to 2 shared categories joined by " · ",
"N people", "+N% in 6 mo" when positive, and the stage when it scored. Stage names: pre_seed Pre-seed, seed Seed,
series_a to series_g Series A to G, private_equity Private equity, post_ipo_equity and ipo Public,
secondary_market Secondary sale.

## 4 · Show it

The image shows the seed logos and at most 5 lookalikes: logo, name, what they do in a few words, and the score.
Read the top 10 descriptions yourself. Give each shown lookalike `what` (a few plain words, like "Platform to
build and ship web apps"), and `verified: false` on one that is clearly a different business (a category tag can be
wrong) so the image leaves it off. Never re-rank by guesswork. Save `result.json` in this shape:

```json
{"seeds": [{"id": 0, "name": "", "domain": "", "logo": "", "headcount": 0, "country": "", "growth_6m": 0,
   "stage": "", "categories": []}],
 "missing": [], "profile": {"categories": [], "core_categories": [], "industries": [], "headcount_band": [117, 2058],
   "headcount_median": 0, "country": "USA", "growth_6m_median": 0, "stages": []},
 "query": "", "pool": 60, "fetched": 60, "kept": 0,
 "lookalikes": [{"id": 0, "name": "", "domain": "", "logo": "", "description": "", "what": "", "headcount": 0,
   "country": "", "city": "", "growth_6m": 0, "stage": "", "categories_shared": [], "score": 0,
   "parts": {"what_they_do": 0, "categories": 0, "size": 0, "growth": 0, "stage": 0}, "chips": []}],
 "spent": 0, "maxCredits": 2, "stopped": null, "say": null, "complete": true,
 "cost": {"profile": 0, "pull": 0, "total": 0}}
```

`lookalikes` holds the top `limit`. `input_label` (optional) is the subtitle on the image.

```bash
python3 scripts/render.py result.json lookalikes.png
```

Give the image and a table of every lookalike: name, domain, score, chips and a one-line description. Say plainly
which ones look like a different business.

Next steps to offer: `hiring-signals` (which lookalikes are hiring for what you sell), `contact-finder` (people and
emails at the ones you pick).

## No access and running out

- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable (its score part or chip stays empty), and don't ask for it again this session.
- Company search not on the plan (403 on the endpoint itself): `stopped: "no_access"`, nothing more spent, and say
  in one line: "Company search is not on your plan. Ask your Crustdata contact to enable it."
- Out of credits (402): stop, `stopped: "out_of_credits"`, give what was ranked, say what was spent.
- 429: wait, retry once. 5xx: retry once, then rank what came back and say the pool is short.

## 5 · Say what it cost

One line: `Used N credits.`, N being `spent` (the summed `spent_this_call`); `cost` in `result.json` splits it into
profile and pull the same way.

## Example

A live run on 27 Nov 2026 with linear.app, vercel.com, retool.com, posthog.com and supabase.com. Profile: Developer
Tools and Developer Platform, 117 to 2,058 people, US HQ, about 15% growth in 6 months, Series C to F. 60 candidates
ranked. Top 8: Netlify 80, Coder 80, Docker 79, Merge 77, Kissflow 71, Sourcegraph 67, Port 67, Temporal 67.
Cost: 0.15 profile + 1.8 pull = 1.95 credits.
