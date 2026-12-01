# Sales Prospecting

Build target lists, rank your accounts, size your market, and find champions who left your customers. Powered by [Crustdata](https://crustdata.com)'s real-time data on 60M+ companies and 1B+ people.

## What it does

Tell it your goal and it picks the playbook:

1. **Find new companies**: a fresh target list from your ICP plus buying signals
2. **Lookalikes**: companies that share your best customers' traits
3. **Rank my accounts**: paste a book, territory, or CSV; get who to work first and why
4. **Event prospecting**: a conference's real sponsor and exhibitor roster, ranked into a meet-list
5. **Expansion radar**: upsell openings inside your customers: new funding, new execs, open roles
6. **TAM builder**: TAM, SAM, and SOM from real company counts
7. **Champion tracker**: people who just left your customers, and where they went

Every row is scored FIT x TIMING x WARMTH, with the signal and its date. Each list ends with optional next steps, priced before anything runs: work emails for the people it found (when your plan includes contact data), and a weekly watch for new matches, new champion moves, or new job postings.

## Example

**Input:**
> "Rank these accounts and tell me who to work first this week: ramp.com, brex.com, deel.com, gusto.com, notreal-xyz-9876.com"

**Output:**

| Account | Why now | Score |
|---|---|---|
| Ramp | Series G in Oct 2026; 300+ postings in the last 90 days | 🔥 |
| Deel | Recent round; hiring across sales and engineering | 🟡 |
| Gusto | Last raise over a year ago; steady headcount | ⚪ |
| notreal-xyz-9876.com | Not found, check the domain | n/a |

Plus a "top 5 this week" shortlist and, if you want them, the right people at each hot account.

## How it works

1. **Resolves your inputs**: names, domains, or a CSV, matched against Crustdata's company database. Anything that can't be matched is flagged.
2. **Searches in rounds**: companies, people, and job postings, refined on real signals such as funding recency, headcount growth, hiring, and job changes.
3. **Scores and hands off**: a ranked table with evidence, then a CSV for your sequencer or CRM, a spreadsheet, or a deep-dive with **account-research**.

## Setup

### Claude.ai (web), Claude Desktop, or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills` and install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
4. Go to **Customize > Connectors > Add custom connector**
5. Paste `https://mcp.crustdata.com/mcp` and click **Add**, then sign in when asked
6. Ask: "Rank these accounts: ramp.com, brex.com, deel.com"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Run `claude mcp add --transport http crustdata https://mcp.crustdata.com/mcp`
4. Ask: "Find companies like notion.so and figma.com"

## Crustdata tools used

| Tool | What it does | Expected cost |
|------|-------------|------|
| `crustdata_company_identify_v2` | Matches names and domains to companies | 0.2 credits per company |
| `crustdata_company_search_db_v2` | Company lists, account data, market counts | 0.43 to 0.83 credits per company (count queries bill 1 result) |
| `crustdata_people_search_db_v2` | Buyers, new execs, champion moves | 0.23 credits per profile |
| `crustdata_job_search` | Open-role counts per account | Free (counts only) |
| `crustdata_autocomplete_company_v2` / `crustdata_autocomplete_person_v2` | Exact filter values | Free |
| `crustdata_web_search_v2` | Event rosters, analyst market sizes | 1 credit per 10 results |
| `crustdata_web_fetch_v2` | Reads sponsor and exhibitor pages | 1 credit per page |
| `crustdata_social_post_search` | People posting about an event | 0.5 credits per post |
| `crustdata_people_contact_enrich` / `crustdata_batch_person_contact_enrich` | Work emails for the people you pick (optional; offered only when your plan includes it) | 1 credit per person found |
| `crustdata_watch_create` | Weekly alerts (optional) | 0.5 per new person or posting, 2 per new company |

Expected costs are standard list prices; your plan's rates may differ, and the skill quotes your rates before it spends. Calls that return nothing are free. Typical runs: ranking 20 accounts about 13 credits, a 25-company list after two 10-row refine rounds, with 50 buyers, about 50 credits, a 3-layer TAM about 3 credits.

## Related skills

- **icp-builder**: define your ICP once; this skill reads the config automatically
- **account-research**: deep-dive any account this skill surfaces

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover list building with refinement, account ranking, market sizing, champion tracking with a watch, the contact-access check, and running with no config.

See [SKILL.md](./SKILL.md) for the full methodology.
