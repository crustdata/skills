# Competitive Landscape

Put your company next to 3 to 5 competitors, powered by [Crustdata](https://crustdata.com)'s company, people and job data: how big each team is, how fast it grows, what they hire for, how they are funded, and who senior they just brought in.

![Ramp vs Brex, Mercury and Airwallex](examples/ramp-vs-fintech.png)

## What it does

- **Input:** your company domain and 3 to 5 competitor domains. For example "ramp.com vs brex.com, mercury.com, airwallex.com, navan.com".
- **Output:** a side-by-side grid with logos for you and up to three competitors, and a report with the rest:
  - verified team size and how much it changed in 12 months
  - the team split by function: engineering, sales, marketing, customer success, product, operations
  - open roles posted in the last 90 days, by function, so you see what each one is investing in
  - funding, checked on the web: last round, acquisition or IPO
  - in the report: senior people who joined from other companies in the last 6 months, and where they came from
- **Numbers you can trust:** only verified profiles are counted, internal promotions are not counted as hires, and no funding figure is shown unless it was confirmed.
- **Budget first:** it tells you the cost before it starts and stops at the limit you set.

## Example

**Input:**
> "Size up ramp.com against brex.com, mercury.com, airwallex.com and navan.com"

**Output:**

| | Ramp | Brex | Mercury | Airwallex |
|---|---|---|---|---|
| Team | 2,079 | 1,386 | 1,212 | 1,991 |
| Change in a year | +26% | +8% | +23% | +30% |
| Sales / engineering share | 18% / 21% | 22% / 19% | 7% / 23% | 24% / 15% |
| Jobs posted, 90 days | 332, mostly sales | 181, mostly engineering | 195, mostly engineering | 1,112, mostly sales |
| Latest funding | $1.85B at $60B (reported, Oct 2026) | Acquired by Capital One (Apr 2026) | $200M Series D (May 2026) | $320M Series H (Jun 2026) |

The run also covered Navan. The chat report lists it, plus the senior people each company hired from outside.

Credits used: 3.15.

## How it works

1. Finds each company by its domain and tells you the cost before going further.
2. Counts verified employees by function, who joined and who left, groups their job postings by function, and finds senior people who joined from outside.
3. Checks each company's funding on the web and draws the comparison grid.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Size up ramp.com against brex.com, mercury.com, airwallex.com and navan.com"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Size up ramp.com against brex.com, mercury.com, airwallex.com and navan.com"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`. The skills use its tools mode.

## Evals

See [evals/evals.json](evals/evals.json).
