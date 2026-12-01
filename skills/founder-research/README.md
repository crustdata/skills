# Founder Research

See who founded a startup, what they built before, what they sold, where they studied and who backed them, powered by [Crustdata](https://crustdata.com)'s company and people data.

![Who founded Sierra](examples/sierra-founders.png)

## What it does

- **Input:** one company website. For example `sierra.ai`.
- **Output:** a team card, plus the data behind it:
  - every founder with years of experience and past companies as a timeline
  - companies they founded before and how each ended (acquired, IPO), with the buyer
  - schools and degrees
  - the company's investors, total raised and last round
- **Clean data:** only verified founder profiles count, and people who only mention a founder in their title (assistants, founding engineers) are left out.
- **Budget first:** it counts the founder profiles before it spends anything, and asks before the paid acquirer lookup.

## Example

**Input:**
> "Who founded sierra.ai? Show their careers, schools, and any companies they sold"

**Output:**

| | Result |
|---|---|
| Founders | Bret Taylor, Clay Bavor |
| Bret Taylor | 23 years; co-founded FriendFeed (acquired by Facebook, 2009) and Quip (acquired by Salesforce, 2016); Stanford |
| Clay Bavor | 21 years; Google VP Labs; Princeton |
| Backed by | Benchmark, Sequoia, Greenoaks, Lightspeed and 8 more |
| Last round | Series F, $1.75B, Nov 2026 |
| Credits used | 4.27 |

## How it works

1. Finds the company by its website and counts verified profiles with a founder title there, and asks before going further.
2. Reads each founder's career and schools, and works out which earlier companies they founded.
3. Checks how those companies ended and who backs the company today, then draws one column per founder with their key past companies.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Who founded sierra.ai? Show their careers, schools, and any companies they sold"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Who founded sierra.ai? Show their careers, schools, and any companies they sold"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`. The skills use its tools mode.

## Evals

See [evals/evals.json](evals/evals.json).
