# Lead Routing

Route every signup by company size, powered by [Crustdata](https://crustdata.com)'s company data: each email gets a segment (enterprise, mid-market or self-serve) and an owner, from a rule config you can edit.

![Every signup, routed by company size](examples/five-signups.png)

## What it does

- **Input:** a list of signup emails, and optionally your own thresholds and reps.
- **Output:** for each email the company, its headcount, a segment and an owner, plus:
  - a ready rule config, [`snippets/routing-rules.json`](snippets/routing-rules.json)
  - a Node function, [`snippets/route.mjs`](snippets/route.mjs), that applies it to every new signup in your app
- **Safe by default:** personal emails and unknown domains go to a fallback segment, owners rotate round-robin, and any lookup error still routes the lead.

## Example

**Input:**
> "Route these five signups by company size and give each an owner"

**Output:**

| Signup | Company | Segment | Owner |
|---|---|---|---|
| •••@datadoghq.com | Datadog | Enterprise (1,000+) | Enterprise AE 1 |
| •••@ramp.com | Ramp | Enterprise (1,000+) | Enterprise AE 2 |
| •••@posthog.com | PostHog | Mid-market (100 to 999) | Mid-market AE |
| •••@linear.app | Linear | Mid-market (100 to 999) | Mid-market AE |
| •••@resend.com | Resend | Self-serve (under 100) | Product-led (no rep) |

Credits used: 0.21.

## How it works

1. Finds the company behind each email domain with Crustdata's company search.
2. Puts it in the first segment whose minimum headcount it reaches (1,000+, 100+, everyone else).
3. Hands it to the next owner in that segment, round-robin.

## Use it in your app

Copy both files from [`snippets/`](snippets/) into your backend, edit the rules, set `CRUSTDATA_API_KEY`, and call it on signup:

```js
import { route } from './route.mjs';

const { segment, owner } = await route(user.email); // { segment: 'Enterprise', owner: 'Enterprise AE 1', ... }
```

It caches by domain, so a second signup from the same company makes no call.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "Route these signups by company size: enterprise, mid-market or self-serve, and give each an owner"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "Route these signups by company size: enterprise, mid-market or self-serve, and give each an owner"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp` (tools mode).

## Evals

See [evals/evals.json](evals/evals.json).
