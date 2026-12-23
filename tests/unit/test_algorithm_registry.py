import json
import re
import unittest

from tests.support import REPO_ROOT

FIELDS = ("id", "name", "title", "functions", "class", "work", "author", "date", "locus", "references", "rule", "note")


class AlgorithmRegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = json.loads((REPO_ROOT / "research" / "algorithms.json").read_text(encoding="utf-8"))
        self.source = (REPO_ROOT / self.registry["module"]).read_text(encoding="utf-8")

    def test_every_library_function_is_registered_once(self):
        module = re.search(r"^प्रकरण (\S+)", self.source, re.M).group(1)
        declared = re.findall(rf"^कार्य {module}_([^\s(]+)\(", self.source, re.M)
        self.assertEqual(len(declared), len(re.findall(r"^कार्य ", self.source, re.M)), "a function has no module prefix")
        listed = [name for entry in self.registry["algorithms"] for name in entry["functions"]]
        self.assertEqual(sorted(listed + self.registry["helpers"]), sorted(declared))

    def test_entries_are_complete_and_cite_the_bibliography(self):
        keys = set(re.findall(r"^@\w+\{([^,]+),", (REPO_ROOT / "research" / "references.bib").read_text(encoding="utf-8"), re.M))
        entries = self.registry["algorithms"]
        self.assertEqual([e["id"] for e in entries], [f"GAN-{i:03}" for i in range(1, len(entries) + 1)])
        self.assertEqual(len({e["name"] for e in entries}), len(entries))
        for entry in entries:
            with self.subTest(entry["id"]):
                self.assertEqual(tuple(entry), FIELDS)
                self.assertIn(entry["class"], self.registry["classes"])
                self.assertTrue(entry["references"] and entry["rule"] and entry["author"] and entry["date"])
                self.assertLessEqual(set(entry["references"]), keys)

    def test_every_algorithm_is_tested(self):
        text = (REPO_ROOT / (self.registry["tests"].replace(".", "/") + ".py")).read_text(encoding="utf-8")
        for entry in self.registry["algorithms"]:
            for name in entry["functions"]:
                self.assertTrue(f".{name}(" in text or f'"{name}(' in text, f"{entry['id']}: {name} is not tested")


if __name__ == "__main__":
    unittest.main()
