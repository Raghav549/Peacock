# Native bootstrap front end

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
