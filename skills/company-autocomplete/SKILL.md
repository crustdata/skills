---
name: company-autocomplete
display-name: Company Autocomplete
category: more
icon: text-search
summary: "Add a company field that suggests real companies with logo and domain as the user types."
sample-prompts:
  - "Add company autocomplete to my React signup form, with logos and domains"
  - "Show me what a company autocomplete returns when someone types pay"
  - "Give me the exact API calls behind a company typeahead and what each keystroke costs"
description: >
  Company autocomplete, company typeahead and company name search for your app's forms. Typed text in; matching
  companies out, each with name, logo, website domain and headcount, best match first. Uses the free Crustdata
  company-name autocomplete, then one company search row per suggestion for the logo and domain. Ships the exact
  public API calls, a Node backend helper (suggest.mjs) with caching and a timeout, and a small dependency-free
  React combobox (CompanyAutocomplete.tsx) with debounce, keyboard navigation and logos, so product builders can
  replace a free-text company field with clean, deduplicated company records. Use when someone asks for company
  autocomplete, a company picker, a company search box, an employer field with logos, a Clearbit-style
  autocomplete, or how to turn typed company names into domains.
---

# Company Autocomplete

Input: the text a user typed (2+ characters). Output: up to 5 companies with name, logo, domain and headcount,
the exact API calls, and code to drop into the user's app.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools: `crustdata_autocomplete_company_v2` (free)
and `crustdata_company_search_db_v2`, plus `crustdata_credit_costs` (free). Put every argument inside `params` and
pass `format: "json"` to the search. A local Chrome, Chromium or Playwright for the PNG (optional).

- Pass `user_query` (the user's request, verbatim) on every call that accepts it (`crustdata_credit_costs` takes no
  params).
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates. Never quote prices
  from memory. Below, `<row rate>` is its per-result rate for `crustdata_company_search_db_v2`, plus any premium
  group in `fields` it bills on the response side.
- Spend is the sum of each answer's `credits.spent_this_call`, kept in a running `spent`. Never a formula.
For the snippets in the user's app: Node 18+, React 18+ and a Crustdata API key in `CRUSTDATA_API_KEY`.

## Cost, said up front

- Company names: **free** (`crustdata_autocomplete_company_v2`).
- Logo and domain: **`<row rate>` per suggestion** (one company search row each), so `5 × <row rate>` for a 5-row
  dropdown. Empty results are free.
- In an app the cost is per *query*, not per keystroke: the React component debounces 250 ms and starts at 2
  characters, and `suggest.mjs` caches by query. Tell the user this in one line, and offer names only (free,
  names without logos) if they want zero spend.

There is no question to ask for a single query: it costs at most `limit × <row rate>`. If the user asks to run
many queries (for example "test these 200 company names"), say the total (`n × limit × <row rate>`) and ask for a
cap (`maxCredits`) first.
Fewer than 2 characters: no call, no cost.

## 1 · Run it

`limit` is 5 unless the user asks for another number (1 to 10). `maxCredits` defaults to `limit × <row rate>`.

1. **Names (free):** `crustdata_autocomplete_company_v2` with `{"field": "basic_info.name", "query": <text>,
   "limit": <limit + 4>, "user_query": "<the user's request>"}`.
   It returns a plain list of names, best match first. Drop repeats (case-insensitive). For names only, stop here
   and give the first `limit` names.
2. **Logo, domain and size, one call per name**, the first `limit` names first (in parallel), then the extra names
   one at a time only while fewer than `limit` suggestions have a domain and logo. `crustdata_company_search_db_v2`
   with `filters: {field: "basic_info.name", type: "=", value: <name>}`, `sorts: [{field: "headcount.total",
   order: "desc"}]`, `limit: 1`, `fields: ["basic_info.name", "basic_info.primary_domain",
   "basic_info.logo_permalink", "basic_info.employee_count_range", "headcount.total",
   "taxonomy.professional_network_industry", "locations.country"]`, `user_query` (one row, `<row rate>`). Skip the
   call if `spent + <row rate>` would pass `maxCredits`, and set `stopped: "budget"`.
3. **Keep** a row only with both `primary_domain` and `logo_permalink`, so the dropdown never shows a blank logo.
   Drop repeats by domain. Keep the autocomplete order. At most `limit` suggestions.

Each suggestion: `name`, `domain` (`primary_domain`), `logo` (`logo_permalink`), `size` (`employee_count_range`),
`headcount` (`headcount.total`), `industry`, `country`.

## 2 · Show it

Save `result.json` in this shape, then run render.py:

```json
{"query": "pay", "suggestions": [{"name": "", "domain": "", "logo": "", "size": "", "headcount": 0,
   "industry": "", "country": ""}],
 "names": [""], "spent": 0, "fetched": 0, "complete": true, "stopped": null}
```

`names` is the first `limit` free names, `fetched` the number of suggestions.

```bash
python3 scripts/render.py result.json company-autocomplete.png
```

- The image is the input with the typed text and the dropdown underneath. Without Chrome, Chromium or Playwright it
  writes the HTML; then list the suggestions.
- List the suggestions: name, domain, headcount.
- When the user is building this, give both snippets and the two API calls (below).
- End with one line: `Used N credits.`, N being `spent` (the sum of `credits.spent_this_call`).

## The snippets for the user's app

- `snippets/suggest.mjs` (backend, Node 18+): `POST https://api.crustdata.com/company/search/autocomplete`
  `{ field: "basic_info.name", query, limit }`, then `POST https://api.crustdata.com/company/search` per name.
  Headers `Authorization: Bearer $CRUSTDATA_API_KEY`, `x-api-version: 2025-11-01`. Caches by lowercase query,
  2 s timeout, returns `[]` on any error so the field still works as plain text.
- `snippets/CompanyAutocomplete.tsx` (frontend): calls the user's own `/api/companies?q=` route (never the
  Crustdata API from the browser, which would expose the key), 250 ms debounce, aborts stale requests,
  arrow keys, Enter and Escape, logo + name + domain per row.

## Errors and limits

- **403 naming a gated field**: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't ask for it again this session.
- **No access (403)** on company search itself: return the free `names` without logos, `stopped:
  "no_access: crustdata_company_search_db_v2"`, and say in one line: "Company search isn't on your plan, so
  suggestions come without logos and domains. Ask your Crustdata contact to enable it." A 403 on the autocomplete
  itself: stop, say so.
- **Out of credits (402)**: stop, `stopped: "out_of_credits"`. Return the free names and what was spent.
- **429**: wait, retry once. **5xx**: retry once, then leave that suggestion out and say so.
- **Nothing matches**: an empty list. Never invent a company or a logo.
