# Social Listening

Give it a topic and see who is talking about it on LinkedIn, powered by [Crustdata](https://crustdata.com)'s social post data: the most engaged voices, who they are, and the themes they keep raising.

![Who is talking about data enrichment](examples/data-enrichment.png)

## What it does

- **Input:** a topic or keyword. For example "data enrichment", "Clay alternative" or "AI SDR".
- **Output:** an image and a short report:
  - the image: the biggest voices posting about the topic, with face, title, company and followers
  - the report: the themes people raise with how many posts raise each one, links to the best posts, and engagement
- **Only real posts about the topic:** job ads, internship posts and posts that name the topic once in passing are left out.
- **Budget first:** it counts the posts for free, tells you the cost, and stops at the limit you set.

## Example

**Input:**
> "Who is posting about data enrichment on LinkedIn? Show me the most engaged voices and the themes."

**Output:**

| | Result |
|---|---|
| Posts in 6 months | 1,899 mention data enrichment |
| Really about it | 15 of the 40 most-liked, 2,651 reactions |
| Biggest voices | Maja Voje (author, GTM Strategist) 90.1k followers, Brigitta Ruha (Growth Today) 21.9k, Katya Rozenoer (Blastra) 12.2k, Liz Fulham (TAMI) 8.1k |
| Themes | Which tools to stack (5 posts), AI doing the enrichment (3), accuracy and stale records (3), price and contracts (2), privacy and data rules (2) |
| Credits used | 28: 40 posts at 0.5, 8 author lookups at 1 |

## How it works

1. Counts every original post that mentions the topic in the last 6 months, for free, and asks before going further.
2. Reads the most-liked posts up to your limit, keeps the ones that are really about the topic, and looks up the top authors.
3. Groups what they say into themes for the report and draws the biggest voices.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Who is posting about data enrichment on LinkedIn? Show me the most engaged voices and the themes."

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Who is posting about data enrichment on LinkedIn? Show me the most engaged voices and the themes."

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Crustdata tools used

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Every call puts its arguments inside `params`.

| Tool | What it does |
|------|-------------|
| `crustdata_social_post_search` | Counts the posts for free, then reads the most-liked ones |
| `crustdata_people_enrich_v2` | Followers, title, company and photo for the top authors |

## Evals

See [evals/evals.json](evals/evals.json).
