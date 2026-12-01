# Talent Flow

See who a company hired and lost in the last six months, where they came from and where they went, powered by [Crustdata](https://crustdata.com)'s people data.

![Notion's talent flow](examples/notion-talent-flow.png)

## What it does

- **Input:** one company website. For example `notion.com`.
- **Output:** a talent-flow chart, plus the numbers behind it:
  - how many people joined and left in the last six full months
  - the companies new hires came from
  - the companies leavers went to
- **Clean numbers:** interns, internal moves and fake profiles are removed, and people who left without updating their old job are counted.
- **Budget first:** it counts the profiles before it spends anything, tells you the cost, and stops at the limit you set.

## Example

**Input:**
> "Show me Notion's talent flow"

**Output:**

| | Result |
|---|---|
| Window | May to October 2026 |
| Joined | 408 |
| Left | 363 |
| Top sources | Salesforce 9, LinkedIn 6 |
| Top destinations | Anthropic 9, OpenAI 7 |
| Credits used | 59 |

## How it works

1. Finds the company and counts everyone who joined or left in the window, using Crustdata's company and people search, and asks before going further.
2. Reads each profile's job history to find the previous and next employer, verified profiles only.
3. Draws the top five sources and destinations as a flow chart.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Show me Notion's talent flow"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Show me Notion's talent flow"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Evals

See [evals/evals.json](evals/evals.json).
