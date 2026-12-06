#!/usr/bin/env python3
"""Keep graph and imported-store values inert in generated and local HTML."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_viewer import script_safe_json  # noqa: E402


class ViewerSafetyTests(unittest.TestCase):
    def test_embedded_json_cannot_terminate_its_script_element(self):
        value = {
            "name": '</script><script>alert("xss")</script>&',
            "separator": "\u2028\u2029",
        }
        encoded = script_safe_json(value)
        self.assertNotIn("<", encoded)
        self.assertNotIn(">", encoded)
        self.assertNotIn("&", encoded)
        self.assertIn(r"\u003c", encoded)
        self.assertIn(r"\u2028", encoded)
        self.assertEqual(json.loads(encoded), value)

    def test_templates_use_text_sinks_not_html_sinks(self):
        for relative in (
                "templates/viewer.template.html",
                "templates/simulation.template.html"):
            with self.subTest(template=relative):
                source = (ROOT / relative).read_text(encoding="utf-8")
                self.assertNotIn(".innerHTML", source)
                self.assertIn(".textContent", source)

    def test_shipped_viewer_has_no_html_sink(self):
        # The generated artifact is what a judge opens; checking only the
        # template let a stale viewer.html keep an innerHTML sink while this
        # suite stayed green.
        source = (ROOT / "viewer.html").read_text(encoding="utf-8")
        self.assertNotIn(".innerHTML", source)
        self.assertIn(".textContent", source)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)
