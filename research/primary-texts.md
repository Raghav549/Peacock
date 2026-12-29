# Primary-text source ledger

The [historical mathematics example](../examples/historical_math.सूत्र) and its [package check](../tools/native_package.सूत्र) reproduce a numerical identity. Attribution and dating depend on textual evidence recorded here.

This ledger records the Sanskrit grammatical and mathematical sources consulted for
PEACOCK's native catalog, symbol registry and research notes. It is an audit trail,
not a critical edition. Records were fetched on **2026-12-23** unless a different
date is stated.

## Reading rules

PEACOCK keeps four kinds of claim separate:

| Class | Meaning | Example in this repository |
|---|---|---|
| `attested` | A rule, notation or table is stated in a named primary text or an accepted edition/translation of it. | Āryabhaṭīya alphabetical numeration; the four Kaṭapayādi rows; Piṅgala's eight gaṇas; the fourteen Māheśvara rows. |
| `modern-generalization` | A systematic completion or modern restatement derived from an attested rule, but not claimed as a historical usage. | Row-local expansion of all 43 Māheśvara start+marker combinations; modern index ranges in the native family catalog. |
| `conventional` | A standard modern mathematical or computational operation with a Sanskrit technical name; no historical text is credited. | Primality, factorials, radicals, unit fractions, Boolean truth tables. |
| `peacock-original` | Defined for PEACOCK as a symbol, binding or library function and not attributed to any historical author. | The `PEACOCK` entries in the symbol registry and the generated name families. |

No manuscript image was collated. A web page or archive record being accessible does
not mean the whole work was read; the "verified here" column states the limit.

## Sanskrit grammar and Pāṇinian sources

| Work | Edition / witness and URL | Verified here on 2026-12-23 | Used for |
|---|---|---|---|
| Aṣṭādhyāyī | GRETIL e-text, data entry Mari Minamino, version 2020-07-31, from Aryendra Sharma's *Kāśikā* edition (Osmania University/Sanskrit Academy 1969–1985): <https://gretil.sub.uni-goettingen.de/gretil/corpustei/transformations/html/sa_pANini-aSTAdhyAyI.htm> | Header, source statement, scope and encoding of the e-text. The repository's separate 3,983-sūtra text corpus has its own provenance record under `peacock/vyakarana/data/PROVENANCE.md`; the GRETIL page was not diffed against it in this session. | Grammar corpus orientation; citation target for Pāṇinian rules. |
| Māheśvara / Śiva sūtras | CTLF record 4307, *Pratyāhārasūtra*: <https://ctlf.huma-num.fr/n_fiche.php?cod=4307>; and the Kāśikāvṛtti opening (the sūtras with Jayāditya's own vṛtti), GRETIL e-text, data entry Mari Minamino, from Aryendra Sharma's *Kāśikā* edition (Osmania University/Sanskrit Academy 1969–1985): <https://gretil.sub.uni-goettingen.de/gretil/1_sanskr/6_sastra/1_gram/jvkasixu.htm> | CTLF record (2026-12-23): title, alternate names, fourteen ordered formulae and appendage status. Kāśikāvṛtti (2026-12-28): all fourteen sūtras read against the served vṛtti text, section closing `iti pratyāhāraprakaraṇam`; the served sūtra 11 reads `kha pha dha ḍha tha ca ṭa ta v` where the received text is `खफछठथचटतव्` — assessed as a CSX transcription shift (छ/ठ are one code-point step before ध/ढ), corroborated by the systematic phoneme arrangement (voiced aspirates already in sūtra 9 `घढधष्`) and the universal received reading; the repository keeps `खफछठथचटतव्`. The `pratyahara.py` module previously named here was retired with the Python implementation (see CHANGELOG slice 22); the pratyāhāra engine now lives in `bootstrap/portable/व्याकरण.सूत्र` and `tests/native/शिवसूत्र.सूत्र` pins the fourteen received strings plus the classic expansions अच्/यण्/झश्/झल्/हल्. | Māheśvara-sūtra symbols and pratyāhāra validation; `व्याकरण_शिवसूत्राणि()`. |
| Dhātupāṭha | Pramāṇa catalogue page: <https://indike.org/pramana/in.vedanga.vyakarana.dhatu.dhatupatha-3> | Page metadata: ten classes, 2,323 passages, 5,123 words, partly digitised, with the ten class headings `bhvādayaḥ` through `curādayaḥ`. No full text was downloaded or vendored. | Catalog scope only; PEACOCK does not claim a complete Dhātupāṭha corpus. |
| Gaṇapāṭha | Pramāṇa catalogue page: <https://indike.org/pramana/in.vedanga.vyakarana.khila.ganapatha> | Page metadata: 271 passages, 6,957 words, complete digital text attributed to Sansknet; first entries inspected. No full text was downloaded or vendored. | Catalog scope only; no gaṇa-list algorithm is derived from it. |
| Nyāyasūtra | GRETIL e-text, Sansknet Project data entry, version 2020-07-31: <https://gretil.sub.uni-goettingen.de/gretil/corpustei/transformations/html/sa_gautama-nyAyasUtra.htm> | Header and e-text presentation. | Orientation for the `न्याय`/logic vocabulary only; no sūtra is cited for a computed result. |
| Tattvacintāmaṇi, Śabdakhaṇḍa | GRETIL e-text: <https://gretil.sub.uni-goettingen.de/gretil/1_sanskr/6_sastra/3_phil/nyaya/gangtciu.htm> | Location and incomplete status; not used as an algorithm source. | Navya-Nyāya orientation only. |

The Dhātupāṭha and Gaṇapāṭha pages are catalogue evidence. PEACOCK does **not**
bundle those texts, and no count of "Sanskrit roots" or "gaṇas" is claimed as a
verified corpus size.

## Sanskrit mathematical and astronomical sources

| Work | Edition / translation and URL | Verified here on 2026-12-23 | Used for |
|---|---|---|---|
| Āryabhaṭīya | GRETIL e-text (T. Hayashi, from K. S. Shukla's INSA 1976 edition): <https://gretil.sub.uni-goettingen.de/gretil/corpustei/transformations/html/sa_AryabhaTa-AryabhaTIya.htm>; W. E. Clark's 1930 translation: <https://archive.org/details/TheAryabhatiyaOfAryabhata> and <https://en.wikisource.org/wiki/Āryabhaṭīya_of_Āryabhaṭa> | The GRETIL header; Clark's note on the alphabetical numeration (Daśagītikā B): varga consonants k–m = 1–25, avarga y–h = 30–100, nine vowels marking place pairs, with the worked example `cayagiyiṅuśuchlṛ` = 57,753,336; and II.2 place names `eka` through `vṛnda` as tenfold classes. | `आर्यभटसंज्ञा` symbols, `आर्यभटस्थान` symbols, existing algorithm registry entries GAN-003/004/005/006/007/008. |
| Brāhmasphuṭasiddhānta | GRETIL e-text (Takao Hayashi, from S. Dvivedin's Benares 1902 edition): <https://gretil.sub.uni-goettingen.de/gretil/corpustei/transformations/html/sa_brahmagupta-brAhmasphuTasiddhAnta.htm> | GRETIL header, data-entry date and chapter scope (selected chapters, not the whole treatise). Verse-level claims in `research/algorithms.json` continue to rely on the cited studies there. | Existing GAN-011/012/013/014 entries; no new verse claim is added here. |
| Chandaḥsūtra (Piṅgala) | Bibliotheca Indica edition, ed. Viśvanātha Śāstrī, Calcutta 1874, with Halāyudha's commentary: <https://rarebooksocietyofindia.org/book_archive/196174216674_10155615448061675.pdf>; romanised study by Ānandajoti Bhikkhu (2004): <https://ancient-buddhist-texts.net/Textual-Studies/Chandas-Sastra/Chandas-Sastra.pdf> | Title page, editor, series and publisher of the 1874 print; existence/record of the 2004 study. The eight gaṇa names य म त र ज भ न स are used as attested notation; the row-local prastāra operations are limited to the existing algorithm registry GAN-019 through GAN-023. | `पिङ्गलगण` symbols; existing prosody algorithms. |
| Śulbasūtras | Primary: Baudhāyana Śulbasūtra, sa.wikisource.org/wiki/बौधायनशुल्बसूत्रम् (sections 1–8 fetched 2026-12-28 via the mobile host); secondary witness for the same Sanskrit: eternalraga.com/en/scriptures/vedangas/baudhayana-sulbasutra (accessed 2026-12-28, Devanagari preserved verbatim as on Wikisource). Bibliographic: George Thibaut, "On the Śulbasūtras", *JASB* 44 (1875), pp. 227–275: <https://archive.org/details/biostor-281230>; S. N. Sen and A. K. Bag (eds.), INSA 1983: <https://archive.org/details/Kium_the-sulaba-sutras-of-baudayana-apastamba-katyayana-and-manava-by-sn-sen-and-ak-b> | Sections 1–8 read from the served Sanskrit on 2026-12-28: units (1.3), square/oblong constructions (1.4–1.8), the diagonal rules 1.9–1.12 (square↔circle transformations, the general rectangle theorem, Pythagorean triples at 1.13), the √2 approximation 2.12, and the transformation rules 2.1–2.11. The 1.13 triple list (3-4-5, 5-12-13, 8-15-17, 7-24-25, 12-35-37, 15-36-39) is verified natively by exact arithmetic (GAN-039); 15-36-39 is a non-primitive triple — the list is illustrative of the diagonal rule, not a primitive-only list. Sections 9–10 (ritual construction prose) were not re-fetched after the host began returning errors; the mathematically central content is in chapters 1–2 and is fully captured. | GAN-001 (√2), GAN-038 (square-circle transformations 1.9–1.11), GAN-039 (Pythagorean triples 1.13). |
| Līlāvatī and Bījagaṇita (Bhāskara II), with Brahmagupta's arithmetic/algebra | H. T. Colebrooke, *Algebra, with Arithmetic and Mensuration, from the Sanscrit of Brahmegupta and Bháscara* (London: John Murray, 1817): <https://archive.org/details/algebrawitharith00brahuoft> | Archive metadata and scan availability. | Existing historical algorithm clusters; bibliographic support for future work. |
| Gaṇitasārasaṅgraha (Mahāvīrācārya) | M. Rangacharya (tr.), Government Press, Madras 1912: <https://archive.org/details/in.ernet.dli.2015.196163> | Archive metadata and title/publication data. | Existing GAN-016/017/018 entries; no new verse claim. |
| Pāṭīgaṇita (Śrīdhara) | K. S. Shukla (ed. and tr.), Lucknow University 1959: <https://archive.org/details/Patiganita> | Title page and archive record. | Bibliographic support only; not cited for a new computed claim. |
| Mahābhāskarīya (Bhāskara I) | K. S. Shukla (ed. and tr.), Lucknow University 1960: <https://archive.org/details/MahaBhaskariya> | Title page, preface and archive text presentation. | Existing GAN-010 sine approximation with `gupta1967bhaskara`. |
| Gaṇitakaumudī (Nārāyaṇa Paṇḍita) | Part I, ed. Padmākara Dvivedī, Princess of Wales Sarasvati Bhavana Texts 57, Benares 1936; Part II, Benares 1942: <https://archive.org/details/ganithakoumudipa015625mbp> | Foreword to Part II dated 20-10-1942 and its statement that Part I appeared in 1936 as No. 57; archive record for Part II. | Existing GAN-026 through GAN-029 entries; bibliographic support. |
| Sūryasiddhānta | Ebenezer Burgess, *Translation of the Sūrya-Siddhānta* (New Haven: American Oriental Society, 1860): <https://archive.org/details/dli.bengal.10689.17955> | Archive bibliographic record. | Orientation only; no new algorithm from this text. |
| Kaṭapayādi | IIT Kanpur Jñānasangraha, Kaṭapayādi table: <https://sanskrit.iitk.ac.in/jnanasangraha/sankhya/katapayaadi> | The four consonant rows (`k–ñ`, `ṭ–n`, `p–m`, `y–h`), zero rule for vowels/`ñ`/`ṇ`, and the page's Sadratnamālā citation. | `कटपयादि` symbols and their independent verifier check. |
| Bhūtasaṃkhyā | Alessandra Petrocchi, "The Bhūtasaṃkhyā Notation", ORA record: <https://ora.ox.ac.uk/objects/uuid:5babcfd0-ae8d-4eb6-9ce9-5df583dc1951>; IIT Kanpur Jñānasangraha word list: <https://sanskrit.iitk.ac.in/jnanasangraha/sankhya/bhoota/list> | ORA record/abstract (2017-01-01) and the IITK word list for numbers 0–64. Full ORA chapter PDF was not retrievable, so page numbers are not claimed. Ambiguous words that the list assigns to more than one number are kept with explicit value-qualified glyphs. | `भूतसंख्या` symbols; each binding records only the number given by the cited table. |
| Yuktibhāṣā / Kerala school | Existing bibliography entries `sarma2008yuktibhasa`, `krishnachandran2024pi`; Springer catalogue record <https://link.springer.com/book/9781848820722> | Catalogue metadata rechecked; no new algorithm added in this release. | Existing GAN-030 through GAN-033 entries. |

## Discrepancies and limits to keep visible

1. **Pratyāhāra counts.** The Māheśvara rows have fourteen formulae. A row-local
   enumeration (a sound with the marker ending its own row) yields 43 distinct
   strings, while traditional lists and the CTLF record discuss smaller inventories
   actually used in the Aṣṭādhyāyī. PEACOCK's registry therefore labels all 43 as a
   *modern enumeration of row-local expansions* and does not claim that every one is
   used by Pāṇini.
2. **Bhūtasaṃkhyā polysemy.** The IITK table gives some words under more than one
   number (for example `ब्रह्मन्` under 0 and 1, and `रन्ध्र` under 0 and 9). The
   registry disambiguates those glyphs by attaching the value, rather than silently
   choosing one reading.
3. **Edition differences.** Numbering of Śulbasūtra and other verses differs between
   editions. `research/algorithms.json` keeps the locus wording used there and marks
   uncertain loci; this ledger does not replace that.
4. **Partial e-texts.** GRETIL's Brāhmasphuṭasiddhānta file covers selected
   chapters; its Tattvacintāmaṇi file is incomplete. Neither is treated as a
   complete critical edition.
5. **Not consulted.** No physical manuscript, no critical apparatus and no complete
   English translation was newly collated for this release. Older bibliography
   entries were not retroactively verified.

## Machine checks

- `tools/verify_symbol_registry.सूत्र` (native) checks that every cited key in the
  serialised symbol registry exists in `research/references.bib`, that provenance
  classes are respected, that glyphs/names/definitions are unique and that every
  symbol's binding executes against an independent expected value.
- `tools/verify_command_catalog.सूत्र` (native; run with `--compiler` at the seed compiler) checks the expanded native command
  catalog, including Sanskrit source spellings, documentation, examples and failure
  behaviour.
- `python -m unittest tests.unit.test_documentation` checks that every citation key
  used in Markdown exists in the bibliography and that relative links resolve.
