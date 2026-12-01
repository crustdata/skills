# Buyer Outreach

Describe your ideal customer, get the buyers at the companies that fit, their work emails and a first email for each. Powered by [Crustdata](https://crustdata.com)'s real-time company and people data.

## What it does

- **Finds the companies**: industry, size, country, funding stage and growth in; a ranked list of matching companies out.
- **Finds the buyers**: one or two people per company with the titles you sell to (CTO, VP Engineering, CISO, CFO), shown before anything else is looked up.
- **Gets contact details on request**: work emails with their deliverability status, only for the buyers you approve. An email on another domain is kept and flagged, never dropped.
- **Drafts the outreach**: one short email per buyer that opens on a real signal, such as a new round, a hiring push or fast growth. Saved as Gmail drafts if Gmail is connected. Nothing is ever sent.
- **Asks before every paid step**: each step shows the count and the estimate first, and never goes past your budget.

## Example

**Input:**
> "Find US devtools companies at Series A or B, the CTO or VP Engineering at each, and draft an email to each."

**Output (excerpt):**

| | |
|---|---|
| Companies | 47 US developer-tool companies at Series A or B |
| Buyers | CTO and engineering heads at 14 of them |
| Blitzy | Sid Pardeshi, co-founder and CTO: "Congrats on the $200M raise. 42 open roles says the team is scaling fast." |
| Vapi | Nikhil Gupta, co-founder and CTO: "Congrats on the $50M Series B and a billion calls on Vapi." |
| Firecrawl | Nicolas Silberstein Camara, co-founder and CTO: "Congrats on the $75M Series B and the Alexandria launch in September." |
| Credits used | 8.28 (companies 1.44, buyers 0.84, emails 6) |

Every buyer and every signal above was checked on the web; the links are in the example JSON `notes`.

![Buyer outreach](examples/devtools-buyers.png)

## How it works

1. **Finds and ranks the companies** that match your ideal customer, after showing the count and the cost.
2. **Finds the buyers** at the companies you pick and shows them to you.
3. **Looks up work emails** for the buyers you approve, then **drafts one email each**, ready to review in Gmail or in the chat.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Find US devtools companies at Series A or B, the CTO or VP Engineering at each, and draft an email to each."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Find US devtools companies at Series A or B, the CTO or VP Engineering at each, and draft an email to each."

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Crustdata tools used

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Every call puts its arguments inside `params`.

| Tool | What it does |
|------|-------------|
| `crustdata_autocomplete_company_v2` | Finds the exact industry, category and round values |
| `crustdata_company_search_db_v2` | Counts and ranks the matching companies |
| `crustdata_job_search` | Counts each company's recent job postings |
| `crustdata_people_search_db_v2` | Finds the buyers by title at each company |
| `crustdata_credit_costs` | This account's rates, for every estimate (free) |
| `crustdata_account_endpoints_v2` | Checks contact enrichment is on your plan (free) |
| `crustdata_batch_person_contact_enrich` | Work emails for the buyers you approve (batch first) |
| `crustdata_get_batch` | Fetches a batch's results without billing again |
| `crustdata_people_contact_enrich` | Work emails, when batch isn't on your plan |

## Related skills

- **target-accounts**: the account list on its own
- **champion-tracking**: past champions who moved to new companies

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover the full flow, a budget smaller than the list, an email on another domain (kept and flagged), and contact data that is not on your plan.

See [SKILL.md](./SKILL.md) for the full method.
