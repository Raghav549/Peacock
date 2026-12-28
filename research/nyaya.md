# न्यायः: logic and checkable inference

`bootstrap/portable/न्यायः.सूत्र` (module `न्यायः`, embedded in
`bootstrap/library.inc`) has two halves, deliberately kept apart:

1. a **propositional core** over CNF clauses — satisfaction, models, total
   evaluation and entailment by refutation;
2. a **five-membered inference** (pañcāvayava) checker whose vocabulary comes
   from the Nyāya tradition and whose checking rules are PEACOCK's own.

## Encoding (and why it is flat)

Clauses are a single flat `सूची<पूर्णाङ्क>` in DIMACS order: a positive number is
a variable, a negative number its negation, `0` ends a clause. `[1, 0, -1, 0]`
is the unsatisfiable pair `(p1) ∧ (¬p1)`; `[0]` alone is the empty clause
(contradiction); an empty list is *no premises* (vacuously satisfiable).

The flat encoding is not an aesthetic choice: nested generic types
(`सूची<सूची<पूर्णाङ्क>>`) parse as a local declaration but not as a parameter
type, as recorded in the audit report. A flat encoding keeps the module
portable across both compiler profiles, and it is the same format DIMACS uses.

## The propositional core

| Function | Meaning |
|---|---|
| `न्याय_परीक्षा(सूत्राणि, चराः)` | structural validation: every clause terminated by `0`, no literal outside `±1…चराः`; throws otherwise |
| `न्याय_सरलीकरणम्` | simplify under a partial assignment: satisfied clauses dropped, falsified literals removed |
| `न्याय_संवर्धनम्` | unit propagation, one assignment per pass with re-simplification (a batch pass would assign `x` and `¬x` together — that defect was found by test and fixed, see the report) |
| `न्याय_अन्वेषः` | complete search in a fixed order (DPLL-style with the propagation above); returns a model or the conflict sentinel `[0]` |
| `न्याय_संतोषणीयम्` | satisfiability as a boolean |
| `न्याय_प्रतिरूपम्` | the model as `p1=सत्यम्` / `p1=असत्यम्` lines; empty list when unsatisfiable |
| `न्याय_मूल्याङ्कनम्` | evaluate under a total assignment (throws if the assignment is short) |
| `न्याय_अनुगमः` | `सूत्राणि ⊨ लक्ष्य` by refutation: negate the target clause, add as unit clauses, test unsatisfiability |
| `न्याय_सूत्रपाठः` | human-readable `(p1 ∨ ¬p2)` rendering |

What is proved by the regressions, not asserted in prose:

| Claim | Test |
|---|---|
| excluded middle is a tautology | `न्याय_अनुगमः([], [१, -१], १)` |
| modus ponens | `न्याय_अनुगमः([-१,२,०, १,०], [२], २)` |
| hypothetical chain `p1→p2, p2→p3, p1 ⊨ p3` | `न्याय_अनुगमः([-१,२,०,-२,३,०, १,०], [३], ३)` |
| `p1 ∨ p2` does **not** entail `p1` | `न न्याय_अनुगमः([१,२,०], [१], २)` |
| a contradiction entails anything | `न्याय_अनुगमः([१,०,-१,०], [२], २)` |

## The five-membered inference

The members — **प्रतिज्ञा** (thesis), **हेतु** (reason), **उदाहरण** (example),
**उपनय** (application), **निगमन** (conclusion) — are the standard five of the
Nyāya tradition. This module asserts **no sūtra number** for them, because no
critical edition was collated while writing it; the structure is used in the
form that introductory Nyāya literature transmits.

`न्याय_पञ्चावयवपरीक्षा(["प्रतिज्ञा: …", …])` checks, in the module's own words:

* exactly five members are present;
* each member is labelled with its own role, in the traditional order;
* no member has an empty body;
* the conclusion **restates** the thesis (`निगमनं प्रतिज्ञां न अनुवदति`
  otherwise) — the traditional requirement that nigamana repeat the pratijñā.

These four checks are **PEACOCK-original engineering rules**, not quotations
from any text. Rejecting a well-formed argument is possible; the module claims
only structural conformance.

## Pervasion (व्याप्तिः) over a finite model

`न्याय_व्याप्तिपरीक्षा(हेतु, साध्य, साक्ष्यम्)` takes a researcher-supplied
finite evidence set, each entry `"नाम, धर्मः, धर्मः, …"`, and reports every
individual where the reason holds and the target property does not:

```
अन्वयदोषः: पर्वतः — धूमवान् अस्ति, वह्निमान् नास्ति
```

An empty defect list is the only thing `न्याय_व्याप्तिः` reports as `सत्य`.
This is a **counterexample search over supplied data**, not a proof of
pervasion: no empirical claim about smoke and fire is made, and the module's
disclosure line says exactly that (`व्याप्तिः सीमितेन साक्ष्येण परीक्ष्यते,
सिद्धा न क्रियते`).

## Limits, stated in the program

`न्याय_प्रतिवेदनम्()` returns five lines that the test asserts:

1. only propositional CNF — no predicate logic;
2. pervasion is checked against a finite witness set, never proved;
3. the five members are traditional, the checking rules are PEACOCK-original;
4. the module makes no religious or philosophical judgement;
5. no proof theory is claimed — only entailment by refutation.

Not implemented: predicate logic, quantifier elimination, resolution proof
objects, type theory, a theorem prover over arithmetic, SMT-style theories.
Those are listed here as gaps rather than approximated.
