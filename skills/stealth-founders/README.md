# Stealth Founders

Spot founders before they launch, powered by [Crustdata](https://crustdata.com)'s people data: who left the companies you care about and now says Stealth, Founder or Building something new.


## What it does

- **Input:** a talent pool. For example "senior people who left OpenAI, Anthropic or Google DeepMind in the last 12 months".
- **Output:** the founders in that pool and the list behind them:
  - each person's prior company and role
  - where they are now: stealth, or the new company and their title
  - pairs who look like co-founders: the same new company, or years together at an earlier employer
  - what was removed and why (still employed, older side projects, new regular jobs)
- **Budget first:** it counts the pool before it spends anything, tells you the cost, and stops at the limit you set.

## Example

**Input:**
> "Senior people who left OpenAI, Anthropic or Google DeepMind in the last 12 months and now found a company"

**Output:**

| | Result |
|---|---|
| Matched the search | 347 people |
| Passed the checks | 58: 26 still in stealth, 32 with a named company |
| Co-founding together | 3 pairs at the same new company |
| Shown, checked in the press | Andrew Dai (Elorian), Kevin Weil (Warp Sciences), Thore Graepel (Metis Reasoning), Junhyuk Oh (Ineffable Intelligence) |
| Removed | 289: not senior, older founder titles, new regular jobs, still employed |
| Credits used | 10.44 |

Stealth founders are counted and listed for you in chat; shared images only show companies that have been announced.

## How it works

1. Counts everyone who left those companies in the window and now has a founder-type title, using Crustdata's people search, and asks before going further.
2. Pulls verified profiles only, up to your limit, and re-checks each person: a real exit, a new founder title, no new regular job.
3. Finds co-founder overlaps and draws the founders whose companies are announced.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Senior people who left OpenAI, Anthropic or Google DeepMind in the last 12 months and now found a company"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Senior people who left OpenAI, Anthropic or Google DeepMind in the last 12 months and now found a company"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Evals

See [evals/evals.json](evals/evals.json).
