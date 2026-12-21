# PEACOCK 0.10.0 native preview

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

Feed UTF-8 text up to the cursor to `peacock-assist suggest` without adding a newline. A newline requests the next line. The command prints up to three matching lines. The MIT-licensed model combines previous-line frequencies with a neural prefix score. The default completion list contains only observed lines. Treat them as suggestions because they can contain identifiers that are unavailable in your program.

## Neural model

The `peacock-assist neural` command generates an unchecked continuation for one line. A two-layer causal transformer has four attention heads, a 64-character context, 172 character IDs and 92,288 parameters. It trained from scratch for 1,900 updates on 352,642 characters from all 53 valid tracked PEACOCK sources. A further 700 updates fine-tuned the same decoder on stripped code lines. The native forward pass uses per-tensor int8 weights and floating-point arithmetic. The model can generate invalid syntax. There is no held-out accuracy claim or guarantee of novelty.

The preview updates just the output projection with one pass of stochastic gradient descent. The base weights stay frozen. On 1,749 next-character predictions in bootstrap/control.सूत्र, top-1 accuracy rose from 51.46% to 54.03% and mean cross-entropy fell from 2.00018 to 1.81948 nats. This one-file check measures teacher-forced character predictions. It cannot establish whole-line correctness or generalization.

To repeat adaptation in a UTF-8 shell, use the checked-in weights and pass training files before the separator and validation files after it. The tool ignores comments beginning with / or *, very short lines and examples containing unknown characters in the context window. Inspect the reported validation scores before replacing head.inc.

```sh
cc -O3 -std=c11 assistant/fit.c -lm -o fit
LC_ALL=C
export LC_ALL
./fit bootstrap/compiler.सूत्र bootstrap/portable/*.सूत्र -- bootstrap/control.सूत्र > candidate.inc
```

The separate frequency index uses `python assistant/train.py`. The original base training script in 0.9 used CPU PyTorch 2.16.0. Retraining the base on the current corpus changes the vocabulary and requires regenerating the projection. The distributed model includes its weights. To rebuild without Python, use `make -f bootstrap/Makefile tools` or PowerShell 7 and `./bootstrap/build.ps1 -Rebuild`.

`peacock-assist fix` reads a source document and prints a proposed edit for simple missing statement semicolons. This is a rule-based preview. The CLI does not change files. The editor command and MCP bridge pass the edit through the subset compiler before offering it. Review changes for multiline expressions.

## Editors and agents

For VS Code, Cursor or another compatible extension host, copy the included editors/vscode directory to the host's extensions directory as peacock-language.peacock-language-0.10.0, then restart it. Set peacock.nativeDirectory in user settings to the absolute extracted directory containing both executables. Open a trusted .सूत्र document, request completions, or run PEACOCK Repair missing semicolons from the command palette. Edits remain unsaved and undoable.

For Cursor or Claude Desktop, merge this server entry into the client's MCP settings. Use the full path to peacock-mcp.exe on Windows or peacock-mcp on macOS and Linux. The server includes its own compiler and model. No Node installation or shell is required.

```json
{"mcpServers":{"peacock":{"command":"/absolute/path/to/peacock-mcp"}}}
```

Claude Code can register the server with `claude mcp add --transport stdio peacock -- /absolute/path/to/peacock-mcp`. For Codex add this block to the MCP configuration.

```toml
[mcp_servers.peacock]
command = "/absolute/path/to/peacock-mcp"
```

The bridge exposes suggest, neural, check and fix over stdio. Each takes a source string, with a 256 KiB input limit. It checks submitted text in process and does not execute the program, read project paths, save changes or contact a remote model. Check requires a complete native program, including any imported module sources.

The native server embeds cJSON 1.7.19 from Dave Gamble and contributors. See [the MIT license](json/LICENSE).
