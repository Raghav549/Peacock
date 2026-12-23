"""Every operand of a compiled image is replaced by wrong values; only PEACOCK errors may come out."""
import copy
import io
import tempfile
import unittest

from peacock.compiler.bytecode import BytecodeError, verify_image
from peacock.compiler.pipeline import compile_source
from peacock.runtime.artifact import image_from_bytes, image_to_bytes
from peacock.runtime.errors import RuntimeError_
from peacock.runtime.host import HostPolicy
from peacock.runtime.vm import VM
from tests.compiler.test_function_values import EXPECTED, PROGRAM
from tests.support import read_example

WRONG = (["क"], {"क": 1}, None, True, -1, 0, 1, 3, 10 ** 30, 1.5, "\ud800", "नास्ति")


class ImageOperandTests(unittest.TestCase):
    def test_wrong_operands_never_raise_python_errors(self):
        checked = executed = 0
        sources = [PROGRAM] + [read_example(f"{name}.सूत्र") for name in ("tour", "xor", "native", "viparyaya")]
        with tempfile.TemporaryDirectory() as root:
            for source in sources:
                image = compile_source(source).image
                seen = set()
                for name, function in image["functions"].items():
                    for index, instruction in enumerate(function["code"]):
                        for operand in range(len(instruction)):
                            if (instruction[0], operand) in seen:
                                continue
                            seen.add((instruction[0], operand))
                            for value in WRONG:
                                damaged = copy.deepcopy(image)
                                damaged["functions"][name]["code"][index][operand] = value
                                checked += 1
                                try:
                                    verify_image(damaged)
                                    executed += 1
                                    VM(damaged, HostPolicy(max_steps=20_000, root=root), stdout=io.StringIO()).run()
                                except (BytecodeError, RuntimeError_):
                                    pass
        self.assertGreater(checked, 1000)
        self.assertGreater(executed, 100)

    def test_function_values_survive_serialisation(self):
        image = image_from_bytes(image_to_bytes(compile_source(PROGRAM).image))
        text = io.StringIO()
        VM(image, stdout=text).run()
        self.assertEqual(text.getvalue(), EXPECTED)


if __name__ == "__main__":
    unittest.main()
