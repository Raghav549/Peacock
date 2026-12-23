# GitHub Linguist support: prepared, not accepted

The [Linguist grammar](../linguist/peacock.tmLanguage.json) and [editor grammar](../editors/vscode/syntaxes/peacock.tmLanguage.json) are separate distribution inputs. Compare their contents when updating token rules.

Use bootstrap/compiler.सूत्र as a large real-world input when checking highlighting. Keep the .सूत्र file extension intact. Generated bootstrap/seed.c belongs to the C toolchain.

PEACOCK is **not** a GitHub-recognised language. Nothing has been submitted
upstream. The repository is prepared so a contribution can be made when the
language is stable enough to justify it.

## Files in this repository

```
linguist/
  languages.yml      # proposed language entry (name, type, extensions, tm_scope, ace_mode)
  peacock.tmLanguage.json   # TextMate grammar for .सूत्र
  samples/           # representative .सूत्र programs
  SUBMISSION.md      # submission checklist and current requirements
```

## Proposed registration

* Name: `Peacock`
* Type: `programming`
* Extensions: `.सूत्र`
* `tm_scope`: `source.peacock`
* `ace_mode`: `text`
* `codemirror_mode`/`codemirror_mime_type`: omitted until a mode exists

## Requirements that must be satisfied upstream (checked, not assumed)

Linguist requires a language to be used in real repositories, with a grammar,
samples and a maintainer. A pull request must add the entry to `languages.yml`,
the grammar to `vendor/grammars` or a new submodule, and samples to
`samples/<Language>/`. Requirements change; verify the current CONTRIBUTING guide
and grammar registry before submitting.

## Status

| Step | State |
|---|---|
| Investigate Linguist requirements | done (documented in `linguist/SUBMISSION.md`) |
| Language definition and `.सूत्र` mapping | prepared |
| TextMate grammar | prepared |
| Representative samples | present in `linguist/samples/` (compiled by the real compiler) |
| Distinctive logo/icon | [coral-pink pixel-tail mark](../assets/peacock.svg) and [current transparent logo](../assets/peacock-coral.png) |
| Upstream pull request | **not opened** |
| Accepted by GitHub | **no** |

Do not claim official recognition, syntax highlighting on GitHub, or inclusion
in the language picker until the upstream change is merged.
