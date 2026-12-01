# Portfolio Monitoring

See what changed at your portfolio companies: headcount, executive moves, new rounds and hiring, then get alerts, powered by [Crustdata](https://crustdata.com)'s company and people data.

![Portfolio update for five companies](examples/portfolio-monitoring.png)

## What it does

- **Input:** a list of company websites and a window. For example five portfolio companies, last 90 days.
- **Output:** a dashboard with one row per company, plus the data behind it:
  - a one-year headcount trend
  - new funding rounds, checked on the web
  - executive hires (and where they came from) and departures (and where they went)
  - new job postings
- **Clean data:** only verified profiles count, titles must read like an executive, internal moves are not departures, and a broken headcount history is flagged instead of drawn as a cliff.
- **Alerts:** turns the list into a watch that notifies you on new rounds, new C-level hires and headcount changes.

## Example

**Input:**
> "What changed at sierra.ai, harvey.ai, elevenlabs.io, mistral.ai and clay.com in the last 90 days?"

**Output:**

| | Result |
|---|---|
| Window | Aug 27 to Nov 27, 2026 |
| New rounds | Sierra $1.75B, Mistral $3.49B, Harvey $550M, Clay $115M |
| Exec hires | Sierra CFO from Pinterest, Harvey Chief Research Officer from Microsoft AI, ElevenLabs CFO from Adyen |
| Exec departures | Mistral CISO; Clay Head of GTM Engineering to Anthropic |
| New job postings | 120 to 504 per company |
| Credits used | 4.5 |

## How it works

1. Finds each company by its website and asks before going further.
2. Reads headcount history, the last round, and verified executives who joined or left in the window, plus new job postings.
3. Checks each round on the web, draws one row per company, and offers to set up alerts for the same list.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "What changed at sierra.ai, harvey.ai, elevenlabs.io, mistral.ai and clay.com in the last 90 days?"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "What changed at sierra.ai, harvey.ai, elevenlabs.io, mistral.ai and clay.com in the last 90 days?"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`. The skills use its tools mode.

## Evals

See [evals/evals.json](evals/evals.json).
