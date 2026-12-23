# Sanskrit Grammar

The [primary-text ledger](../../research/primary-texts.md) distinguishes sourced terminology from modern PEACOCK conventions.

Choose the grammar sample in the playground for sandhi, a numbered rule lookup and a data count. Its source is tested against the packaged reference library.

[Home](Home.md) · [Language Syntax](Language-Syntax.md) · [Tutorials](Tutorials.md)

## Design position (read this first)

PEACOCK is a formal language **written with Sanskrit vocabulary**. It is *not* a
parser for unrestricted Sanskrit prose, not a complete computational
*Aṣṭādhyāyī*, and not a claim that classical grammar solves programming-language
design. Every analogy has an explicit implementation boundary — detailed in
[`docs/language/sanskrit.md`](https://github.com/Raghav549/Peacock/blob/main/docs/language/sanskrit.md).

- Language name: **PEACOCK / मयूर**.
- Reserved vocabulary is Sanskrit; operators/punctuation remain ASCII.
- The normative grammar (EBNF, types, capabilities, limits) is
  [`SPECIFICATION.md`](https://github.com/Raghav549/Peacock/blob/main/SPECIFICATION.md).

## The व्याकरण engine

The `peacock/vyakarana/` package ships a **complete offline corpus and
executable derivation engine** — no network, no scripting injection:

- **3,983 sūtra texts** from `1.1.1 वृद्धिरादैच्` to `8.4.68 अ अ`, each with
  numeric ID, kind labels, anuvṛtti/adhikāra references and an executable flag
  (1.3 MB vendored JSON; provenance: `ashtadhyayi-com/data` commit `5744762f0`,
  README-permitted with credit — see `peacock/vyakarana/data/PROVENANCE.md`).
- **3,983 ordered rules** with conflict resolution (5 paribhāṣā including
  `1.4.2 विप्रतिषेधे परं कार्यम्`), adhikāra tracking and derivation logging.
- **46 directly executable transformations**: 20 sandhi + varṇa, paribhāṣā,
  kāraka, samāsa, śabda, dhātu.

### CLI

```bash
./bin/peacock व्याकरण सूत्र 1.1.1            # numbered sūtra text
./bin/peacock व्याकरण अन्वेषय गुण --अवधि 5   # search (≤200 matches)
./bin/peacock व्याकरण प्रत्याहार अच्           # pratyāhāra expansion
./bin/peacock व्याकरण संधि राम इन्द्रः        # → रामेन्द्रः
./bin/peacock व्याकरण साहित्य                 # connected works
./bin/peacock व्याकरण आच्छादन                # executable-rule coverage
```

Unknown sūtras, invalid pratyāhāras and unsupported sandhi boundaries produce a
**controlled error**, never a guessed form. No capability grant needed — it is
fully offline.

### From `.सूत्र`

Native calls include `व्याकरण.सूत्र()`, `व्याकरण.संधि()`, `व्याकरण.नियमप्रयोग()`
(ordered derivation trace with conflict log) and `व्याकरण.अधिकारविस्तार()`.
See [`docs/language/vyakarana.md`](https://github.com/Raghav549/Peacock/blob/main/docs/language/vyakarana.md).

## Vocabulary conventions in the language

| Sanskrit | Means |
| --- | --- |
| `प्रकरण` | module |
| `कार्य` | function |
| `संघटन` | struct |
| `स्थापय` / `प्रत्यानय` | bind / return |
| `यदि` / `यावत्` / `प्रति` | if / while / for |
| `यत्न` `गृह्ण` `क्षिप` | try / catch / throw |
| `निश्चिनु` | assert |
| `मुद्रय` | print |
| `अधिकार` | capability declaration |
| `प्रतिमान` / `अभ्यास` | model / training |
| `एकाग्रता` / `रूपान्तरक` | attention / transformer |

## Research boundaries (honest)

- Pāṇinian inspiration is structural (अधिकāra-style context, pratyāhāra
  compactness); it is **not** a claim of Aṣṭādhyāyī completeness.
- The full executable grammar beyond the 20 sandhi rules remains roadmap work —
  see [Roadmap & Status](Roadmap-and-Status.md).

**Next:** [Language Syntax](Language-Syntax.md) · [Tutorials](Tutorials.md)
