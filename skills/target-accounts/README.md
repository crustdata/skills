# Target Accounts

Describe your ideal customer, get every company that fits, ranked by how fast it is growing. Powered by [Crustdata](https://crustdata.com)'s real-time company data.

## What it does

- **Reads your ICP**: industry or category, headcount band, country, funding stage and minimum growth.
- **Counts before it spends**: tells you how many companies match and what the pull will use, then asks how many you want and your budget. It never goes past that budget.
- **Ranks the accounts**: by 6-month headcount growth, with headcount, last round and date, total raised, investors and open roles for each. Acquired companies are removed.
- **Shows it**: the fastest growers as a ranked list with logos and a growth bar, plus the full list as a table.

## Example

**Input:**
> "Find Series A and B devtools companies in the US whose headcount grew more than 20% in 6 months."

**Output (excerpt):**

| | |
|---|---|
| Matches | 47 US companies in developer tools, APIs or platforms, Series A or B, 20 to 1,000 people |
| #1 | Blitzy: 242 people, +124% in 6 months, Series A, 42 open roles |
| #2 | Parallel Web Systems: 145 people, +93%, Series B, 27 open roles |
| #3 | E2B: 55 people, +77%, Series A, 11 open roles |
| Left out | River AI, TerraFirma and Arena: tagged as developer companies but not developer tools |
| Credits used | 1.44 |

Every company shown has its last round sourced on the web; the links are in the example JSON `notes`.

![Target accounts chart](examples/devtools-us-series-a-b.png)

## How it works

1. **Counts the matches** for your ICP and asks how many accounts you want and the most you want to use.
2. **Pulls the accounts**, fastest growing first, and stops at your budget.
3. **Adds open roles** from recent job postings and draws the chart.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Find Series A and B devtools companies in the US whose headcount grew more than 20% in 6 months."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Find Series A and B devtools companies in the US whose headcount grew more than 20% in 6 months."

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Crustdata tools used

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Every call puts its arguments inside `params`.

| Tool | What it does |
|------|-------------|
| `crustdata_autocomplete_company_v2` | Finds the exact category, industry and round values |
| `crustdata_company_search_db_v2` | Counts the matches, then pulls the accounts |
| `crustdata_job_search` | Counts each account's recent job postings |

## Related skills

- **champion-tracking**: past champions who moved to new companies

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover the full ICP, an ICP with no matches, a budget smaller than the list, and data that is not on your plan.

See [SKILL.md](./SKILL.md) for the full method.
