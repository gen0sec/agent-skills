"""Tests for the plugin manifest, the marketplace entry and the skills."""

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "gen0sec"
SKILLS = PLUGIN / "skills"
MANIFEST = PLUGIN / ".claude-plugin" / "plugin.json"
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
MAX_FILE = 5 * 1024 * 1024
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
RESERVED = {"claude-code-marketplace", "claude-plugins-official", "anthropic"}

TOOL_VERBS = ("validate", "get", "fetch", "list")
TOOL_RE = re.compile(r"`((?:{})_[a-z0-9_]+)`".format("|".join(TOOL_VERBS)))
PROMPT_RE = re.compile(r"`([a-z0-9]+(?:_[a-z0-9]+)*_prompt)`")
URI_RE = re.compile(r"\b([a-z]+context://[a-z-]+)")


def allowed_mcp_names():
    names = set()
    for line in (ROOT / "tests" / "mcp_tools.txt").read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            kind, _, name = line.partition(" ")
            assert kind in {"tool", "resource", "prompt"}, line
            names.add(name)
    return names


def named_mcp_items(text):
    return (
        set(TOOL_RE.findall(text))
        | set(PROMPT_RE.findall(text))
        | set(URI_RE.findall(text))
    )


def skill_dirs():
    return sorted(p for p in SKILLS.iterdir() if p.is_dir())


class ManifestTest(unittest.TestCase):
    def setUp(self):
        self.assertTrue(MANIFEST.is_file(), f"missing {MANIFEST}")
        self.m = json.loads(MANIFEST.read_text())

    def test_name_is_kebab_and_not_reserved(self):
        self.assertEqual(self.m["name"], "gen0sec")
        self.assertRegex(self.m["name"], KEBAB)
        self.assertNotIn(self.m["name"], RESERVED)

    def test_display_name_version_and_description(self):
        self.assertEqual(self.m["displayName"], "Gen0Sec")
        self.assertIsInstance(self.m["version"], str)
        self.assertRegex(self.m["version"], r"^\d+\.\d+\.\d+$")
        self.assertGreater(len(self.m["description"]), 40)

    def test_author_and_links(self):
        self.assertEqual(self.m["author"]["name"], "Gen0Sec")
        for key in (
            "homepage",
            "repository",
            "documentationUrl",
            "supportUrl",
            "privacyPolicyUrl",
            "termsOfServiceUrl",
        ):
            self.assertRegex(self.m[key], r"^https://[a-z0-9.-]+(/\S*)?$", key)
        self.assertRegex(self.m["author"]["url"], r"^https://")

    def test_keywords(self):
        self.assertTrue(self.m["keywords"])
        for word in self.m["keywords"]:
            self.assertIsInstance(word, str)

    def test_icon_exists_inside_the_plugin_and_is_small(self):
        icon = self.m["icon"]
        self.assertTrue(icon.startswith("./"), icon)
        path = (PLUGIN / icon).resolve()
        self.assertTrue(path.is_relative_to(PLUGIN), icon)
        self.assertTrue(path.is_file(), icon)
        self.assertLess(path.stat().st_size, MAX_FILE)

    def test_license_matches_the_license_file(self):
        self.assertEqual(self.m["license"], "Apache-2.0")
        text = (ROOT / "LICENSE").read_text()
        self.assertIn("Apache License", text)
        self.assertIn("Version 2.0", text)

    def test_the_plugin_ships_the_same_license(self):
        copy = PLUGIN / "LICENSE"
        self.assertTrue(copy.is_file(), f"missing {copy}")
        self.assertEqual(copy.read_bytes(), (ROOT / "LICENSE").read_bytes())

    def test_declares_the_mcp_server_without_a_credential(self):
        self.assertEqual(
            self.m.get("mcpServers"),
            {"gen0sec": {"type": "http", "url": "https://mcp.gen0sec.com/mcp"}},
        )


class PluginFolderTest(unittest.TestCase):
    def test_holds_the_plugin_and_no_root_only_file(self):
        for name in (".claude-plugin/plugin.json", "skills", "assets", "README.md"):
            self.assertTrue((PLUGIN / name).exists(), name)
        for name in (
            "install.sh",
            "Makefile",
            "tests",
            "scripts/gen_operations.py",
            ".github",
            ".mcp.json",
        ):
            self.assertFalse((PLUGIN / name).exists(), name)


class MarketplaceEntryTest(unittest.TestCase):
    def setUp(self):
        self.market = json.loads(MARKETPLACE.read_text())
        self.m = json.loads(MANIFEST.read_text())

    def test_one_entry_named_like_the_manifest(self):
        names = [p["name"] for p in self.market["plugins"]]
        self.assertEqual(names, [self.m["name"]])

    def test_entry_does_not_repeat_the_version(self):
        for plugin in self.market["plugins"]:
            self.assertNotIn("version", plugin)
        self.assertNotIn("version", self.market.get("metadata", {}))

    def test_entry_points_at_the_plugin_folder(self):
        source = self.market["plugins"][0]["source"]
        self.assertEqual(source, "./plugins/gen0sec")
        self.assertTrue((ROOT / source / ".claude-plugin" / "plugin.json").is_file())

    def test_marketplace_is_named_gen0sec(self):
        self.assertEqual(self.market["name"], "gen0sec")

    def test_manifest_points_at_the_renamed_repository(self):
        repo = "https://github.com/gen0sec/agent-skills"
        self.assertEqual(self.m["repository"], repo)
        self.assertEqual(self.m["homepage"], repo)
        self.assertEqual(self.m["version"], "0.3.0")

    def test_the_old_plugin_name_maps_to_the_new_one(self):
        self.assertEqual(
            self.market.get("renames"), {"gen0sec-management-api": "gen0sec"}
        )


class SkillsTest(unittest.TestCase):
    def test_there_are_skills(self):
        names = {p.name for p in skill_dirs()}
        self.assertLessEqual({"gen0sec-management-api", "gen0sec-rules"}, names)

    def test_no_symlinks_and_no_large_files(self):
        for path in ROOT.rglob("*"):
            if ".git" in path.relative_to(ROOT).parts:
                continue
            self.assertFalse(path.is_symlink(), path)
            if path.is_file():
                self.assertLess(path.stat().st_size, MAX_FILE, path)

    def test_readme_has_enough_words(self):
        words = (ROOT / "README.md").read_text().split()
        self.assertGreaterEqual(len(words), 40)

    def test_readme_names_the_plugin_and_the_rename(self):
        text = (ROOT / "README.md").read_text()
        self.assertIn("gen0sec@gen0sec", text)
        self.assertIn("`gen0sec-management-api`", text)
        self.assertIn("version", text.lower())

    def test_readme_shows_every_install_route(self):
        text = (ROOT / "README.md").read_text()
        for line in (
            "npx skills add gen0sec/agent-skills -y",
            "npx skills add gen0sec/agent-skills --skill gen0sec-rules -y",
            "claude plugin marketplace add gen0sec/agent-skills",
            "claude plugin install gen0sec@gen0sec",
            "copilot plugin marketplace add gen0sec/agent-skills",
            "copilot plugin install gen0sec@gen0sec",
        ):
            self.assertIn(line, text)

    def test_readme_names_the_old_repo_and_marketplace_only_in_the_note(self):
        text = (ROOT / "README.md").read_text()
        head, sep, note = text.partition("### Renamed plugin")
        self.assertTrue(sep)
        note = note.split("\n### ", 1)[0]
        self.assertIn("gen0sec-skills", note)
        rest = head + text.partition("### Renamed plugin")[2][len(note) :]
        self.assertNotRegex(rest, r"(?<!plugins/)gen0sec/skills")
        self.assertNotIn("gen0sec-skills", rest)

    def test_readme_does_not_reinstall(self):
        text = (ROOT / "README.md").read_text()
        self.assertNotIn("uninstall gen0sec-management-api", text)
        self.assertNotIn("2.1.275", text)


class MakeLintTest(unittest.TestCase):
    def lint_without_claude(self, ci):
        tools = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tools, ignore_errors=True)
        for tool in ("make", "ruff", "python3", "sh"):
            found = shutil.which(tool)
            if found is None:
                self.skipTest(f"{tool} not found")
            os.symlink(found, os.path.join(tools, tool))
        env = {"PATH": tools, "HOME": tools}
        if ci:
            env["CI"] = "true"
        return subprocess.run(
            ["make", "lint"],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_lint_fails_in_ci_when_claude_is_missing(self):
        proc = self.lint_without_claude(ci=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("claude not found", proc.stderr)

    def test_lint_skips_locally_when_claude_is_missing(self):
        proc = self.lint_without_claude(ci=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("skipping plugin validate", proc.stdout)


class McpNamesTest(unittest.TestCase):
    def test_every_named_tool_or_resource_is_deployed(self):
        allowed = allowed_mcp_names()
        seen = set()
        for skill in skill_dirs():
            for md in skill.rglob("*.md"):
                found = named_mcp_items(md.read_text())
                seen |= found
                for name in found:
                    self.assertIn(name, allowed, f"{md.relative_to(ROOT)}: {name}")
        self.assertTrue(seen, "no skill names an MCP tool")

    def test_the_rules_skill_names_the_validation_tools(self):
        text = (SKILLS / "gen0sec-rules" / "SKILL.md").read_text()
        for name in (
            "validate_waf_expression",
            "validate_waf_expression_with_tests",
            "get_rule_fields",
        ):
            self.assertIn(f"`{name}`", text)

    def test_a_fake_tool_is_caught(self):
        found = named_mcp_items("Call `validate_nothing` and read wafcontext://nope.")
        self.assertEqual(found, {"validate_nothing", "wafcontext://nope"})
        self.assertFalse(found & allowed_mcp_names())

    def test_a_fake_prompt_is_caught(self):
        found = named_mcp_items("Use `invented_rule_prompt` and `get_nothing`.")
        self.assertEqual(found, {"invented_rule_prompt", "get_nothing"})
        self.assertEqual(found & allowed_mcp_names(), set())

    def test_a_real_prompt_is_found_and_allowed(self):
        found = named_mcp_items("Use `natural_waf_rule_generation_prompt`.")
        self.assertEqual(found, {"natural_waf_rule_generation_prompt"})
        self.assertLessEqual(found, allowed_mcp_names())

    def test_the_allow_list_has_the_validation_tools(self):
        self.assertLessEqual(
            {"validate_waf_expression", "get_rule_fields", "wafcontext://fields"},
            allowed_mcp_names(),
        )


if __name__ == "__main__":
    unittest.main()
