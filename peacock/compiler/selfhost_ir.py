"""Differential bridge to the PEACOCK-native IR kernel.

Mirrors `selfhost_types.py` but for the PIR layer. It extracts the Python
IR, renders a PEACOCK program that drives `selfhost/ir.सूत्र` to build the
same IR, executes it on the VM, and compares digests.

This is an oracle adapter, not a second compiler: Python remains
authoritative until broader parity gates are met.
"""
from __future__ import annotations

import io
import re
from pathlib import Path
from peacock.sources import source_root

from peacock.sanskrit import INTERNAL_TO_SOURCE, LEGACY_KEYWORDS, generated_ident, source_name

from . import types as T
from .ir import build_ir, IRModule, IRFunction, IRInstr

_MAX_PROBES = 20000
_GENERATED_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

def _native_generated(source: str) -> str:
    def repl(m: re.Match[str]) -> str:
        w = m.group(0)
        return INTERNAL_TO_SOURCE.get(w, LEGACY_KEYWORDS.get(w, w))
    return _GENERATED_WORD.sub(repl, source)

def _type_key(ty: T.Type | None) -> str:
    if ty is None or ty is T.ErrorType:
        return "<error>"
    if isinstance(ty, T.PrimitiveType):
        return ty.name
    if isinstance(ty, T.ListType):
        return f"list<{_type_key(ty.element)}>"
    if isinstance(ty, T.TensorType):
        if ty.shape is None:
            return f"tensor<{ty.dtype},?>"
        return f"tensor<{ty.dtype},{list(ty.shape)}>"
    if isinstance(ty, T.StructType):
        return ty.name
    if isinstance(ty, T.OpaqueType):
        return ty.name
    return str(ty.display() if hasattr(ty, "display") else ty)

def _quote(s: str) -> str:
    e = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t").replace("\0", "\\0")
    return f'"{e}"'

def _escape_for_peacock_str(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')

# ---------------------------------------------------------------------------
# Python digest (canonical form matching PEACOCK module_digest)
# ---------------------------------------------------------------------------

def _instr_digest_py(instr: IRInstr) -> str:
    op = instr.op
    dest = instr.dest
    args = instr.args
    dest_type = instr.dest_type
    tk = _surface_type_key(dest_type) if dest_type is not None else ""
    dest_part = f" %{dest}" if dest is not None else ""
    if op == "label":
        return f"({op}{dest_part} {args[0]})"
    if op == "jump":
        return f"({op}{dest_part} {args[0]})"
    if op == "branch":
        return f"({op}{dest_part} {args[0]} {args[1]} {args[2]})"
    if op == "return":
        if args[0] is None:
            return f"({op}{dest_part})"
        return f"({op}{dest_part} {args[0]})"
    if op == "throw":
        return f"({op}{dest_part} {args[0]})"
    if op == "const":
        suffix = f" :{tk}" if tk else ""
        if isinstance(args[0], bool):
            return f"({op}{dest_part} {'true' if args[0] else 'false'}{suffix})"
        if isinstance(args[0], str):
            return f"({op}{dest_part} {_quote(args[0])}{suffix})"
        return f"({op}{dest_part} {args[0]}{suffix})"
    if op == "slot_set":
        return f"({op}{dest_part} {args[0]} {args[1]})"
    if op == "slot_get":
        suffix = f" :{tk}" if tk else ""
        return f"({op}{dest_part} {args[0]}{suffix})"
    if op == "move":
        suffix = f" :{tk}" if tk else ""
        return f"({op}{dest_part} {args[0]}{suffix})"
    if op == "binop":
        suffix = f" :{tk}" if tk else ""
        return f"({op}{dest_part} {args[0]} {args[1]} {args[2]}{suffix})"
    if op == "unop":
        suffix = f" :{tk}" if tk else ""
        return f"({op}{dest_part} {args[0]} {args[1]}{suffix})"
    if op in ("call", "call_native"):
        callee = source_name(args[0]) if op == "call" else _surface_name(args[0])
        joined = ",".join(str(x) for x in args[1]) if len(args) > 1 and isinstance(args[1], (list, tuple)) else ""
        suffix = f" :{_surface_type_key(dest_type)}" if dest_type is not None else ""
        if joined:
            return f"({op}{dest_part} {callee} [{joined}]{suffix})"
        return f"({op}{dest_part} {callee}{suffix})"
    if op == "make_list":
        # args may be tuple of regs
        joined = ",".join(str(x) for x in args) if args else ""
        suffix = f" :{tk}" if tk else ""
        if joined:
            return f"({op}{dest_part} [{joined}]{suffix})"
        return f"({op}{dest_part}{suffix})"
    if op == "make_range":
        suffix = f" :{tk}" if tk else ""
        return f"({op}{dest_part} {args[0]} {args[1]}{suffix})"
    if op == "index_get":
        suffix = f" :{tk}" if tk else ""
        return f"({op}{dest_part} {args[0]} {args[1]}{suffix})"
    if op == "index_set":
        return f"({op}{dest_part} {args[0]} {args[1]} {args[2]})"
    if op == "field_get":
        suffix = f" :{tk}" if tk else ""
        fname = _member(args) if args[1] else ""
        return f"({op}{dest_part} {args[0]} {fname}{suffix})"
    if op == "field_set":
        fname = args[1] if len(args) > 1 else ""
        return f"({op}{dest_part} {args[0]} {fname} {args[2]})"
    if op == "len":
        suffix = f" :{tk}" if tk else ""
        return f"({op}{dest_part} {args[0]}{suffix})"
    if op == "assert":
        if len(args) > 1 and args[1] is not None:
            return f"({op}{dest_part} {args[0]} {args[1]})"
        return f"({op}{dest_part} {args[0]})"
    if op == "struct_new":
        joined = ",".join(str(x) for x in args[1]) if len(args) > 1 and isinstance(args[1], (list, tuple)) else ""
        suffix = f" :{tk}" if tk else ""
        sname = args[0] if args[0] else ""
        if joined:
            return f"({op}{dest_part} {sname} [{joined}]{suffix})"
        return f"({op}{dest_part} {sname}{suffix})"
    if op in ("model_init", "training_method"):
        # model_init: args (model_name, tuple), training_method: (training_name, method, tuple)
        if op == "model_init":
            mname = args[0] if args[0] else ""
            arg_regs = args[1] if len(args) > 1 else []
            joined = ",".join(str(x) for x in arg_regs) if arg_regs else ""
            suffix = f" :{_surface_type_key(dest_type)}" if dest_type is not None else ""
            if joined:
                return f"({op}{dest_part} {mname} [{joined}]{suffix})"
            return f"({op}{dest_part} {mname}{suffix})"
        else:
            tname = args[0] if args[0] else ""
            mname = _surface_name(args[1]) if len(args) > 1 else ""
            arg_regs = args[2] if len(args) > 2 else []
            joined = ",".join(str(x) for x in arg_regs) if arg_regs else ""
            suffix = f" :{_surface_type_key(dest_type)}" if dest_type is not None else ""
            if joined:
                return f"({op}{dest_part} {tname} {mname} [{joined}]{suffix})"
            return f"({op}{dest_part} {tname} {mname}{suffix})"
    if op == "method":
        # args: (method_name, receiver, tuple(args))
        mname = _surface_name(args[0]) if len(args) > 0 else ""
        recv = args[1] if len(args) > 1 else ""
        arg_regs = args[2] if len(args) > 2 else []
        joined = ",".join(str(x) for x in arg_regs) if arg_regs else ""
        suffix = f" :{_surface_type_key(dest_type)}" if dest_type is not None else ""
        if joined:
            return f"({op}{dest_part} {mname} {recv} [{joined}]{suffix})"
        return f"({op}{dest_part} {mname} {recv}{suffix})"
    if op in ("try_begin", "finally_begin", "try_end", "finally_end", "finally_resume", "catch"):
        parts = " ".join(str(a) for a in args if a not in (None, ""))
        suffix = f" :{_surface_type_key(dest_type)}" if dest_type is not None else ""
        if parts:
            return f"({op}{dest_part} {parts}{suffix})"
        if suffix:
            # catch with type but no args: "(catch %5 :Type)"
            return f"({op}{dest_part}{suffix})"
        return f"({op}{dest_part})"
    # fallback generic
    parts = " ".join(str(a) for a in args)
    return f"({op}{dest_part} {parts})"

def _member(args) -> str:
    """Record fields are source names; only built-in properties are translated."""
    return args[1] if args[2] == "struct_field" else _surface_name(args[1])


def _surface_name(name: str) -> str:
    # Convert internal identifiers to Sanskrit surface where mapping exists
    # Handles dotted names like "text.is_alpha" -> "पाठ्य.वर्णः"
    if "." in name:
        parts = name.split(".")
        return ".".join(INTERNAL_TO_SOURCE.get(p, p) for p in parts)
    return INTERNAL_TO_SOURCE.get(name, name)

def _surface_type_key(ty) -> str:
    # Record names belong to the program; only standard type names are translated.
    if isinstance(ty, T.ListType):
        return f"list<{_surface_type_key(ty.element)}>"
    if isinstance(ty, T.StructType):
        return ty.name
    k = _type_key(ty)
    for internal, surface in INTERNAL_TO_SOURCE.items():
        k = re.sub(rf'\b{re.escape(internal)}\b', surface, k)
    return k

def ir_module_digest(ir: IRModule) -> str:
    mod_name = ir.name or ""
    lines = [f"(module {mod_name}"]
    for use in ir.uses:
        lines[0] += f" (use {_surface_name(use)})"
    lines[0] += ")"
    for fn_name, fn in ir.functions.items():
        surf_fn = source_name(fn.name)
        surf_ret = _surface_type_key(fn.return_type)
        lines.append(f"(fn {surf_fn} slots={fn.slot_count} ret={surf_ret}")
        for instr in fn.instrs:
            d = _instr_digest_py(instr)
            lines.append(f"  {d}")
        lines.append(")")
    for sname, fields in ir.structs.items():
        surf_s = sname
        surf_fields = " ".join(fields)
        lines.append(f"(struct {surf_s} {surf_fields})")
    return "\n".join(lines)

def _peacock_type_key(ty) -> str:
    return _surface_type_key(ty)

# ---------------------------------------------------------------------------
# Probe emitter: Python IR -> PEACOCK builder calls
# ---------------------------------------------------------------------------

def _emit_ir_module(ir: IRModule) -> list[str]:
    lines: list[str] = []
    mod_name = ir.name or ""
    lines.append(f'    स्थापय mod = नूतन_एकांश({_quote(mod_name)});')
    for use in ir.uses:
        lines.append(f'    एकांश_योजन_प्रयोग(mod, {_quote(_surface_name(use))});')
    _counter = 0
    for fn_name, fn in ir.functions.items():
        surf_fn = source_name(fn_name)
        bvar = generated_ident("b_", fn_name)
        tk = _peacock_type_key(fn.return_type)
        lines.append(f'    स्थापय {bvar} = नूतन_निर्माता({_quote(surf_fn)}, {fn.decl.slot_count}, {_quote(tk)});')
        for instr in fn.instrs:
            _counter += 1
            op = instr.op
            dest = instr.dest
            args = instr.args
            dt = instr.dest_type
            tk2 = _peacock_type_key(dt) if dt is not None else ""
            # generate emit call
            if op == "const":
                val = args[0]
                # render value repr as string
                if isinstance(val, str):
                    vrepr = _quote(val)
                elif isinstance(val, bool):
                    vrepr = _quote("true" if val else "false")
                else:
                    vrepr = _quote(str(val))
                lines.append(f'    लेखन_स्थिर({bvar}, {dest}, {vrepr}, {_quote(tk2)});')
            elif op == "slot_set":
                # args: (slot, reg)
                lines.append(f'    लेखन_स्थान_निर्धारण({bvar}, {args[0]}, {args[1]});')
            elif op == "slot_get":
                lines.append(f'    लेखन_स्थान_प्राप्ति({bvar}, {dest}, {args[0]}, {_quote(tk2)});')
            elif op == "move":
                lines.append(f'    लेखन_स्थानान्तरण({bvar}, {dest}, {args[0]}, {_quote(tk2)});')
            elif op == "binop":
                lines.append(f'    लेखन_द्विक्रिया({bvar}, {dest}, {_quote(args[0])}, {args[1]}, {args[2]}, {_quote(tk2)});')
            elif op == "unop":
                lines.append(f'    लेखन_एकक्रिया({bvar}, {dest}, {_quote(args[0])}, {args[1]}, {_quote(tk2)});')
            elif op == "call":
                callee = source_name(args[0]) if args[0] else ""
                arg_regs = list(args[1]) if len(args) > 1 else []
                arr = f"[{','.join(str(x) for x in arg_regs)}]" if arg_regs else "[]"
                tmp = f"tmp_call_{_counter}"
                lines.append(f'    स्थापय {tmp}: सूची<पूर्णाङ्क> = {arr};')
                lines.append(f'    लेखन_आह्वान({bvar}, {dest if dest is not None else -1}, {_quote(callee)}, {tmp}, {_quote(tk2)});')
            elif op == "call_native":
                callee = _surface_name(args[0]) if args[0] else ""
                arg_regs = list(args[1]) if len(args) > 1 else []
                tmp = f"tmp_call_{_counter}"
                arr2 = f"[{','.join(str(x) for x in arg_regs)}]"
                lines.append(f'    स्थापय {tmp}: सूची<पूर्णाङ्क> = {arr2};')
                lines.append(f'    लेखन_आह्वान_देशीय({bvar}, {dest if dest is not None else -1}, {_quote(callee)}, {tmp}, {_quote(tk2)});')
            elif op == "branch":
                lines.append(f'    लेखन_शाखा({bvar}, {args[0]}, {_quote(args[1])}, {_quote(args[2])});')
            elif op == "jump":
                lines.append(f'    लेखन_लङ्घन({bvar}, {_quote(args[0])});')
            elif op == "label":
                lines.append(f'    लेखन_सङ्केतक({bvar}, {_quote(args[0])});')
            elif op == "return":
                if args[0] is None:
                    lines.append(f'    लेखन_प्रत्यर्पण({bvar}, -१);')
                else:
                    lines.append(f'    लेखन_प्रत्यर्पण({bvar}, {args[0]});')
            elif op == "throw":
                lines.append(f'    लेखन_क्षेप({bvar}, {args[0]});')
            elif op == "make_list":
                arg_regs = list(args) if args else []
                tmp = f"tmp_elems_{_counter}"
                lines.append(f'    स्थापय {tmp}: सूची<पूर्णाङ्क> = [{",".join(str(x) for x in arg_regs)}];')
                lines.append(f'    लेखन_निर्माण_गणसूची({bvar}, {dest}, {tmp}, {_quote(tk2)});')
            elif op == "make_range":
                lines.append(f'    लेखन_निर्माण_परास({bvar}, {dest}, {args[0]}, {args[1]}, {_quote(tk2)});')
            elif op == "index_get":
                lines.append(f'    लेखन_अनुक्रम_प्राप्ति({bvar}, {dest}, {args[0]}, {args[1]}, {_quote(tk2)});')
            elif op == "index_set":
                lines.append(f'    लेखन_अनुक्रम_निर्धारण({bvar}, {args[0]}, {args[1]}, {args[2]});')
            elif op == "field_get":
                lines.append(f'    लेखन_क्षेत्र_प्राप्ति({bvar}, {dest}, {args[0]}, {_quote(_member(args))}, {_quote(tk2)});')
            elif op == "field_set":
                lines.append(f'    लेखन_क्षेत्र_निर्धारण({bvar}, {args[0]}, {_quote(args[1])}, {args[2]});')
            elif op == "len":
                lines.append(f'    लेखन_लम्बन({bvar}, {dest}, {args[0]}, {_quote(tk2)});')
            elif op == "assert":
                if len(args) > 1 and args[1] is not None:
                    lines.append(f'    लेखन_निश्चय({bvar}, {args[0]}, {args[1]});')
                else:
                    lines.append(f'    लेखन_निश्चय({bvar}, {args[0]}, -१);')
            elif op == "struct_new":
                callee = args[0] if args[0] else ""
                arg_regs = list(args[1]) if len(args) > 1 and args[1] else []
                tmp = f"tmp_sargs_{_counter}"
                lines.append(f'    स्थापय {tmp}: सूची<पूर्णाङ्क> = [{",".join(str(x) for x in arg_regs)}];')
                lines.append(f'    लेखन_संरचना_नूतन({bvar}, {dest}, {_quote(callee)}, {tmp}, {_quote(tk2)});')
            elif op == "method":
                mname = _surface_name(args[0]) if args[0] else ""
                recv = args[1]
                arg_regs = list(args[2]) if len(args) > 2 and args[2] else []
                tmp = f"tmp_margs_{_counter}"
                lines.append(f'    स्थापय {tmp}: सूची<पूर्णाङ्क> = [{",".join(str(x) for x in arg_regs)}];')
                lines.append(f'    लेखन_विधि({bvar}, {dest}, {_quote(mname)}, {recv}, {tmp}, {_quote(tk2)});')
            elif op == "try_begin":
                lines.append(f'    लेखन_प्रयत्न_आरम्भण({bvar}, {_quote(args[0])});')
            elif op == "try_end":
                lines.append(f'    लेखन_प्रयत्न_अन्त({bvar});')
            elif op == "catch":
                lines.append(f'    लेखन_ग्रहण({bvar}, {dest}, {_quote(tk2)});')
            elif op == "finally_begin":
                lines.append(f'    लेखन_अन्तिम_आरम्भण({bvar}, {_quote(args[0])});')
            elif op == "finally_end":
                lines.append(f'    लेखन_अन्तिम_अन्त({bvar}, {_quote(args[0])});')
            elif op == "model_init":
                mname = args[0] if args[0] else ""
                arg_regs = list(args[1]) if len(args) > 1 and args[1] else []
                tmp = f"tmp_model_{_counter}"
                lines.append(f'    स्थापय {tmp}: सूची<पूर्णाङ्क> = [{",".join(str(x) for x in arg_regs)}];')
                lines.append(f'    लेखन_प्रतिरूपक_आरम्भिक({bvar}, {dest}, {_quote(mname)}, {tmp}, {_quote(tk2)});')
            elif op == "training_method":
                tname = args[0] if args[0] else ""
                mname = _surface_name(args[1]) if len(args) > 1 else ""
                arg_regs = list(args[2]) if len(args) > 2 and args[2] else []
                tmp = f"tmp_train_{_counter}"
                lines.append(f'    स्थापय {tmp}: सूची<पूर्णाङ्क> = [{",".join(str(x) for x in arg_regs)}];')
                lines.append(f'    लेखन_प्रशिक्षण_विधि({bvar}, {dest}, {_quote(tname)}, {_quote(mname)}, {tmp}, {_quote(tk2)});')
            elif op == "finally_resume":
                lines.append(f'    लेखन_अन्तिम_पुनरारम्भ({bvar});')
            else:
                lines.append(f'    // skipped op {op}')
        lines.append(f'    स्थापय {generated_ident("kary_", fn_name)} = निर्माता_समाप्ति({bvar});')
        lines.append(f'    एकांश_योजन_कृत्य(mod, {generated_ident("kary_", fn_name)});')
        # verification
        lines.append(f'    निश्चिनु(सत्यापन_कृत्य({generated_ident("kary_", fn_name)}) == "");')
    for sname, fields in ir.structs.items():
        surf_s = sname
        surf_fields = " ".join(fields)
        desc = f"(struct {surf_s} {surf_fields})"
        lines.append(f'    एकांश_योजन_संरचना(mod, {_quote(desc)});')
    lines.append(f'    मुद्रय(एकांश_सारांश(mod));')
    return lines

class SelfHostIRMismatch(RuntimeError):
    pass

def shadow_ir_check(source: str, path: str = "<source>") -> dict:
    from .pipeline import compile_source
    from peacock.runtime.vm import VM
    from peacock.runtime.host import HostPolicy
    compiled = compile_source(source, path, optimize_ir=False)
    if not compiled.ok or compiled.typed is None:
        # No IR to check if semantic failed
        return {"ir_cases": 0, "verified": False}
    from .ir import build_ir
    ir = build_ir(compiled.typed, source, path)
    # generate PEACOCK probe
    probe_lines = _emit_ir_module(ir)
    # Wrap into main that uses library
    repo_root = source_root()
    lib_path = repo_root / "selfhost" / "ir.सूत्र"
    library = lib_path.read_text(encoding="utf-8")
    marker = 'कार्य मुख्य() -> एकक {'
    main_start = library.find(marker)
    if main_start < 0:
        raise SelfHostIRMismatch(f"{lib_path} missing main")
    # Build generated main
    gen_main = 'कार्य मुख्य() -> एकक {\n' + "\n".join(probe_lines) + "\n}\n"
    source_combined = library[:main_start] + gen_main
    compiled2 = compile_source(source_combined, "<selfhost-ir-shadow>", optimize_ir=False)
    if not compiled2.ok:
        raise SelfHostIRMismatch("generated IR shadow failed to compile: " + compiled2.diagnostics.render_all(source_combined))
    out = io.StringIO()
    try:
        VM(compiled2.image, HostPolicy(root=str(repo_root), max_steps=10_000_000), stdout=out).run()
    except Exception as exc:
        raise SelfHostIRMismatch(f"PEACOCK IR kernel disagrees: {exc}") from exc
    peacock_digest = out.getvalue().strip()
    py_digest = ir_module_digest(ir).strip()
    if peacock_digest != py_digest:
        raise SelfHostIRMismatch(f"IR digest mismatch:\nPython:\n{py_digest}\n\nPEACOCK:\n{peacock_digest}")
    return {"ir_cases": len(ir.functions), "verified": True}

