#!/usr/bin/env bash
# Native-independence guard (ratchet, not a snapshot of virtue):
#   Zone A — bootstrap/portable/, सङ्कलक/, tests/native/ must stay free of
#     tracked Python/C/C++/header files. New native capability lands as
#     .सूत्र executed by sankalak, never as foreign-language code.
#   Zone B — the legacy Python/C surface outside tests/ is frozen to the
#     list below (peacock/, assistant/, bootstrap/*.c, shells/, benchmarks/,
#     tools/*.py generators). Additions fail CI; removals are progress and
#     pass. Shrinking the frozen list is how legacy retirement lands.
#   The native test runner must never invoke Python.
# This cannot detect renamed foreign code inside a .सूत्र file; acceptance
# remains executable behaviour (tests/native/run.sh on a C-seed-built
# sankalak), with this guard as the cheap tripwire.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
fail=0

tracked=$(git -c core.quotepath=false ls-files '*.py' '*.c' '*.cpp' '*.cc' '*.h')

# Zone A: pure-native trees.
zone_a=$(printf '%s\n' "$tracked" | grep -E '^(bootstrap/portable/|सङ्कलक/|tests/native/)' || true)
if [ -n "$zone_a" ]; then
    echo "zone-A violation: foreign-language files in native trees:" >&2
    printf '%s\n' "$zone_a" >&2
    fail=1
fi

# Zone B: frozen legacy surface outside tests/.
cat > "$root/.legacy-surface.tmp" <<'FROZEN'
assistant/assist.c
assistant/fit.c
assistant/json/cJSON.c
assistant/json/cJSON.h
assistant/mcp.c
assistant/neural.h
assistant/neural.py
benchmarks/differential.py
bootstrap/bootstrap.h
bootstrap/host.h
bootstrap/loopback.h
bootstrap/seed.c
bootstrap/source.h
bootstrap/support.h
bootstrap/vm.c
peacock/__init__.py
peacock/__main__.py
peacock/benchmarks.py
peacock/cli.py
peacock/compiler/ast_nodes.py
peacock/compiler/builtins.py
peacock/compiler/bytecode.py
peacock/compiler/diagnostics.py
peacock/compiler/ir.py
peacock/compiler/lexer.py
peacock/compiler/optimizer.py
peacock/compiler/parser.py
peacock/compiler/pipeline.py
peacock/compiler/selfhost_bytecode.py
peacock/compiler/selfhost_ir.py
peacock/compiler/selfhost_optimizer.py
peacock/compiler/selfhost_parser.py
peacock/compiler/selfhost_types.py
peacock/compiler/selfhost_vm.py
peacock/compiler/semantic.py
peacock/compiler/tokens.py
peacock/compiler/types.py
peacock/frontend/__init__.py
peacock/frontend/canvas.py
peacock/frontend/colour.py
peacock/frontend/easing.py
peacock/frontend/layout.py
peacock/frontend/physics.py
peacock/frontend/png.py
peacock/frontend/scene3d.py
peacock/frontend/spectral.py
peacock/frontend/spring.py
peacock/frontend/timeline.py
peacock/frontend/ui.py
peacock/fuzzing.py
peacock/intelligence/__init__.py
peacock/intelligence/agent.py
peacock/intelligence/datasets.py
peacock/intelligence/default_agent.py
peacock/intelligence/evaluation.py
peacock/intelligence/gpu.py
peacock/intelligence/layers.py
peacock/intelligence/linalg.py
peacock/intelligence/llm.py
peacock/intelligence/optim.py
peacock/intelligence/random.py
peacock/intelligence/serialization.py
peacock/intelligence/tensor.py
peacock/intelligence/training.py
peacock/math/__init__.py
peacock/math/catalog.py
peacock/math/symbols.py
peacock/native/__init__.py
peacock/native/builder.py
peacock/native/codegen.py
peacock/native/runtime.c
peacock/native/runtime.h
peacock/native/tokenizer_host.c
peacock/platforms/__init__.py
peacock/platforms/base.py
peacock/platforms/headless.py
peacock/platforms/httpd.py
peacock/platforms/server.py
peacock/platforms/ui.py
peacock/platforms/web.py
peacock/platforms/window.py
peacock/runtime/__init__.py
peacock/runtime/artifact.py
peacock/runtime/disasm.py
peacock/runtime/errors.py
peacock/runtime/host.py
peacock/runtime/native.py
peacock/runtime/values.py
peacock/runtime/vm.py
peacock/sanskrit.py
peacock/security/chacha20.py
peacock/security/ed25519.py
peacock/security/hkdf.py
peacock/security/keyfile.py
peacock/sources.py
peacock/tools/__init__.py
peacock/tools/bootstrap.py
peacock/tools/bootstrap_compiler.py
peacock/tools/formatter.py
peacock/tools/native_tokenizer.py
peacock/tools/package.py
peacock/vyakarana/__init__.py
peacock/vyakarana/corpus.py
peacock/vyakarana/derivation.py
peacock/vyakarana/dhatu.py
peacock/vyakarana/karaka.py
peacock/vyakarana/pratyahara.py
peacock/vyakarana/samasa.py
peacock/vyakarana/sandhi.py
peacock/vyakarana/shabda.py
peacock/vyakarana/sutra_engine.py
peacock/vyakarana/validator.py
peacock/vyakarana/varna.py
shells/android/app/src/main/cpp/peacock_jni.c
shells/desktop/main.c
shells/ios/PeacockBridge.h
shells/ios/PeacockRunner.h
tools/build_playground.py
tools/embed_grammar.py
tools/evidence/elfrun.py
tools/evidence/wipe_patterns.py
tools/generate_command_catalog.py
tools/generate_grammar.py
tools/generate_native_unicode.py
tools/generate_symbol_registry.py
tools/independence_audit.py
tools/native_package.py
tools/preview.py
tools/verify_command_catalog.py
tools/verify_symbol_registry.py
FROZEN
current=$(printf '%s\n' "$tracked" | grep -v '^tests/' || true)
additions=$(comm -13 <(sort "$root/.legacy-surface.tmp") <(printf '%s\n' "$current" | sort))
rm -f "$root/.legacy-surface.tmp"
if [ -n "$additions" ]; then
    echo "legacy-surface violation: new Python/C files outside tests/ (freeze list in tools/check-native-independence.sh):" >&2
    printf '%s\n' "$additions" >&2
    fail=1
fi

# The native runner executes only sankalak-built programs.
if grep -nE '(^|[^A-Za-z])python[0-9.]*([^A-Za-z]|$)' tests/native/run.sh >/dev/null; then
    echo "native runner violation: tests/native/run.sh invokes Python" >&2
    fail=1
fi

if [ "$fail" != 0 ]; then exit 1; fi
echo "native-independence guard: ok"
