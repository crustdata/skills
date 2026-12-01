# Candidate Shortlist

Give it a job description or a role brief, get back a ranked shortlist of real candidates with proof of work for each, then emails and a personal outreach draft for the people you pick. Powered by [Crustdata](https://crustdata.com)'s real-time people data.

## What it does

- **Reads a job description or a brief**: role, location or remote, seniority, must-have and nice-to-have skills, company type and dealbreakers. You check the brief before anything runs.
- **Counts before it spends**: tells you how many people match and what the search will use, then asks how many candidates you want and your budget. It never goes past that budget.
- **Ranks a shortlist**: verified profiles only, with interns, students, freelancers and stealth roles removed. Each candidate comes with their current role, past employers, tenure, years of experience, notable companies, matched skills and a score out of 100 that shows how it was built.
- **Shows it**: a clean ranked image of the top five with faces and fit scores, plus the full list as a table with the proof of work for each candidate.
- **Finds emails on request**: business emails for the candidates you choose, never for the whole list.
- **Drafts outreach on request**: one short email per candidate that opens on something real from their profile, such as a past employer or their time in the current job. Saved as Gmail drafts when Gmail is connected, otherwise shown in the chat. Never sent.

## Start from a job description

Paste the job description, or its link, and ask for candidates. The skill reads it and shows you the brief it will search for, in a few short lines:

> Role: senior backend engineer
> Where: Berlin, hybrid
> Must have: Java or Go, cloud (AWS, GCP or Azure), distributed systems
> Nice to have: observability, security, Kubernetes
> Source from: fintech and banking companies
> Dealbreakers: people already at the hiring company

Correct anything that is off, then it counts the matches and asks how many candidates you want and your budget, as with any brief.

## Example

**Input:**
> "Here is the job description for our Senior Backend Engineer (Java/Go) role in Berlin. Find me 25 candidates, max 5 credits, and show me the shortlist before you look up any emails." (followed by a public Solaris SE posting)

Every candidate, title and company below was checked on the open web; sources are in [`examples/jd-senior-backend-berlin.json`](./examples/jd-senior-backend-berlin.json) under `notes`.

**Output (excerpt):**

| | |
|---|---|
| Brief | Senior backend engineer, Berlin, Java or Go, cloud, distributed systems, from fintech and banking, Solaris staff excluded |
| Matches | 53 senior backend engineers in Berlin at financial services or banking companies |
| Shortlist | 50 profiles pulled, 48 kept after checks, top 25 ranked |
| #1 | Senior Backend Engineer at Qonto, ex-Amazon, 15+ years in software, score 89 |
| #2 | Senior Backend Engineer at SumUp, Berlin, score 89 |
| Emails | Looked up for the top 3 only: 3 found |
| Outreach | 3 drafts, each opening on a real fact, e.g. "From Amazon to Qonto's backend, with 15 years of building behind you" |
| Credits used | 4.56 (shortlist 1.56, emails 3); drafts are free |

## How it works

1. **Reads the job description or brief**, shows it back for you to correct, then **counts the matches** and asks how many candidates you want and the most you want to use.
2. **Pulls and ranks** a pool of verified profiles, stopping at your budget, and scores each one on level, experience, notable employers, skills and tenure.
3. **Finds emails and drafts outreach** for the candidates you pick, each in a separate step you confirm. Drafts are never sent.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Source senior backend engineers in Berlin who work at fintechs. Give me 25 candidates."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Source senior backend engineers in Berlin who work at fintechs. Give me 25 candidates."

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Crustdata tools used

Typed tools on the Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode).

| Tool | What it does |
|------|-------------|
| `crustdata_people_search_db_v2` | Counts the matches, then pulls the profiles to rank |
| `crustdata_people_contact_enrich` | Business emails for the candidates you pick |

## Related skills

- **talent-map**: where a role works in a city, before you source from it
- **talent-flow**: which companies a target employer hires from and loses people to

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover the full brief, a job description, a brief with no matches, a budget smaller than the pull, emails for picked candidates, and an account without contact data, and the outreach drafts.

See [SKILL.md](./SKILL.md) for the full method.
