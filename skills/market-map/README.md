# Market Map

Map any sector in minutes, powered by [Crustdata](https://crustdata.com)'s company data: the players grouped into sub-categories, with how big they are, how much they raised and how fast they grow.

![The AI coding tools market](examples/ai-coding-tools.png)

## What it does

- **Input:** a sector in plain words. For example "AI coding tools".
- **Output:** a market-map image and the numbers behind it:
  - 4 to 6 sub-categories, each with its biggest companies as logos
  - logo size hints at headcount; under each name: total raised
  - headcount growth over 12 months in the report
  - every funding figure checked on the web, with sources and corrections noted
- **Budget first:** it shows the groups and the cost before it spends anything, and stops at the limit you set.

## Example

**Input:**
> "Map the AI coding tools market"

**Output:**

| | Result |
|---|---|
| Map | 19 companies in 4 groups: coding agents and editors, app builders, code review and testing, code context |
| Biggest | Lovable 1,189 people ($930M+), Replit 738 ($850M+), Cognition 642 ($3B+), CodeRabbit 329 ($219M) |
| Fastest growing | Emergent +193%, CodeRabbit +184%, Replit and Cognition +129% |
| Removed | Cursor (bought by SpaceX) and 5 other acquired companies, plus 20 adjacent or off-sector candidates |
| Funding checked on the web | All 19; 7 differed from the data and show the web figure |
| Credits used | 23.3 (4.3 for the map, 19 for the funding check) |

## How it works

1. Splits the sector into sub-categories and names the companies everyone expects in each, then shows you the plan and the cost.
2. Finds the companies in each group with Crustdata's company search, ranked by what they do, and keeps funded companies of 10+ people.
3. Removes acquired and off-sector companies, checks every funding figure on the web, and draws the map.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Map the AI coding tools market"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Map the AI coding tools market"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`. The skills use its tools mode.

## Evals

See [evals/evals.json](evals/evals.json).
