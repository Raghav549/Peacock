# Direct PKB / machine-code compiler (bounded native profile)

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

From the repository root with the bootstrap VM built from the same checkout, seed-build and run the native harness: `gzip -dc bootstrap/native/sankalak-linux-x86_64.gz > seed-bin && chmod +x seed-bin && ./seed-bin tools/direct.सूत्र -o direct-bin && ./direct-bin ./peacockvm fresh-build`. Pass a sankalak binary as a third argument to build the native standalone checker (`tools/test-standalone.सूत्र`) with it; on Linux x86-64 the checked-in seed is used when it is omitted. Windows uses `./peacockvm.exe`. Use a fresh directory each time. The harness requires no Python, external compiler or assembler. The initial host executable is a trusted, C-built bootstrap dependency.

1. The seed builds संयोजन.सूत्र. This composition tool replaces the old emission function in compiler.सूत्र using two source boundaries. Missing or duplicate boundaries stop the build. The input includes अष्टक.सूत्र and the chosen backend. Keep these fragments in order. They are parts of the compiler.
2. The seed builds the resulting PKB compiler once. The next two generations execute the compiler as a guest, writing PKB records directly via सञ्चय.निर्गम. The frontend, typed instruction stream and optimizer are shared. The legacy seed still uses C-style assembly text. The direct generations bypass that assembler.
3. Compare three images byte for byte, rebuild the composer, compare 24 example images against seed output and reject a type error. Native package tests independently exercise VM replay. The range test traverses 546 sound pairs.
4. Compile both machine-code writers using direct.pkb. Windows x64 and Linux x86-64 each execute 17 programs. Seven successful programs must match the VM byte for byte. Ten failure programs must return status 1 with empty stdout. macOS can cross-emit these images only.

## Standalone profile

Use मुख्य returning एकक. Functions can take and return signed 64-bit integers, Booleans and references to integer lists. The linker patches calls after collecting all code offsets, including forward and mutually recursive references. A private stack convention passes arguments left to right. The caller removes them and receives the result in RAX. RBP isolates locals, R14 counts active calls and R12/R13 track allocation position and remaining objects. The backend aligns the stack before platform calls.

The limits are 128 active calls including मुख्य, 512 local slots per function and 128 temporary values per expression stack. The program terminates on excess call depth. The compiler rejects excessive slot or temporary counts. Arithmetic covers checked addition, subtraction, multiplication, negation, signed division and remainder. Quotients truncate toward zero. Zero divisors and minimum integer divided by negative one fail before hardware division. Control operations include comparisons, न, तथा, वा, यदि, अन्यथा, यावत्, विच्छिन्दु, अनुवर्तय and निश्चिनु. Short-circuited operands are skipped.

Integer lists must begin with a nonempty literal. A stack-backed arena reserves 33 pages of 4 KiB for up to 128 allocations. Each has a length word and 128 eight-byte integer slots. Assignment and calls share references. Indexed access, mutation, compound assignment, दैर्घ्य, प्राप्नु, योजय and निष्कासय check the relevant bounds. A list may become empty after removal. No space is recycled before process exit. A loop allocating a list per iteration can exhaust the arena even if earlier references are gone.

Print literal strings or an integer through पाठ्यीकरण directly inside मुद्रय. UTF-8 text goes to stdout. Arithmetic overflow, bounds errors, resource exhaustion, assertion failure or a short write terminate the program. There is no diagnostic recovery. Records, arbitrary text values, generic collections, exceptions, a managed heap, networking, graphics and general tensor operations still require further work. Use the bootstrap VM for its 24 top-level examples or the separate [सङ्कलक](sankalak.md) Linux-only backend for its larger native profile.

### शिक्षणप्रयोगः

शून्यभारैः आरभ्य षडुदाहरणैः वर्गीकरणं शिक्ष्यते । विपरीतफलैः पुनः शिक्षणं क्रियते ।

```sh
./peacockvm --output learn --run linux.pkb < bootstrap/direct/शिक्षणप्रयोग.सूत्र
chmod +x learn
./learn
```

For Windows use windows.pkb and learn.exe. The program fits a two-feature integer perceptron with a bias and a cap of 64 epochs. It checks a zero-error training pass and two held-out points, then fits a separate model with inverted labels and tests both again. The first fit prints भाराः followed by 3, 1 and -1 on separate lines. This synthetic example tests updates and independent allocations. It gives no evidence of language modelling or generalization beyond those points.

The Linux writer builds one RX load segment and a non-executable stack with write and exit system calls. The Windows writer separates RX code from writable import data. It uses the [PE32+ format](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format) and [x64 calling convention](https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention?view=msvc-170) to call GetStdHandle, WriteFile and ExitProcess in KERNEL32.dll. No CRT is imported. There is no Windows unwind metadata. Use trusted programs only. Standalone code has no VM step limit or sandbox. The test harness applies a five-second external timeout.

## Reproduction evidence

Two local builds with separate output directories on Windows produced the same SHA-256 values. The ELF programs ran under Linux x86-64 in WSL. Both targets were exercised with empty environments. These are file identities for this revision, not signatures or performance claims.

| File | SHA-256 |
|---|---|
| direct.pkb | `6ae559ac26623bb372d763bd8a211c948b76dac295d5a41d78c2a235e7dd3790` |
| sum.exe | `3d94b5d513868e2fc66771a27b6b1ba2727e24564dec5c29e8c6ad038ee38f90` |
| sum.elf | `8671caa390df3d8d5c3e91e9fa5f0ddd8c75401ca190c602c070f8c86d4520b8` |

Inspect with `readelf -lW fresh-build/sum.elf` and `objdump -p fresh-build/sum.exe`. The integration script checks these tables when the relevant tools are available. The preview VM and its build dependencies have a different dependency tree.
