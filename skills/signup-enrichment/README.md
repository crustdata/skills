# Signup Enrichment

Find out who is behind every signup email and who sales should call first, powered by [Crustdata](https://crustdata.com)'s company and people data.

![Six signups ranked by fit](examples/six-signups.png)

## What it does

- **Input:** a list of signup emails. Personal addresses (Gmail, Outlook) are skipped.
- **Output:** a ranked lead board:
  - the person: name, title, seniority, photo
  - the company: size range and last funding round
  - a fit score out of 100 with a badge: Call first, Good fit or Later
- **Checked matches:** every person must currently work at the email's company, or the row says so.
- **Your ideal customer:** set the company size band and the scores follow it.
- **Budget first:** it tells you the cost before it starts and stops at the limit you set.

## Example

**Input:**
> "Here are this week's signup emails. Who are they, and who should sales call first?"

**Output (sample run):**

The inputs below are sample first-name work emails at six public companies, described rather than listed. They are not real signups.

| Sample input | Person | Company | Fit |
|---|---|---|---|
| first-name email at figma.com | Dylan Field, Co-founder & CEO | Figma, 1,001-5,000 | 95 |
| first-name email at linear.app | Karri Saarinen, CEO | Linear, 51-200 | 95 |
| first-name email at resend.com | Zeno Rocha, Founder & CEO | Resend, 11-50 | 95 |
| first-name email at vercel.com | Guillermo Rauch, CEO | Vercel, 501-1,000 | 95 |
| first-name email at stripe.com | Patrick Collison, CEO | Stripe, 5,001-10,000 | 80 |
| first-name email at airbnb.com | Brian Chesky, Co-founder & CEO | Airbnb, 5,001-10,000 | 80 |

Credits used: 0.72.

## How it works

1. Finds the company behind each email domain using Crustdata's company search.
2. Finds the person from the name in the email at that company, and checks they still work there.
3. Scores each lead on seniority, company size, funding and how sure the match is, then ranks them.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Here are this week's signup emails. Who are they, and who should sales call first?"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Here are this week's signup emails. Who are they, and who should sales call first?"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp` (tools mode).

## Evals

See [evals/evals.json](evals/evals.json).
