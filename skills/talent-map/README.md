# Talent Map

See where a role works in any city, powered by [Crustdata](https://crustdata.com)'s people data: the companies that employ them, how senior they are, how long they have been in their job, and where they came from.

![Backend engineers in Berlin](examples/backend-engineers-berlin.png)

## What it does

- **Input:** a role and a city. For example "backend engineers in Berlin".
- **Output:** a talent map image and the numbers behind it:
  - the top employers as bubbles with logos, sized by how many people hold the role there
  - seniority split and where they worked before
  - in the chat report: time in current job, company size, schools, skills and languages
- **Budget first:** it counts the pool before it spends anything, tells you the cost, and stops at the limit you set.

## Example

**Input:**
> "Talent map of backend engineers in Berlin"

**Output:**

| | Result |
|---|---|
| People | 528 at 302 companies |
| Top employers | HelloFresh 20, N26 18, GitLab 15, SumUp 10, SoundCloud 10 |
| Seniority | 9% lead, 58% senior, 34% mid |
| 2 to 4 years in job | 176 people |
| Worked before at | HelloFresh, Delivery Hero, Babbel |
| Studied at | TU Berlin, HTW Berlin, Hasso Plattner Institute |
| Credits used | 16.8 |

## How it works

1. Counts everyone whose current title matches the role in that city, using Crustdata's people search, and asks before going further.
2. Pulls verified profiles only, up to your limit, and removes interns, students and freelancers.
3. Groups them by employer, seniority, tenure, past company, school and skill, and draws the map.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Talent map of backend engineers in Berlin"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Talent map of backend engineers in Berlin"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp`.

## Evals

See [evals/evals.json](evals/evals.json).
