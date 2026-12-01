# Team Health

Check any startup's team in one go, powered by [Crustdata](https://crustdata.com)'s company and people data: is it growing or shrinking, who is leaving, and is the leadership staying.

![Retool's team health](examples/retool.png)

## What it does

- **Input:** one company. For example "retool.com".
- **Output:** a team-health dashboard and the numbers behind it:
  - headcount over the last 12 months
  - people who joined vs left, for each team (engineering, sales, marketing and more)
  - directors, VPs and C-level who left, counted by level, with web-checked names only
  - average tenure and open roles
  - one plain verdict line, where every claim is a number
- **Budget first:** it shows the cost before it spends anything, and stops at the limit you set.

## Example

**Input:**
> "Check Retool's team health over the last 12 months"

**Output:**

| | Result |
|---|---|
| Profiles on record | 455 to 407 in 12 months (down 10.5%) |
| Left vs joined | 176 left, about 95 joined (internal moves removed) |
| Senior departures in our data | 32 directors and above: 6 C-level, 6 VPs, 19 directors; the CFO's move to Peregrine is confirmed |
| Hardest hit | Sales (52 left, 21 joined), engineering (47 left, 26 joined) |
| Checked on the web | Revelio Labs also has Retool down about 12%; the CFO's move confirmed by Peregrine |
| Average tenure | 2.5 years; 56% have been there 2+ years |
| Open roles | 16 posted in the last 60 days |
| Credits used | 8.1 |

## How it works

1. Finds the company and tells you the cost before spending anything.
2. Pulls its headcount history and counts verified people who joined and left in each team, using Crustdata's company and people data. Promotions are not counted as new hires.
3. Lists the senior people who left, measures tenure and open roles, and writes a one-line verdict backed by the numbers.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Check Retool's team health over the last 12 months"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Check Retool's team health over the last 12 months"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`. The skills use its tools mode.

## Evals

See [evals/evals.json](evals/evals.json).
