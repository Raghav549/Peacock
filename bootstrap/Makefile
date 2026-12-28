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

# Cross-profile builtin parity: tests/native/builtins.सूत्र is compiled by the
# C seed compiler and by the native compiler; both artifacts must print the
# same transcript (tests/native/run.सूत्र asserts the expected lines, this
# target asserts the two profiles agree with each other).
.PHONY: builtins-parity
builtins-parity: $(OUT)/peacockc $(OUT)/sankalak
	$(OUT)/peacockc < tests/native/builtins.सूत्र > $(OUT)/builtins-seed.c
	$(CC) $(FLAGS) $(OUT)/builtins-seed.c $(RUNTIME) -lm -o $(OUT)/builtins-seed
	$(OUT)/sankalak --library bootstrap/library.inc tests/native/builtins.सूत्र -o $(OUT)/builtins-native
	$(OUT)/builtins-seed > $(OUT)/builtins-seed.txt
	$(OUT)/builtins-native > $(OUT)/builtins-native.txt
	cmp $(OUT)/builtins-seed.txt $(OUT)/builtins-native.txt
	@echo "builtins-parity: C-seed and native profiles agree line for line"

# Native tools (assistant-pack, peacock-sahayak) need a full sankalak; the
# C-seed tokenizer alone cannot build them (libraries embed from files and
# the sources exceed its input limit).  Step the sanctioned bootstrap
# route by hand, as .github/workflows/native-preview.yml does:
# seed -> peacockc -> stage0 -> stage1 (sankalak).  The retired C
# assistant (assist.c/mcp.c) is replaced by सङ्कलक/सहायक.सूत्र.
BOOTFLAGS = $(FLAGS) "-DINPUT_LIMIT=(4u*1024u*1024u)" "-DP_MAX_OUTPUT=(16*1024*1024)" -DP_MAX_CALL_DEPTH=100000 -DP_MAX_STACK=1048576 -DPEACOCK_STEP_LIMIT=2000000000
STAGE0_MODULES = पदविभाग विस्तारः विन्यास अर्थ दशमलवरूपम् सङ्केतक उत्पादक निष्पाद्यम् सङ्कलनम् पुस्तकालयः बीज
BUNDLE_MODULES = आदेशः चालकः पदविभाग विस्तारः विन्यास अर्थ दशमलवरूपम् सङ्केतक उत्पादक निष्पाद्यम् सङ्कलनम् पुस्तकालयः आधारमूलम् आधारस्मृतिः आधारपाठः आधारसूची आधाररूपम् आधारयन्त्रम् आधारगणितम् आधारवर्गः

.PHONY: tools
tools: $(OUT)/peacockvm $(OUT)/peacock-sahayak $(OUT)/peacock
$(OUT)/seed-stage: bootstrap/seed.c $(RUNTIME) | $(OUT)
	$(CC) $(BOOTFLAGS) bootstrap/seed.c $(RUNTIME) -lm -o $@
$(OUT)/stage-peacockc.c: $(OUT)/seed-stage bootstrap/compiler.सूत्र
	$(OUT)/seed-stage < bootstrap/compiler.सूत्र > $@
$(OUT)/stage-peacockc: $(OUT)/stage-peacockc.c $(RUNTIME)
	$(CC) $(BOOTFLAGS) $< $(RUNTIME) -lm -o $@
$(OUT)/stage0.सूत्र: $(OUT)/stage-peacockc $(wildcard सङ्कलक/*.सूत्र)
	{ printf 'प्रकरण बीज\n'; for module in $(STAGE0_MODULES); do grep -v -E '^(प्रकरण|उपयोग) ' "सङ्कलक/$$module.सूत्र"; done; } > $@
$(OUT)/stage0.c: $(OUT)/stage-peacockc $(OUT)/stage0.सूत्र
	$(OUT)/stage-peacockc < $(OUT)/stage0.सूत्र > $@
$(OUT)/stage0: $(OUT)/stage0.c $(RUNTIME)
	$(CC) $(BOOTFLAGS) $< $(RUNTIME) -lm -o $@
$(OUT)/bundle: $(OUT)/stage0 $(wildcard सङ्कलक/*.सूत्र)
	{ for module in $(BUNDLE_MODULES); do printf '@@@ %s\n' "$$module"; cat "सङ्कलक/$$module.सूत्र"; done; } > $@
$(OUT)/stage1.hex: $(OUT)/stage0 $(OUT)/bundle
	$(OUT)/stage0 < $(OUT)/bundle > $@
$(OUT)/sankalak: $(OUT)/stage1.hex
	tr -d '\n' < $< | basenc --base16 -d > $@ && chmod +x $@
$(OUT)/assistant-pack: tools/assistant-pack.सूत्र $(OUT)/sankalak
	$(OUT)/sankalak $< -o $@
$(OUT)/assistant-data.inc: $(OUT)/assistant-pack assistant/weights.inc assistant/head.inc assistant/model.tsv
	$< $@ assistant/weights.inc assistant/head.inc assistant/model.tsv
$(OUT)/peacock-sahayak: सङ्कलक/सहायक.सूत्र $(OUT)/assistant-data.inc $(OUT)/sankalak
	$(OUT)/sankalak --library $(OUT)/assistant-data.inc --library bootstrap/library.inc --library bootstrap/grammar.inc $< -o $@
$(OUT)/peacock: tools/peacock.सूत्र bootstrap/library.inc bootstrap/grammar.inc $(OUT)/sankalak
	$(OUT)/sankalak --library bootstrap/library.inc --library bootstrap/grammar.inc $< -o $@
