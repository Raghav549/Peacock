# PEACOCK for VS Code (prepared)

Extension 0.10.0 tracks package version 0.10.0. Open bootstrap/compiler.सूत्र and examples/modules/main.सूत्र to inspect Devanagari identifiers and imports. Run the CLI separately for semantic checks.

A minimal, declarative extension: language registration for `.सूत्र`, bracket and
comment behaviour, and a TextMate grammar shared with the proposed Linguist
submission. There is no language server, formatter or debugger yet.

```bash
cd editors/vscode
npm install -g @vscode/vsce   # optional, external tool; not required to edit
vsce package
```

This package has **not** been published to the VS Code Marketplace, and GitHub
does not yet recognise PEACOCK. The grammar is also usable by any TextMate-
compatible editor by copying `syntaxes/peacock.tmLanguage.json`.

Known limitations: contextual keywords (`input`, `output`, `stack`, `epochs`,
...), named arguments and type parameters receive only generic highlighting.
