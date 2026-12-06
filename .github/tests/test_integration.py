"""Static checks that need no Home Assistant installation."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMPONENT = ROOT / "custom_components" / "lost_pet_watch"


class IntegrationLayout(unittest.TestCase):
    def test_manifest_domain_matches_folder_and_constants(self):
        manifest = json.loads((COMPONENT / "manifest.json").read_text())
        self.assertEqual(manifest["domain"], COMPONENT.name)
        self.assertIn(f'DOMAIN = "{COMPONENT.name}"', (COMPONENT / "const.py").read_text())

    def test_manifest_uses_the_home_assistant_pets_category(self):
        manifest = json.loads((COMPONENT / "manifest.json").read_text())
        self.assertEqual(manifest["categories"], ["pets"])

    def test_domain_rename_produces_one_hacs_zip_at_the_new_path(self):
        hacs = json.loads((ROOT / "hacs.json").read_text())
        manifests = list((ROOT / "custom_components").glob("*/manifest.json"))
        self.assertEqual(hacs["filename"], "lost_pet_watch.zip")
        self.assertEqual(len(manifests), 1)
        self.assertEqual(manifests[0].parent, COMPONENT)
        self.assertFalse((ROOT / "custom_components" / "tasso_tierregister").exists())

    def test_card_source_uses_the_new_name_and_preserves_old_card_alias(self):
        source = (COMPONENT / "www" / "lost-pet-watch-card.js").read_text()
        self.assertIn('customElements.define("lost-pet-watch-card"', source)
        self.assertIn('customElements.define("tasso-tierregister-card"', source)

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
