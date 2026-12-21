# Run from the checkout root with make -f bootstrap/Makefile
CC ?= cc
OUT ?= build/native
FLAGS = -std=c11 -O1 -Ibootstrap -Ipeacock/native
RUNTIME = peacock/native/runtime.c
HEADERS = bootstrap/loopback.h bootstrap/grammar.inc bootstrap/formatter.inc bootstrap/source.h bootstrap/library.inc bootstrap/control.inc bootstrap/bootstrap.h bootstrap/support.h bootstrap/host.h bootstrap/unicode.inc peacock/native/runtime.h peacock/native/tokenizer_host.c
.DELETE_ON_ERROR:
.PHONY: verify
verify: $(OUT)/two.c $(OUT)/peacockvm
	$(OUT)/peacockc < bootstrap/control.सूत्र > $(OUT)/control.inc
	cmp $(OUT)/control.inc bootstrap/control.inc
	cmp $(OUT)/one.c $(OUT)/two.c
$(OUT):
	mkdir -p "$@"
$(OUT)/peacockvm: bootstrap/vm.c bootstrap/seed.c $(HEADERS) $(RUNTIME) | $(OUT)
	$(CC) $(FLAGS) $< $(RUNTIME) -lm $(if $(filter Windows_NT,$(OS)),-lws2_32) -o $@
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

.PHONY: tools
tools: $(OUT)/peacockvm $(OUT)/peacock-assist $(OUT)/peacock-mcp
ASSIST = assistant/assist.c assistant/neural.h assistant/weights.inc assistant/head.inc assistant/model.inc
$(OUT)/peacock-assist: $(ASSIST) | $(OUT)
	$(CC) $(FLAGS) assistant/assist.c -lm -o $@
$(OUT)/peacock-mcp: $(ASSIST) $(HEADERS) $(RUNTIME) bootstrap/seed.c assistant/mcp.c assistant/json/cJSON.c assistant/json/cJSON.h | $(OUT)
	$(CC) $(FLAGS) -DCJSON_NESTING_LIMIT=64 assistant/mcp.c assistant/json/cJSON.c $(RUNTIME) -lm -o $@
