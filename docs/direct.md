# Direct compiler preview 0.13.0

## प्रयोगः

प्रथमं सूत्रपाठं सङ्कलयतु । ततः स्वकीययन्त्रे निर्मितं कार्यक्रमं चालयतु । अयं प्रयोगः पूर्णाङ्कगणनायै मुद्रणाय च । विश्वसनीयमेव सूत्रं प्रयुञ्जीत ।

Extract a preview archive in a new directory. In Bash on Linux x86-64, run the following once. The compiler refuses to overwrite an existing output.

```sh
./peacockvm --output sum --run linux.pkb < bootstrap/direct/वर्गयोग.सूत्र
chmod +x sum
./sum
```

On Windows x64 use Command Prompt in UTF-8 mode with the following commands.

```bat
chcp 65001
peacockvm.exe --output sum.exe --run windows.pkb < bootstrap\direct\वर्गयोग.सूत्र
sum.exe
```

Both binaries compute the sum of squares from 1 through 10 and print

```text
वर्गयोगः
385
```

For bytecode on any preview host, use Bash and run

```sh
./peacockvm --output demo.pkb --run direct.pkb < examples/hello.सूत्र
./peacockvm --run demo.pkb
```

The compiler reads a single UTF-8 stream. It can use embedded modules. For local modules provide all sources together in dependency order with the entry module first and a newline between files. Existing source-file CLI module discovery remains available on the original path.

## Rebuild and test

From the repository root with a matching 0.13 VM and Bash, run `bash tools/direct.sh ./peacockvm fresh-build`. Windows Git Bash uses `./peacockvm.exe`. Use a fresh directory each time. The test harness uses ordinary shell utilities including cmp and timeout. It requires no Python, external compiler or assembler. The initial host executable is a trusted, C-built bootstrap dependency.

1. The seed builds संयोजन.सूत्र. This composition tool replaces the old emission function in compiler.सूत्र using two source boundaries. Missing or duplicate boundaries stop the build. The input includes अष्टक.सूत्र and the chosen backend. Keep these fragments in order. They are parts of the compiler.
2. The seed builds the resulting PKB compiler once. The next two generations execute the compiler as a guest, writing PKB records directly via सञ्चय.निर्गम. The frontend, typed instruction stream and optimizer are shared. The legacy seed still uses C-style assembly text. The direct generations bypass that assembler.
3. Compare three images byte for byte, rebuild the composer, compare 23 example images against seed output and reject a type error. Native package tests independently exercise VM replay. The range test traverses 546 sound pairs.
4. Compile both machine-code writers using direct.pkb. Each writes executable bytes in PEACOCK. The tests compare output for a greeting, a loop and signed limits with Unicode escapes. They check exit status 1 on overflow and assertion failure and reject list lowering. Linux x86-64 and Windows x64 each run their own target. macOS can cross-emit these images only.

## Standalone profile

Use a single मुख्य returning एकक with implicit return. The tested subset covers signed 64-bit integer literals, local slots, assignment, addition, subtraction, multiplication, unary negation, comparisons, Boolean negation, यदि, अन्यथा, यावत् and निश्चिनु. Print literal strings or an integer through पाठ्यीकरण directly inside मुद्रय. UTF-8 text goes to stdout. Arithmetic overflow, assertion failure or a short write terminate the program. There is no diagnostic recovery. Unsupported instructions such as LIST fail compilation. This profile has no heap, exceptions, function calls, general string expressions, division, network, graphics or AI. Use the VM for the 23 examples.

The shared backend reserves 512 eight-byte local slots with a separate expression stack and patches relative branches. The Linux writer builds one RX load segment and a non-executable stack with write and exit system calls. The Windows writer separates RX code from writable import data. It uses the [PE32+ format](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format) and [x64 calling convention](https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention?view=msvc-170) to call GetStdHandle, WriteFile and ExitProcess in KERNEL32.dll. No CRT is imported. There is no Windows unwind metadata. Use trusted programs only. Standalone code has no VM step limit or sandbox. The test harness applies a five-second external timeout.

## Reproduction evidence

Two local builds with separate output directories on Windows produced the same SHA-256 values. The ELF programs ran under Linux x86-64 in WSL. Both targets were exercised with empty environments. These are file identities for this revision, not signatures or performance claims.

| File | SHA-256 |
|---|---|
| direct.pkb | `6ae559ac26623bb372d763bd8a211c948b76dac295d5a41d78c2a235e7dd3790` |
| sum.exe | `20e7824eb32d28764b81fa868b6620cd1307b39bee981bd498f7e44f79b1ceb8` |
| sum.elf | `c2bd94c714cb7c5908ab72eda9238092570f03d2686a8ad3f8542ae56205d18c` |

Inspect with `readelf -lW fresh-build/sum.elf` and `objdump -p fresh-build/sum.exe`. The integration script checks these tables when the relevant tools are available. The preview VM and its build dependencies have a different dependency tree.
