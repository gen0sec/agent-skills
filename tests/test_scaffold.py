import base64
import json
import re
import unittest
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class MarketplaceTest(unittest.TestCase):
    def setUp(self):
        path = ROOT / ".claude-plugin" / "marketplace.json"
        self.assertTrue(path.is_file(), f"missing {path}")
        self.data = json.loads(path.read_text())

    def test_marketplace_has_name_owner_and_plugins(self):
        self.assertTrue(self.data["name"])
        self.assertTrue(self.data["owner"]["name"])
        self.assertTrue(self.data["plugins"])

    def test_plugin_source_is_inside_the_repository(self):
        for plugin in self.data["plugins"]:
            self.assertTrue(plugin["name"])
            self.assertTrue(plugin["description"])
            source = plugin["source"]
            self.assertIsInstance(source, str)
            self.assertTrue(source.startswith("./"), source)
            self.assertTrue((ROOT / source).is_dir(), source)

    def test_plugin_names_are_unique(self):
        names = [p["name"] for p in self.data["plugins"]]
        self.assertEqual(len(names), len(set(names)))


class ReadmeTest(unittest.TestCase):
    def test_readme_documents_both_install_paths(self):
        text = (ROOT / "README.md").read_text()
        self.assertIn("/plugin marketplace add gen0sec/agent-skills", text)
        self.assertIn("~/.claude/skills", text)


MCP_URL = "https://mcp.gen0sec.com/mcp"
AGENTS = ("Cursor", "VS Code", "OpenAI Codex CLI", "Gemini CLI", "Windsurf")


def mcp_section():
    text = (ROOT / "README.md").read_text()
    heading = "### Connect the MCP server in other agents"
    assert heading in text, "missing the MCP section"
    return text.split(heading, 1)[1].split("\n### ", 1)[0].split("\n## ", 1)[0]


def fenced(section, lang):
    return re.findall(r"```" + lang + r"\n(.*?)```", section, re.DOTALL)


class McpSectionTest(unittest.TestCase):
    def setUp(self):
        self.section = mcp_section()

    def test_json_snippets_parse_and_name_the_url(self):
        blocks = fenced(self.section, "json")
        self.assertEqual(len(blocks), 3)
        for block in blocks:
            data = json.loads(block)
            self.assertEqual(block.count(MCP_URL), 1, block)
            self.assertIn(MCP_URL, json.dumps(data))

    def test_toml_snippet_parses_and_names_the_url(self):
        try:
            import tomllib
        except ImportError:
            self.skipTest("tomllib needs Python 3.11")
        (block,) = fenced(self.section, "toml")
        data = tomllib.loads(block)
        self.assertEqual(data["mcp_servers"]["gen0sec"]["url"], MCP_URL)

    def test_gemini_command_names_the_url(self):
        self.assertIn(
            f"gemini mcp add --transport http gen0sec {MCP_URL}", self.section
        )

    def test_no_key_shaped_value(self):
        for word in (
            "Authorization",
            "Bearer",
            "api_key",
            "headers",
            "GEN0SEC_API_KEY=",
        ):
            self.assertNotIn(word, self.section)

    def test_each_agent_has_a_label(self):
        for agent in AGENTS:
            self.assertRegex(self.section, rf"(?m)^(\*\*|#### ){re.escape(agent)}")

    def test_copilot_cli_is_left_out(self):
        self.assertNotIn("Copilot CLI", self.section)

    def test_the_cursor_deeplink_decodes_to_the_same_config(self):
        (link,) = re.findall(r"cursor://\S+?(?=[)\s>]|$)", self.section)
        query = urllib.parse.parse_qs(urllib.parse.urlparse(link).query)
        self.assertEqual(query["name"], ["gen0sec"])
        config = json.loads(base64.b64decode(query["config"][0]))
        self.assertEqual(config, {"url": MCP_URL})

    def test_the_section_says_oauth_and_the_api_key_variable(self):
        self.assertIn("OAuth", self.section)
        self.assertIn("GEN0SEC_API_KEY", self.section)


if __name__ == "__main__":
    unittest.main()
