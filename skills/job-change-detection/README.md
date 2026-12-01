# Job Change Detection

Find the contacts in your CRM who no longer work at the company on file, and where they went, powered by [Crustdata](https://crustdata.com)'s people data.

![6 of 10 contacts have left](examples/ten-crm-contacts.png)

## What it does

- **Input:** a list of contacts, each a name and the company you have on file (a domain works best).
- **Output:** one status per contact:
  - still there, with their current title
  - moved, with the new company, new title, when they left and when they started
  - left, with no new role listed
- **Stale count:** how many of your contacts are out of date.
- **Real jobs only:** board seats and advisory roles do not count as working somewhere.
- **Budget first:** it tells you the cost before it starts and stops at the limit you set.

## Example

**Input:**
> "Which of these CRM contacts no longer work at the company we have on file? Where are they now?"

**Output (10 contacts, 6 stale):**

| Contact | On file | Now |
|---|---|---|
| Kevin Weil | OpenAI, left Apr 2026 | Co-founder & CEO, Warp Sciences |
| Keith Rabois | Founders Fund, left Jan 2024 | Managing Director, Khosla Ventures |
| Mira Murati | OpenAI, left Sep 2024 | CEO, Thinking Machines Lab |
| Brian Niccol | Chipotle, left Aug 2024 | Chair & CEO, Starbucks |
| Bret Taylor | Salesforce, left Jan 2023 | Co-founder, Sierra |
| Mike Krieger | Instagram, left 2018 | Anthropic, since May 2024 |
| Brian Chesky, Dylan Field, Satya Nadella, Karri Saarinen | | Still there |

Credits used: 0.57.

## How it works

1. Matches each company on file using Crustdata's company search.
2. Finds each contact who ever worked there using Crustdata's people search, verified profiles only.
3. Compares their current jobs with the company on file and reports who moved, where and when.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Which of these CRM contacts no longer work at the company we have on file? Where are they now?"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Which of these CRM contacts no longer work at the company we have on file? Where are they now?"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp` (tools mode).

## Evals

See [evals/evals.json](evals/evals.json).
