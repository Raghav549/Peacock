# Native compiler bootstrap

`compiler.सूत्र` is a self-compiling PEACOCK subset. It reads UTF-8 stdin and emits a C11 translation unit using the instruction macros in `bootstrap.h`. The input compiler is a PEACOCK program. A C compiler and the existing PEACOCK runtime provide machine code, memory management and checked operations. This path is separate from the Python CLI.

## Initial seed and fixed point

From a checkout, use Python once to generate the initial seed, then use a C compiler supporting __int128 and GNU attributes. Run these commands in a POSIX shell.

```sh
set -eu
python -m peacock.tools.bootstrap_compiler build/chain
cd build/chain
cc -std=c11 -O1 seed.c runtime.c -lm -o seed
./seed < compiler.सूत्र > one.c
cc -std=c11 -O1 one.c runtime.c -lm -o one
./one < compiler.सूत्र > two.c
cmp one.c two.c
cc -std=c11 -O1 two.c runtime.c -lm -o two
./two < compiler.सूत्र > three.c
cmp two.c three.c
./two < ../../examples/hello.सूत्र > hello.c
cc -std=c11 -O1 hello.c runtime.c -lm -o hello
./hello
```

The generated directory contains all runtime sources and Unicode data. Once the seed exists, recompiling the compiler and building programs require no Python installation. Compare emitted source across generations. Executable hashes depend on linker metadata and compiler settings.

## Implementation and limits

The first pass collects function signatures and record layouts. The second resolves names, validates types, argument lists, mutations and return paths, then creates a linear stack IR. A separate pass removes integer right identities without dropping left operand effects. Code generation maps instructions to C blocks and calls. Strings retain UTF-8 spelling. Names in generated C are numeric, except quoted field and record data.

This subset covers its own source, functions and recursion, blocks, conditionals, while loops, signed 64-bit integer arithmetic, booleans, strings, lists, records and selected natives. The host maps only the virtual path "-" to stdin. Input is capped at 256 KiB and output at one million characters. Use trusted inputs. Memory is reclaimed at process exit.

The main compiler still handles the broader language. The subset lacks full Unicode normalization, module resolution, tensor declarations, finally blocks, and most library bindings. Its parser and stack IR are specific to the bootstrap. It does not consume the structural digest from the independent parser or emit .बीज artifacts.

Run `python -m unittest tests.integration.test_bootstrap_compiler -v` to compare generation outputs and programs against the VM. Set PEACOCK_ZIG to a Zig executable to use zig cc instead of cc.

## Kernel coverage

The native compiler builds all ten top-level selfhost sources, including the VM and native checks and the formatter. The integration test compiles them with the second-generation compiler. The first two run on source text. Seven run their built-in checks. Link the formatter with -DPEACOCK_FILTER=1 to transform stdin into stdout without modifying a file. Set -DPEACOCK_PARSER=1 when linking the parser to disable the tokenizer-specific --dump option. The compiler also supports half-open integer ranges, list iteration and indexing, and assignment through record and list references. The original examples/native.सूत्र and examples/tour.सूत्र run through this path. Decimal literals, explicit throws and nested catch blocks are supported. Runtime resource faults stay fatal.
