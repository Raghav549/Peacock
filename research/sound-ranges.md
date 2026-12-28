# Sound ranges and lexical boundaries

For a reproducible native run, [direct.sh](../tools/direct.सूत्र) emits `ranges.txt` from the compiled range fixture. Inspect the rows as well as the aggregate counts when changing marker selection.

## प्रत्याहारः

आदिवर्णात् आरभ्य निर्दिष्टम् इत्संज्ञकं वर्णं यावत् सामान्यवर्णाः सङ्गृह्यन्ते । इत्संज्ञकाः वर्णाः फले न सन्ति । यथा इक् इत्यस्य इ उ ऋ ऌ इति फलम् ।

[Native implementation](../bootstrap/portable/व्याकरण.सूत्र) · [Executable cases](../bootstrap/direct/प्रत्याहारपरीक्षा.सूत्र)

The library takes an initial sound and a terminating marker with virāma, e.g. `यण्`. It reads fourteen ordered groups, omits markers and returns base letters in encounter order. The first reachable marker wins. Thus `अण्` stops in group 1 and `यण्` in group 6. Deduplicating ह, ignoring ASCII spaces and rejecting malformed or reversed ranges are PEACOCK interface conventions. This is a base-letter inventory. It does not infer vowel length variants, choose readings from grammatical context or split program identifiers by sandhi. These choices keep token boundaries stable.

## Source ledger

The following entries record the material consulted. The code uses a separately checked sound inventory already present in the project's reference implementation. No manuscript images, modern translations or commentary datasets are bundled here. Unknown rights give no redistribution clearance.

| Witness and location | Passage and use | Rights observed |
|---|---|---|
| [University of Hyderabad, Pāṇini with anuvṛtti](https://sanskrit.uohyd.ac.in/scl/ashtadhyayi_simulator/aRt.html), 18 February 2024, V. Sheeba and students, Pawan Goyal, checked by Himanshu Ayachit | 1.1.71, आदिः अन्त्येन सहेता. Read the initial together with a final marker. The page also displays inherited material, which must be distinguished from the short sūtra. | Markup licence unverified |
| [Māheśvara rows and explanatory examples](https://sa.wikisource.org/wiki/अष्टाध्यायी_हिन्दी_व्याख्या_सहितम्/माहेश्वर_सूत्राणि), community transcription, individual editor and edition unclear | 0.1.1–14 and 0.2.1–3. Check the order, repeated ण् and examples of अण् and अच्. Explanatory lists include variants beyond the literal sequence. | Page-specific terms unverified |
| [Internet Archive, Vasu translation](https://ia800504.us.archive.org/11/items/ashtadhyayi/ashtadhyayi0.pdf#page=1), originally 1891–98 | Title page identifies Jayāditya and Vāmana's Kāśikāvṛtti as interpretative basis. [Introduction p. v](https://ia800504.us.archive.org/11/items/ashtadhyayi/ashtadhyayi0.pdf#page=5) describes the eight-chapter organisation. Keep commentary distinct from the numbered rule text. | Scan reuse unverified |
| [Penn, Ms. Coll. 390 Item 252](https://openn.library.upenn.edu/Data/0002/html/mscoll390_item252.html), Pāṇini, 1725 according to catalogue | Catalogue identifies title f. 1r and colophon f. 60r, with nonconsecutive foliation. Catalogue evidence only. No independent folio transcription or variant claim. | Image rights unverified |
| [Dhātupāṭha, digital listing](https://www.ashtadhyayi.com/dhatu/), Pāṇinian tradition, revision unspecified | 01.0001 भू सत्तायाम्. A root entry distinguishes meaning and class. Computational meanings require separate attribution. | Reuse unverified |
| [Gaṇapāṭha, digital listing](https://ashtadhyayi.com/ganapath), Pāṇinian tradition, revision unspecified | Group 1, सर्वादिः, linked to 1.1.27. Explicit membership differs from a phonological range. | Reuse unverified |
| [Patañjali, Mahābhāṣya, GRETIL](https://gretil.sub.uni-goettingen.de/gretil/1_sanskr/6_sastra/1_gram/pmbhasuu.htm), Kielhorn 1880–85 revised by Abhyankar, Cardona input, Kobayashi formatting | P_1,1.27.3, KA I 87.7–89.3 considers name and subordinate uses in the discussion of सर्वादि. A spelling match alone cannot determine role. | Reference only under source terms |
| [Krishnan and Kulkarni, Sanskrit Segmentation Revisited](https://aclanthology.org/2019.icon-1.12/), ICON 2019, pp. 105–114 | [Opening discussion](https://aclanthology.org/2019.icon-1.12.pdf#page=1) describes boundary changes in continuous text. Keep linguistic segmentation an explicit operation. | Article reuse unverified |

The last four entries inform design constraints. This change implements sound ranges only. See [corpus provenance](../peacock/vyakarana/data/PROVENANCE.md) for the separate imported rule text and its credit conditions.

## Voice and case candidates in the native VM

[Preeti Patel, E-Teaching Capsule for Srimad Bhagavad-Gita](https://sanskrit.uohyd.ac.in/faculty/amba/PUBLICATIONS/Student_Thesis/Preeti_PhD.pdf#page=241) (University of Hyderabad hosted PDF, submission dated 2018, appendix C, kāraka entries 1–4) distinguishes the semantic agent in 1.4.54 and object in 1.4.49 from how they are expressed. Compare [Pāṇini with inherited context](https://sanskrit.uohyd.ac.in/scl/ashtadhyayi_simulator/aRt.html) (Sheeba et al., edition above), 2.3.1–2, 2.3.18 and 2.3.46. The instrumental may express an agent or instrument. The condition अनभिहिते matters for case assignment. Neither digital source has a verified redistribution grant here.

The new VM operation models a limited set of possibilities for simple transitive clauses. It preserves multiple case analyses and accepts a caller-supplied voice. This is a software heuristic. It does not infer verb voice, rank parses, implement all exceptions or equate every nominative with an agent. The earlier कारक operation still returns a single heuristic label for compatibility.

### कारकविकल्पाः

`व्याकरण.कारकविकल्पाः(रूपम्: अक्षरमाला, प्रयोगः: अक्षरमाला) -> सूची<अक्षरमाला>`

प्रयोगः कर्तरि, कर्मणि अथवा अनिर्णीतम् । कोशे रूपाभावे रिक्ता सूची लभ्यते । अनुचिते प्रयोगे दोषः । उदाहरणम् — `व्याकरण.कारकविकल्पाः("रामेण", "कर्मणि")` इत्यत्र कर्ता करणं च सम्भाव्ये ।

Each entry gives lemma, case, number and candidate role. The operation considers only the first three cases in the embedded paradigms. See the [ambiguity and error tests](../bootstrap/direct/कारकपरीक्षा.सूत्र).
