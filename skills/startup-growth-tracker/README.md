# Startup Growth Tracker

Find the startups in a sector or city that are growing fastest by headcount, with fake growth removed, powered by [Crustdata](https://crustdata.com)'s company and people data.

![Breakout AI infra startups, seed to Series A](examples/ai-infra-growth.png)

## What it does

- **Input:** a sector in plain words or a city, plus funding stages. For example "AI infra, seed to Series A".
- **Output:** a ranked chart of the fastest-growing startups by 6-month headcount growth, plus the rows behind it:
  - head count six months ago and now
  - the last funding round, checked on the web
  - open job postings
- **Clean numbers:** every company is checked against the people behind it, so growth made of fake profiles, title farms or a tiny starting team is removed, and the removals are listed.
- **Budget first:** it counts the field before it spends anything, tells you the cost, and stops at the limit you set.

## Example

**Input:**
> "Which AI infra startups at seed to Series A grew headcount fastest in the last 6 months?"

**Output:**

| | Result |
|---|---|
| Field | 2,811 seed to Series A companies that grew 20%+ |
| Top three | RadixArk +340% (15 to 66), Ornn +131%, 4Minds +118% |
| Removed | 4 grew from under 10 people, 1 title farm, 1 off-sector, 1 unconfirmed round |
| Hiring | All eight have open roles |
| Credits used | 9.06 |

## How it works

1. Counts the startups that match the stage and growth filters, ranks the ones closest to your sector, and asks before going further.
2. Checks the top of the list against the profiles of the people who work there and drops growth that does not hold up.
3. Checks each round on the web and draws the top six as a ranked chart with logos.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Which AI infra startups at seed to Series A grew headcount fastest in the last 6 months?"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Which AI infra startups at seed to Series A grew headcount fastest in the last 6 months?"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`. The skills use its tools mode.

## Evals

See [evals/evals.json](evals/evals.json).
