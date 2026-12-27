# Machine integers in सङ्कलक

This page specifies how the native compiler `सङ्कलक` treats `पूर्णाङ्क` values as 64-bit words: the bitwise words, the modular words, the base-16 and base-2 literals, and the library `सूक्ष्माङ्क` built on them.

These features exist in `सङ्कलक` only. The Python reference implementation and the C VM do not have them and will not get them; programs that use them compile only with `सङ्कलक`.

Everything below is checked by `tests/native/bitwise.सूत्र` and `tests/native/integer.सूत्र` (2,765 checks whose expected values are computed by `tests/fixtures/integer/generate.सूत्र`, seed 20261226). Both run in `tests/native/run.सूत्र` on every target of the CI matrix.

## Representation

A `पूर्णाङ्क` is a 64-bit two's-complement word. The least value is −9223372036854775808 and the greatest is 9223372036854775807.

The ordinary operators treat the word as a signed number and never wrap:

| Operation | Outcome |
|---|---|
| `अ + ब`, `अ - ब`, `अ * ब`, `अ ** ब` out of range | PE4004 |
| unary `-अ` when `अ` is the least value | PE4004 |
| `अ / ब` when `अ` is the least value and `ब` is −1 | PE4004 |
| `अ % ब` when `अ` is the least value and `ब` is −1 | `०` |
| `अ / ब` or `अ % ब` when `ब` is zero | PE4005 |
| `अ ** ब` when `ब` is negative | PE4004 |

Division truncates toward zero and the remainder takes the sign of the dividend. `यत्न`/`गृह्ण` catches every fault in the table; the caught value is the message without the code.

## Bitwise words

Both operands must be `पूर्णाङ्क`. None of these words can overflow.

| Word | Result |
|---|---|
| `अ उभय ब` | each bit is set when it is set in both operands (AND) |
| `अ अन्यतर ब` | each bit is set when it is set in either operand (OR) |
| `अ विषम ब` | each bit is set when it is set in exactly one operand (XOR) |
| `व्यत्यय अ` | every bit inverted (NOT); equal to `-अ - १` |
| `अ वामगति न` | bits move `न` places toward the high end; zeros enter at the low end; bits that leave the word are lost |
| `अ दक्षिणगति न` | bits move `न` places toward the low end; the sign bit is copied into the high end (arithmetic shift) |

A shift count must be from 0 to 63. Any other count raises PE4002, which `यत्न`/`गृह्ण` can catch. The count is never reduced modulo 64.

`अ दक्षिणगति न` equals the floor of `अ` divided by 2ⁿ, so `-१ दक्षिणगति १` is `-१`, whereas `-१ / २` is `०`.

## Modular words

These treat the word as a number modulo 2⁶⁴. They never fault on overflow.

| Word | Result |
|---|---|
| `अ चक्रयोग ब` | sum modulo 2⁶⁴ |
| `अ चक्रान्तर ब` | difference modulo 2⁶⁴ |
| `अ चक्रगुण ब` | low 64 bits of the product |
| `अ शून्यगति न` | shift toward the low end with zeros entering at the high end (logical shift) |
| `अ वामावर्त न` | rotation by `न` places toward the high end |
| `अ दक्षिणावर्त न` | rotation by `न` places toward the low end |

The count rule is the same as for the shifts: 0 to 63, otherwise PE4002. A rotation by zero returns the operand unchanged.

Signed and unsigned addition, subtraction and low-word multiplication produce the same bits, so the three arithmetic words serve both readings. Unsigned comparison, division and remainder differ from the signed ones and are library functions (below).

## Precedence

Lowest to highest. Operators on one level associate to the left, except `**` and the unary operators.

| Level | Operators |
|---|---|
| 1 | `वा` |
| 2 | `तथा` |
| 3 | `== != < > <= >=` |
| 4 | `..` |
| 5 | `अन्यतर` |
| 6 | `विषम` |
| 7 | `उभय` |
| 8 | `वामगति` `दक्षिणगति` `शून्यगति` `वामावर्त` `दक्षिणावर्त` |
| 9 | `+` `-` `चक्रयोग` `चक्रान्तर` |
| 10 | `*` `/` `%` `चक्रगुण` |
| 11 | unary `-`, `न`, `व्यत्यय` |
| 12 | `**` |

Unlike C, a comparison binds looser than every bitwise word: `क उभय ३ == २` means `(क उभय ३) == २`.

All twelve words are reserved. They cannot name a variable, parameter, function or field.

## Base-16 and base-2 literals

A literal that starts with `०ष` is written in base 16 (ष for षोडश, sixteen). One that starts with `०द` is written in base 2 (द for द्वि, two).

| Digit | ० | १ | २ | ३ | ४ | ५ | ६ | ७ | ८ | ९ | अ | आ | इ | ई | उ | ऊ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Value | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |

The six vowels are the first six of the varnamala, in order. `_` may separate digits.

```
स्थापय मुखावरणम् = ०षऊऊ;                  // 255
स्थापय ध्रुवाङ्कः = ०ष६अ०९_उ६६७;          // 0x6a09e667
स्थापय चिह्नाङ्कः = ०द१०००_००००;          // 128
स्थापय न्यूनतमः = ०ष८०००००००००००००००;    // the least पूर्णाङ्क
```

A literal names a bit pattern of at most 64 bits. When bit 63 is set the value is negative, as the last line shows. The compiler rejects, with PE4020, a literal with no digits, a digit outside its base, a trailing or doubled separator, and a literal of more than 64 bits.

These literals are a notation for the same integers that decimal digits write. They hide nothing: a constant written in base 16 is exactly as visible in the program and in the executable as one written in base 10.

## The library `सूक्ष्माङ्क`

`उपयोग सूक्ष्माङ्क` brings in functions named `सूक्ष्म_…`, written in PEACOCK source (`bootstrap/portable/सूक्ष्माङ्क.सूत्र`) on top of the words above. Errors are thrown strings that begin with `सूक्ष्माङ्क:`.

| Group | Functions |
|---|---|
| Selection without a branch in the source | `आवरणम्`, `वरणम्`, `शून्यता`, `समता`, `न्यूनता`, `चिह्नन्यूनता`, `विनिमयः`, `वरणप्रतिलिपिः`, `सूचीसमता` |
| Unsigned reading | `अचिह्नन्यूनम्`, `अचिह्नतुलना`, `अचिह्नभागः`, `अचिह्नशेषः`, `अचिह्नपाठः`, `योगवहनम्`, `गुणोच्चम्`, `चिह्नगुणोच्चम्` |
| Overflow tests and saturation | `योगसम्भवः`, `अन्तरसम्भवः`, `गुणसम्भवः`, `संतृप्तयोगः` |
| Narrow widths | `छेदः`, `चिह्नविस्तारः`, `वामावर्तः३२`, `दक्षिणावर्तः३२`, `योगः३२`, `गुणः३२` |
| Bit counting | `स्थितगणना`, `युग्मता`, `द्वयङ्कदैर्घ्यम्`, `अग्रशून्यानि`, `अन्त्यशून्यानि`, `द्वयङ्कविपर्ययः` |
| Byte order | `अष्टकविपर्ययः६४`, `अष्टकविपर्ययः३२`, `अष्टकविपर्ययः१६`, `पठनम्`, `लेखनम्`, `योजनम्` |
| Multiword (64-bit limbs, least significant first) | `बहुयोगः`, `बहुअन्तरम्`, `बहुगुणः`, `षोडशपाठः` |
| Arithmetic modulo a number below 2⁶³ | `मापयोगः`, `मापान्तरम्`, `मापगुणः`, `मापघातः`, `महत्तमः`, `मापव्युत्क्रमः`, `अभाज्यता` |

`पठनम्(सूची, स्थानम्, न, महान्त्यम्)` reads `न` bytes (1 to 8) from a byte list as one integer; `लेखनम्` and `योजनम्` write and append one. The last argument chooses big-endian order.

### Limits

- "Without a branch in the source" describes the PEACOCK source. Whether the machine code is also free of secret-dependent branches is measured separately, per function and per target; see [the trace evidence](../../research/native-security.md).
- `मापघातः` (modular power) branches on the bits of the exponent. Do not use it with a secret exponent.
- `अभाज्यता` is a deterministic Miller–Rabin test for 64-bit inputs. It is not a tool for generating cryptographic primes.
- Integers wider than 64 bits are in `महासङ्ख्या`, not here.

## Not yet in the language

Checked against the source at the commit that added this page:

- No unsigned integer type. Unsigned readings are functions.
- No byte-array type. Bytes are `सूची<पूर्णाङ्क>`, one word per byte.
- No vector (SIMD) operations and no way to request a particular machine instruction.
- No user-level raw memory access. `स्मृति.*` and `यन्त्र.आह्वानम्` are available only to the runtime modules of the compiler.
