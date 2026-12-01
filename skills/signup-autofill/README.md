# Signup Autofill

Pre-fill your signup form from the email alone, powered by [Crustdata](https://crustdata.com)'s company and people data: name, job title, company, company size and industry, with a copy-paste Node snippet for your backend.

![One email fills the whole form](examples/ramp-signup.png)

## What it does

- **Input:** a signup email, or a list of them. For example `alex.rivera@yourcompany.com`.
- **Output:** the fields your form can pre-fill:
  - first name, last name, job title and seniority
  - company name and domain, company size, industry, country
- **For your app:** a Node 18+ snippet that makes the same two API calls with a timeout and falls back to an empty form on any error, so signup never waits on enrichment.
- **Careful matching:** personal emails (gmail, outlook) are skipped, the person must currently work at the email's company, and shared hosts like notion.so never match a random workspace.

## Example

**Input:**
> "A user signed up with their Ramp work email. What can I pre-fill on my signup form?"

**Output:**

| Field | Pre-filled |
|---|---|
| Full name | Eric Glyman |
| Job title | Co-Founder, Co-CEO |
| Company | Ramp (ramp.com) |
| Company size | 1,001-5,000 (2,909 people) |
| Industry | Financial Services |
| Country | USA |
| Credits used | 0.06 |

## How it works

1. Finds the company that owns the email's domain with Crustdata's company search.
2. Finds the person with the name in the email who currently works there, using people search on verified profiles.
3. Returns the form fields, and leaves any field it can't fill empty instead of guessing.

## Use it in your app

Copy [`snippets/autofill.mjs`](snippets/autofill.mjs) into your backend, set `CRUSTDATA_API_KEY`, and call it when the email field loses focus:

```js
import { autofill } from './autofill.mjs';

const fields = await autofill(req.body.email); // { firstName, lastName, jobTitle, company, companySize, industry, ... }
```

Run it server side only, since it holds your API key. Cache results by domain.

## Setup

### Claude.ai (web), Claude Desktop or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
5. Ask: "A user signed up with alex.rivera@yourcompany.com. What can I pre-fill on my signup form?"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Ask: "A user signed up with alex.rivera@yourcompany.com. What can I pre-fill on my signup form?"

Only want the data tools without the skills? Go to **Customize > Connectors > Add custom connector** and paste `https://mcp.crustdata.com/mcp` (tools mode).

## Evals

See [evals/evals.json](evals/evals.json).
