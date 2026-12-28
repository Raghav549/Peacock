# PEACOCK native packages

The [experimental direct compiler](../docs/direct.md) rebuilds its PKB image in PEACOCK and emits standalone x86-64 programs for Windows and Linux. The standalone profile covers recursive calls, integer arithmetic, short-circuit conditions, bounded integer lists and text output. The compiler itself runs on the C-backed VM.

Extract the ZIP. Only open trusted PKB files. The native VM and local line predictor require no Python, Node or compiler at runtime. The program uses the C runtime and covers the native subset. It does not read reference .बीज artifacts or implement the full model DSL and graphical frontend.

## Running the 24 examples

Run `./peacockvm examples/historical_math.सूत्र` from the extracted archive. The चक्रवालम् example prints 1766319049 and 226153980, a solution of x² − 61y² = 1. The bootstrap accepts computation grants within the declaring call and its descendants. Arbitrary byte-file paths remain unavailable.

All top-level examples ship as UTF-8 .सूत्र sources and PKB programs. Run these commands in a fresh extracted directory. On Windows use `.\peacockvm.exe` in place of `./peacockvm`. The executable accepts ordinary paths, including paths with spaces when quoted. Only run trusted files.

```sh
./peacockvm examples/tensors.सूत्र
./peacockvm examples/colour_lab.सूत्र
./peacockvm examples/vyakarana.सूत्र
./peacockvm examples/autonomous_agent.सूत्र
./peacockvm --steps 1000000000 examples/spiral.सूत्र
./peacockvm --steps 1000000000 --output aurora.png examples/aurora.सूत्र
./peacockvm --steps 1000000000 --output bands.png examples/colour_spectral.सूत्र
./peacockvm --output scene.png examples/scene3d.सूत्र
./peacockvm --steps 1000000000 --output landscape.png examples/spectral_scene.सूत्र
./peacockvm --steps 1000000000 --frames motion examples/present.सूत्र
./peacockvm --output layout.html examples/ui_builder.सूत्र
./peacockvm --frames ui --click 80,120 examples/ui_events.सूत्र
./peacockvm --listen examples/http_server.सूत्र
```

For the remaining examples use the executable followed by the path, for example `./peacockvm examples/hello.सूत्र`. Use `--run tensors.pkb` in place of the source path to run the matching bytecode. Place the step budget first. The equivalent Sanskrit options are पदसीमा, निर्गम, चित्रावली, स्पर्श and श्रवणम्.

* **Output files.** The host uses the destination you supply with `--output`, even if the example prints its original reference path. Existing files are never overwritten. Choose a fresh prefix for each frame sequence. The host writes up to 32 numbered files such as motion-001.png or ui-002.html.
* **Presentation and UI.** This is a headless renderer. The presentation example writes four PNGs. UI events use one supplied click on the layout, perform hit testing and write before and after HTML documents. No live window opens. The headless event queue returns immediately when empty.
* **Networking.** The server accepts one local GET or POST on 127.0.0.1 with an ephemeral port. Use a second terminal to send `curl --data hello http://127.0.0.1:PORT/test` with the printed port within 60 seconds. Only UTF-8 bodies with a known length up to 64 KiB are supported. This is a development example.
* **Agent and grammar.** The offline agent recognizes numbered sūtra requests and uses the bundled corpus. It has no general LLM planner. The 3,983 texts and inheritance metadata are derived from the [Ashtadhyayi.com data project](https://github.com/ashtadhyayi-com/data). See peacock/vyakarana/data/PROVENANCE.md for attribution. Native grammar uses finite tables, 14 distinct sandhi rule IDs, a limited lexicon and heuristic case roles. Derivations and word checks summarize the available lexical matches.
* **Numerics and rendering.** The native tensor subset supports rank-two matrices with decimal arithmetic and reverse-mode derivatives for matrix multiplication, subtraction, scaling, transpose, row softmax and mean squared error. Colour distance uses Euclidean Oklab. The software rasterizer uses flat face lighting, approximate bounding-sphere shadows and an optional ACES-style curve on 8-bit output. The GPU example runs on the CPU. The transformer example initializes parameters only.

## Direct .सूत्र commands

From the extracted folder on Linux or macOS, run `./peacockvm examples/modules/main.सूत्र`. In PowerShell use `.\peacockvm.exe examples/modules/main.सूत्र`. Paths may contain spaces when quoted. No launcher or separate compiler is needed.

| Sanskrit | Alternative | Result |
| --- | --- | --- |
| चालय | --source | Run source from a path or stdin |
| परीक्षस्व | --check | Compile and validate without running |
| प्रारूपय | --format | Write formatted text to stdout, preserving the file |
| निरीक्षस्व | --inspect | Show source instructions without executing |
| सङ्कलय | --emit | Write binary PKB to stdout |
| विवृणु | --disassemble | List instructions from a PKB file |
| निष्पादय | --run | Execute trusted PKB |
| पदसीमा N | --steps N | Set the VM budget before the command, up to two billion steps |

```sh
./peacockvm परीक्षस्व examples/modules/main.सूत्र
./peacockvm प्रारूपय examples/hello.सूत्र
./peacockvm निरीक्षस्व examples/xor.सूत्र
./peacockvm सङ्कलय examples/modules/main.सूत्र > demo.pkb
./peacockvm विवृणु demo.pkb
./peacockvm निष्पादय < demo.pkb
./peacockvm पदसीमा 1000000000 examples/spiral.सूत्र
```

Use a binary-safe shell for PKB redirection. Never redirect formatter output over its input file. The default VM budget is 300 million instructions. The spiral training run needs the higher limit shown above. Paths to source files enable automatic import discovery only for the trusted compiler. It uses the PEACOCK lexer, resolves embedded modules first, then searches beside the root and in its peacock_modules directory. Files share a flat namespace. Local source inputs together may occupy up to 256 KiB. Use trusted trees only. The compiler rejects incorrect module names, cycles and missing dependencies. Stdin and guest programs cannot open local modules.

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

Feed UTF-8 text up to the cursor to `peacock-sahayak suggest` without adding a newline. A newline requests the next line. The command prints up to three matching lines. The project-licensed model (see [license and earlier grants](../LICENSE.md)) combines previous-line frequencies with a neural prefix score. The default completion list contains only observed lines. Treat them as suggestions because they can contain identifiers that are unavailable in your program. The assistant is a single native PEACOCK build (सङ्कलक/सहायक.सूत्र); its weights, adapted head and frequency model are embedded as library entries (:सहायकभाराः and :सहायकप्रतिमानम्) by tools/assistant-pack.सूत्र, and one binary serves every mode: `peacock-sahayak [suggest|fix|neural|mcp]`.

## Neural model

The `peacock-sahayak neural` command generates an unchecked continuation for one line. A two-layer causal transformer has four attention heads, a 64-character context, 172 character IDs and 92,288 parameters. It trained from scratch for 1,900 updates on 352,642 characters from all 53 valid tracked PEACOCK sources. A further 700 updates fine-tuned the same decoder on stripped code lines. The native forward pass uses per-tensor int8 weights and floating-point arithmetic. The model can generate invalid syntax. There is no held-out accuracy claim or guarantee of novelty.

The preview updates just the output projection with one pass of stochastic gradient descent. The base weights stay frozen. On 1,749 next-character predictions in bootstrap/control.सूत्र, top-1 accuracy rose from 51.46% to 54.03% and mean cross-entropy fell from 2.00018 to 1.81948 nats. This one-file check measures teacher-forced character predictions. It cannot establish whole-line correctness or generalization.

To repeat adaptation in a UTF-8 shell, use the checked-in weights and pass training files before the separator and validation files after it. The tool ignores comments beginning with / or *, very short lines and examples containing unknown characters in the context window. Inspect the reported validation scores before replacing head.inc.

```sh
./build/native/peacock-sahayak-fit bootstrap/compiler.सूत्र bootstrap/portable/*.सूत्र -- bootstrap/control.सूत्र > candidate.inc
```
(Build the fitting tool from its native sources — tools/assistant-fit.सूत्र — with the stage1 sankalak produced by the make bootstrap route.)

The separate frequency index is fitted by the native trainer `tools/assistant-train.सूत्र` (the former Python `assistant/train.py` was retired once the native trainer reproduced its output byte for byte). The original base training script used CPU PyTorch 2.16.0. Retraining the base on the current corpus changes the vocabulary and requires regenerating the projection. The distributed model includes its weights. To rebuild without Python, use `make -f bootstrap/Makefile tools` or PowerShell 7 and `./bootstrap/build.ps1 -Rebuild` — both step the C seed through to a full sankalak and build the packer and `peacock-sahayak` from native sources.

`peacock-sahayak fix` reads a source document and prints a proposed edit for simple missing statement semicolons. This is a rule-based preview. The CLI does not change files. The editor command and MCP bridge pass the edit through the subset compiler before offering it. Review changes for multiline expressions.

## Editors and agents

For VS Code, Cursor or another compatible extension host, copy the included editors/vscode directory to the host's extensions directory as peacock-language.peacock-language-0.17.0, then restart it. Set peacock.nativeDirectory in user settings to the absolute extracted directory containing both executables. Open a trusted .सूत्र document, request completions, or run PEACOCK Repair missing semicolons from the command palette. Edits remain unsaved and undoable.

For Cursor or Claude Desktop, merge this server entry into the client's MCP settings. Use the full path to peacock-sahayak.exe on Windows or peacock-sahayak on macOS and Linux, passing `mcp` as the first argument. The server includes its own compiler and model. No Node installation or shell is required.

```json
{"mcpServers":{"peacock":{"command":"/absolute/path/to/peacock-sahayak","args":["mcp"]}}}
```

Claude Code can register the server with `claude mcp add --transport stdio peacock -- /absolute/path/to/peacock-sahayak mcp`. For Codex add this block to the MCP configuration.

```toml
[mcp_servers.peacock]
command = "/absolute/path/to/peacock-sahayak"
args = ["mcp"]
```

The bridge exposes suggest, neural, check and fix over stdio. Each takes a source string, with a 256 KiB input limit. It checks submitted text in process and does not execute the program, read project paths, save changes or contact a remote model. Check requires a complete native program, including any imported module sources.

The native server speaks JSON directly in PEACOCK sources; no third-party JSON library is embedded.
