# Gen0Sec agent skills

Agent skills for the [Gen0Sec](https://gen0sec.com) platform, plus the Gen0Sec
MCP server. A skill is a folder with a `SKILL.md` that an agent loads when a
task matches its description. The `gen0sec` plugin for
[Claude Code](https://claude.com/product/claude-code) and GitHub Copilot CLI
gives you all of them. The plugin lives in
[`plugins/gen0sec`](plugins/gen0sec).

## Skills

| Skill | Use it to |
|---|---|
| [`gen0sec-management-api`](plugins/gen0sec/skills/gen0sec-management-api/SKILL.md) | Read and change workspace rules through the Gen0Sec Management API: access rules and lists, firewall, smart firewall, WAF and WAF rate-limit rules, and managed rule settings. |
| [`gen0sec-rules`](plugins/gen0sec/skills/gen0sec-rules/SKILL.md) | Write and check Gen0Sec rule expressions (Wirefilter) for the WAF and the smart firewall, validated with the Gen0Sec MCP server before you use them. |

## Install

### Any agent

Use the [skills CLI](https://github.com/vercel-labs/skills). It copies the
skills into the agent you pick:

```sh
npx skills add gen0sec/agent-skills -y
```

To install one skill:

```sh
npx skills add gen0sec/agent-skills --skill gen0sec-rules -y
```

The skills CLI copies only the skills. `gen0sec-rules` needs the Gen0Sec MCP
server: see the next section.

### Connect the MCP server in other agents

The skills CLI copies only the skills. `gen0sec-rules` needs the Gen0Sec MCP
server at `https://mcp.gen0sec.com/mcp`. It is a remote HTTP server that signs
you in with OAuth, so no key goes in any config below. The Management API
skill still reads `GEN0SEC_API_KEY` from the environment in every agent.

#### Cursor

Add this to `~/.cursor/mcp.json`, or to `.cursor/mcp.json` in a project:

```json
{ "mcpServers": { "gen0sec": { "url": "https://mcp.gen0sec.com/mcp" } } }
```

Or use the [install link](cursor://anysphere.cursor-deeplink/mcp/install?name=gen0sec&config=eyJ1cmwiOiJodHRwczovL21jcC5nZW4wc2VjLmNvbS9tY3AifQ%3D%3D).
Docs: [MCP](https://docs.grok.com/build/agents-window/mcp) and
[install links](https://docs.grok.com/build/agents-window/mcp/install-links).

#### VS Code with GitHub Copilot

Add this to `.vscode/mcp.json`:

```json
{ "servers": { "gen0sec": { "type": "http", "url": "https://mcp.gen0sec.com/mcp" } } }
```

Docs: [MCP servers in VS Code](https://code.visualstudio.com/docs/copilot/customization/mcp-servers).

#### OpenAI Codex CLI

Add this to `~/.codex/config.toml`:

```toml
[mcp_servers.gen0sec]
url = "https://mcp.gen0sec.com/mcp"
```

Then sign in with `codex mcp login gen0sec` (add `--no-browser` on a headless
machine). Docs: [Codex MCP](https://learn.chatgpt.com/docs/extend/mcp?surface=cli).

#### Gemini CLI

```sh
gemini mcp add --transport http gen0sec https://mcp.gen0sec.com/mcp
```

Then run `/mcp auth gen0sec` inside Gemini CLI. The browser sign-in needs a
local browser. Docs: [MCP servers](https://geminicli.com/docs/tools/mcp-server/).

#### Windsurf

Add this to `~/.codeium/windsurf/mcp_config.json`:

```json
{ "mcpServers": { "gen0sec": { "serverUrl": "https://mcp.gen0sec.com/mcp" } } }
```

Docs: [Cascade MCP](https://docs.devin.ai/windsurf/plugins/cascade/mcp).

### Claude Code plugin

```sh
claude plugin marketplace add gen0sec/agent-skills
claude plugin install gen0sec@gen0sec
```

The plugin bundles the MCP server, so installing it connects the server.

### GitHub Copilot CLI

```sh
copilot plugin marketplace add gen0sec/agent-skills
copilot plugin install gen0sec@gen0sec
```

### The installer for Claude Code

Run the installer:

```sh
curl -fsSL https://raw.githubusercontent.com/gen0sec/agent-skills/main/install.sh | sh
```

It adds this repository as a plugin marketplace, installs the
`gen0sec` plugin, and connects the Gen0Sec MCP server at
`https://mcp.gen0sec.com/mcp`. The plugin declares that server in its
`plugin.json`, so installing the plugin is what connects it. Running the
installer twice changes nothing.

Then:

1. Set `GEN0SEC_API_KEY` in your shell profile and restart your shell. Never
   paste the key into a chat. The installer never asks for it.
2. In Claude Code, run `/mcp` and sign in to the `gen0sec` server. The MCP
   server signs you in with OAuth and needs no key.

Pass flags after `sh -s --`:

```sh
curl -fsSL https://raw.githubusercontent.com/gen0sec/agent-skills/main/install.sh | sh -s -- --no-mcp
```

| Flag | Effect |
|---|---|
| `--no-skill` | Do not install the plugin. Only connect the MCP server with `claude mcp add`. |
| `--no-mcp` | Do not run `claude mcp add`. The plugin still bundles the MCP server; toggle it off in `/mcp` if you do not want it. |
| `--scope user\|project` | Where to install. The default is `user`. |
| `--dry-run` | Print the commands and change nothing. |
| `--force` | Let the copy fallback overwrite a different installed skill. |
| `-h`, `--help` | Show the usage. |

Without the `claude` CLI on `PATH`, the installer prints where to get Claude
Code and, unless you pass `--no-skill`, copies every skill into
`~/.claude/skills/` (`.claude/skills/` with `--scope project`). It refuses to
overwrite a different copy without `--force`. The copy has no MCP server.

### The manual commands

The installer runs these:

```sh
claude plugin marketplace add gen0sec/agent-skills --scope user
claude plugin marketplace update gen0sec
claude plugin install gen0sec@gen0sec --scope user
```

With `--no-skill` it runs this instead, unless a server named `gen0sec`
exists:

```sh
claude mcp add --transport http --scope user gen0sec https://mcp.gen0sec.com/mcp
```

Inside Claude Code, the plugin commands are
`/plugin marketplace add gen0sec/agent-skills`,
`/plugin marketplace update gen0sec` and
`/plugin install gen0sec@gen0sec`.

### By copying skills

```sh
git clone https://github.com/gen0sec/agent-skills.git
cp -r agent-skills/plugins/gen0sec/skills/* ~/.claude/skills/
```

Use `.claude/skills/` inside a project to share the skills with that project
only. A copied skill has no MCP server, so `gen0sec-rules` needs the server
from the `--no-skill` command above.

### Renamed plugin

The plugin was called `gen0sec-management-api` and is now `gen0sec`, with
every skill in this repository. The marketplace was called `gen0sec-skills`
and is now `gen0sec`, so the install id is `gen0sec@gen0sec`. The installer
removes the old marketplace and plugin for you. A project or local install is
removed only for the project the installer runs in. To move by hand:

```sh
claude plugin uninstall gen0sec@gen0sec-skills --scope user
claude plugin marketplace remove gen0sec-skills
claude plugin marketplace add gen0sec/agent-skills
claude plugin install gen0sec@gen0sec
```

Restart Claude Code afterwards. Without this, you would keep two `gen0sec`
plugins and two MCP servers.

### Uninstall

```sh
claude plugin uninstall gen0sec --scope user
claude plugin marketplace remove gen0sec
claude mcp remove gen0sec            # only if you added the server with --no-skill
rm -rf ~/.claude/skills/gen0sec-*    # only if you copied the skills
```

## Credentials

Skills never ask for a secret in the conversation. The Management API skill
reads its API key from the `GEN0SEC_API_KEY` environment variable. Set it in
your shell before you start Claude.

## Development

```sh
make help      # list the targets
make test      # run the tests
make lint      # static checks
```

### Releases

The plugin version lives in
`plugins/gen0sec/.claude-plugin/plugin.json` only; the
marketplace entry does not repeat it. Bump `version` by hand in the commit
that releases a change, because Claude Code updates an installed plugin only
when its version changes. `make lint` runs `claude plugin validate --strict`
on the marketplace and on the plugin when the `claude` CLI is on `PATH`.

Some tests compare the skill with the public Management API specification
and need network access. They fail in CI when the specification cannot be
fetched.

## License

Apache-2.0. See [LICENSE](LICENSE).
