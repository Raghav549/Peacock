# Native bootstrap front end

For 0.16.0 the [generated seed](../bootstrap/seed.c) must match the C emitted from [compiler.सूत्र](../bootstrap/compiler.सूत्र). Run `make -f bootstrap/Makefile verify` and compare `build/native/one.c` with the seed.

The [experimental direct compiler](direct.md) rebuilds its PKB image in PEACOCK and emits standalone x86-64 programs for Windows and Linux. The standalone profile covers recursive calls, integer arithmetic, short-circuit conditions, bounded integer lists and text output. The compiler itself runs on the C-backed VM.

The tokenizer and parser checks below isolate individual kernels. To compile all ten from a clean checkout, start with the [self-compiling subset](../bootstrap/README.md) and run tests.integration.test_bootstrap_compiler with cc or PEACOCK_ZIG.

From the checkout root, generate and compile the PEACOCK tokenizer.

```sh
python -m peacock.tools.native_tokenizer build/tokenizer
cd build/tokenizer
cc -std=c11 -O2 tokenizer.c runtime.c -lm -o peacock-tokenizer
./peacock-tokenizer --dump < ../../examples/hello.सूत्र
```

The emitter compiles the actual strict selfhost/tokenizer.सूत्र through the Python bootstrap and AOT backend. Keep the generated C sources, header and unicode.inc together to rebuild with a C11 compiler supporting __int128 without installing Python. The emitted executable needs neither Python nor external Unicode files. Its character predicates use ranges generated from the bootstrap interpreter’s Unicode database. The first line is the token count. With --dump each following line gives a category and raw spelling.

The host supplies one virtual path named "-" backed by standard input. It rejects malformed UTF-8 and input over 256 KiB. Output is limited to 1 MiB. The normal native backend still rejects filesystem access. This scanner does not perform strict-source policy checks or validate program syntax.

Run python -m unittest tests.integration.test_native_tokenizer from the checkout root. With cc on PATH the test builds the kernel. Alternatively set PEACOCK_TOKENIZER to the compiled executable. Tests compare complete token streams, including escaped string spelling, and exercise malformed UTF-8, input limits and nested comments. Rebuild any existing native hosts with the new runtime header because the string representation now caches character offsets.

## Standalone parser

Generate the parser from the same checkout with the following commands.

```sh
python -m peacock.tools.native_tokenizer --stage parser build/parser
cd build/parser
cc -std=c11 -O2 parser.c runtime.c -lm -o peacock-parser
./peacock-parser < ../../selfhost/parser.सूत्र
```

The parser consumes source directly and prints the canonical syntax tree before import resolution. It includes the lexer in parser.सूत्र and does not consume the tokenizer's human-readable dump. The native compiler now emits struct construction, field reads and writes with shared identity. Native property access remains unsupported. Rebuild both binaries when the runtime header changes.

Set PEACOCK_PARSER to an existing parser executable to test without a local cc. The differential tests compare every valid distributed source with the Python parser before semantic analysis, including both module examples and the parser itself. They check positioned failures on all five negative fixtures. The compiled host reads stdin only. Use trusted input within the size limit. The parser has a 300 million instruction budget and a 128-call depth limit. The runtime retains allocations until exit.

A clean C rebuild and a parser parsing its own source are different from a compiler rebuilding itself. The emitter, full semantic analysis, lowering and executable generation still require Python.

## Rebuilding the seven standalone kernels

Generate the C bundle once with the Python bootstrap.

```sh
python -m peacock.tools.native_tokenizer --stage all build/kernels
```

After that, the emitted directory is sufficient to rebuild on a host with a compatible C toolchain. In that directory run the following commands.

```sh
for name in tokenizer parser type_model ir optimizer bytecode pipeline
do
    cc -std=c11 -O1 "$name.c" runtime.c -lm -o "peacock-$name" || exit 1
done
```

Windows users can use Zig 0.14.1 from PowerShell.

```powershell
foreach ($name in 'tokenizer','parser','type_model','ir','optimizer','bytecode','pipeline') {
    zig cc -std=c11 -O1 -s "$name.c" runtime.c -o "peacock-$name.exe"
    if ($LASTEXITCODE -ne 0) { throw "Build failed for $name" }
}
```

Only the tokenizer and parser consume source. The other five executables run the assertions defined by their PEACOCK main functions and exit. Set PEACOCK_KERNEL_DIR to this directory for comparisons with the VM. The pipeline kernel checks its internal digest operations. It does not compile a new input. The native backend also supports literal string splitting and non-overlapping replacement, including insertion at Unicode code-point boundaries for an empty search string.
