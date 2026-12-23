# PEACOCK Modules — user file imports

## Native module graph

Run `./bootstrap/run.ps1 examples/modules/main.सूत्र` to discover siblings and modules under the root’s peacock_modules directory. For an explicit build use the command below.

From Windows run `./bootstrap/build.ps1 -Source examples/modules/main.सूत्र -Module examples/modules/सहायक.सूत्र`. Supply the complete dependency graph once per module, in any order after the root. The compiler traverses transitive imports and rejects cycles. The native path shares a namespace and rejects missing, unexpected or duplicate modules. Use the reference resolver below for automatic file discovery.

PEACOCK now supports genuine multi-file programs. This is the foundation for
self-hosting the compiler.

## Syntax

```text
प्रकरण मुख्य
उपयोग सहायक        // file import: सहायक.सूत्र in same directory
उपयोग तन्त्रजाल     // builtin: kept as capability namespace

कार्य मुख्य() -> एकक {
    वर्ग(५); // from सहायक.सूत्र
}
```

Save the snippets beside [सहायक.सूत्र](../../examples/modules/सहायक.सूत्र). A dotted import such as `उपयोग pkg.गणित` also needs `pkg/गणित.सूत्र`.

## Resolution

* `उपयोग <name>;` where `<name>` is **not** a known builtin namespace
  (`तन्त्रजाल`, `सञ्चय`, `गणित`, `पाठ्य`, etc.) is treated as a file import.
* File search: `<base_dir>/<dotted_path>.सूत्र` and `<base_dir>/peacock_modules/<dotted_path>.सूत्र`
  with both internal and surface (Sanskrit) file-name variants.
* A name not found there is looked up in the PEACOCK library
  (`bootstrap/portable/`): `महासङ्ख्या`, `प्राचीनगणितम्`.
* A file imported from several places is loaded and merged once.
* `क.ख(…)` finds the function `ख` declared in `क`, or else `क_ख`.
* Imports are merged flat: top-level `कार्य`/`संघटन`/`प्रतिमान`/`अभ्यास` become
  available in the importer. Duplicate names are errors.
* Recursive imports are resolved depth-first; circular imports are rejected
  with `PE3001`.
* Builtin `उपयोग` entries are preserved for capability checking.

## Example

```
examples/modules/
  सहायक.सूत्र  — defines वर्ग, घन, बिन्दु
  main.सूत्र    — उपयोग सहायक; calls वर्ग(५)
```

```bash
./bin/peacock run examples/modules/main.सूत्र
# वर्ग ५ = 25
```

## Qualified access

Both forms work:

```text
उपयोग सहायक
कार्य मुख्य() -> एकक {
    वर्ग(५);           // unqualified (flat merge)
    सहायक.वर्ग(५);     // qualified
    सहायक.बिन्दु(१,२); // struct via module
}
```

## Aliases (`रूपेण`)

`रूपेण` introduces a local alias; only the alias is visible:

```text
उपयोग गणित रूपेण g
उपयोग सहायक रूपेण S

कार्य मुख्य() -> एकक {
    g.वर्गमूल(९.०);
    S.वर्ग(५);
}
```

## Limitations (0.4)

* Flat merge + qualified `module.func`/`module.Struct` + `रूपेण` aliases now implemented.
* No package versioning; `peacock_modules/` is conventional, not enforced.

This is an incremental foundation; future phases will add re-exports,
visibility control and a deterministic package manager.
