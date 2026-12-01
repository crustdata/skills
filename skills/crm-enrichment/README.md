# CRM Enrichment

Fill in industry, company size, funding, headquarters, job title and seniority for every domain and contact in your CRM, powered by [Crustdata](https://crustdata.com)'s company and people data.

![Ten CRM rows, filled in](examples/ten-saas-accounts.png)

## What it does

- **Input:** a CSV or list of company domains, with a contact name or LinkedIn URL per row if you have one.
- **Output:** the same rows, filled in:
  - company: industry, size range, total funding and last round, headquarters
  - contact: current title and seniority
- **Coverage report:** a bar per field and a list of every gap, so you know what is still missing.
- **Honest gaps:** a contact who no longer works at the company stays empty and is flagged, never guessed.
- **Budget first:** it tells you the cost before it starts and stops at the limit you set.

## Example

**Input:**
> "Here's a CSV of our accounts with a contact per row. Fill in industry, headcount, funding, HQ, title and seniority."

**Output (10 rows, every field filled):**

| Field | Filled |
|---|---|
| Industry | 10 of 10 |
| Size | 10 of 10 |
| Funding | 10 of 10 |
| HQ | 10 of 10 |
| Title | 10 of 10 |
| Seniority | 10 of 10 |

| Before | After |
|---|---|
| figma.com, Dylan Field | Figma · Design Services · 1,001-5,000 employees · San Francisco · CEO & Co-founder |
| vercel.com, Guillermo Rauch | Vercel · Software Development · 501-1,000 employees · $863M raised, Series F · San Francisco · CEO |
| attio.com, Nicolas Sharp | Attio · Software Development · 51-200 employees · $116M raised, Series B · London · Co-founder & CEO |

## How it works

1. Matches each domain to the company that owns it, biggest first, using Crustdata's company search.
2. Finds each contact by name at that company as their current employer, using Crustdata's people search.
3. Counts what was filled per field and draws the before and after table.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Here's a CSV of our accounts with a contact per row. Fill in industry, headcount, funding, HQ, title and seniority."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Here's a CSV of our accounts with a contact per row. Fill in industry, headcount, funding, HQ, title and seniority."

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp` (tools mode).

## Evals

See [evals/evals.json](evals/evals.json).
