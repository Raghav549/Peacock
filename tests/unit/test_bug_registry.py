import json
import unittest
from collections import Counter

from tests.support import REPO_ROOT

FIELDS = {"id", "title", "severity", "subsystem", "status", "reproduction", "root_cause", "fix", "tests"}


class BugRegistryTests(unittest.TestCase):
    def test_entries_are_complete_and_name_real_tests(self):
        registry = json.loads((REPO_ROOT / "docs" / "bugs" / "registry.json").read_text(encoding="utf-8"))
        bugs = registry["bugs"]
        self.assertEqual([k for k, n in Counter(b["id"] for b in bugs).items() if n > 1], [])
        for bug in bugs:
            self.assertLessEqual(FIELDS, set(bug), bug.get("id"))
            self.assertIn(bug["severity"], registry["severity"], bug["id"])
            self.assertIn(bug["status"], ("open", "fixed"), bug["id"])
            if bug["status"] == "fixed":
                self.assertTrue(bug["tests"], bug["id"])
            for name in bug["tests"]:
                suite = unittest.defaultTestLoader.loadTestsFromName(name)
                self.assertGreater(suite.countTestCases(), 0, name)
                self.assertFalse(any("_FailedTest" in str(t) for t in _flatten(suite)), name)


def _flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _flatten(item)
        else:
            yield item


if __name__ == "__main__":
    unittest.main()
