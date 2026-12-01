# Reference Check

Give it a candidate, get back the people who actually worked with them: managers, peers and reports who were at the same company at the same time. Powered by [Crustdata](https://crustdata.com)'s real-time people data.

## What it does

- **Reads the candidate's career**: every company, with the whole stint merged into one span.
- **Counts first**: tells you how many people overlapped at each company and what the pull will use, then asks how many you want and your budget.
- **Finds real overlap**: same company, same time, at least three months together. Same function at any level, plus directors and up.
- **Ranks them**: by months together and seniority, each marked above, peer or below the candidate's role at the time.
- **Checks names you give it**: ask whether specific people worked with the candidate, and it tells you where and for how long.
- **Cleans the list**: verified profiles only, with interns, advisors, resellers and agency partners removed.
- **Works on any plan**: if your plan has no contact data, it still finds the candidate and their colleagues.
- **Shows it**: a timeline of the candidate's career, with a bar for each top colleague over the exact months they worked together, plus the full ranked list.

## Example

**Input:**
> "Find references for this CRO candidate, and check whether these six executives worked with her. Max 11 credits." (a CRO at Notion)

**Output (excerpt, surnames shortened here):**

| Company | Colleague | Title then | Together |
|---|---|---|---|
| GitHub | Kyle D. | VP, Strategy & Chief of Staff to the CEO | 9 years 5 months |
| GitHub | Thomas D. | Chief Executive Officer | 4 years 5 months |
| GitHub | Erica B. | Chief Operating Officer | 2 years 6 months |
| Notion | Ivan Z. | Founder | 3 years 9 months |
| Notion | Akshay K. | Co-Founder | 3 years 9 months |
| Notion | Rama K. | Chief Financial Officer | 3 years 9 months |

2,268 people overlapped with her across three companies; 278 references kept from 300 pulled. 9.3 credits used.

## How it works

1. **Counts the overlap** at each company the candidate worked at, and asks how many people to pull and the most you want to use.
2. **Pulls and ranks** the colleagues with the longest overlap, stopping at your budget.
3. **Draws the timeline** and lists the top references with their title then and the months they spent together.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Who worked longest with Ivan Zhao at Notion? Managers and peers first, max 10 credits."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Who worked longest with Ivan Zhao at Notion? Managers and peers first, max 10 credits."

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Crustdata tools used

Typed tools on the Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode).

| Tool | What it does |
|------|-------------|
| `crustdata_people_contact_enrich` | Matches a profile URL to a person |
| `crustdata_people_enrich_v2` | Matches a profile URL when contact data is not on your plan |
| `crustdata_people_search_db_v2` | Reads the candidate's history, counts the overlap, pulls the colleagues |
| `crustdata_credits_check` | Checks the balance before a large pull |

## Related skills

- **contact-finder**: get emails for the references you want to call
- **candidate-shortlist**: build the shortlist the candidate came from

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover a senior candidate with three companies, an ambiguous name, a budget smaller than the pull, and a plan without contact data.

See [SKILL.md](./SKILL.md) for the full method.
