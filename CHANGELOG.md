# Changelog

All notable changes to this plugin will be documented here.

## 1.11.2

- Bulk work in the bundled skills and the Cursor rule `crustdata-tool-selection` uses
  `crustdata_run_batch` (read the rows with `crustdata_read_result`) in place of the retired
  `crustdata_batch_person_identify` and `crustdata_batch_person_search`. Skills that still named the
  retired `crustdata_web_search` call `crustdata_web_search_v2`.

## 1.11.0

- The `crustdata` MCP server moves to `https://mcp.crustdata.com/mcp`, which serves one typed tool
  per operation (`crustdata_company_identify_v2`, `crustdata_people_search_db_v2`, ...) in place of
  Code Mode's `list_tools`, `get_schema` and `execute`. The bundled skills call those tools directly.
- 33 new skills, for 42 in all. The [README](README.md) lists every one.
- The Cursor rule `crustdata-tool-selection` now describes the typed tools and which one to reach for.
- `/crustdata:login` signs in at `mcp.crustdata.com` too. You may be asked to sign in again after
  updating; run `/crustdata:login` once more if skill sync stops picking up new skills.

## 1.10.6

- The plugin descriptions, the README and the bundled skill READMEs give Crustdata coverage as
  1B+ profiles and 60M+ companies. Tools and inputs are unchanged.

## 1.10.3

- The `crustdata` MCP server points at `https://install.crustdata.com/mcp` again. The 1.10.2 entry
  below was wrong: `https://install.crustdata.com/mcp` keeps serving Code Mode (`list_tools`,
  `get_schema`, `execute`), and no typed-tool switch is coming. `https://install.crustdata.com/mcp/code`
  serves the same Code Mode and keeps working, so 1.10.2 installs need no action.

## 1.10.2

- The `crustdata` MCP server points at `https://install.crustdata.com/mcp/code`, the Code Mode
  surface the bundled skills are written for. `https://install.crustdata.com/mcp` will serve one typed
  tool per operation instead.

## 1.10.1

- The Cursor rule now matches the server. It names `feedback`, and tells the agent to open
  every script with `// user query:`, call `list_tools` and `get_schema` directly, pass
  arrays to `in_`-style builders, and preview alerts with `preview: true`, not `watch_preview`.
- The Cursor manifest no longer uses `..` in its MCP path, which Cursor's checklist rejects.
- The Cursor Marketplace description now says what you can do: people and company search, enrichment, job postings, social posts and contact data.

## 1.10.0

- Bundles the **Social Connections** skill: see who a person knows from one LinkedIn URL, and why each name is on the list.

## 1.8.0

- Skill sync runs in Claude Code only. Codex, Cursor, Grok and Muse read the bundled skills from
  the package instead.
- `/crustdata:login` and `/crustdata:skills` say so on those clients rather than storing a
  credential nothing reads.

## 1.6.0

- When the session-start sync installs, updates or removes a skill, Claude says so in one line at the start of its first reply. Until now the update was silent.
- An updated skill that ships a `CHANGELOG.md` gets its entries for that update read out too.

## 1.5.0

- `/crustdata:skills` lists what is installed on this machine and what else your account can have.
- `/crustdata:reload-skills` is now `/crustdata:skills sync`, so the skill commands live in one place.

## 1.4.0

- `/crustdata:reload-skills`: the mid-session sync for Claude Desktop, which has no built-in
  `/reload-skills`. Prints one line, worst first, and says when a new session is needed.
- Command files declare `allowed-tools`, without which Claude Code aborted the command before it
  ran and reported success. `/crustdata:login` had never run in a published version because of
  this; CI now fails a command file that omits it.
- The hook and the commands resolve the credential and plugin root through one shared module, so
  a command syncs as the same caller as the hook beside it.

## 1.3.0

- `/crustdata:login` for skill sync: the browser sign-in (or an API key pasted on the same page)
  stores a token in `~/.crustdata/credentials.json`, which the SessionStart hook reads when
  `CRUSTDATA_API_KEY` is not set. Claude only; Grok keeps the env var, and the MCP tools stay on
  the client's own OAuth.

## 0.6.0

- Cursor installs from this bundle. `.cursor-plugin/plugin.json` and `.cursor-mcp.json`
  ship alongside the Claude and Codex manifests, so one repo now serves all three clients
  and the separate Cursor plugin repo is retired.
- Every vendor manifest is generated from `plugin.meta.json`, so identity and version
  cannot drift between clients.

## 0.5.2

- Added `.codex-plugin/plugin.json` and `.agents/plugins/marketplace.json`, making the
  bundle installable from Codex and submittable to the OpenAI plugin directory.

## Cursor plugin 1.0.0 (initial release, previously versioned separately)

- Added the `crustdata` MCP server backed by Crustdata's hosted MCP (`https://install.crustdata.com/mcp`).
- Auth uses OAuth via Crustdata sign-in. No API key to configure.
- Added `crustdata-tool-selection` rule: how to drive the Code Mode server (`list_tools` / `get_schema` / `execute`) and which tool to reach for, cheapest correct path first.
- Bundled Crustdata's public skills catalog (the skills published at crustdata/skills).
