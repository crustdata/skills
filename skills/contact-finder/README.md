# Contact Finder

Give it a list of candidates, get back their business email, personal email and phone, with a clear found or not found for each. Powered by [Crustdata](https://crustdata.com)'s real-time people data.

## What it does

- **Takes profile URLs or names**: paste LinkedIn URLs, or write "Name @ Company".
- **Tells you the cost first**: shows who matched and what each channel would use, then asks which channels you want and your budget.
- **Stops at your budget**: it never looks up a person whose worst case would go over it.
- **Charges only for what it finds**: a channel with nothing on file uses nothing.
- **Skips bad data**: an email marked invalid is never shown and not counted as found.
- **Respects your plan**: if contact data, or one channel such as phone, is not on your plan, it says so and uses nothing for it.
- **Shows it**: a contact sheet image with faces, roles and the emails it found, plus the full contacts as a table.

## Example

**Input:**
> "Get business and personal emails for these 5 candidates, max 15 credits."

**Output (excerpt, surnames shortened and values masked here):**

| Candidate | Business email | Personal email |
|---|---|---|
| Luca G., Staff Full Stack Engineer, Stripe | l•••@stripe.com | l•••@gmail.com |
| Paul M., Staff Engineer, Datadog | p•••@datadoghq.com | p•••@gmail.com |
| Theron J., Senior Staff Software Engineer, Airbnb | t•••@airbnb.com | t•••@gmail.com |
| Jenny S., Senior Staff Engineer, Shopify | j•••@shopify.com | j•••@gmail.com |
| Manoj B., Staff Software Engineer, Atlassian | m•••@atlassian.com | i•••@gmail.com |

5 of 5 business emails and 5 of 5 personal emails found, 15.3 credits used.

## How it works

1. **Matches the people** you gave it and shows what each contact channel would use.
2. **Asks** which channels you want (business email only is the default) and the most you want to use.
3. **Looks up contacts** for everyone that fits your budget in one lookup, then reports what it used.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Find business emails for Patrick Collison @ Stripe and Ivan Zhao @ Notion."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Find business emails for Patrick Collison @ Stripe and Ivan Zhao @ Notion."

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Crustdata tools used

Typed tools on the Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode).

| Tool | What it does |
|------|-------------|
| `crustdata_people_contact_enrich` | Finds business emails, personal emails and phones for the profile URLs |
| `crustdata_people_search_db_v2` | Matches "Name @ Company" and reads that person's title, company and photo |
| `crustdata_people_enrich_v2` | Reads the title, company and photo for each profile URL you give |
| `crustdata_account_endpoints_v2` | Checks which contact channels your plan includes |
| `crustdata_credits_check` | Checks the balance before a large lookup |

## Related skills

- **candidate-shortlist**: build the shortlist first, then find contacts for the people you pick
- **reference-check**: find who worked with a candidate before you reach out

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover a mixed list of URLs and names, an ambiguous name, a budget smaller than the list, and a plan without contact data.

See [SKILL.md](./SKILL.md) for the full method.
