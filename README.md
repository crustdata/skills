# Crustdata Skills

Open-source skills for [Claude.ai](https://claude.ai), [Claude Desktop](https://claude.ai/download), [Claude Code](https://docs.anthropic.com/en/docs/claude-code/skills), [OpenAI Codex](https://developers.openai.com/codex), [Grok Build](https://docs.x.ai/build), and [Muse Code](https://dev.meta.ai/docs/muse-code), powered by [Crustdata](https://crustdata.com)'s real-time B2B data APIs. Each skill is a ready-to-use AI workflow for sales, recruiting, and growth tasks. No coding required.

## Skills

| Skill | What it does |
|-------|-------------|
| [Email Enrichment](./skills/email-enrichment/) | Find verified emails for a list of people, or identify the person behind an email |
| [Candidate Sourcing](./skills/candidate-sourcing/) | Find engineers for an open role and draft the outreach to each one |
| [Sales Prospecting](./skills/sales-prospecting/) | Build a list of companies worth selling to, and rank the ones you already have |
| [Account Research](./skills/account-research/) | Learn how a company works before you call it: who runs it, what they run on |
| [ICP Builder](./skills/icp-builder/) | Turn one LinkedIn URL into the customer profile every other skill reads |
| [Warm-Path Deal Workspace](./skills/warm-path-workspace/) | See who decides at an account, and who on your team can introduce you |
| [Meeting Prep](./skills/meeting-prep/) | Walk into today's calls knowing who you're talking to |
| [Sales Outreach](./skills/sales-outreach/) | Write the cold email, opening on something the person actually did |
| [Social Connections](./skills/social-connections/) | See who a person knows from one LinkedIn URL, and why each name is on the list |
| [Candidate Shortlist](./skills/candidate-shortlist/) | Get a ranked shortlist for a role, with proof of work per candidate and a budget you set |
| [Talent Map](./skills/talent-map/) | See where a role works in a city: top employers, seniority, tenure, schools and skills |
| [Talent Flow](./skills/talent-flow/) | See who a company hired and lost, where they came from and where they went |
| [Startup Growth Tracker](./skills/startup-growth-tracker/) | The fastest-growing startups in a sector or city by 6-month headcount, fake growth removed, with last round |
| [Founder Research](./skills/founder-research/) | One startup in, its founding team out: past companies, exits, schools, experience and who backed them |
| [Portfolio Monitoring](./skills/portfolio-monitoring/) | Portfolio domains in, what changed out: headcount trend, exec hires and departures, new rounds, job openings |
| [CRM Enrichment](./skills/crm-enrichment/) | Fill in industry, size, funding, HQ, title and seniority for every domain and contact in your CRM |
| [Job Change Detection](./skills/job-change-detection/) | Which CRM contacts no longer work at the company on file, where they went and when |
| [Company Autocomplete](./skills/company-autocomplete/) | Add a company field that suggests real companies with logo and domain as the user types |
| [Signup Autofill](./skills/signup-autofill/) | Turn a signup email into the name, job title, company, company size and industry your form can pre-fill |
| [Lead Routing](./skills/lead-routing/) | Give every signup email a segment and an owner from company size: enterprise, mid-market or self-serve |
| [Signup Enrichment](./skills/signup-enrichment/) | Who is behind every signup email: name, title, company size and funding, ranked by fit for sales |
| [Hiring Signals](./skills/hiring-signals/) | Accounts hiring for what you sell right now, ranked by open roles and recency, with the hiring manager |
| [Funding Signals](./skills/funding-signals/) | Companies in your market that just raised, with amount, lead investor, headcount and 1-2 likely buyers each |
| [Lookalike Companies](./skills/lookalike-companies/) | 3 to 5 of your best customers in, a ranked list of similar companies out, with why each one matches |
| [Contact Finder](./skills/contact-finder/) | Business email, personal email and phone for a list of candidates, priced before you spend and capped |
| [Reference Check](./skills/reference-check/) | Who actually worked with a candidate: colleagues who overlapped, ranked by months together and seniority |
| [Target Accounts](./skills/target-accounts/) | Every company that fits your ICP, ranked by growth, with headcount, last round and open roles |
| [Champion Tracking](./skills/champion-tracking/) | Who changed jobs in the last few months, where they went, and whether the new company fits your ICP |
| [Org Chart](./skills/org-chart/) | A company and a team in, its leaders by level out: most senior leader, VPs and directors, with faces |
| [Executive Search](./skills/executive-search/) | A leadership brief in, a ranked slate out: leaders who already did the job, with the growth they ran as proof |
| [Hiring Intel](./skills/hiring-intel/) | A role and a city in: who is hiring for it right now, the pay in the posts and how long the jobs stay open |
| [Talent Poaching](./skills/talent-poaching/) | A company and a team in: its people ranked by tenure signals, each with a plain reason |
| [Social Listening](./skills/social-listening/) | Give it a topic and see who posts about it on LinkedIn, the most engaged voices and the themes they raise |
| [Tech Stack Prospecting](./skills/tech-stack-prospecting/) | Name a tool and your ideal customer, and get the companies that use it, split by size, fastest growing first |
| [Competitive Landscape](./skills/competitive-landscape/) | Your company vs 3 to 5 rivals: team size, growth, sales vs engineering, open roles, funding, senior hires |
| [Buyer Outreach](./skills/buyer-outreach/) | Describe your ideal customer, get buyers at the best-fit companies, their work emails and a draft for each |
| [Market Map](./skills/market-map/) | Map any sector: its companies grouped into 4 to 6 sub-categories, with headcount, total raised and growth |
| [Stealth Founders](./skills/stealth-founders/) | Spot founders before they launch: people who left top companies and now say Stealth, Founder or Building |
| [Team Health](./skills/team-health/) | Check a startup's team: headcount trend, who joined and left by team, senior exits, tenure and open roles |
| [Warm Intros](./skills/warm-intros/) | Match every leader at a target account to the teammate who really worked with them, and draft the intro ask |
| [Relationship Map](./skills/relationship-map/) | See which leaders at an account worked together before, where each came from, and who knows your customers |
| [Account Signals](./skills/account-signals/) | For each target account, the strongest dated buying signal of the last 30 days, who to contact and an opener |

*More skills coming soon.*

---

## Getting started

Install the plugin. It carries the Crustdata connector (1B+ profiles, 60M+ companies) and every skill in the table above, so there is nothing else to set up.

### Claude.ai, Claude Desktop, or Cowork

1. Open **Customize** in the left sidebar, then the **Plugins** tab
2. Click **Add**, then **Add marketplace**
3. Enter the repository `crustdata/skills`
4. Install the **Crustdata** plugin ([step-by-step guide](https://support.claude.com/en/articles/13837440-use-plugins-in-claude))

### Claude Code

```bash
claude plugin marketplace add crustdata/skills
claude plugin install crustdata@crustdata-plugin
```

### Codex

```bash
codex plugin marketplace add crustdata/skills
codex plugin add crustdata@crustdata-plugin
```

Then start a new thread: Codex picks up a plugin's skills and tools at session start. Needs Codex 0.152 or newer. `/plugins` lists what is installed and `/skills` the skills it found; each one is also callable directly as `$crustdata:sales-prospecting`.

### Muse Code

Muse installs a plugin from a directory rather than a marketplace, so clone the bundle
first. The management commands are behind an experimental flag; what they install runs
without it.

```bash
git clone https://github.com/crustdata/skills
MUSE_EXPERIMENTAL_PLUGINS=1 muse plugins install ./skills --scope user
MUSE_EXPERIMENTAL_PLUGINS=1 muse plugins approve crustdata
MUSE_EXPERIMENTAL_PLUGINS=1 muse plugins enable crustdata
```

`muse skills list --source plugin` shows what it picked up, and the connector comes with
the plugin, so there is nothing to add separately.

Verified on Muse 1.3.0; earlier builds install nothing and say nothing. Plugins also roll
out per install, so if `muse plugins --help` says the command is not available in this
build, yours does not have them yet whatever the version says. The subsystem is beta and
the commands may change.

### Grok Build

Not in the xAI plugin catalog yet, and Grok has no documented way to add a marketplace of
its own, so there is no install today. Add the connector on its own — see
[Just the data, without the skills](#just-the-data-without-the-skills) — and copy any skill
folder from `skills/` into `.grok/skills/`.

### Cursor

Install the connector on its own for now: follow [Just the data, without the skills](#just-the-data-without-the-skills) below, then copy any skill folder you want from `skills/` into `.cursor/skills/` in your project. Cursor reads `SKILL.md` from there natively. The Cursor Marketplace listing currently installs an older build whose bundled rule names tools the server no longer serves.

The plugin is pure Node with no native dependencies, and runs the same on macOS, Linux, Windows, and WSL. It needs Node 22 or newer on your `PATH`.

### Signing in

The first time the agent uses a Crustdata tool it asks you to connect. Your browser opens, you sign in, and the connection is reused every session after. There's no API key to paste. In Codex, `codex mcp login crustdata` starts the same sign-in on demand.

That covers the tools. **The skills granted to your account need one more step**, because the sign-in above is held by the client and the hook that installs skills cannot read it:

```
/crustdata:login
```

Your browser opens on Crustdata's authorization page. Sign in there, or paste an API key on the same page if your account has no browser sign-in — either way you land in the same place, and your skills install at the start of your next session.

If you would rather not sign in at all, set `CRUSTDATA_API_KEY` in your environment instead; it takes precedence over anything `/crustdata:login` stores, so a scripted install keeps working untouched. Without either, the plugin's bundled skills still work and nothing else is installed.

Skill sync is Claude only. Codex, Cursor, Grok and Muse read the bundled skills straight from the package and sync nothing, so none of them needs a credential for this.

### Getting an update mid-session

Your granted skills refresh on their own at the start of every session, and when one was installed, updated or removed, Claude tells you in its first reply, with the changelog entries for that update when the skill ships one. If we ship a new version while you are working and you want it now:

```
/crustdata:skills sync
```

It syncs and prints one line saying what changed. Claude Code has a built-in
`/reload-skills`; Claude Desktop does not, which is why the plugin carries its own. Whether
the files are picked up without a restart is the client's call, so if a skill does not show
up straight away, start a new session.

### Just the data, without the skills

Inside Claude, add Crustdata as a connector instead: **Customize > Connectors > Add custom connector**, then paste `https://mcp.crustdata.com/mcp`.

The same endpoint works from your own code, for agent frameworks and backend jobs where a browser sign-in isn't practical. Point any MCP client at it and pass your API key as a bearer token:

```json
{
  "mcpServers": {
    "crustdata": {
      "type": "streamable-http",
      "url": "https://mcp.crustdata.com/mcp",
      "headers": { "Authorization": "Bearer YOUR_API_KEY" }
    }
  }
}
```

Full reference in the [MCP docs](https://docs.crustdata.com/for-agents/mcp).

---

## Structure

```
.claude-plugin/   plugin and marketplace manifests, for Claude
.codex-plugin/    plugin manifest, for Codex
.cursor-plugin/   plugin manifest, for Cursor
.grok-plugin/     plugin manifest, for Grok Build
.muse-plugin/     plugin manifest, for Muse Code — carries its own connector
.agents/plugins/  marketplace catalog, for Codex
.mcp.json         the Crustdata connector (Claude, Codex)
.cursor-mcp.json  the Crustdata connector (Cursor)
plugin.meta.json  the source every manifest above is generated from
assets/           logo and icons
rules/            Cursor rules
skills/           one folder per skill above
hooks/            session hook, syncs your skills at startup
commands/         /crustdata:login and /crustdata:skills
scripts/          what those commands run
tests/            plugin tests
```

One bundle serves every client: the connector, the skills and every manifest ship together and always carry the same version.

## License

MIT. See [LICENSE](./LICENSE).

---

Built on [Crustdata](https://crustdata.com), the public data layer for AI and humans.
