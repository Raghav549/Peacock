# PEACOCK 0.8.0 native preview

Extract the ZIP. Only open trusted PKB files. The native VM and local line predictor require no Python, Node or compiler at runtime. The program uses the C runtime and covers the native subset. It does not read reference .बीज artifacts or implement the full model DSL and graphical frontend.

In Windows Command Prompt run these commands from the extracted folder.

```bat
peacockvm.exe --run < tour.pkb
peacockvm.exe --run < train.pkb
peacockvm.exe --run < render.pkb > feather.ppm
```

On Linux and macOS use `./peacockvm --run < tour.pkb`. The preview binaries are unsigned. Build from source if your system requires signed software.

## Compiler independence

From a source checkout, `peacockvm --compile-with compiler.pkb < bootstrap/compiler.सूत्र > rebuilt.pkb` runs the compiler inside the VM. Compare the output with compiler.pkb. Programs can also be compiled by passing their UTF-8 source on stdin to this command. The initial VM build still uses C. PKB is a local format for trusted artifacts.

## Local suggestions

Feed UTF-8 text up to the cursor to `peacock-assist suggest` without adding a newline. A newline requests the next line. The command prints up to three matching lines. The MIT-licensed frequency model was trained from all 50 valid .सूत्र files in this checkout. It uses a previous-line bigram with a unigram fallback. Comments beginning a line, empty lines and lines over 384 bytes are excluded as candidates. It can repeat training text, including identifiers. It cannot invent unseen lines. There is no held-out accuracy claim. Refit with `python assistant/train.py` from the repository root and rebuild the assistant with `cc -std=c11 -O2 assistant/assist.c -o peacock-assist`.

`peacock-assist fix` reads a source document and prints a proposed edit for simple missing statement semicolons. This is a rule-based preview. The CLI does not change files. The editor command and MCP bridge pass the edit through the subset compiler before offering it. Review changes for multiline expressions.

## Editors and agents

For VS Code, Cursor or another compatible extension host, copy the included editors/vscode directory to the host's extensions directory as peacock-language.peacock-language-0.8.0, then restart it. Set peacock.nativeDirectory in user settings to the absolute extracted directory containing both executables. Open a trusted .सूत्र document, request completions, or run PEACOCK Repair missing semicolons from the command palette. Edits remain unsaved and undoable.

For Cursor or Claude Desktop, merge this server entry into the client's MCP settings. Supply the full absolute path to the extracted mcp.mjs. Use Node 20 or later for this optional bridge.

```json
{"mcpServers":{"peacock":{"command":"node","args":["/absolute/path/to/mcp.mjs"]}}}
```

Claude Code can register the server with `claude mcp add --transport stdio peacock -- node /absolute/path/to/mcp.mjs`. For Codex add this block to the MCP configuration.

```toml
[mcp_servers.peacock]
command = "node"
args = ["/absolute/path/to/mcp.mjs"]
```

The bridge exposes suggest, check and fix over stdio. Each takes a source string, with a 256 KiB input limit. It runs local helpers on submitted text and does not execute the program, read project paths, save changes or contact a remote model. Check requires a complete native program, including any imported module sources.
