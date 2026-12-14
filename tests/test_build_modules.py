import json
import tempfile
import unittest
from pathlib import Path

from build_modules import build_modules


class BuildModulesTests(unittest.TestCase):
    def test_builds_files_in_configured_order(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "modules" / "de").mkdir(parents=True)
            (root / "modules" / "de" / "first.md").write_text("First\n", encoding="utf-8")
            (root / "modules" / "de" / "second.md").write_text("Second", encoding="utf-8")
            config_path = root / "build_config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "builds": [
                            {
                                "output": "nested/result.md",
                                "files": ["de/second.md", "de/first.md"],
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )

            outputs = build_modules(config_path, root)

            self.assertEqual(outputs, [root / "build" / "nested" / "result.md"])
            self.assertEqual(
                outputs[0].read_text(encoding="utf-8"),
                "Second\n\nFirst\n",
            )

    def test_rejects_source_paths_outside_modules(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            config_path = root / "build_config.json"
            config_path.write_text(
                json.dumps(
                    {"builds": [{"output": "result.md", "files": ["../outside.md"]}]}
                ),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "innerhalb von"):
                build_modules(config_path, root)

if __name__ == "__main__":
    unittest.main()
