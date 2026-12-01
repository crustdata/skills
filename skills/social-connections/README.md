# Social Connections

Paste one LinkedIn URL and get a ranked list of the people that person knows, each with the reason they are on it. Powered by [Crustdata](https://crustdata.com)'s real-time people, company and post data.

## What it does

- **Input:** one LinkedIn profile URL, plus anything you want to focus on ("who at Stripe", "leave out weak matches")
- **Output:** a spreadsheet (`.xlsx`) with one row per person, tiered A to D by how strong the evidence is
- **Every row says why.** "Worked on the same team 2019-2021", "commented on their post about the launch". Never "seems related"
- **Sliced by where people work now.** A filterable people tab, plus a tab that counts each current employer by tier
- **Works for any career.** Engineers, recruiters, founders, sellers, academics. The profile decides where to look

You never see someone's real connection list, and neither does this. It rebuilds it from overlap (jobs, teams, schools, labs) and from who engages with the person online.

## Example

**Input:**
> "Who does linkedin.com/in/&lt;their-profile&gt; know? I mostly care about who's at Stripe now."

**Output (excerpt from the tier A tab, names made up):**

| Tier | Name | Works at now | Why they're here |
|---|---|---|---|
| A | Priya Raman | Stripe | Same payments team 2019-2021; commented on their post about the launch |
| A | Marco Silva | Stripe | Co-authored a paper with them in 2016; same lab at university |
| B | Dana Fox | Plaid | Same company and function 2020-2022 |
| C | Sam Ortiz | Stripe | Same company, overlapping years, different function |

Plus a summary tab, a by-employer tab ("Stripe: 14 people, 3 in tier A"), and a coverage tab that says which sources were searched and what was left out.

## How it works

1. **Reads the person's history.** Crustdata's people data gives their jobs, teams, schools and posts, and Claude picks the places their network most likely came from
2. **Searches each one.** Crustdata finds who overlapped with them, and who engages with their posts, and every match is kept only with a named reason
3. **Scores and ships.** People found through several independent routes rise to the top, each row is matched to where that person works today, and the spreadsheet is written

Before the big search steps, Claude tells you roughly how many credits the run will use and waits for your go-ahead. At the end it offers optional next steps, priced first: work emails for the strongest matches (when your plan includes contact data), and a watch that tells you when they change jobs or when someone new tags the person.

## Setup

### Claude.ai (web), Claude Desktop, or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills` and install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
4. Go to **Customize > Connectors > Add custom connector**
5. Paste `https://mcp.crustdata.com/mcp` and click **Add**, then sign in when asked
6. Ask: "Who does linkedin.com/in/dvdhsu know?"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Run `claude mcp add --transport http crustdata https://mcp.crustdata.com/mcp`
4. Run `/crustdata:social-connections https://www.linkedin.com/in/<their-profile>`

A busy profile is a long job. Claude Code runs the searches side by side, which is the fastest way to use it. Elsewhere they run one after another.

For agent frameworks and backend jobs, see the [MCP docs](https://docs.crustdata.com/for-agents/mcp).

## Crustdata tools used

| Tool | What it does | Expected cost |
|------|-------------|------|
| `crustdata_people_enrich_v2` | The person's profile, and where each match works now | 1 credit per profile |
| `crustdata_company_identify_v2` | Turns each employer into an exact company id | 0.2 credits per company |
| `crustdata_people_search_db_v2` / `crustdata_batch_person_search` | Who overlapped with them at each job and school | About 0.23 credits per person found |
| `crustdata_social_post_search` | Posts that tag them | Counts free, 0.5 credits per post |
| `crustdata_social_posts_v2` | Who commented on their own posts (optional; offered only when your plan includes it) | 1 credit per post, plus 5 per 100 comments |
| `crustdata_web_search_v2` / `crustdata_web_fetch_v2` | Papers, patents, panels and press that name them together | 1 credit per 10 results / 1 credit per page |
| `crustdata_autocomplete_person_v2` | Resolves exact filter values | Free |
| `crustdata_people_contact_enrich` / `crustdata_batch_person_contact_enrich` | Work emails for the people you pick (optional; offered only when your plan includes it) | 1 credit per person |
| `crustdata_watch_create` | Alerts on job changes or new posts tagging them (optional) | 5 credits per job-change alert, 2 per new post |

Expected costs are standard list prices; your plan's rates may differ, and Claude reads your account's rates before quoting. A focused run (a few angles and the person's top posts) costs about 30 to 40 credits. A full run with every angle and every match tied to a current employer can pass 150. Most of it goes to the overlap searches and the employer lookup. Calls that return nothing are free. Without the post tools the skill still runs on work and school history, and says what it skipped.

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json). The merge, scoring and spreadsheet scripts have offline checks in [`evals/test_merge.py`](./evals/test_merge.py).
