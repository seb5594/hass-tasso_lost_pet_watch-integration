"""Static checks that need no Home Assistant installation."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMPONENT = ROOT / "custom_components" / "tasso_tierregister"


class IntegrationLayout(unittest.TestCase):
    def test_manifest_domain_matches_folder_and_constants(self):
        manifest = json.loads((COMPONENT / "manifest.json").read_text())
        self.assertEqual(manifest["domain"], COMPONENT.name)
        self.assertIn(f'DOMAIN = "{COMPONENT.name}"', (COMPONENT / "const.py").read_text())

    def test_manifest_uses_the_home_assistant_pets_category(self):
        manifest = json.loads((COMPONENT / "manifest.json").read_text())
        self.assertEqual(manifest["categories"], ["pets"])

    def test_compatibility_matrix_covers_five_years_and_probes_older_releases(self):
        settings = json.loads((ROOT / ".github" / "ha-compatibility.json").read_text())
        self.assertIs(settings["five_year"], True)
        self.assertIs(settings["probe_backwards"], True)

    def test_translations_mirror_strings(self):
        strings = json.loads((COMPONENT / "strings.json").read_text())
        english = json.loads((COMPONENT / "translations/en.json").read_text())
        self.assertEqual(strings, english)


if __name__ == "__main__":
    unittest.main()
