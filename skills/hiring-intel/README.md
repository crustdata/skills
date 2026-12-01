# Hiring Intel

Name a role and a city, and see which companies are hiring for it right now, what their posts say they pay and how long the jobs have been open. Powered by [Crustdata](https://crustdata.com)'s real-time job data.

## What it does

- **Counts the open jobs for free**: how many posts are up for the role in the city, and how many companies are hiring.
- **Ranks the companies hiring most**, with the same job listed on two sites counted once.
- **Reads the pay in the posts**: the salary ranges companies list, per company and overall. Companies that list no pay are shown as such, never guessed.
- **Shows how long jobs stay open**: days since each post went up, per company and overall.
- **Shows it**: a ranked bar chart with logos, a pay range strip per company and the totals.

## Example

**Input:**
> "Who's hiring Product Managers in New York right now? Show me the pay ranges in the posts."

**Output (excerpt):**

| | |
|---|---|
| Open posts | 1,370 at 410 companies |
| Hiring most | JPMorganChase 41 roles, Google 39, Amazon Lab126 34, Stripe 19, AWS 16 |
| Pay in the posts | Median $181k to $240k; Google $192k to $278k, Stripe $214k to $322k, JPMorganChase lists none |
| Time open | Median 38 days; Google 17 days, Bloomberg 73 days |
| Credits used | 7.35 (the count was free) |

## How it works

1. **Counts the posts** for the role in the city and groups them by company, for free.
2. **Reads the posts** of the companies hiring most, stopping at your budget.
3. **Pulls out the pay and the time open** from each post and puts it in one chart.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Who's hiring Product Managers in New York right now? Show the pay ranges in the posts."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Who's hiring Product Managers in New York right now? Show the pay ranges in the posts."

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Crustdata tools used

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Every call puts its arguments inside `params`.

| Tool | What it does |
|------|-------------|
| `crustdata_job_search` | Counts the posts by company (free), then reads the top companies' posts |
| `crustdata_company_search_db_v2` | Logos for the chart |

## Related skills

- **talent-map**: where people in a role work today in a city
- **talent-poaching**: who at a company is most likely to move now

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover the full request, a role with no open posts, a budget smaller than the read, and an account without job search.

See [SKILL.md](./SKILL.md) for the full method.
