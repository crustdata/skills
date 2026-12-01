# Candidate Sourcing

Go from "I need to hire for role X" to Gmail drafts ready to send, each one referencing the candidate's own work. Powered by [Crustdata](https://crustdata.com)'s real-time people data.

## What it does

Give it a role and it runs the whole loop:

- **Finds candidates by their work**: papers they published, open-source repos they own, or titles and employers, across Crustdata's 1B+ people profiles.
- **Verifies profile URLs**: never guesses one. Every URL is confirmed through Crustdata or marked unverified.
- **Skips active founders**: unless their company is shrinking.
- **Finds work emails**: optional, priced before it runs, and offered only when your plan includes contact data.
- **Writes personal outreach**: each opener names a specific paper, repo or post, not a job title.
- **Creates Gmail drafts and a CSV tracker**: you review and click send.

It ends with optional, priced next steps: a watch that tells you when a shortlisted candidate changes jobs, or when new people match your search.

## Example

**Input:**
> "Find 5 ML engineers who've published on retrieval-augmented generation. Prioritize startups over big tech. Draft outreach for our Founding ML Engineer role at Acme."

**Output:**

| Candidate | Company | Proof of work | Email | Status |
|-----------|---------|---------------|-------|--------|
| Jane Chen | Lumen AI | First author, RAG benchmarking paper (ACL 2025) | jane@lumen.ai (deliverable) | Draft ready |
| Raj Patel | Vectorly | Owns an open-source RAG eval toolkit (2.3K stars) | raj.patel@vectorly.io (deliverable) | Draft ready |
| Maria Lopez | Quanta | Paper on hybrid retrieval for long documents | none found | No contact |

Each draft opens with their work: "Read your RAG benchmarking paper. The ablation on chunk size was the clearest I've seen."

## How it works

1. **Search**: Crustdata people search by research topic, open-source topic, or title, employer, location and school. Then it confirms each profile URL.
2. **Contact**: on your yes, Crustdata contact enrichment returns work emails with a deliverability status.
3. **Draft**: it writes one email per candidate, saves Gmail drafts, and logs every candidate to a CSV tracker.

## Setup

### Claude.ai (web), Claude Desktop, or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills` and install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
4. Go to **Customize > Connectors > Add custom connector**
5. Paste `https://mcp.crustdata.com/mcp` and click **Add**, then sign in when asked
6. Find Gmail in your Connectors list and click **Connect**
7. Ask: "I need to hire a founding ML engineer. Find candidates and set up outreach."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Run `claude mcp add --transport http crustdata https://mcp.crustdata.com/mcp`
4. Connect Gmail so the skill can save drafts
5. Ask: "Source backend engineers in Berlin and draft outreach."

## Crustdata tools used

| Tool | What it does | Expected cost |
|------|-------------|------|
| `crustdata_people_search_db_v2` | Search by title, employer, location, school; verify profile URLs | 0.23 credits per profile |
| `crustdata_people_search_researchers` | Find people by the papers they published | 0.43 credits per profile |
| `crustdata_people_search_developers` | Find people by their open-source code | 1.63 credits per profile with code evidence |
| `crustdata_people_enrich_v2` | Check a profile URL you already have | 1 credit per matched URL |
| `crustdata_company_enrich_v2` | Headcount trend for the founder check | 2 credits per company |
| `crustdata_web_search_v2` | Company research, extra proof of work, profile URL fallback | 1 credit per 10 results |
| `crustdata_web_fetch_v2` | Reads a code profile to name a specific repo | 1 credit per page |
| `crustdata_autocomplete_person_v2` | Resolve exact filter values | Free |
| `crustdata_people_contact_enrich` / `crustdata_batch_person_contact_enrich` | Work emails (optional; offered only when your plan includes it) | 1 credit per person found |
| `crustdata_watch_create` | Alerts on candidate job changes or new matches (optional) | 5 credits per job-change alert, 0.5 per new match |

Expected costs are standard list prices; your plan's rates may differ. Sourcing 10 candidates typically costs 3 to 15 credits before emails, plus about 10 credits for their work emails. Calls that return nothing are free.

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover search by proof of work, profile URL verification, the contact-access check, the priced offers, and outreach quality.

See [SKILL.md](./SKILL.md) for the full methodology.
