# Warm Intros

Name an account and your team, and see which teammate really worked with each of its leaders, for how long, with the intro ask already written. Powered by [Crustdata](https://crustdata.com)'s real-time people data.

## What it does

- **Your team in one line**: your company domain pulls everyone, or paste the profile URLs of the people who make intros.
- **Counts before it spends**: tells you how many of the account's leaders share a past with your team and what checking them uses, then asks for your budget. It never goes past it.
- **Only real ties**: the same company at the same time, co-founders, the same board or fund, the same school in the same years. An investor or advisor role on one side does not count.
- **Ranks every path**: longer overlap, smaller company, more recent and more senior leader is stronger. Each leader keeps the best path.
- **Writes the ask**: "Hey James, you and Kalinda were both at LinkedIn for years. Would you be up for a quick intro?"
- **Contacts on request**: work emails for the leaders you pick, only after you say yes.

## Example

**Input:**
> "Get us a warm intro to Airbnb's leadership. Our team: Atlassian's C-level."

The public example uses public executives on both sides so every overlap can be checked in the press. On your own team it works the same way with anyone's profile.

**Output (excerpt):**

| Leader at Airbnb | Teammate | Shared company | Together |
|---|---|---|---|
| Rebecca Van Dyck, Chief Marketing Officer | Charlie Sutton, Chief Design Officer | Meta | both there until 2022 |
| Kalinda Raina, Chief Privacy Officer | James Chuong, Chief Financial Officer | LinkedIn | both there 2017 to 2023 |

Credits used: 2.68.

![Warm intros into Airbnb](examples/airbnb-warm-intros.png)

## How it works

1. **Pulls your team** with every past job and school, and counts the account's leaders who share one.
2. **Checks the dates** of every shared company and keeps only real overlaps, ranked by strength.
3. **Draws the best paths** and drafts the intro ask for each.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Get us a warm intro to Airbnb's leadership. Our team is everyone at atlassian.com."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Get us a warm intro to Airbnb's leadership. Our team is everyone at atlassian.com."

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Crustdata tools used

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Every call puts its arguments inside `params`.

| Tool | What it does |
|------|-------------|
| `crustdata_company_identify_v2` | Turns both domains into companies |
| `crustdata_people_search_db_v2` | Pulls your team, then counts and pulls the account's leaders who share a past |
| `crustdata_people_enrich_v2` | Reads a pasted team list |
| `crustdata_account_endpoints_v2` | Checks contact enrichment is on your plan (free) |
| `crustdata_batch_person_contact_enrich` / `crustdata_people_contact_enrich` | Work emails for the leaders you pick (opt-in, batch first) |

## Related skills

- **relationship-map**: who already worked together inside the account
- **account-signals**: when to ask for the intro

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover a team domain into a large account, a pasted team, an account with no shared past, a budget smaller than the leader count, the opt-in email step, and data that is not on your plan.

See [SKILL.md](./SKILL.md) for the full method.
