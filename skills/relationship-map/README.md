# Relationship Map

Name an account and see who on its leadership team worked together before, where each leader came from, and which of their ex-colleagues work at your customers. Powered by [Crustdata](https://crustdata.com)'s real-time people data.

## What it does

- **Counts before it spends**: tells you how many leaders it will map and what that uses, then asks for your budget. It never goes past it.
- **Finds the alliances**: two leaders at the same company at the same time, with how long they overlapped. Ties at companies over 50,000 people are left off, and investor or advisor roles never count.
- **Shows where everyone came from**: each leader's last company, and the companies that feed the team.
- **Finds your way in**: give it your customer domains and it lists people there who worked with a leader.
- **Draws it**: leaders as photos, one line per pair who worked together, labelled with the company (and the years when public sources date them).

## Example

**Input:**
> "Map who knows who at Anthropic: which execs worked together before, and where did each come from?"

**Output (excerpt):**

| | |
|---|---|
| Leaders mapped | 30 C-level and VP |
| Stripe alliance | Rahul Patil (CTO), Sasha de Marigny (Chief Brand and Communications Officer), Hannah Pritchett (Chief People Officer) |
| Meta tie | Ami Vora (CPO) and Hannah Pritchett both worked at Facebook |
| Came from | Krishna Rao (CFO) from Fanatics, Paul Smith (CCO) from ServiceNow, Ami Vora (CPO) from Faire, Sasha de Marigny from Thrive Capital, Hannah Pritchett from Binti |
| Credits used | 1.83 |

![Who knows who at Anthropic](examples/anthropic-relationship-map.png)

## How it works

1. **Counts the leadership team** and asks for your budget.
2. **Reads every leader's work history** and pairs the ones who overlapped at the same company.
3. **Draws the map** and, if you asked, checks your customers for their ex-colleagues.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Map who knows who at Anthropic: which execs worked together before, and where did each come from?"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Map who knows who at Anthropic: which execs worked together before, and where did each come from?"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`. The skills use its tools mode.

## Crustdata tools used

Every tool is a typed call on the Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode), with arguments inside `params`.

| Tool | What it does |
|------|-------------|
| `crustdata_company_identify_v2` | Turns the account and your customers into companies |
| `crustdata_people_search_db_v2` | Counts and pulls the leaders with their work history, and finds ex-colleagues at your customers |

## Related skills

- **warm-intros**: which of your teammates worked with these leaders
- **account-signals**: what changed at the account this month

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover a large account, a customer check, an account with no shared history, a budget smaller than the team, and data that is not on your plan.

See [SKILL.md](./SKILL.md) for the full method.
