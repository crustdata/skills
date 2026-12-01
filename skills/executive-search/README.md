# Executive Search

Give it a leadership brief, get back a ranked slate of people who already did that job, with the growth they ran as proof. Powered by [Crustdata](https://crustdata.com)'s real-time people and company data.

## What it does

- **Reads a brief**: the role, the kind of company, its funding stage, the region and the growth the hire must have done before ("scaled a team from 30 to 150").
- **Counts before it spends**: tells you how many people held the role and what the search will use, then asks for your budget. It never goes past that budget.
- **Finds people who did it before**: verified leaders who held the role at a similar company, with interim, advisory and board roles removed.
- **Proves it with numbers**: for each person, the company's headcount when they joined and when they left, the funding stage at both ends (checked on the web), how long they stayed, and their current role.
- **Shows it**: a slate image with faces and the company's size when they joined and left, plus the full slate as a table.

## Example

**Input:**
> "Run an executive search: VP Engineering for a Series B fintech in Europe, someone who has scaled a team from 30 to 150."

**Output (excerpt):**

| | |
|---|---|
| Matches | 1,367 people in Europe held a VP or Head of Engineering title at a fintech |
| Checked | 150 careers read, 20 company headcount histories checked, 23 people ranked |
| #1 | Head of Engineering at RemotePass since 2022: the company grew from 30 to 134 people, Seed stage to Series B, score 95 |
| #2 | VP of Engineering at Djamo since 2022: 77 to 327 people, Seed stage to Series B, score 92 |
| #3 | Head of Engineering at Pomelo 2021 to 2023: 15 to 324 people, score 80 |
| Credits used | 60.64 (slate 48.64, stage checks 12) |

## How it works

1. **Counts the people** who held the role at a similar company and asks the most you want to use.
2. **Reads their careers** and the headcount history of the best-fitting companies, stopping at your budget.
3. **Ranks by evidence**: growth during their time there, how close it is to your brief, the funding stage, and tenure.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Run an executive search: VP Engineering for a Series B fintech in Europe who has scaled a team from 30 to 150. Max 50 credits."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Run an executive search: VP Engineering for a Series B fintech in Europe who has scaled a team from 30 to 150. Max 50 credits."

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Crustdata tools used

Typed tools on the Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode).

| Tool | What it does |
|------|-------------|
| `crustdata_people_search_db_v2` | Counts the people who held the role, then reads their careers |
| `crustdata_company_search_db_v2` | A cheap size check on every employer found |
| `crustdata_company_enrich_v2` | Headcount history and funding rounds for the best-fitting companies |
| `crustdata_web_search_v2` | Checks the funding stages before they are shown |

## Related skills

- **candidate-shortlist**: a ranked shortlist for individual contributor roles
- **talent-poaching**: who at a given company is most likely to move now

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover the full brief, a brief with no matches, a budget smaller than the plan, and an account without company history.

See [SKILL.md](./SKILL.md) for the full method.
