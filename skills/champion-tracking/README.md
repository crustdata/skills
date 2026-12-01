# Champion Tracking

Give it your past champions, or a company whose alumni you follow, and see who changed jobs, where they went, and whether the new company fits your ICP. Powered by [Crustdata](https://crustdata.com)'s real-time people data.

## What it does

- **Two ways in**: a list of profile URLs (past champions, customer contacts, users), or a company domain to track its alumni.
- **Counts before it spends**: tells you how many people it will check and what that will use, then asks for your budget. It never goes past it.
- **Finds real moves**: new jobs that started in your window, at another company. Internal promotions, board seats, advisory roles and communities are removed.
- **Grades the new company**: headcount, 6-month growth and funding against your ICP, as strong fit, fit, or outside with the reason.
- **Shows it**: the moves into companies that fit, with faces and logos, plus the full list.

## Example

**Input:**
> "Who left Salesforce in the last 6 months for a VP or C-level role at a company with 100 to 5,000 people?"

**Output (excerpt):**

| | |
|---|---|
| Matches | 124 people; 17 senior go-to-market moves into companies that fit |
| Teri H. | EVP Sales and Solutions at Salesforce, now Chief Revenue Officer at Iterable (883 people) |
| Lynn K. | VP of Sales, SMB at Salesforce, now SVP Inside Sales at MNTN (924 people, +12%) |
| Simon M. | SVP Customer Success EMEA at Salesforce, now Chief Customer Officer at LumApps (907 people) |
| Adam L. | RVP UK Tableau Commercial at Salesforce, now VP EMEA Commercial at ThoughtSpot (1,796 people) |
| Credits used | 4.56 for the search; each move above was also checked on the web |

![Champion tracking](examples/salesforce-6-months.png)

## How it works

1. **Counts the people** to check and asks for your budget.
2. **Finds the job changes** in your window and removes anything that is not a real move.
3. **Grades each new company** against your ICP and draws the cards.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Who left Salesforce in the last 6 months for a VP or C-level role somewhere else?"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Who left Salesforce in the last 6 months for a VP or C-level role somewhere else?"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Crustdata tools used

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Every call puts its arguments inside `params`.

| Tool | What it does |
|------|-------------|
| `crustdata_company_identify_v2` | Turns the domain into the company |
| `crustdata_people_search_db_v2` | Counts and pulls alumni who started a new job |
| `crustdata_people_enrich_v2` | Checks each champion on your list |
| `crustdata_company_search_db_v2` | Size, growth and funding of the new companies |

## Related skills

- **target-accounts**: find more companies like the ones they moved to

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover company alumni, a pasted champion list, a company with no recent movers, a budget smaller than the list, and data that is not on your plan.

See [SKILL.md](./SKILL.md) for the full method.
