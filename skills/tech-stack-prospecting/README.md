# Tech Stack Prospecting

Name a tool and your ideal customer, and get the companies that use it, powered by [Crustdata](https://crustdata.com)'s company and technographics data: how many there are by size, and which ones are growing fastest.

![US companies using Snowflake](examples/snowflake-us.png)

## What it does

- **Input:** a technology and an ideal customer. For example "US companies with 200 to 5,000 employees that use Snowflake".
- **Output:** an image and the list behind it:
  - the image: the fastest growing ones as a logo list with their 12-month team growth
  - the report: how many companies use the tool, split by company size, and how many grew their team 20% or more
  - the full list with domain, industry, headcount, growth, last round and headquarters
- **Numbers you can trust:** the tool's own partners and rows whose growth looks like a data error are set aside, with the reason.
- **Budget first:** it counts before it spends, tells you the cost, and stops at the limit you set.

## Example

**Input:**
> "Find US companies with 200 to 5,000 employees that use Snowflake, fastest growing first"

**Output:**

| | Result |
|---|---|
| Companies | 5,983 |
| By size | 2,290 with 200 to 500 people, 1,457 with 500 to 1k, 2,236 with 1k to 5k |
| Grew 20%+ in a year | 721 |
| Fastest growing | Blitzy +290%, TENEX.AI +245%, Serval +236%, Profound +222%, Reflection +211% |
| Set aside | 17 rows with growth that looked like data errors, 1 Snowflake partner |
| Credits used | 2.55 |

## How it works

1. Finds the tool's exact name, counts every company that uses it and fits your profile, split by size, and asks before going further.
2. Pulls the fastest growing companies up to your limit, sets aside partners, and checks each growth number against real people.
3. Draws the fastest growers as a logo list.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Find US companies with 200 to 5,000 employees that use Snowflake, fastest growing first"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Find US companies with 200 to 5,000 employees that use Snowflake, fastest growing first"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp` (tools mode).

## Evals

See [evals/evals.json](evals/evals.json).
