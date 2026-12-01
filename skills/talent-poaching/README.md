# Talent Poaching

Name a company and a team, and get its people ranked by tenure signals, each with a plain reason. Powered by [Crustdata](https://crustdata.com)'s real-time people and company data.

## What it does

- **Finds the team**: everyone in the function you name at the company, optionally in one city, with freelancers, agency contractors and interns removed.
- **Counts before it spends**: tells you how many people there are and what reading them will use, then asks how many to read. It never goes past your budget.
- **Reads the tenure signals**: 2 to 4 years at the company, the same title for years, a lead of their team or office who left recently, and a shrinking company.
- **Gives a reason for each person**, in plain words, and a score out of 100 that shows how it was built.
- **Shows it**: a ranked list image with faces and years in the same role, plus the full list with reasons as a table. Layoff news, if any, comes as headlines to read.

## Example

**Input:**
> "Who should we try to hire away from Klarna's engineering team? Rank them by tenure signals."

**Output (excerpt):**

| | |
|---|---|
| Team | 913 people in engineering at Klarna, 300 read, 269 ranked |
| Company signals | Headcount down 2% in 12 months, 34 engineering leads left in 12 months |
| Top of the list | Engineers with 3.1 to 3.2 years at Klarna in the same role, in Sweden, Germany, Italy and Spain, each checked on their public profile |
| Credits used | 11.08 |

## How it works

1. **Finds the company** and counts its people in the function, then asks how many to read.
2. **Reads their careers** and looks up the leads in that function who left in the last 12 months.
3. **Ranks everyone** by time at the company, time in the same title, leads who left and the company's headcount trend, with a reason line for each.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Who should we try to hire away from Klarna's engineering team? Rank them by tenure signals."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Who should we try to hire away from Klarna's engineering team? Rank them by tenure signals."

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Crustdata tools used

Typed tools on the Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode).

| Tool | What it does |
|------|-------------|
| `crustdata_company_search_db_v2` | Finds the company and its headcount trend |
| `crustdata_people_search_db_v2` | Counts and reads the team, and finds the leads who left |
| `crustdata_web_search_v2` | One search for layoff news |

## Related skills

- **executive-search**: leaders who already did the job you are hiring for
- **talent-flow**: where a company hires from and where its people go

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover the full request, a company that cannot be found, a budget smaller than the team, and an account without people search.

See [SKILL.md](./SKILL.md) for the full method.
