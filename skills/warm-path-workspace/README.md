# Warm-Path Deal Workspace

Point it at a target account and your team's LinkedIn connection exports. Get back one shareable workspace showing who decides and which teammate can get you to them. Powered by [Crustdata](https://crustdata.com)'s real-time company and people data.

## What it does

Builds one self-contained HTML workspace, with a tab set per account:

- **Account brief**: what they do, scale, funding, hiring shape, what's changing and why now
- **Buying group**: 6-8 stakeholders grouped by deal role. Each has a dossier of priorities, talking points, likely objections, and an opener drawn from their own posts. Every claim has an evidence dropdown
- **Relationship map**: every route from your team's connections, through a real named intermediary, to the decision makers. Routes are scored, so an intern and a VP are not the same door
- **Signals and plays**: hiring surges, job changes, funding, and intent posts, turned into 3-6 moves that name the connection, the intermediary, and the decision maker

It reads LinkedIn connection exports (`Connections.csv` or the full data-export zip) from one or more teammates and detects each file's owner. Before a connection becomes a route, it checks they still work at the account and that "we worked together" claims have overlapping dates.

At the end it offers optional next steps, priced before anything runs: work emails for the stakeholders (when your plan includes contact data), and watches that alert you when the account changes or a stakeholder changes jobs.

## Example

**Input:**
> "Find the warmest path into Acme. Here are my and Priya's LinkedIn exports."

**Output (excerpt from the ranked chain list):**

| Route | Strength |
|---|---|
| Priya → Dana Fox (VP Platform Eng, former colleague at Initech 2021-2023, dates checked) → Sam Ortiz, CTO | Strong |
| You → Chris Lee (Director of Ops) → Ops leadership → Jordan Kim, VP Procurement | Medium |
| You → junior analyst, different function | Weak, flagged as weak |

Plus the workspace itself: stakeholder dossiers with copy-ready openers, live signals, and plays that spend your team's intro favors only on routes likely to land.

## How it works

1. **Researches the account**: Crustdata company enrichment, job postings, people search, and recent posts build the brief and the buying group
2. **Maps your network onto it**: parses the exports on your machine, matches them to the account (including acquired brands), checks each match against Crustdata's people data, and scores every route
3. **Publishes the workspace**: one interactive HTML page your team can open, with evidence behind every claim

## Setup

### Claude.ai (web), Claude Desktop, or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills` and install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
4. Go to **Customize > Connectors > Add custom connector**
5. Paste `https://mcp.crustdata.com/mcp` and click **Add**, then sign in when asked
6. Ask: "Who do we know at Acme?" and attach your LinkedIn connections export

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Run `claude mcp add --transport http crustdata https://mcp.crustdata.com/mcp`
4. Ask: "Map our warm intros into acme.com" with your export files in the working folder

To get a LinkedIn connections export: LinkedIn > Settings > Data privacy > Get a copy of your data > Connections.

## Crustdata tools used

| Tool | What it does | Expected cost |
|------|-------------|------|
| `crustdata_company_identify_v2` | Resolves the account | 0.2 credits per company |
| `crustdata_company_enrich_v2` | Brief: firmographics, headcount growth, funding, news | 2 credits per company |
| `crustdata_job_search` | Hiring shape and notable roles | Counts free, 0.03 credits per listing |
| `crustdata_social_post_search` | Company and stakeholder posts | Counts free, 0.5 credits per post |
| `crustdata_people_search_db_v2` | Buying group and named intermediaries | 0.23 credits per profile |
| `crustdata_people_enrich_v2` | Stakeholder profiles, checking your connections still work there | 1 credit per profile |
| `crustdata_web_search_v2` | Acquired brands, so connections who list them still match | 1 credit per 10 results |
| `crustdata_autocomplete_person_v2` | Resolves exact filter values | Free |
| `crustdata_people_contact_enrich` / `crustdata_batch_person_contact_enrich` | Work emails for the stakeholders (optional; offered only when your plan includes it) | 1 credit per person |
| `crustdata_watch_create` | Alerts on account changes or stakeholder job changes (optional) | 5 credits per alert |

Expected costs are standard list prices; your plan's rates may differ. One account with 8 stakeholders and a 10-person bench typically costs about 80 credits, most of it stakeholder posts. It asks before any run estimated above 25 credits. Calls that return nothing are free.

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover a single-account run, a two-account workspace with two teammates' exports, and an account with many acquired brands.

See [SKILL.md](./SKILL.md) for the full methodology.
