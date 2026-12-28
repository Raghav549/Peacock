# Sanskrit Mathematics

[Home](Home.md) · [Sanskrit Grammar](Sanskrit-Grammar.md) · [Standard Library](Standard-Library.md)

Run the reference example from the checkout:

```sh
python -m peacock run examples/historical_math.सूत्र
```

It exercises कुट्टक, चक्रवाल and combinatorics. The pair 1766319049 and 226153980 solves x² − 61y² = 1. The example is included in the native VM’s 24-example verification, but the reference registry is broader than the native portable library.

## Registry and provenance

The 2,185 executable symbols are classified as 528 attested, 43 modern generalizations, 10 conventional and 1,604 PEACOCK-original. These describe the provenance classes; 1,604 original glyphs do not imply that their underlying mathematical operations were unknown or newly discovered. Only the Python reference embeds the complete registry.

Follow [mathematics](../mathematics.md), [symbols and definitions](../../research/symbols.md), [primary-text ledger](../../research/primary-texts.md) and the [bibliography](../../research/references.bib). Read the source-access boundaries and do not conflate catalogue metadata with a consulted manuscript.

```sh
native-build/sankalak tools/generate_symbol_registry.सूत्र -o native/generate-symbol-registry
./native/generate-symbol-registry --check
native-build/sankalak tools/verify_symbol_registry.सूत्र -o native/verify-symbol-registry
./native/verify-symbol-registry
```

**Next:** [Standard Library](Standard-Library.md)
