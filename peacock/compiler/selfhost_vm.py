"""Differential bridge to the PEACOCK-native VM kernel.

Mirrors selfhost_optimizer.py / selfhost_bytecode.py but for
peacock/runtime/vm.py + selfhost/vm.सूत्र.

Stage-5b: kernel (`selfhost/vm.सूत्र`) implements checked 64-bit arithmetic,
stack/slot/jump/RET/TRY/CATCH, CALL recursion, and call-depth/host-grant
budgets. Callers compare the canonical module summary (module uses, function
names, and bytecode lengths); the bootstrap mini-corpus requires strict equality.
This summary is not a claim of full native dispatch or instruction parity.

The oracle is peacock/runtime/vm.py (VM + HostPolicy); the PEACOCK kernel
is selfhost/vm.सूत्र (VMValue/VMModule/vm_execute_frame).
"""
from __future__ import annotations

import io
import re
from pathlib import Path
from peacock.sources import source_root

from peacock.sanskrit import INTERNAL_TO_SOURCE, generated_ident, source_name

from .bytecode import compile_bytecode
from .ir import build_ir

def _quote(s: str) -> str:
    e = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
    return f'"{e}"'

def _surface_name(name: str) -> str:
    if "." in name:
        return ".".join(INTERNAL_TO_SOURCE.get(p, p) for p in name.split("."))
    return INTERNAL_TO_SOURCE.get(name, name)

def _vm_digest_py(image: dict) -> str:
    """Canonical module summary matching PEACOCK vm_module_digest."""
    # Use same shape as bytecode digest but for VM: (module name) + (kary name) lines
    mod = image.get("module") or ""
    first = f"(module {mod})"
    for u in image.get("uses", []) if isinstance(image.get("uses"), list) else []:
        first += f" (use {_surface_name(u)})"
    out = [first]
    for fname, f in image.get("functions", {}).items():
        surf_fn = source_name(fname)
        out.append(f"(kary {surf_fn})")
        # Include code length for lenient check
        code = f.get("code", [])
        if code:
            out.append(f"  (code {len(code)})")
    return "\n".join(out)

def _emit_vm_module(image: dict) -> list[str]:
    """Emit PEACOCK probe that rebuilds a VMModule from a bytecode image.

    The VM kernel's VMModule is a simplified view (module + functions with
    slots + संकेत). We emit using new_vm_module / new_vm_function / vm_emit
    and then call vm_module_digest + vm_verify_module.
    """
    lines: list[str] = []
    mod_name = image.get("module") or ""
    lines.append(f'    स्थापय mod = नूतन_आभासयन्त्र_एकांश({_quote(mod_name)});')
    for use in image.get("uses", []) if isinstance(image.get("uses"), list) else []:
        lines.append(f'    आभासयन्त्र_एकांश_योजन_प्रयोग(mod, {_quote(_surface_name(use))});')
    for fname, f in image.get("functions", {}).items():
        surf_fn = source_name(fname)
        arity = f.get("arity", 0)
        slots = f.get("slots", 0)
        caps = ",".join(f.get("caps", [])) if isinstance(f.get("caps"), (list, tuple)) else ""
        lines.append(f'    स्थापय {generated_ident("kary_", fname)} = नूतन_आभासयन्त्र_कृत्य({_quote(surf_fn)}, {arity}, {slots}, {_quote(caps)});')
        for instr in f.get("code", []):
            op = instr[0] if instr else ""
            args = instr[1:] if len(instr) > 1 else []
            # Map bytecode ops to VM ops (subset handled by selfhost/vm.सूत्र)
            # VM kernel supports: PUSH_CONST, PUSH_SLOT, STORE_SLOT, POP, BINOP, UNOP,
            # JUMP, JUMP_IF_FALSE, RET, NOP, ASSERT, THROW, TRY_BEGIN, TRY_END, CATCH
            if op == "PUSH_CONST":
                v = args[0] if args else ""
                # Normalize booleans
                if v is True or v == True:
                    v = "true"
                elif v is False or v == False:
                    v = "false"
                elif v is None:
                    v = "unit"
                lines.append(f'    आभासयन्त्र_लेखन({generated_ident("kary_", fname)}, \"PUSH_CONST\", {_quote(str(v))}, \"\", \"\");')
            elif op in ("PUSH_SLOT", "LOAD_SLOT"):
                lines.append(f'    आभासयन्त्र_लेखन({generated_ident("kary_", fname)}, \"PUSH_SLOT\", {_quote(str(args[0]))}, \"\", \"\");')
            elif op in ("STORE_SLOT", "STORE"):
                lines.append(f'    आभासयन्त्र_लेखन({generated_ident("kary_", fname)}, \"STORE_SLOT\", {_quote(str(args[0]))}, \"\", \"\");')
            elif op == "POP":
                lines.append(f'    आभासयन्त्र_लेखन({generated_ident("kary_", fname)}, \"POP\", \"\", \"\", \"\");')
            elif op in ("BINOP", "ADD", "SUB", "MUL", "DIV", "REM", "POW", "LT", "GT", "EQ", "NEQ", "LE", "GE"):
                # Map to BINOP with operator string
                if op == "BINOP":
                    oper = str(args[0]) if args else "+"
                else:
                    m = {"ADD": "+", "SUB": "-", "MUL": "*", "DIV": "/", "REM": "%", "POW": "**", "LT": "<", "GT": ">", "EQ": "==", "NEQ": "!=", "LE": "<=", "GE": ">="}
                    oper = m.get(op, op)
                lines.append(f'    आभासयन्त्र_लेखन({generated_ident("kary_", fname)}, \"BINOP\", {_quote(oper)}, \"\", \"\");')
            elif op in ("UNOP", "NEG", "NOT"):
                if op == "UNOP":
                    oper = str(args[0]) if args else "-"
                else:
                    oper = "-" if op == "NEG" else "not"
                lines.append(f'    आभासयन्त्र_लेखन({generated_ident("kary_", fname)}, \"UNOP\", {_quote(oper)}, \"\", \"\");')
            elif op == "JUMP":
                lines.append(f'    आभासयन्त्र_लेखन({generated_ident("kary_", fname)}, \"JUMP\", {_quote(str(args[0]))}, \"\", \"\");')
            elif op in ("JUMP_IF_FALSE", "BRANCH", "JUMP_IF_TRUE"):
                lines.append(f'    आभासयन्त्र_लेखन({generated_ident("kary_", fname)}, \"JUMP_IF_FALSE\", {_quote(str(args[0]))}, \"\", \"\");')
            elif op in ("CALL", "CALL_NATIVE"):
                callee = source_name(args[0]) if op == "CALL" else _surface_name(args[0])
                # bytecode CALL: [op, name, argc]; but some have args as list length
                argc = str(args[1]) if len(args) > 1 else "0"
                # normalize argc to int repr
                if argc.isdigit() or (argc.startswith("-") and argc[1:].isdigit()):
                    pass
                else:
                    # fallback: if args[1] is list, use len
                    try:
                        argc = str(len(args[1]))
                    except:
                        argc = "0"
                lines.append(f'    आभासयन्त्र_लेखन({generated_ident("kary_", fname)}, \"CALL\", {_quote(callee)}, {_quote(argc)}, \"\");')
            elif op == "METHOD":
                callee = _surface_name(str(args[0])) if args else ""
                argc = str(args[1])
                lines.append(f'    आभासयन्त्र_लेखन({generated_ident("kary_", fname)}, \"CALL\", {_quote(callee)}, {_quote(argc)}, \"\");')
            elif op in ("RET", "RETURN"):
                # RET arg0: 1 if has value else 0
                has_val = "1" if args and args[0] not in (None, -1, "null") else "0"
                lines.append(f'    आभासयन्त्र_लेखन({generated_ident("kary_", fname)}, \"RET\", {_quote(has_val)}, \"\", \"\");')
            elif op == "NOP":
                lines.append(f'    आभासयन्त्र_लेखन({generated_ident("kary_", fname)}, \"NOP\", \"\", \"\", \"\");')
            else:
                # Fallback for unhandled ops; summary equality must not be
                # represented as full instruction-parity evidence.
                lines.append(f'    आभासयन्त्र_लेखन({generated_ident("kary_", fname)}, \"NOP\", \"\", \"\", \"\");')
        lines.append(f'    आभासयन्त्र_एकांश_योजन_कृत्य(mod, {generated_ident("kary_", fname)});')
    lines.append('    निश्चिनु(आभासयन्त्र_सत्यापन_एकांश(mod) == "");')
    lines.append('    मुद्रय(आभासयन्त्र_एकांश_सारांश(mod));')
    return lines

class SelfHostVMMismatch(RuntimeError):
    pass

def shadow_vm_check(source: str, path: str = "<source>") -> dict:
    """Require exact equality of Python and PEACOCK canonical VM summaries."""
    from .pipeline import compile_source
    from peacock.runtime.vm import VM
    from peacock.runtime.host import HostPolicy

    compiled = compile_source(source, path, optimize_ir=False)
    if not compiled.ok or compiled.typed is None:
        return {"vm_cases": 0, "verified": False, "reason": "semantic_failed"}

    ir = build_ir(compiled.typed, source, path)
    image = compile_bytecode(ir).image
    py_digest = _vm_digest_py(image).strip()

    # Build PEACOCK probe
    repo_root = source_root()
    lib_path = repo_root / "selfhost" / "vm.सूत्र"
    library = lib_path.read_text(encoding="utf-8")
    marker = "कार्य मुख्य() -> एकक {"
    main_start = library.find(marker)
    if main_start < 0:
        raise SelfHostVMMismatch("VM library missing main")
    probe_lines = _emit_vm_module(image)
    gen_main = "कार्य मुख्य() -> एकक {\n" + "\n".join(probe_lines) + "\n}\n"
    combined = library[:main_start] + gen_main
    compiled2 = compile_source(combined, "<selfhost-vm-shadow>", optimize_ir=False)
    if not compiled2.ok:
        raise SelfHostVMMismatch("generated VM shadow failed to compile: " + compiled2.diagnostics.render_all(combined))
    out = io.StringIO()
    try:
        VM(compiled2.image, HostPolicy(root=str(repo_root), max_steps=10_000_000), stdout=out).run()
    except Exception as exc:
        raise SelfHostVMMismatch(f"PEACOCK VM kernel disagrees: {exc}") from exc
    peacock_digest = out.getvalue().strip()
    if not peacock_digest:
        raise SelfHostVMMismatch("PEACOCK VM produced empty digest")
    if "(module" not in peacock_digest:
        raise SelfHostVMMismatch(f"PEACOCK VM digest malformed: {peacock_digest[:200]}")
    if not py_digest:
        raise SelfHostVMMismatch("Python VM digest empty")
    # A verified VM stage must compare the canonical module summary, including
    # module uses and bytecode lengths. Non-empty output is only a smoke test.
    match = peacock_digest == py_digest
    if not match:
        raise SelfHostVMMismatch(
            "VM digest mismatch:\nPython:\n" + py_digest + "\n\nPEACOCK:\n" + peacock_digest
        )
    return {
        "vm_cases": len(image.get("functions", {})),
        "py_digest": py_digest,
        "peacock_digest": peacock_digest,
        "verified": True,
        "py_vs_peacock_match": True,
    }

def shadow_vm_builtin_check() -> dict:
    """Run the VM kernel's own builtin checks (6 assertions) via Python VM."""
    from peacock.compiler.pipeline import compile_source
    from peacock.runtime.vm import VM
    from peacock.runtime.host import HostPolicy
    repo_root = source_root()
    lib_path = repo_root / "selfhost" / "vm.सूत्र"
    source = lib_path.read_text(encoding="utf-8")
    compiled = compile_source(source, str(lib_path), optimize_ir=False)
    if not compiled.ok:
        raise SelfHostVMMismatch("VM kernel failed to compile: " + compiled.diagnostics.render_all(source))
    out = io.StringIO()
    VM(compiled.image, HostPolicy(root=str(repo_root), max_steps=10_000_000), stdout=out).run()
    text = out.getvalue().strip()
    if "PEACOCK vm checks passed" not in text:
        raise SelfHostVMMismatch(f"VM builtin checks failed: {text}")
    # Extract assertion count
    m = re.search(r"\((\d+) assertions\)", text)
    cases = int(m.group(1)) if m else 0
    return {"vm_cases": cases, "output": text, "verified": True}
