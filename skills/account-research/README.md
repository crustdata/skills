# Account Research

Know a company completely before you sell to it: a full account plan, an org chart, their tech stack, or a battlecard against a competitor. Powered by [Crustdata](https://crustdata.com)'s real-time company and people data.

## What it does

Four research modes, one ask each:

- **Account deep-dive & plan**: firmographics, headcount growth, funding, last-90-days news, open roles, what the company is posting about, and who runs the function you sell to. If your CRM, call recorder, team chat, or email are connected, it also sweeps your own history with the account (read-only) and folds it into the plan.
- **Org chart**: who runs the company and who reports to whom, rendered as a standalone HTML chart with photos, names, clean titles, and profile links.
- **Tech stack & wedge**: what tools they run today, a confidence tag on each item, and the single best opening for what you sell.
- **Competitive battlecard**: a competitor's real strengths, their gaps, discovery questions that expose those gaps, and responses to the objections you'll hear.

Each deliverable ends with optional next steps, priced before anything runs: work emails for the people it names (when your plan includes contact data), and a watch that alerts you when the account (or competitor) posts news, changes headcount, raises, or opens new roles.

Works standalone: if you haven't defined your ICP yet, it asks two quick questions and gets on with it (or use the **icp-builder** skill to set up a reusable config).

## Example

**Input:**
> "Account plan for acme.com. We sell a data-quality platform to engineering teams."

**Output (excerpt):**

| Section | Sample from the plan |
|---|---|
| One-line read | Acme is a 412-person cloud data-integration platform scaling into enterprise after its March Series C, the stage where pipeline data quality breaks first |
| Signals | Headcount +18% in 12 months · $85M Series C (Mar 2026) · 34 engineering roles posted in the last 90 days, 9 mentioning "data pipeline". Every claim has a source link |
| Why we win | 9 pipeline-heavy job posts plus a public incident postmortem, and no data-quality tooling named anywhere: growing surface, no owner |
| Who to talk to | Priya Raman, VP Data Platform (champion hypothesis) · Marcus Webb, CTO (economic buyer), with profile links |
| Our history | Two 2025 email threads with their platform team; a stalled-eval note in the CRM (pulled from your connected tools, if any) |
| Entry play + risks | Open with the postmortem angle via Priya; risk: their observability vendor is expanding into quality checks |
| Next steps | Aug 7: intro note to Priya · Aug 14: postmortem teardown follow-up · Sep 4: exec brief for Marcus |

## How it works

1. **Reads your context**: what you sell (from your config or two quick questions) and which internal sources are connected: CRM, call recorder, team chat, email. All internal sources are read-only.
2. **Sweeps Crustdata**: company enrichment, headcount and funding history, news, job postings, technographics, leadership search, recent company posts, and targeted web search. Then it merges in your team's own history with the account.
3. **Writes the deliverable**: account plan, org chart, stack map, or battlecard, with a source on every fact and inferences labeled as inferences.

## Setup

### Claude.ai (web), Claude Desktop, or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills` and install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
4. Go to **Customize > Connectors > Add custom connector**
5. Paste `https://mcp.crustdata.com/mcp` and click **Add**, then sign in when asked
6. Optional: connect your CRM, call recorder, team chat, or email from the Connectors list so account plans include your own history with the account
7. Ask: "Account plan for acme.com"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Run `claude mcp add --transport http crustdata https://mcp.crustdata.com/mcp`
4. Ask: "Research this account: acme.com" or "Org chart for acme.com"

## Crustdata tools used

| Tool | What it does | Expected cost |
|------|-------------|------|
| `crustdata_company_identify_v2` | Resolves a domain or name to a company | 0.2 credits per company |
| `crustdata_company_enrich_v2` | Firmographics, headcount growth, funding, news | 2 credits per company |
| `crustdata_company_technographics` | The tools a company runs, with the job posts that name them | 4 credits per company |
| `crustdata_people_search_db_v2` | Leadership snapshots and org-chart people pulls | 0.23 credits per profile |
| `crustdata_job_search` | Open roles, hiring focus, tech-stack checks | Counts free, 0.03 credits per listing |
| `crustdata_social_post_search` | The company's recent posts | 0.5 credits per post |
| `crustdata_web_search_v2` | Last-90-days news sweep | 1 credit per 10 results |
| `crustdata_web_fetch_v2` | Reads specific pages (docs, blogs, leadership pages) | 1 credit per page |
| `crustdata_autocomplete_company_v2` / `crustdata_autocomplete_person_v2` | Resolve exact filter values | Free |
| `crustdata_people_contact_enrich` / `crustdata_batch_person_contact_enrich` | Work emails for the people you choose (optional; offered only when your plan includes it) | 1 credit per person |
| `crustdata_watch_create` | Alerts on account changes or new job postings (optional) | 5 credits per change alert, 0.5 per new posting |

Expected costs are standard list prices; your plan's rates may differ. A full account plan typically costs about 15 credits, and an org chart of 100 leaders about 25. Calls that return nothing are free.

## Related skills

- **sales-prospecting**: find lookalikes of an account you just researched
- **icp-builder**: define what you sell and who buys it; this skill reads that config automatically

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover the account deep-dive, tech-stack detection, the org chart pipeline, and battlecard freshness rules.

See [SKILL.md](./SKILL.md) for the full methodology.
