# Company Autocomplete

Turn the free-text company field in your app into a real company picker, powered by [Crustdata](https://crustdata.com)'s company data: as the user types, matching companies appear with their logo and website.

![Company autocomplete, with real logos](examples/pay.png)

## What it does

- **Input:** what the user typed, for example "pay".
- **Output:** up to 5 companies, best match first, each with name, logo, domain and headcount.
- **For your app:**
  - [`snippets/suggest.mjs`](snippets/suggest.mjs), a Node backend helper that makes the two API calls, caches by query and times out safely
  - [`snippets/CompanyAutocomplete.tsx`](snippets/CompanyAutocomplete.tsx), a small React combobox with debounce, keyboard navigation and logos
- **Cheap per query:** company names are free; logos and domains are looked up only for the rows shown.

## Example

**Input:**
> "Show me what a company autocomplete returns when someone types pay"

**Output:**

| Suggestion | Domain |
|---|---|
| Paytm | paytm.com |
| PayPal | paypal.com |
| PayU | payu.in |
| Payoneer | payoneer.com |
| Paychex | paychex.com |

Credits used: 0.15.

## How it works

1. Matches the typed text against company names with Crustdata's free company-name autocomplete.
2. Looks up each name's logo, website and size with company search, biggest company of that name first.
3. Drops names with no website or logo and removes duplicates, so every row in the dropdown is a real company.

## Use it in your app

1. Copy [`snippets/suggest.mjs`](snippets/suggest.mjs) to your backend, set `CRUSTDATA_API_KEY`, and expose it as a route:

   ```js
   app.get('/api/companies', async (req, res) => res.json(await suggest(req.query.q)));
   ```

2. Copy [`snippets/CompanyAutocomplete.tsx`](snippets/CompanyAutocomplete.tsx) into your frontend:

   ```tsx
   <CompanyAutocomplete onSelect={(c) => setCompany(c)} />
   ```

The API key stays on your server; the browser only talks to your own route.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Add company autocomplete to my React signup form, with logos and domains"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Add company autocomplete to my React signup form, with logos and domains"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp` (tools mode).

## Evals

See [evals/evals.json](evals/evals.json).
