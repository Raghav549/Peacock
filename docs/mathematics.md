# Mathematics library

Two modules written in PEACOCK. They run on the reference VM, the C VM and as native programs, and give the same text on all three.

```
उपयोग महासङ्ख्या
उपयोग प्राचीनगणितम्

कार्य मुख्य() -> एकक {
    स्थापय मूले = प्राचीनगणितम्.चक्रवालम्(६१);
    मुद्रय(महासङ्ख्या_पाठ्यम्(मूले[०]) + " " + महासङ्ख्या_पाठ्यम्(मूले[१]));
    मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.कुट्टकः(२२१, १९५, ६५)));
    मुद्रय(प्राचीनगणितम्.परिध्यङ्काः(३०));
}
```

prints

```
1766319049 226153980
[5, 6]
3.141592653589793238462643383279
```

## Unlimited integers: महासङ्ख्या

Sign and magnitude in blocks of nine digits. Values never change; every function returns a new one.

| Function | Result |
|---|---|
| `नव(क)`, `पाठात्(प)` | from a 64-bit integer or decimal text (Devanagari or ASCII digits) |
| `पाठ्यम्(अ)`, `पूर्णाङ्कः(अ)` | text; 64-bit integer, with a fault if it does not fit |
| `योगः`, `अन्तरम्`, `गुणनम्` | sum, difference, product |
| `भागः(अ, ब)` | `[भागफलम्, शेषः]`, rounding towards zero like `/` and `%` |
| `भागफलम्`, `शेषः` | one part of `भागः` |
| `तुलना`, `समम्` | -1, 0 or 1; equality |
| `विपरीतम्`, `परिमाणम्` | negation, absolute value |
| `घातः(अ, क)`, `घातशेषः(अ, क, म)` | power, power modulo म |
| `मूलम्`, `महत्तमः`, `क्रमगुणितम्` | integer square root, greatest common divisor, factorial |

`अ.योगः(ब)` is the same as `महासङ्ख्या_योगः(अ, ब)`. Multiplication is schoolbook and division is Knuth's Algorithm D, so very long numbers take quadratic time. This module is not constant-time; do not use it for cryptography.

## Historical algorithms: प्राचीनगणितम्

35 entries. [research/algorithms.json](../research/algorithms.json) has the verse, the bibliography keys, the rule and where the program departs from the text.

| Function | What it does | Source | Class |
|---|---|---|---|
| `द्विकरणी` | √2 by unit fractions | Baudhāyana, Āpastamba and Kātyāyana Śulbasūtras (Baudhāyana and others, c. 800-200 BCE) | Vedic |
| `आसन्नमूलम्` | Approximate root of a non-square | Bakhshālī manuscript (unknown, disputed; Hayashi: about the 7th century CE) | Sanskrit |
| `वर्गमूलम्` | Digit-by-digit square root | Āryabhaṭīya (Āryabhaṭa, 499 CE) | Sanskrit |
| `घनमूलम्` | Digit-by-digit cube root | Āryabhaṭīya (Āryabhaṭa, 499 CE) | Sanskrit |
| `ज्याखण्डाः`, `आर्यभटज्या` | Table of sine differences | Āryabhaṭīya (Āryabhaṭa, 499 CE) | Sanskrit |
| `चितिघनः` | Sum of triangular numbers | Āryabhaṭīya (Āryabhaṭa, 499 CE) | Sanskrit |
| `वर्गचितिघनः`, `घनचितिघनः` | Sums of squares and cubes | Āryabhaṭīya (Āryabhaṭa, 499 CE) | Sanskrit |
| `कुट्टकः`, `साग्रकुट्टकः` | Pulverizer | Āryabhaṭīya with the commentary of Bhāskara I; Līlāvatī (Āryabhaṭa, Bhāskara I, Bhāskara II, 499, 629 and c. 1150 CE) | Sanskrit |
| `स्थिरकुट्टकः` | Constant pulverizer | Āryabhaṭīyabhāṣya (Bhāskara I, 629 CE) | Sanskrit |
| `भास्करज्या` | Rational sine | Mahābhāskarīya (Bhāskara I, 7th century CE) | Sanskrit |
| `चतुर्भुजफलम्` | Area of a cyclic quadrilateral | Brāhmasphuṭasiddhānta (Brahmagupta, 628 CE) | Sanskrit |
| `कर्णौ` | Diagonals of a cyclic quadrilateral | Brāhmasphuṭasiddhānta (Brahmagupta, 628 CE) | Sanskrit |
| `भावना`, `क्षेपसमापनम्` | Composition | Brāhmasphuṭasiddhānta (Brahmagupta, 628 CE) | Sanskrit |
| `खण्डखाद्यज्या` | Second-order interpolation | Khaṇḍakhādyaka (Brahmagupta, 665 CE) | Sanskrit |
| `चक्रवालम्`, `चक्रवालभावना` | Cyclic method | Bījagaṇita; Jayadeva quoted in Udayadivākara's Sundarī (Jayadeva, Bhāskara II, 11th century or earlier; 1150 CE) | Sanskrit |
| `भङ्गसङ्ख्या` | Number of combinations | Gaṇitasārasaṅgraha (Mahāvīra, c. 850 CE) | Sanskrit |
| `रूपविभागः` | One as a sum of n unit fractions | Gaṇitasārasaṅgraha (Mahāvīra, c. 850 CE) | Sanskrit |
| `भिन्नविभागः` | Any fraction as unit fractions | Gaṇitasārasaṅgraha (Mahāvīra, c. 850 CE) | Sanskrit |
| `प्रस्तारः` | Enumeration of syllabic metres | Chandaḥsūtra (Piṅgala, c. 200 BCE (dates vary widely)) | Sanskrit |
| `नष्टम्` | Pattern from its row number | Chandaḥsūtra (Piṅgala, c. 200 BCE (dates vary widely)) | Sanskrit |
| `उद्दिष्टम्` | Row number of a pattern | Chandaḥsūtra (Piṅgala, c. 200 BCE (dates vary widely)) | Sanskrit |
| `वृत्तसङ्ख्या` | Power of two by halving | Chandaḥsūtra (Piṅgala, c. 200 BCE (dates vary widely)) | Sanskrit |
| `मेरुपङ्क्तिः` | Row of the meru table | Mṛtasañjīvanī on the Chandaḥsūtra (Halāyudha, 10th century CE) | Sanskrit |
| `मात्रासङ्ख्या` | Number of moric metres | Vṛttajātisamuccaya (Prakrit) (Virahāṅka, c. 600-800 CE) | Later Indian |
| `मात्राप्रस्तारः` | Enumeration of moric metres | Vṛttajātisamuccaya (Prakrit) (Virahāṅka, c. 600-800 CE) | Later Indian |
| `सामासिकीपङ्क्तिः` | Additive sequence | Gaṇitakaumudī (Nārāyaṇa Paṇḍita, 1356 CE) | Sanskrit |
| `वारसङ्कलितम्` | Repeated sums | Gaṇitakaumudī (Nārāyaṇa Paṇḍita, 1356 CE) | Sanskrit |
| `गोसङ्ख्या` | Cows after n years | Gaṇitakaumudī (Nārāyaṇa Paṇḍita, 1356 CE) | Sanskrit |
| `सम्पुटभद्रम्` | Folded magic squares | Gaṇitakaumudī (Nārāyaṇa Paṇḍita, 1356 CE) | Sanskrit |
| `माधवपरिधिः` | Alternating series for π with corrections | Yuktibhāṣā (Malayalam), Yuktidīpikā (Sanskrit) (attributed to Mādhava; Jyeṣṭhadeva, Śaṅkara Vāriyar, 14th-16th century CE) | Later Indian |
| `माधवशीघ्रपरिधिः` | Series for π from √12 | Yuktibhāṣā, Yuktidīpikā (attributed to Mādhava, 14th-16th century CE) | Later Indian |
| `माधवज्या`, `माधवकोटिज्या` | Sine and cosine series | Yuktibhāṣā, Yuktidīpikā (attributed to Mādhava, 14th-16th century CE) | Later Indian |
| `माधवचापः` | Arc from its tangent | Yuktibhāṣā, Yuktidīpikā (attributed to Mādhava, 14th-16th century CE) | Later Indian |
| `कटपयादिः` | Letters as digits | Kaṭapayādi convention, used in Kerala astronomy (traditional, in use by the 7th-9th century CE) | Later Indian |
| `परिध्यङ्काः` | Digits of π in unlimited arithmetic | PEACOCK (PEACOCK contributors, 2026) | PEACOCK |

"Later Indian" covers works in Malayalam or Prakrit, conventions, and results known only through later authors. "PEACOCK" marks code written for this project that no text describes.

### Limits

- Integers are 64-bit except where the result is a `महासङ्ख्या`. Overflow is a fault, never a wrong answer.
- The sources were read as abstracts, first pages or excerpts of modern scholarship. No manuscript was consulted, and loci that could not be confirmed say so.
- The library states what a text's rule computes. It makes no claim about priority over other traditions.
- `नष्टम्`, `उद्दिष्टम्` and `वृत्तसङ्ख्या` amount to binary conversion and fast doubling. The texts speak of metres, not of binary numbers.

## Tests

`python3 -m unittest tests.library.test_mathematics tests.unit.test_algorithm_registry`

Results are checked against methods that share no code with the library: Python integers for `महासङ्ख्या`, continued fractions for the least solution of every non-square up to 1100, brute force for the pulverizer, Machin's formula for 400 digits of π, and chords of a circle for the quadrilateral. Worked examples from the Līlāvatī, the Bakhshālī manuscript and the Gaṇitakaumudī are included.
