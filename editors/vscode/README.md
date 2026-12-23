# PEACOCK for VS Code and Cursor

From the repository root run `node --check editors/vscode/extension.js` and `node tools/test_native_editor.cjs build/native` after building `make -f bootstrap/Makefile tools`. The handler tests use local native executables.

Extension 0.15.0 (see `package.json`) supports .सूत्र files, Sanskrit syntax highlighting and offline suggestions. Set `peacock.nativeDirectory` to the absolute path of the extracted native package. Select PEACOCK as the document formatter to use the bundled PEACOCK formatter.

Open a saved file in a trusted workspace and search for PEACOCK in the command palette. **परीक्षस्व** checks the source, **निरीक्षस्व** lists the bytecode and **चालय** runs the saved program. Results appear in the PEACOCK output channel. Run longer training jobs in a terminal since editor commands time out after 30 seconds.

Semicolon repair uses the active buffer. Its validation runs via stdin and cannot resolve additional local files. The extension has no debugger or language server.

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
