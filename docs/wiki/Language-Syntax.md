# Language Syntax

Strict mode limits source identifiers and numeric literals to the Devanagari profile; punctuation, operators, comments and quoted multilingual text remain legal. The expanded historical math catalog belongs to the Python reference profile, not a new grammar version.

For a portable syntax sample compare examples/tour.सूत्र with its historical Windows native output (capture retired in 0.17.0). Run `./bin/peacock check <file>` when verifying new identifiers and numerals; Devanagari numerals are required in code positions.

[Home](Home.md) · [Sanskrit Grammar](Sanskrit-Grammar.md) · [Tutorials](Tutorials.md)

Normative authority: [`SPECIFICATION.md`](https://github.com/Raghav549/Peacock/blob/main/SPECIFICATION.md).
This page is a friendly map of the **implemented 0.4 subset**.

## Source files

- UTF-8, extension **`.सूत्र`** (canonical). Compiled images: **`.बीज`**, models: **`.ज्ञान`**.
- Identifiers normalise to Unicode NFC — equivalent spellings are the same name.
- Mathematical operators and punctuation stay ASCII so precedence stays unambiguous.

## Program structure

```text
प्रकरण उदाहरणम्          // module declaration (one per file)

उपयोग तन्त्रजाल          // import a standard module

संघटन बिन्दुः {             // struct
    क्ष: पूर्णाङ्क
    य: पूर्णाङ्क
}

कार्य दूरत्ववर्गः(अ: बिन्दुः, ब: बिन्दुः) -> पूर्णाङ्क {
    स्थापय अन्तरम् = अ.क्ष - ब.क्ष;   // immutable-ish binding
    स्थापय ऊर्ध्वम् = अ.य - ब.य;
    प्रत्यानय अन्तरम् * अन्तरम् + ऊर्ध्वम् * ऊर्ध्वम्; // return
}
```

## Types

| Type | Notes |
| --- | --- |
| `पूर्णाङ्क` | 64-bit checked integer |
| `दशमलव` / `दशमलव३२` | binary64 float; f32 for tensors |
| `तार्किक` | boolean |
| `पाठ्य` | string |
| `एकक` | unit |
| `सूची<T>` | list, needs annotation when empty: `स्थापय सूचीका: सूची<पूर्णाङ्क> = [];` |
| `आयाम<dtype, shape>` | tensor type, e.g. `आयाम<दशमलव३२, [२]>` |
| struct types | declared with `संघटन` |

## Control flow & errors

```text
यदि संख्या < ० { क्षिप "negative"; }            // if / throw
यावत् क्रमः < ३ { … क्रमः += १; }                 // while
प्रति मूल्य मध्ये मूल्यानि { … }              // for-each over list
प्रति क्रमः मध्ये १..६ { … }                   // half-open range

यत्न { … } गृह्ण (सन्देश) { मुद्रय(सन्देश); }  // try / catch
निश्चिनु(योग == ५५, "message");           // assert
```

`अन्ते { … }` is finalisation (cleanup runs inner-to-outer; see
[Runtime](Runtime.md)).

## Declarations

- `स्थापय मानम् = …;` binds; `स्थापय परिवर्तनीय मानम् = …;` marks mutable.
- Reading an uninitialised local is a fault — no hoisting.
- Recursion allowed to the host depth limit; **no closures**, no user default
  args, no varargs (native signatures may have defaults).

## AI DSL (reference profile)

```text
प्रतिमान विषमयोगजालम् {              // model declaration
    निवेश क्ष: आयाम<दशमलव३२, [२]>
    निर्गम य: आयाम<दशमलव३२, [२]>
    क्रम { सघन(एककानि: ८, सक्रियण: धनाङ्क)  सघन(एककानि: २) }
}

अभ्यास विषमयोगाभ्यासः {           // training declaration
    उद्देश्य: "अन्तरएन्ट्रॉपी"
    अनुकूलक: "आदम"
    आवृत्ति: ४००  अधिगमदर: ०.०५  बीज: ७
}
```

Layers in `क्रम`: `सघन` (dense), `एकाग्रता` (attention), `सामान्यीकरण`
(LayerNorm), `रूपान्तरक` (transformer block). See [Transformers](Transformers.md).

## Capabilities in source

```text
उपयोग सञ्चय
कार्य मुख्य() -> एकक {
    अधिकार सञ्चय;            // static declaration, required
    सञ्चय.पाठ्यलेखन("out.txt", "सिद्धम्");
}
```

## Idioms & common mistakes

Valid patterns and traps (empty-list annotations, `--grant` pairing, sandbox
roots) are collected in
[`docs/language/idioms.md`](https://github.com/Raghav549/Peacock/blob/main/docs/language/idioms.md)
and demonstrated by [`examples/tour.सूत्र`](https://github.com/Raghav549/Peacock/blob/main/examples/tour.सूत्र).

**Next:** [Sanskrit Grammar](Sanskrit-Grammar.md) · [Compiler](Compiler.md) · [Tutorials](Tutorials.md)
