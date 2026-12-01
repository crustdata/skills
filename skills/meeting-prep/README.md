# Meeting Prep

Score today's inbound and walk into today's calls knowing something real. Powered by [Crustdata](https://crustdata.com)'s data on 60M+ companies and 1B+ people.

## What it does

Three modes, all built for the two minutes you actually have:

1. **Inbound triage**: paste a form fill, an email, or a whole day's leads. Get a score, a verdict, and the reasons, with every signal dated. Batch mode ranks the day in one table
2. **Pre-call brief**: one screen per meeting: what the company is doing right now, who you're meeting, three talking points, one opener, two discovery questions, and the objection you're going to hear
3. **Call plan**: a discovery question plan of 8-12 open questions mapped to your qualification framework, or a demo flow built only from pains the prospect actually said out loud

Nothing is invented. If there's no recent news, it says so instead of writing a fake hook.

Each deliverable can end with optional next steps, priced before anything runs: work emails for the people you're meeting (when your plan includes contact data), and a watch that alerts you when the account posts news, changes headcount, or raises.

## Example

**Input:**
> "Score this inbound: jordan@northwind.example, Jordan Lee, 'Director of Data Platform', filled out the pricing form. We sell data-quality tooling to engineering teams at US software companies, 200-2000 people."

**Output:**

| | |
|---|---|
| **Company** | Northwind Systems, software, resolved from the email domain. 840 people, +26% headcount in 12 months |
| **Fit** | 3/3. US, software, inside the size band |
| **Title** | 2/2. Director of Data Platform is a named buyer title |
| **Timing** | 2/2. $85M Series C on 2026-03-11; 34 engineering postings in the last 90 days, 9 of them data engineering |
| **Verdict** | 🔥 **Route now**: 7/7, no disqualifiers |
| **Why now** | Data hiring is outpacing the rest of the company, and a platform director filling out a pricing form is a build-vs-buy decision already in motion |

Ask for a brief on the same lead and you get the other side of it:

> **Opener:** "Saw you're nine data hires deep since the Series C. Is the platform team catching pipeline breaks before the finance team does, or after?"
>
> **Likely objection:** "We built our own checks." **Pre-empt:** ask what happens when the person who wrote them is on vacation.

## How it works

1. **Resolves the lead or account** against Crustdata's company database, so a whole day's inbound is resolved in one pass, and anything unresolvable is flagged rather than dropped
2. **Pulls the signals that matter**: Crustdata's company enrichment (size, growth, funding, news), job postings API (what they're hiring for, which is what they're about to buy), people enrichment (career, tenure, background), and social post API (what they're saying right now)
3. **Scores or writes**: a transparent rubric with the evidence and its date on every row, or a one-screen brief. Every claim traces to a source

Got a CRM, call recorder, or email connected? It reads them for past context with the same account, read-only. It never writes, logs, or sends anything.

## Works well with

- **icp-builder**: define your ICP once; this skill scores against it automatically
- **account-research**: take a hot inbound into a full account plan
- **sales-prospecting**: find more companies like the good ones
- **sales-outreach**: turn the brief's dated opener into the actual email, call script, or sequence
- **warm-path-workspace**: find out who you already know there

All optional. With no config present, the skill asks two quick questions and runs.

## Setup

### Claude.ai (web), Claude Desktop, or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills` and install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
4. Go to **Customize > Connectors > Add custom connector**
5. Paste `https://mcp.crustdata.com/mcp` and click **Add**, then sign in when asked
6. Optional: connect your CRM, call recorder, calendar, or email from the Connectors list so briefs include your own history with the account
7. Ask: "Prep my call with acme.com" or paste an inbound lead and say "is this worth my time?"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Run `claude mcp add --transport http crustdata https://mcp.crustdata.com/mcp`
4. Ask: "Prep my 2pm with acme.com"

## Crustdata tools used

| Tool | What it does | Expected cost |
|------|-------------|------|
| `crustdata_company_identify_v2` | Resolves domains and names to companies | 0.2 credits per company |
| `crustdata_company_search_db_v2` | Size, growth, and funding for a batch of leads, across all result pages | About 0.5 credits per company |
| `crustdata_company_enrich_v2` | Size, growth, funding, and news for one account | 2 credits per company |
| `crustdata_people_enrich_v2` | Career, tenure, and education for the person you're meeting | 1 credit per person |
| `crustdata_job_search` | Recent job postings: what a company is about to buy | Counts free, 0.03 credits per listing |
| `crustdata_social_post_search` | What the person you're meeting posts about | 0.5 credits per post |
| `crustdata_web_search_v2` | Recent news the company data missed (only when needed) | 1 credit per 10 results |
| `crustdata_autocomplete_company_v2` / `crustdata_autocomplete_person_v2` | Resolve exact filter values | Free |
| `crustdata_people_contact_enrich` / `crustdata_batch_person_contact_enrich` | Work emails for attendees (optional; offered only when your plan includes it) | 1 credit per person |
| `crustdata_watch_create` | Alerts when the account posts news, changes headcount, or raises (optional) | 5 credits per alert |

Expected costs are standard list prices; your plan's rates may differ. Triage of 10 leads costs about 7 credits, and a pre-call brief about 5. Calls that return nothing are free. Optional steps are priced and run only when you say yes.

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover single-lead scoring, batch triage with a hard disqualifier, batches larger than one result page, unrelated hiring-title matches, a pre-call brief with a grounded opener, a discovery plan mapped to a qualification framework, and a demo request with thin discovery.

See [SKILL.md](./SKILL.md) for the full methodology.
