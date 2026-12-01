# Email Enrichment

Find the person behind any email address, or find emails and phone numbers for a list of people. Powered by [Crustdata](https://crustdata.com)'s 1B+ profile database.

## What it does

**Email to person.** Give it email addresses: work, .edu, or personal (Gmail, Yahoo, Outlook). Get back each person's name, title, company, and profile link.

**Person to email.** Give it names with companies, or profile links. Get back business emails, personal emails, or phone numbers, each with a deliverability status.

Every match is checked before it reaches you. A work email only counts if the person actually works (or worked) at that company and the name fits the address. Anything uncertain is labeled, never guessed.

When it's done, it offers next steps, priced first: contact info for the people it found, and an alert when any of them change jobs.

## Example

**Input:**
```
kayla@openai.com
talling@lamppostgroup.com
rkoning@hbs.edu
jashojit@gmail.com
info@acme.com
```

**Output:**

| email | person | title | company | status |
|-------|--------|-------|---------|--------|
| kayla@openai.com | Kayla Wood | Communications | OpenAI | verified |
| talling@lamppostgroup.com | Ted Alling | Managing Partner | Lamp Post Group (former) | verified |
| rkoning@hbs.edu | Rem Koning | Associate Professor | Harvard Business School | verified |
| jashojit@gmail.com | Jashojit Roy | CEO | | name-verified |
| info@acme.com | | | | role address |

## How it works

1. **Looks up each address** in Crustdata's people and company data, and identifies the company behind every work domain.
2. **Checks every match**: the name has to fit the address, and for work emails the person has to have worked at that company. Misses get a second pass through name and company search, then a web lookup.
3. **Writes a CSV** with a status on every row, plus a summary of what was found and what it cost.

## Setup

### Claude.ai (web), Claude Desktop, or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills` and install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))
4. Go to **Customize > Connectors > Add custom connector**
5. Paste `https://mcp.crustdata.com/mcp` and click **Add**, then sign in when asked
6. Paste your email list or upload a CSV, and ask: "Who are these people?"

### Claude Code (CLI)

1. Run `claude plugin marketplace add crustdata/skills`
2. Run `claude plugin install crustdata@crustdata-plugin`
3. Run `claude mcp add --transport http crustdata https://mcp.crustdata.com/mcp`
4. Ask: "Enrich the emails in my_emails.csv"

## Crustdata tools used

| Tool | What it does | Expected cost |
|------|-------------|------|
| `crustdata_person_identify` / `crustdata_batch_person_identify` | Finds the person behind an email address | 1 credit per match |
| `crustdata_company_identify_v2` | Finds the company behind an email domain | 0.2 credits per company |
| `crustdata_people_enrich_v2` | Confirms where a matched person has worked | 1 credit per person |
| `crustdata_people_search_db_v2` | Finds people by name and company | 0.03 credits per result by name, 0.23 with a company |
| `crustdata_web_search_v2` | Web lookup for addresses the database misses | 1 credit per search |
| `crustdata_people_contact_enrich` / `crustdata_batch_person_contact_enrich` | Business emails, personal emails, phone numbers (when your plan includes contact data) | 1 credit per business email, 2 per personal email, 2 per phone |
| `crustdata_watch_create` | Job-change alerts on the people you choose (optional) | 5 credits per change alert |
| `crustdata_credit_costs` / `crustdata_account_endpoints_v2` | Reads your rates and what your plan includes | Free |

Expected costs are standard list prices; your plan's rates may differ. Lookups that find nothing are free. Identifying 10 emails typically costs about 15 credits. The skill shows an estimate and asks before any run above about 25 credits.

## Evals

Test cases in [`evals/evals.json`](./evals/evals.json) cover email-to-person across work, .edu and personal addresses (including wrong-person matches that must be rejected), and person-to-email from names and from profile links.

See [SKILL.md](./SKILL.md) for the full methodology.
