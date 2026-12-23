"""Random well-typed programs in the language shared by every backend.

The generated text uses only Devanagari names and digits, so सङ्कलक and the C VM
accept it. Every expression has a known static type. Faults (overflow, division by
zero, bad index) are allowed: a program is then compared by its output up to the
fault and by the fault itself.
"""

from __future__ import annotations

import random

DIGITS = str.maketrans("0123456789", "०१२३४५६७८९")
I, F, S, B, LI, LS, R = "पूर्णाङ्क", "दशमलव", "अक्षरमाला", "सत्यता", "सूची<पूर्णाङ्क>", "सूची<अक्षरमाला>", "राशिः"
TYPES = (I, F, S, B, LI, LS, R)
EDGE = (0, 1, -1, 2, 3, 7, 10, 63, 255, 256, 65535, 2**31, -(2**31), 2**53, 2**62, 2**63 - 1, -(2**63 - 1))
FLOATS = ("0.0", "1.0", "0.5", "0.1", "3.14159", "100.25", "1000000.0", "0.000001", "123456789.125", "2.5", "99999999999.5")
WORDS = ("", "क", "मयूरः", "क्षत्रियः", "a b", "é", "🦚", "x,y", "०१२", "ज्ञानम्")


def digits(value) -> str:
    return str(value).translate(DIGITS)


class Program:
    def __init__(self, seed: int, *, catching: bool = True, extended: bool = True,
                 conversion: bool = True):
        self.rng = random.Random(seed)
        self.catching = catching    # यत्न over runtime faults (not in the C VM)
        self.extended = extended    # **, *= and similar (not in the C VM)
        self.conversion = conversion    # दशमलवीकरण (not in the C AOT backend)
        self.names = 0
        self.functions: list[tuple[str, list[str], str]] = []

    def fresh(self) -> str:
        self.names += 1
        return "च_" + digits(self.names)

    # -- expressions -------------------------------------------------------
    def leaf(self, ty, scope):
        rng = self.rng
        known = [n for n, t, _ in scope if t == ty]
        if known and rng.random() < 0.65:
            return rng.choice(known)
        if ty == I:
            v = rng.choice(EDGE) if rng.random() < 0.3 else rng.randint(-20, 20)
            return digits(v) if v >= 0 else f"(-{digits(-v)})"
        if ty == F:
            v = digits(rng.choice(FLOATS))
            return v if rng.random() < 0.7 else f"(-{v})"
        if ty == S:
            return '"' + rng.choice(WORDS) + '"'
        if ty == B:
            return rng.choice(("सत्य", "असत्य"))
        if ty == LI:
            return "[" + ", ".join(self.leaf(I, scope) for _ in range(rng.randint(1, 4))) + "]"
        if ty == LS:
            return "[" + ", ".join(self.leaf(S, scope) for _ in range(rng.randint(1, 4))) + "]"
        return f"राशिः({self.leaf(I, scope)}, {self.leaf(S, scope)}, {self.leaf(LI, scope)})"

    def expr(self, ty, scope, depth=3):
        rng = self.rng
        if depth <= 0 or rng.random() < 0.15:
            return self.leaf(ty, scope)
        sub = lambda t: self.expr(t, scope, depth - 1)
        calls = [f for f in self.functions if f[2] == ty]
        if calls and rng.random() < 0.2:
            name, params, _ = rng.choice(calls)
            return f"{name}({', '.join(sub(p) for p in params)})"
        if ty == I:
            k = rng.randrange(9)
            if k < 5:
                op = rng.choice("+-*/%" if k else "+-*")
                if self.extended and rng.random() < 0.05:
                    return f"({self.leaf(I, scope)} ** {digits(rng.randint(0, 9))})"
                return f"({sub(I)} {op} {sub(I)})"
            if k == 5:
                return f"दैर्घ्य({sub(rng.choice((S, LI, LS)))})"
            if k == 6:
                return f"{sub(LI)}[{digits(rng.randint(0, 2))}]"
            if k == 7:
                return f"({self.leaf(R, scope)}).अङ्कः_१" if rng.random() < 0.5 else f"(-{sub(I)})"
            return f"{self.leaf(LS, scope)}.सूचकाङ्क({sub(S)})"
        if ty == F:
            k = rng.randrange(6)
            if k < 4:
                return f"({sub(F)} {rng.choice('+-*/' if k else '+-*')} {sub(F)})"
            return f"दशमलवीकरण({sub(I)})" if k == 4 and self.conversion else f"(-{sub(F)})"
        if ty == S:
            k = rng.randrange(6)
            if k < 2:
                return f"({sub(S)} + {sub(S)})"
            if k < 4:
                return f"पाठ्यीकरण({sub(rng.choice(TYPES))})"
            if k == 4:
                return f"{sub(LS)}.संयोजय({self.leaf(S, scope)})"
            return f"{self.leaf(S, scope)}.विपर्यय()"
        if ty == B:
            k = rng.randrange(6)
            if k < 3:
                t = rng.choice((I, F, S))
                return f"({sub(t)} {rng.choice(('==', '!=', '<', '<=', '>', '>='))} {sub(t)})"
            if k == 3:
                return f"(न {sub(B)})"
            return f"({sub(B)} {rng.choice(('तथा', 'वा'))} {sub(B)})"
        if ty == LI:
            return "[" + ", ".join(sub(I) for _ in range(rng.randint(1, 3))) + "]"
        if ty == LS:
            return f"{sub(S)}.विभाजय(\",\")" if rng.random() < 0.3 else "[" + ", ".join(sub(S) for _ in range(rng.randint(1, 3))) + "]"
        return f"राशिः({sub(I)}, {sub(S)}, {sub(LI)})"

    # -- statements --------------------------------------------------------
    def block(self, scope, depth, result, loop=False):
        scope = list(scope)
        out: list[str] = []
        for _ in range(self.rng.randint(1, 5)):
            out += self.statement(scope, depth, result, loop)
        return ["    " + line for line in out]

    def statement(self, scope, depth, result, loop):
        rng = self.rng
        k = rng.randrange(13 if depth else 7)
        if k < 3:
            ty, name, mutable = rng.choice(TYPES), self.fresh(), rng.random() < 0.7
            line = f"स्थापय {'परिवर्तनीय ' if mutable else ''}{name}: {ty} = {self.expr(ty, scope)};"
            scope.append((name, ty, mutable))
            return [line]
        if k < 5:
            return [f"मुद्रय(पाठ्यीकरण({self.expr(rng.choice(TYPES), scope)}));"]
        if k < 7:
            targets = [(n, t) for n, t, m in scope if m]
            if not targets:
                return [f"मुद्रय({self.expr(S, scope, 2)});"]
            name, ty = rng.choice(targets)
            if ty == LI and rng.random() < 0.7:
                return [rng.choice((f"{name}.योजय({self.expr(I, scope, 2)});", f"{name}[{digits(rng.randint(0, 1))}] = {self.expr(I, scope, 2)};"))]
            if ty == R and rng.random() < 0.7:
                return [f"{name}.अङ्कः_१ = {self.expr(I, scope, 2)};"]
            if ty in (I, F) and rng.random() < 0.5:
                op = rng.choice(("+=", "-=") + (("*=",) if self.extended else ()))
                return [f"{name} {op} {self.expr(ty, scope, 2)};"]
            return [f"{name} = {self.expr(ty, scope)};"]
        if k < 9:
            out = [f"यदि {self.expr(B, scope, 2)} {{", *self.block(scope, depth - 1, result, loop)]
            if rng.random() < 0.6:
                out += ["} अन्यथा {", *self.block(scope, depth - 1, result, loop)]
            return [*out, "}"]
        if k == 9:
            name = self.fresh()
            return [f"प्रति {name} मध्ये {digits(rng.randint(0, 2))}..{digits(rng.randint(0, 6))} {{",
                    *self.block([*scope, (name, I, False)], depth - 1, result, True), "}"]
        if k == 10:
            name = self.fresh()
            return [f"प्रति {name} मध्ये {self.expr(LI, scope, 1)} {{",
                    *self.block([*scope, (name, I, False)], depth - 1, result, True), "}"]
        if k == 11:
            if loop and rng.random() < 0.5:
                return [f"यदि {self.expr(B, scope, 1)} {{ {rng.choice(('विच्छिन्दु', 'अनुवर्तय'))}; }}"]
            name = self.fresh()
            return [f"स्थापय परिवर्तनीय {name} = ०;", f"यावत् {name} < {digits(rng.randint(1, 5))} {{",
                    f"    {name} += १;", *self.block([*scope, (name, I, False)], depth - 1, result, False), "}"]
        name = self.fresh()
        body = self.block(scope, depth - 1, result, False)
        if not self.catching:
            # The C VM catches only क्षिप; keep the protected region free of faults.
            body = [f"    मुद्रय({self.leaf(S, scope)});", f"    यदि {self.leaf(B, scope)} {{ क्षिप {self.leaf(S, scope)}; }}"]
        elif rng.random() < 0.4:
            body.append(f"    यदि {self.expr(B, scope, 1)} {{ क्षिप {self.expr(S, scope, 1)}; }}")
        out = ["यत्न {", *body, f"}} गृह्ण ({name}) {{", f"    मुद्रय(\"दोषः \" + {name});",
               *self.block([*scope, (name, S, False)], depth - 1, result, False)]
        if self.catching and rng.random() < 0.4:
            out += ["} अन्ते {", f"    मुद्रय({self.leaf(S, scope)});"]
        return [*out, "}"]

    def source(self) -> str:
        rng = self.rng
        out = ["संघटन राशिः { अङ्कः_१: पूर्णाङ्क, लेखः: अक्षरमाला, गणः: सूची<पूर्णाङ्क> }"]
        for index in range(rng.randint(1, 4)):
            params = [rng.choice(TYPES) for _ in range(rng.randint(0, 3))]
            result = rng.choice(TYPES)
            name = "कर्म_" + digits(index)
            scope = [(self.fresh(), p, False) for p in params]
            body = self.block(scope, 2, result)
            out += [f"कार्य {name}({', '.join(f'{n}: {t}' for n, t, _ in scope)}) -> {result} {{", *body,
                    f"    प्रत्यानय {self.expr(result, scope)};", "}"]
            self.functions.append((name, params, result))
        out += ["कार्य मुख्य() -> एकक {", *self.block([], 3, None), *self.block([], 3, None), "}"]
        # सङ्कलक refuses to redeclare an outer name, and two blocks above share one scope.
        return "\n".join(out) + "\n"


def generate(seed: int, **options) -> str:
    return Program(seed, **options).source()
