# Funding Signals

Find the companies in your market that just raised money, with the amount, the lead investor, their size and the one or two people most likely to buy from you. Powered by [Crustdata](https://crustdata.com)'s real-time company and people data.

## What it does

- **Finds fresh rounds**: by sector, region, stage and time window, biggest rounds first.
- **Counts before it spends**: tells you how many rounds match and what each step uses, then asks how many companies you want and your budget. It never goes past that budget.
- **Checks every amount**: rounds that can't be right (a $1B Series A at a 12-person company, a round bigger than the company's total raised) are removed and named. Amounts can be checked against the round history before they are shown.
- **Names the lead investor**: when you ask for it.
- **Finds the buyers**: one or two people per company by title (CTO, VP Engineering, Head of Sales), and work emails only for the people you pick.
- **Shows it**: a funding board with logos, amounts, lead investors and buyer faces, plus the full list as a table.

## Example

**Input:**
> "Which US AI startups at seed to Series B raised in the last 30 days? Show the biggest with amount, lead investor and headcount, and the CTO at each."

**Output (excerpt):**

| | |
|---|---|
| Matches | 60 rounds in the last 30 days |
| Removed | 4 implausible rounds, e.g. a $1B Series A at a 12-person company |
| #1 | Model ML: $250M Series B, 17 Nov, led by General Atlantic and QED Investors, 263 people |
| #2 | Traversal: $120M Series B, 3 Nov, led by Khosla Ventures, Kleiner Perkins and Redpoint, 106 people |
| #3 | Rox: $100M Series B, 11 Nov, led by General Catalyst and March Capital, 181 people |
| Amount check | 8 of 8 amounts matched the round history and press reports |
| Buyers | The CTO or Head of Engineering at all 8 |
| Credits used | 19.2 (companies 0.93, lead investors 18, buyers 0.27) |

## How it works

1. **Counts the rounds** that match your market and asks how many companies you want and the most you want to use.
2. **Pulls the biggest rounds** and removes any amount that fails the sanity check.
3. **Adds lead investors and buyers** in separate steps you confirm, and work emails only for the people you pick.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Which US AI startups at seed to Series B raised in the last 30 days? Show the biggest 10 with amount, lead investor and headcount, max 2 credits."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Which US AI startups at seed to Series B raised in the last 30 days? Show the biggest 10 with amount, lead investor and headcount, max 2 credits."

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Crustdata tools used

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Every call puts its arguments inside `params`.

| Tool | What it does |
|------|-------------|
| `crustdata_autocomplete_company_v2` | Finds the exact category and industry values |
| `crustdata_company_search_db_v2` | Counts and pulls the companies that raised in the window |
| `crustdata_company_enrich_v2` | Round history: lead investors and a second record of the amount |
| `crustdata_people_search_db_v2` | One or two likely buyers per company |
| `crustdata_account_endpoints_v2` | Checks contact enrichment is on your plan (free) |
| `crustdata_batch_person_contact_enrich` / `crustdata_people_contact_enrich` | Work emails for the buyers you pick (batch first) |

## Related skills

- **hiring-signals**: companies hiring for the roles that use your product
- **target-accounts**: every company in your ICP ranked by growth

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover the full run, a window with no rounds, a budget smaller than the pull, implausible amounts, and an account without contact data.

See [SKILL.md](./SKILL.md) for the full method.
