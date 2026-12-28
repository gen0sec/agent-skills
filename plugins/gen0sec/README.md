# Gen0Sec plugin

Skills and the Gen0Sec MCP server for the [Gen0Sec](https://gen0sec.com)
platform.

| Part | What it does |
|---|---|
| [`gen0sec-management-api`](skills/gen0sec-management-api/SKILL.md) | Read and change workspace rules through the Gen0Sec Management API. It reads its API key from `GEN0SEC_API_KEY`. |
| [`gen0sec-rules`](skills/gen0sec-rules/SKILL.md) | Write and check WAF and smart firewall rule expressions. |
| `gen0sec` MCP server | `https://mcp.gen0sec.com/mcp`. It signs you in with OAuth. |

To install it, see the
[repository README](https://github.com/gen0sec/agent-skills#install).
