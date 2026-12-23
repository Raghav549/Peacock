"""Function values, record methods and module-qualified calls, on every backend that has them."""
import io
import subprocess
import tempfile
import unittest
from pathlib import Path

from peacock.compiler.pipeline import compile_source
from peacock.runtime.vm import VM
from tests.native_toolchain import LINUX_X86_64, run_native, sankalak
from tests.support import expect_diagnostic, run_source

PROGRAM = """
संघटन क्रिया { नाम: अक्षरमाला, फलनम्: कार्य(दशमलव) -> दशमलव }
कार्य वर्गः(य: दशमलव) -> दशमलव { प्रत्यानय य * य; }
कार्य घनः(य: दशमलव) -> दशमलव { प्रत्यानय य * य * य; }
कार्य समाकलनम्(फ: कार्य(दशमलव) -> दशमलव, अन्तः: दशमलव, भागाः: पूर्णाङ्क) -> दशमलव {
    स्थापय ह = अन्तः / दशमलवीकरण(भागाः);
    स्थापय परिवर्तनीय यो = फ(०.०) + फ(अन्तः);
    प्रति क मध्ये १..भागाः {
        स्थापय परिवर्तनीय गुणः = २.०;
        यदि क % २ == १ { गुणः = ४.०; }
        यो += गुणः * फ(ह * दशमलवीकरण(क));
    }
    प्रत्यानय यो * ह / ३.०;
}
कार्य चिनु(घनः_वा: सत्यता) -> कार्य(दशमलव) -> दशमलव { यदि घनः_वा { प्रत्यानय घनः; } प्रत्यानय वर्गः; }
कार्य क्रमगुणितम्(क: पूर्णाङ्क) -> पूर्णाङ्क {
    यदि क < २ { प्रत्यानय १; }
    स्थापय स्वयम् = क्रमगुणितम्;
    प्रत्यानय क * स्वयम्(क - १);
}
कार्य सूचय(प: अक्षरमाला, क: पूर्णाङ्क) -> एकक { मुद्रय(प + पाठ्यीकरण(क)); }
कार्य मुख्य() -> एकक {
    मुद्रय(पाठ्यीकरण(समाकलनम्(वर्गः, ३.०, ६)));
    स्थापय सर्वाणि: सूची<कार्य(दशमलव) -> दशमलव> = [वर्गः, घनः, चिनु(सत्य), चिनु(असत्य)];
    प्रति फ मध्ये सर्वाणि { मुद्रय(पाठ्यीकरण(फ(२.५))); }
    स्थापय र = क्रिया("घनः", घनः);
    स्थापय परिवर्तनीय फ = र.फलनम्;
    मुद्रय(पाठ्यीकरण(फ(३.०)));
    फ = वर्गः;
    मुद्रय(पाठ्यीकरण(फ(३.०)));
    मुद्रय(पाठ्यीकरण(र));
    मुद्रय(पाठ्यीकरण(क्रमगुणितम्(२०)));
    स्थापय स = सूचय;
    स("क्रमः ", ७);
}
"""
EXPECTED = ("9.0\n6.25\n15.625\n15.625\n6.25\n27.0\n9.0\nक्रिया(नाम=\"घनः\", फलनम्=<कार्य>)\n"
            "2432902008176640000\nक्रमः 7\n")


class FunctionValueTests(unittest.TestCase):
    def test_program_on_the_reference(self):
        self.assertEqual(run_source(PROGRAM)[0], EXPECTED)

    @unittest.skipUnless(LINUX_X86_64, "needs the native compiler")
    def test_program_on_the_native_compiler(self):
        run = run_native(PROGRAM)
        self.assertEqual((run.returncode, run.stdout.decode()), (0, EXPECTED), run.stderr.decode())

    @unittest.skipUnless(LINUX_X86_64, "needs the native compiler")
    def test_values_survive_garbage_collection(self):
        source = """
कार्य द्विगुणम्(क: पूर्णाङ्क) -> पूर्णाङ्क { प्रत्यानय क * २; }
कार्य मुख्य() -> एकक {
    स्थापय कार्याणि: सूची<कार्य(पूर्णाङ्क) -> पूर्णाङ्क> = [];
    स्थापय परिवर्तनीय यो = ०;
    प्रति क मध्ये ०..२००००० {
        यदि क % १०० == ० { कार्याणि.योजय(द्विगुणम्); }
        स्थापय कचरः = [पाठ्यीकरण(क), "क"];
        यो += दैर्घ्य(कचरः);
    }
    प्रति फ मध्ये कार्याणि { यो += फ(१); }
    मुद्रय(पाठ्यीकरण(यो));
}
"""
        run = run_native(source)
        self.assertEqual((run.returncode, run.stdout.decode()), (0, "404000\n"), run.stderr.decode())

    def test_type_errors(self):
        head = "कार्य फ(क: पूर्णाङ्क) -> पूर्णाङ्क { प्रत्यानय क; }\nकार्य मुख्य() -> एकक { "
        for body, code, text in (
            ("स्थापय ग: कार्य(दशमलव) -> पूर्णाङ्क = फ;", "PE3003", "कार्य(पूर्णाङ्क) -> पूर्णाङ्क"),
            ("स्थापय ग = फ; मुद्रय(पाठ्यीकरण(ग(१, २)));", "PE3004", "expects 1"),
            ("स्थापय ग = फ; मुद्रय(पाठ्यीकरण(ग(१.५)));", "PE3003", "argument 1"),
            ("स्थापय ग = फ; मुद्रय(पाठ्यीकरण(ग(क: १)));", "PE3004", "no names"),
            ("स्थापय ग = ५; मुद्रय(पाठ्यीकरण(ग(१)));", "PE3012", "not a function"),
        ):
            with self.subTest(body):
                expect_diagnostic(head + body + " }", code, text)
                if LINUX_X86_64:
                    self.assertNotEqual(run_native(head + body + " }").returncode, 0)

    @unittest.skipUnless(LINUX_X86_64, "needs the native compiler")
    def test_privileged_library_function_is_not_a_way_round_the_capability_check(self):
        source = "उपयोग सेवक\nकार्य मुख्य() -> एकक { स्थापय फ = सेवक_श्रृणु; }"
        run = run_native(source)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("सञ्जालाधिकारः", run.stderr.decode())


class MethodCallTests(unittest.TestCase):
    MODULE = """प्रकरण राशिः
संघटन राशिः { मानम्: पूर्णाङ्क }
कार्य राशिः_नव(क: पूर्णाङ्क) -> राशिः { प्रत्यानय राशिः(क); }
कार्य राशिः_योगः(अ: राशिः, ब: राशिः) -> राशिः { प्रत्यानय राशिः(अ.मानम् + ब.मानम्); }
कार्य राशिः_नाम() -> अक्षरमाला { प्रत्यानय "सोपसर्गम्"; }
कार्य नाम() -> अक्षरमाला { प्रत्यानय "यथालिखितम्"; }
कार्य केवलम्(क: पूर्णाङ्क) -> पूर्णाङ्क { प्रत्यानय क + १; }
"""
    MAIN = """उपयोग राशिः
कार्य मुख्य() -> एकक {
    स्थापय र = राशिः.नव(५).योगः(राशिः_नव(६)).योगः(राशिः(७));
    मुद्रय(पाठ्यीकरण(र));
    मुद्रय(राशिः.नाम() + " " + राशिः_नाम());
    मुद्रय(पाठ्यीकरण(राशिः.केवलम्(१) + केवलम्(१)));
}
"""
    OUTPUT = "राशिः(मानम्=18)\nयथालिखितम् सोपसर्गम्\n4\n"

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        (self.folder / "राशिः.सूत्र").write_text(self.MODULE, encoding="utf-8")
        (self.folder / "मुख्यः.सूत्र").write_text(self.MAIN, encoding="utf-8")

    def test_reference(self):
        result = compile_source(self.MAIN, str(self.folder / "मुख्यः.सूत्र"))
        self.assertTrue(result.ok, [str(e) for e in result.diagnostics.errors()])
        text = io.StringIO()
        VM(result.image, stdout=text).run()
        self.assertEqual(text.getvalue(), self.OUTPUT)

    @unittest.skipUnless(LINUX_X86_64, "needs the native compiler")
    def test_native(self):
        subprocess.run([str(sankalak()), "मुख्यः.सूत्र", "-o", "मुख्यः"], cwd=self.folder, check=True, timeout=60)
        run = subprocess.run([str(self.folder / "मुख्यः")], capture_output=True, timeout=60)
        self.assertEqual(run.stdout.decode(), self.OUTPUT)

    def test_long_method_chain_is_checked_in_linear_time(self):
        source = ("संघटन र { अ: पूर्णाङ्क }\nकार्य र_ख(य: र) -> र { प्रत्यानय य; }\n"
                  "कार्य मुख्य() -> एकक { मुद्रय(पाठ्यीकरण(र(१)" + ".ख()" * 60 + ")); }")
        self.assertEqual(run_source(source)[0], "र(अ=1)\n")

    def test_underscore_prefix_silences_the_unused_warning(self):
        def warnings(name):
            result = compile_source(f"कार्य मुख्य() -> एकक {{ स्थापय {name} = १; }}")
            return [d.code for d in result.diagnostics.diagnostics if d.code == "PE3100"]
        self.assertEqual((warnings("क"), warnings("_क"), warnings("_")), (["PE3100"], [], []))


if __name__ == "__main__":
    unittest.main()
