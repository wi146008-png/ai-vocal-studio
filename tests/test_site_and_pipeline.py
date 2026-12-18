"""Unit tests for site contract validation and page generator."""
from __future__ import annotations

import unittest
from pathlib import Path

from scripts.validate_site import validate

ROOT = Path(__file__).resolve().parent.parent


class TestSiteAndRules(unittest.TestCase):
    def test_agents_and_claude_md_exist(self) -> None:
        self.assertTrue((ROOT / "AGENTS.md").exists())
        self.assertTrue((ROOT / "CLAUDE.md").exists())

    def test_site_validation_passes(self) -> None:
        errors = validate()
        self.assertEqual(errors, [], f"Validation errors found: {errors}")


if __name__ == "__main__":
    unittest.main()
