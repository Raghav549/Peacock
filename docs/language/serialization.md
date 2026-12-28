# Binary serialization and byte-list operations

`अष्टकक्रम` is a library written in PEACOCK (`bootstrap/portable/अष्टकक्रम.सूत्र`). It turns integers, byte strings, text, booleans and integer lists into bytes and back, and it provides the usual operations on byte ranges. It runs only on the native compiler `सङ्कलक`, because it uses the bitwise words.

**What it is not.** It is not a byte-array type. A byte list is a `सूची<पूर्णाङ्क>` whose elements are 0 to 255, and each element occupies one 64-bit cell. The language has no packed byte storage and no raw memory access.

Inside a function of a program that begins with `उपयोग अष्टकक्रम`:

```
स्थापय ल: सूची<पूर्णाङ्क> = [];
अष्टकक्रम_लेखनम्(ल, ४६६०, २);            // 0x1234, two bytes, little-endian
अष्टकक्रम_सचिह्नचरलेखनम्(ल, -३००);       // zigzag, variable length
अष्टकक्रम_पाठलेखनम्(ल, "मयूरः");          // length, then UTF-8

स्थापय सू = अष्टकक्रम_सूचकः();             // cursor, starts at 0
स्थापय अ = अष्टकक्रम_पठनम्(ल, सू, २);       // ४६६०
स्थापय ब = अष्टकक्रम_सचिह्नचरपठनम्(ल, सू);  // -३००
स्थापय प = अष्टकक्रम_पाठपठनम्(ल, सू);       // "मयूरः"
अष्टकक्रम_समाप्तिः(ल, सू);                 // error if bytes remain
```

## Writing and reading

Writers append to the list. Readers take the data and a cursor (a one-element list holding the position) and advance the cursor.

| Form | Write | Read | Encoding |
|---|---|---|---|
| Unsigned, 1 to 8 bytes, little-endian | `अष्टकक्रम_लेखनम्(ल, मानम्, गणना)` | `अष्टकक्रम_पठनम्(द, सू, गणना)` | value must be in 0 .. 2^(8·गणना) − 1; with 8 bytes the whole word is written as it is |
| Unsigned, big-endian | `अष्टकक्रम_गुरुलेखनम्` | `अष्टकक्रम_गुरुपठनम्` | same range rule |
| Signed, little-endian | `अष्टकक्रम_सचिह्नलेखनम्` | `अष्टकक्रम_सचिह्नपठनम्` | two's complement; value must fit the width; the reader sign-extends |
| Non-negative variable-length | `अष्टकक्रम_चरलेखनम्(ल, मानम्)` | `अष्टकक्रम_चरपठनम्(द, सू)` | LEB128, seven bits per byte, 1 to 9 bytes |
| Signed variable-length | `अष्टकक्रम_सचिह्नचरलेखनम्` | `अष्टकक्रम_सचिह्नचरपठनम्` | zigzag (0, −1, 1, −2 → 0, 1, 2, 3), then LEB128, 1 to 10 bytes; covers every integer |
| Byte string | `अष्टकक्रम_खण्डलेखनम्(ल, खण्डः)` | `अष्टकक्रम_खण्डपठनम्` | variable-length count, then the bytes |
| Text | `अष्टकक्रम_पाठलेखनम्(ल, पाठः)` | `अष्टकक्रम_पाठपठनम्` | byte string holding UTF-8 |
| Boolean | `अष्टकक्रम_सत्यतालेखनम्` | `अष्टकक्रम_सत्यतापठनम्` | one byte, 0 or 1 |
| Integer list | `अष्टकक्रम_सूचीलेखनम्` | `अष्टकक्रम_सूचीपठनम्` | variable-length count, then each element signed variable-length |

Cursor helpers: `अष्टकक्रम_सूचकः()` makes a cursor, `अष्टकक्रम_शेषः(द, सू)` gives the bytes left, `अष्टकक्रम_समाप्तिः(द, सू)` raises an error unless none is left.

## What a reader refuses

Each of these raises an error whose text begins with `अष्टकक्रम:` (invalid UTF-8 is reported by `गूढलेख`). Nothing is truncated or defaulted silently.

- Fewer bytes than the form needs (`अपूर्णं दत्तम्`).
- A variable-length integer that is not in its shortest form, that has a tenth byte other than 0 or 1, or (for the non-negative reader) that exceeds 2^63 − 1.
- A byte-string length or a list count larger than the bytes that remain. The check happens before any memory is requested, so a forged length cannot cause a large allocation.
- A boolean byte other than 0 or 1.
- Text that is not valid UTF-8 (overlong forms, surrogates, code points above U+10FFFF).
- A list element outside 0 .. 255 where a byte is expected.
- A cursor that is not a one-element list or points outside the data.

Writers refuse a value that does not fit the requested width, a negative value for the non-negative form, and a byte outside 0 .. 255.

## Byte-range operations

| Function | Meaning |
|---|---|
| `अष्टकक्रम_शून्यानि(गणना)` | new list of zero bytes |
| `अष्टकक्रम_पूरणम्(ल, स्थानम्, गणना, अष्टकः)` | fill a range with one byte |
| `अष्टकक्रम_प्रतिलेखः(ल, लक्ष्यस्थानम्, स्रोतः, स्रोतस्थानम्, गणना)` | copy a range; correct when source and destination are overlapping ranges of the same list |
| `अष्टकक्रम_खण्डः(द, स्थानम्, गणना)` | new list holding a copy of a range |
| `अष्टकक्रम_तुलना(अ, ब)` | lexicographic comparison: −1, 0 or 1 |
| `अष्टकक्रम_अन्वेषणम्(द, उपक्रमः, आरम्भः)` | first position of a byte sequence at or after `आरम्भः`, or −1 |

All ranges are checked; a range outside the list is an error (`परिसरः सूचीसीमायाः बहिः`).

`अष्टकक्रम_तुलना` and `अष्टकक्रम_अन्वेषणम्` stop at the first difference. Do not use them on secrets; use `गूढलेख_समकालसमता`.

## Verification

`tests/native/serialization.सूत्र` runs in `tests/native/run.सूत्र` on every target. It checks encodings computed by hand (LEB128, zigzag, UTF-8), one record containing every form byte for byte, 28 refusals by message, 4,000 pseudo-random round trips across all widths (each also truncated by one byte and required to fail), and the byte-range operations including both overlapping copy directions. Five deliberate faults introduced into the library (accepting a non-minimal integer, accepting an overlong tenth byte, skipping the length check, copying in the wrong direction, omitting sign extension) each made the test fail.

Limits: the encodings are this library's own layout built from standard pieces. There is no schema, no floating-point form and no self-describing type tag. No other implementation has been tested against it.
