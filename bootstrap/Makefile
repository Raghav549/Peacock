# Run from the checkout root with make -f bootstrap/Makefile
CC ?= cc
OUT ?= build/native
FLAGS = -std=c11 -O1 -Ibootstrap -Ipeacock/native
RUNTIME = peacock/native/runtime.c
HEADERS = bootstrap/bootstrap.h bootstrap/support.h bootstrap/host.h bootstrap/unicode.inc peacock/native/runtime.h peacock/native/tokenizer_host.c
.DELETE_ON_ERROR:
.PHONY: verify
verify: $(OUT)/two.c $(OUT)/peacockvm
	cmp $(OUT)/one.c $(OUT)/two.c
$(OUT):
	mkdir -p "$@"
$(OUT)/peacockvm: bootstrap/vm.c bootstrap/seed.c $(HEADERS) $(RUNTIME) | $(OUT)
	$(CC) $(FLAGS) $< $(RUNTIME) -lm -o $@
$(OUT)/seed: bootstrap/seed.c $(HEADERS) $(RUNTIME) | $(OUT)
	$(CC) $(FLAGS) $< $(RUNTIME) -lm -o $@
$(OUT)/one.c: $(OUT)/seed bootstrap/compiler.सूत्र
	$< < bootstrap/compiler.सूत्र > $@
$(OUT)/peacockc: $(OUT)/one.c $(HEADERS) $(RUNTIME)
	$(CC) $(FLAGS) $< $(RUNTIME) -lm -o $@
$(OUT)/two.c: $(OUT)/peacockc bootstrap/compiler.सूत्र
	$< < bootstrap/compiler.सूत्र > $@
$(OUT)/%.c: examples/%.सूत्र $(OUT)/peacockc
	$(OUT)/peacockc < $< > $@
$(OUT)/%: $(OUT)/%.c $(HEADERS) $(RUNTIME)
	$(CC) $(FLAGS) $< $(RUNTIME) -lm -o $@
