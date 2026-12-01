# ICP Builder

Paste one LinkedIn URL and get your persona profile, inferred ICP, and writing voice, saved as config files your other GTM skills read. Powered by [Crustdata](https://crustdata.com)'s real-time people and company data.

## What it does

Give it your LinkedIn URL and it builds your GTM setup:

- **Who you are**: name, title, company, tenure, background from your profile
- **What you sell**: product and category from your company's data
- **Your inferred ICP**: industries, headcount, geography, funding stage, buyer titles, plus how many companies match it today. Labeled *inferred* and shown back to you for correction before anything is saved
- **Your writing voice**: tone and style derived from your actual posts, not a questionnaire
- **Two config files**: `config/persona-profile.md` and `config/gtm-config.md`, which the [sales-prospecting](../sales-prospecting) and [account-research](../account-research) skills read at startup

No interview. It never asks "what do you sell" or "who's your ICP". The URL answers that.

## Example

**Input:**
> "Build my ICP. My LinkedIn is linkedin.com/in/janedoe"

**Output:**

| Config section | What gets written |
|---|---|
| Identity | Jane Doe, VP Sales at Acme Analytics (since 2023) |
| What we sell | Product analytics for consumer mobile teams |
| Inferred ICP | Consumer mobile companies, 51-500 employees, Series A+; buyers: VP Product, Head of Growth. Labeled *inferred*, you correct it |
| Voice | Direct, short sentences, first-person; derived from her last 10 posts |
| Topics | Activation benchmarks, onboarding experiments |
| Stack | CRM: connected; Sequencer: none (draft-only mode) |

Then: "Here's who I think you are. Correct me if I'm off." You fix anything wrong, and both config files are written.

## How it works

1. **Optional stack question**: name your CRM, sequencer, and other tools, or skip everything. Skipped tools are recorded as draft-only: you get drafts and CSV exports instead of pushes into the tool
2. **One-URL enrichment**: Crustdata's person enrichment (profile and work history), company enrichment (what your company is and does), and social post APIs (your voice and topics) turn the URL into a persona. The ICP is derived from what your company sells and who typically buys it, checked against Crustdata's company data so every value returns results, labeled *inferred*, and shown back for correction
3. **Config written**: `config/persona-profile.md` and `config/gtm-config.md` land in your working directory; sales-prospecting, account-research, sales-outreach, and meeting-prep pick them up automatically. Optional: a weekly alert when new companies match your ICP, priced before anything runs

No Crustdata connection, or a thin profile? It takes 2-3 lines from you instead (name and role, what the company does, who you sell to) and writes the same files. It never runs a long interview.

## Setup

### Claude.ai (web), Claude Desktop, or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills` and install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
4. Go to **Customize > Connectors > Add custom connector**
5. Paste `https://mcp.crustdata.com/mcp` and click **Add**, then sign in when asked
6. Ask: "Set me up. Here's my LinkedIn: [your URL]"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Run `claude mcp add --transport http crustdata https://mcp.crustdata.com/mcp`
4. Ask: "Set me up. Here's my LinkedIn: [your URL]"

## Crustdata tools used

| Tool | What it does | Expected cost |
|------|-------------|------|
| `crustdata_people_enrich_v2` | Profile and work history for your URL | 1 credit |
| `crustdata_company_enrich_v2` | What your company is and does | 2 credits |
| `crustdata_company_identify_v2` | Resolves your company when the profile has no link to it | 0.2 credits |
| `crustdata_social_post_search` | Your recent posts, for voice and topics | 0.5 credits per post (10 max) |
| `crustdata_autocomplete_company_v2` | Filter-ready ICP values | Free |
| `crustdata_watch_create` | Sizes your ICP (preview, free); optional weekly alert on new companies that match it | Free to preview, 2 credits per new company if you turn it on |

Expected costs are standard list prices; your plan's rates may differ. A full setup typically costs about 8 credits. Calls that return nothing are free.

## Works with

- [sales-prospecting](../sales-prospecting): builds lists from the ICP this skill writes
- [account-research](../account-research): researches accounts with your persona as context

Both read `config/gtm-config.md` and `config/persona-profile.md` at startup and point back here when the config is missing.

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover the one-URL happy path, the no-connection fallback, refreshing an existing config, skipping the stack question, and a profile Crustdata can't find.

See [SKILL.md](./SKILL.md) for the full methodology.
