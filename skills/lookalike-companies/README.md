# Lookalike Companies

Give it 3 to 5 of your best customers and get a ranked list of similar companies you don't sell to yet, with the reasons each one matched. Powered by [Crustdata](https://crustdata.com)'s real-time company data.

## What it does

- **Reads your customers**: looks up each domain and works out what they share: category, size, country, growth and funding stage.
- **Shows the profile before it spends**: tells you what it found and what the search will use, then asks how many lookalikes you want and your budget. It never goes past that budget.
- **Ranks the lookalikes**: searches by what companies actually do, inside the size, country and category your customers share, and leaves your customers out.
- **Explains every match**: a score out of 100 with its parts, and plain chips such as "Dev platform + Dev tools", "683 people", "+7% in 6 mo".
- **Shows it**: your customers' logos on one side, the ranked lookalikes on the other, plus the full list as a table.

## Example

**Input:**
> "Our best customers are linear.app, vercel.com, retool.com, posthog.com and supabase.com. Find 20 companies like them, max 2 credits."

**Output (excerpt):**

| | |
|---|---|
| Profile | US developer tools and developer platforms, 117 to 2,058 people, about 15% growth in 6 months, Series C to F |
| Ranked | 60 candidates |
| #1 | Netlify: Dev platform + Dev tools, 217 people, +15% in 6 months, score 80 |
| #2 | Coder: Dev platform + Dev tools, 683 people, Series C, score 80 |
| #3 | Docker: Dev platform + Dev tools, 1,108 people, Series C, score 79 |
| Credits used | 1.95 |

## How it works

1. **Profiles your customers** and asks how many lookalikes you want and the most you want to use.
2. **Searches by what companies do**, inside the profile's size, country and category.
3. **Scores and explains** each lookalike, then draws the list.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Our best customers are linear.app, vercel.com, retool.com, posthog.com and supabase.com. Find 20 companies like them, max 2 credits."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Our best customers are linear.app, vercel.com, retool.com, posthog.com and supabase.com. Find 20 companies like them, max 2 credits."

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp` (tools mode).

## Crustdata tools used

Typed tools on the Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode).

| Tool | What it does |
|------|-------------|
| `crustdata_company_search_db_v2` | Looks up your customers by domain |
| `crustdata_company_search_semantic` | Searches and ranks similar companies by what they do |

## Related skills

- **hiring-signals**: which of these companies are hiring for what you sell
- **contact-finder**: people and work emails at the companies you pick

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover the full run, seeds that share nothing, an unknown domain, a budget smaller than the pull, and an account without company search.

See [SKILL.md](./SKILL.md) for the full method.
