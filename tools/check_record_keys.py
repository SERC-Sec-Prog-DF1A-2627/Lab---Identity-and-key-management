"""Run from the repository root with python3 tools/check_record_keys.py."""

import unittest

from record_keys import key_for_read


class KeySelectionTests(unittest.TestCase):
    def test_old_record_keeps_its_version(self):
        self.assertEqual(key_for_read("v1", {"v1", "v2"}), "v1")

    def test_new_record_uses_its_version(self):
        self.assertEqual(key_for_read("v2", {"v1", "v2"}), "v2")

    def test_missing_or_retired_reference_fails(self):
        for version in ("", "v1", "unknown"):
            with self.subTest(version=version):
                with self.assertRaises(ValueError):
                    key_for_read(version, {"v2"})


if __name__ == "__main__":
    unittest.main()
