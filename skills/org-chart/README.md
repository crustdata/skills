# Org Chart

Name a company and a team, get its leadership by level: the most senior leader, the VPs and the directors, with faces. Powered by [Crustdata](https://crustdata.com)'s real-time people data.

## What it does

- **Finds the team**: everyone at manager level or above in the function you name (Sales, Engineering, Marketing, Product, Finance), from verified profiles.
- **Counts before it spends**: tells you how many people it will pull and what that will use, then asks for your budget. It never goes past it.
- **Groups by level**: ranks people by title (most senior, VPs, directors, managers) and removes assistants, advisers and individual contributors with "manager" in their title. Reporting lines are not public, so any grouping under a VP is inferred from region and segment in the titles.
- **Shows it**: an org chart with names, titles and photos, plus the list with profile links.

## Example

**Input:**
> "Build the org chart of Vanta's sales team, top leader down to directors."

**Output (excerpt):**

| | |
|---|---|
| Team | 419 people in Sales, 150 managers or above |
| Top | Kelly Bray, SVP Global Sales |
| VPs | Eric Martin (Sales), Julie Martin (Americas), Chris Sander (EMEA), Bill Fitzgerald (Channel and Alliances) |
| Directors | 8 |
| Managers | 39 |
| Credits used | 4.62 |

![Org chart](examples/vanta-sales.png)

Every leader on the chart was checked on the web (VantaCon 2026 speakers, press, profiles). Vanta's CRO left in November 2026, so the SVP of Global Sales is the most senior sales leader.

## How it works

1. **Counts the team** and the managers in it, and asks for your budget.
2. **Pulls the leaders** with photos and current titles, stopping at your budget.
3. **Groups and draws the leaders** by level.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Build the org chart of Vanta's sales team, top leader down to directors."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Build the org chart of Vanta's sales team, top leader down to directors."

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`. The skills use its tools mode.

## Crustdata tools used

Every tool is a typed call on the Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode), with arguments inside `params`.

| Tool | What it does |
|------|-------------|
| `crustdata_company_identify_v2` | Turns the domain into the company |
| `crustdata_autocomplete_person_v2` | Finds the exact function name |
| `crustdata_people_search_db_v2` | Counts the team, then pulls its leaders |
| `crustdata_web_search_v2` | Checks the top leader and VPs before the chart is shared |

## Related skills

- **target-accounts**: find the accounts worth mapping
- **champion-tracking**: see which past champions just joined an account

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover a full sales org, a company too small to have the function, a budget smaller than the pull, and an account with no credits left.

See [SKILL.md](./SKILL.md) for the full method.
