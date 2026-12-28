# Standard Library and Command Reference

[Home](Home.md) · [Mathematics](Mathematics.md) · [API Reference](API-Reference.md)

The Python reference compiler registers 1,327 keys: the 174 original catalog entries and 1,153 expanded math/logic commands under अङ्क and तर्क. The expanded set comprises 300 indexed primes, 149 factorials, 199 unit fractions, 249 radicals and 256 ternary truth functions. The raw registry includes aliases and several overloaded signatures; the total is not a claim that all entries are separate research inventions.

- [Generated command registry](../../research/commands.md) and Sanskrit usage examples.
- Reference signatures and capabilities (Python-era `builtins.py` retired in slice 22; native signatures are in the [command catalog](https://github.com/Raghav549/Peacock/blob/v0.17.0/research/commands.md)).
- [Native/portable library profiles](../sankalak.md) and [bootstrap guide](../../bootstrap/README.md).
- [Imports and local modules](../language/modules.md).

The 1,153-command expansion is native in the standalone सङ्कलक compiler (not in the C VM); its portable library covers the original 174 catalogued natives. To verify generated data and examples in a reference checkout:

```sh
native-build/sankalak tools/generate_command_catalog.सूत्र -o native/generate-command-catalog
./native/generate-command-catalog --check
native-build/sankalak tools/verify_command_catalog.सूत्र -o native/verify-command-catalog
./native/verify-command-catalog --compiler native-build/sankalak
```

**Next:** [API Reference](API-Reference.md)
