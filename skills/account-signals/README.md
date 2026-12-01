# Account Signals

Give it your target accounts and see what changed at each one this month that makes now the time to reach out, who to contact, and the first line to send. Powered by [Crustdata](https://crustdata.com)'s real-time people and company data.

## What it does

- **Up to 25 accounts at once**, for the team you sell to: sales, marketing, engineering, data, security, finance, people, or your own title words.
- **Estimates before it spends**: tells you what the check uses, then asks for your budget. It never goes past it.
- **Dated signals from the last 30 days**: a new leader in that team, a new funding round, a hiring spike for that team's roles, people joining that team, and (if you ask) the leaders' own posts on the topic.
- **Who to contact**: the new leader, or the most senior person in that team.
- **One opener per signal**, built from the fact and your one-line pitch.

## Example

**Input:**
> "Which of these accounts had a sales buying signal in the last 30 days: glean.com, harvey.ai, sierra.ai, openai.com, perplexity.ai, mercor.com?"

**Output (excerpt):**

| Account | Strongest signal | Contact | Opener |
|---|---|---|---|
| Harvey | 38 sales roles in 30 days, up from 1 | Steve Zad, CRO | "Saw Harvey posted 38 sales roles in the last 30 days, Steve." |
| Sierra | Raised $1.75B Series F (Nov 23) | Brian L., VP Enterprise Sales | "Congrats on the $1.75B Series F, Brian." |
| OpenAI | Raised $11B (Nov 6) | Andreas H., VP Sales APJ | "Congrats on the $11B round, Andreas." |

Credits used: 3.0.

![This month's buying signals](examples/sales-signals.png)

## How it works

1. **Checks each account** for funding, new leaders, people joining and job postings in that team.
2. **Ranks the signals** and keeps the strongest per account.
3. **Finds who to contact** and writes the opener.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Which of these accounts had a sales buying signal in the last 30 days: glean.com, harvey.ai, sierra.ai, openai.com, perplexity.ai?"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Which of these accounts had a sales buying signal in the last 30 days: glean.com, harvey.ai, sierra.ai, openai.com, perplexity.ai?"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Crustdata tools used

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Every call puts its arguments inside `params`.

| Tool | What it does |
|------|-------------|
| `crustdata_company_identify_v2` | Turns your domains into companies |
| `crustdata_company_search_db_v2` | Latest funding round, date and amount |
| `crustdata_people_search_db_v2` | New leaders, people joining the team, and who to contact |
| `crustdata_job_search` | Job postings for the team, this window against the one before |
| `crustdata_social_posts_v2` | The contacts' recent posts (opt-in) |

## Related skills

- **warm-intros**: who on your team can introduce you
- **relationship-map**: who already knows who inside the account

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover a sales signal check, another buying team, accounts with no signal, a budget smaller than the list, the opt-in posts step, and data that is not on your plan.

See [SKILL.md](./SKILL.md) for the full method.
