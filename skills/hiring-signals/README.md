# Hiring Signals

Find the companies hiring the people who would use your product, ranked by how many roles they have open and how recently they posted, with the hiring manager at each. Powered by [Crustdata](https://crustdata.com)'s real-time company, job and people data.

## What it does

- **Turns what you sell into the roles your buyer hires**: a data warehouse means data engineers and analytics engineers, a sales engagement tool means SDRs.
- **Counts before it spends**: tells you how many job posts and companies match your ICP, for free, then asks how many accounts you want and your budget. It never goes past that budget.
- **Keeps real buyers only**: removes job boards, staffing agencies, contract reposts and jobs a company hosts for its customers, and counts a role posted in 50 cities once.
- **Ranks the accounts**: by distinct open roles, then total posts, then the newest post date.
- **Finds the hiring manager**: the most senior leader of the hiring team at each account (Head of Data, Director of Analytics, VP Engineering).
- **Shows it**: an account board with logos, open-role counts, newest post dates and manager faces, plus the full list as a table.

## Example

**Input:**
> "We sell a data warehouse. Find funded US software companies hiring data engineers or analytics engineers in the last 30 days, max 3 credits."

**Output (excerpt):**

| | |
|---|---|
| Matches | 75 posts at 36 funded US companies (100 to 2,000 people), last 30 days |
| Removed | 2 job boards (Ladders, BioSpace) and 1 company whose posts were jobs it hosts for its customers (Eightfold AI) |
| #1 | EvenUp: 2 open roles (Analytics Engineer, Finance and Senior Analytics Engineer), Head of Analytics |
| #2 | ACV Auctions: analytics engineer role posted 4 times, newest 24 Nov, Director of Analytics |
| #3 | Mux: Senior Data Engineer posted 4 times, Director of Data & Analytics Engineering |
| Hiring managers | Found at 11 of 12 accounts |
| Credits used | 2.13 (accounts 1.44, managers 0.69) |

## How it works

1. **Counts the job posts** for your buyer's roles across your ICP, for free, and asks how many accounts you want and the most you want to use.
2. **Ranks the accounts** after removing job boards and agencies, and reads each one's newest post.
3. **Finds the hiring manager** at each account, in a step you confirm.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "We sell a data warehouse. Find funded US software companies hiring data engineers or analytics engineers in the last 30 days, max 3 credits."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "We sell a data warehouse. Find funded US software companies hiring data engineers or analytics engineers in the last 30 days, max 3 credits."

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Crustdata tools used

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Every call puts its arguments inside `params`.

| Tool | What it does |
|------|-------------|
| `crustdata_job_search` | Counts job posts per company and per title (free), reads each account's newest post |
| `crustdata_company_search_db_v2` | Company profile: logo, size, stage, and whether it is a job board or agency |
| `crustdata_people_search_db_v2` | The hiring manager at each account |

## Related skills

- **target-accounts**: every company in your ICP ranked by growth, not only the ones hiring
- **contact-finder**: work emails for the hiring managers you pick

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover the full run, a search with no posts, a budget smaller than the pull, and an account without people search.

See [SKILL.md](./SKILL.md) for the full method.
