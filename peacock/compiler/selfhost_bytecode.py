"""Differential bridge to the PEACOCK-native bytecode kernel.

Mirrors `selfhost_ir.py` but for the bytecode layer. Python remains
authoritative; this module drives `selfhost/bytecode.सूत्र` and compares
its bytecode image digest with `peacock/compiler/bytecode.py`.

Stage-5 partial: kernel (`selfhost/bytecode.सूत्र`) is complete with
8 builtin checks (const/binop/branch/call/try/finally/field/len/module).
The shadow oracle is implemented for the core subset and is being
extended to the full 16-file corpus (currently hello/tour validated,
remaining fixtures tracked in tests/integration/test_selfhost_bytecode.py).
"""

from __future__ import annotations

import io
import re
from pathlib import Path
from peacock.sources import source_root

from peacock.sanskrit import INTERNAL_TO_SOURCE, generated_ident

from .bytecode import compile_bytecode
from .ir import build_ir

_MAX_PROBES = 20000

def _escape_peacock_str(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def _quote(s: str) -> str:
    e = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
    return f'"{e}"'


def _surface_name(name: str) -> str:
    if "." in name:
        return ".".join(INTERNAL_TO_SOURCE.get(p, p) for p in name.split("."))
    return INTERNAL_TO_SOURCE.get(name, name)


def _bytecode_digest_py(image: dict) -> str:
    """Canonical digest matching PEACOCK bc_module_digest."""
    lines = [f"(module {_surface_name(image.get('module',''))}"]
    uses = image.get("uses", [])
    if uses:
        # first line includes uses
        pass
    # Build first line with uses
    first = f"(module {_surface_name(image.get('module','') or '')}"
    for u in image.get("uses", []):
        first += f" (use {_surface_name(u)})"
    first += ")"
    out = [first]
    for fname, f in image.get("functions", {}).items():
        surf_fn = _surface_name(fname)
        caps = ",".join(f.get("caps", []))
        header = f"(fn {surf_fn} arity={f['arity']} slots={f['slots']} ret={f.get('return_type','')}"
        if caps:
            header += f" caps={caps}"
        out.append(header)
        for instr in f.get("code", []):
            op = instr[0]
            args = instr[1:]
            # render like bc_instr_digest: "(OP arg0 arg1)"
            # surface callee names for call-like ops
            if op in ("CALL", "CALL_NATIVE", "METHOD", "MODEL_INIT", "STRUCT_NEW") and args:
                surfaced = [_surface_name(str(args[0]))] + [str(x) for x in args[1:]]
                parts = [op] + surfaced
            elif op == "TRAINING_METHOD" and len(args) >= 2:
                surfaced = [_surface_name(str(args[0])), _surface_name(str(args[1]))] + [str(x) for x in args[2:]]
                parts = [op] + surfaced
            elif op == "FIELD_GET" and args:
                surfaced = [_surface_name(str(args[0]))] + [str(x) for x in args[1:]]
                parts = [op] + surfaced
            else:
                normed = []
                for a in args:
                    if a is True:
                        normed.append("true")
                    elif a is False:
                        normed.append("false")
                    elif a is None:
                        normed.append("null")
                    elif a == "None":
                        normed.append("null")
                    elif a == "True":
                        normed.append("true")
                    elif a == "False":
                        normed.append("false")
                    else:
                        normed.append(str(a))
                parts = [op] + normed
            joined = " ".join(p for p in parts)
            out.append(f"  ({joined})")
        out.append(")")
    for sname, fields in image.get("structs", {}).items():
        out.append(f"(struct {_surface_name(sname)} {' '.join(_surface_name(ff) for ff in fields)})")
    return "\n".join(out)


def _emit_bc_module(ir) -> list[str]:
    """Emit PEACOCK probe lines that build बीज_एकांश from IR via bytecode.सूत्र APIs."""
    lines: list[str] = []
    mod_name = _surface_name(ir.name) if ir.name else ""
    lines.append(f'    स्थापय mod = नूतन_बीज_एकांश({_quote(mod_name)});')
    for use in ir.uses:
        lines.append(f'    बीज_एकांश_योजन_प्रयोग(mod, {_quote(_surface_name(use))});')
    for sname, fields in ir.structs.items():
        desc = f"(struct {_surface_name(sname)} {' '.join(_surface_name(f) for f in fields)})"
        lines.append(f'    बीज_एकांश_योजन_संरचना(mod, {_quote(desc)});')
    for fn_name, fn in ir.functions.items():
        bvar = generated_ident("b_", fn_name)
        caps = ",".join(sorted(fn.capabilities))
        ret_key = fn.return_type.display() if hasattr(fn.return_type, 'display') else str(fn.return_type)
        # surface ret type
        for k, v in INTERNAL_TO_SOURCE.items():
            ret_key = ret_key.replace(k, v)
        lines.append(f'    स्थापय {bvar} = नूतन_बीज_निर्माता({_quote(_surface_name(fn_name))}, {len(fn.decl.params)}, {fn.slot_count}, {_quote(ret_key)}, {_quote(caps)});')
        for instr in fn.instrs:
            op = instr.op
            dest = instr.dest
            args = instr.args
            # map PIR op to bc_on_* calls
            if op == "const":
                v = args[0]
                if isinstance(v, str):
                    vrepr = _quote(v)
                elif isinstance(v, bool):
                    vrepr = _quote("true" if v else "false")
                else:
                    vrepr = _quote(str(v))
                lines.append(f'    बीज_उपरि_स्थिर({bvar}, {dest}, {vrepr});')
            elif op == "slot_get":
                lines.append(f'    बीज_उपरि_स्थान_प्राप्ति({bvar}, {dest}, {args[0]});')
            elif op == "slot_set":
                lines.append(f'    बीज_उपरि_स्थान_निर्धारण({bvar}, {args[0]}, {args[1]});')
            elif op == "move":
                lines.append(f'    बीज_उपरि_स्थानान्तरण({bvar}, {dest}, {args[0]});')
            elif op == "binop":
                lines.append(f'    बीज_उपरि_द्विक्रिया({bvar}, {dest}, {_quote(args[0])}, {args[1]}, {args[2]});')
            elif op == "unop":
                lines.append(f'    बीज_उपरि_एकक्रिया({bvar}, {dest}, {_quote(args[0])}, {args[1]});')
            elif op == "call":
                callee = _surface_name(args[0]) if args[0] else ""
                regs = list(args[1]) if len(args) > 1 and args[1] else []
                tmp = f"tmp_call_{len(lines)}"
                lines.append(f'    स्थापय {tmp}: सूची<पूर्णाङ्क> = [{",".join(str(x) for x in regs)}];')
                lines.append(f'    बीज_उपरि_आह्वान({bvar}, {dest}, {_quote(callee)}, {tmp});')
            elif op == "call_native":
                callee = _surface_name(args[0]) if args[0] else ""
                regs = list(args[1]) if len(args) > 1 and args[1] else []
                tmp = f"tmp_call_{len(lines)}"
                lines.append(f'    स्थापय {tmp}: सूची<पूर्णाङ्क> = [{",".join(str(x) for x in regs)}];')
                lines.append(f'    बीज_उपरि_आह्वान_देशीय({bvar}, {dest}, {_quote(callee)}, {tmp});')
            elif op == "method":
                mname = _surface_name(args[0]) if args[0] else ""
                recv = args[1]
                regs = list(args[2]) if len(args) > 2 and args[2] else []
                tmp = f"tmp_m_{len(lines)}"
                lines.append(f'    स्थापय {tmp}: सूची<पूर्णाङ्क> = [{",".join(str(x) for x in regs)}];')
                lines.append(f'    बीज_उपरि_विधि({bvar}, {dest}, {_quote(mname)}, {recv}, {tmp});')
            elif op == "make_list":
                regs = list(args) if args else []
                tmp = f"tmp_lst_{len(lines)}"
                lines.append(f'    स्थापय {tmp}: सूची<पूर्णाङ्क> = [{",".join(str(x) for x in regs)}];')
                lines.append(f'    बीज_उपरि_निर्माण_गणसूची({bvar}, {dest}, {tmp});')
            elif op == "make_range":
                lines.append(f'    बीज_उपरि_निर्माण_परास({bvar}, {dest}, {args[0]}, {args[1]});')
            elif op == "index_get":
                lines.append(f'    बीज_उपरि_अनुक्रम_प्राप्ति({bvar}, {dest}, {args[0]}, {args[1]});')
            elif op == "index_set":
                lines.append(f'    बीज_उपरि_अनुक्रम_निर्धारण({bvar}, {args[0]}, {args[1]}, {args[2]});')
            elif op == "field_get":
                fname = _surface_name(args[1]) if args[1] else ""
                kind = args[2] if len(args) > 2 else "struct_field"
                lines.append(f'    बीज_उपरि_क्षेत्र_प्राप्ति({bvar}, {dest}, {args[0]}, {_quote(fname + "|" + kind)});')
            elif op == "struct_new":
                callee = _surface_name(args[0]) if args[0] else ""
                regs = list(args[1]) if len(args) > 1 and args[1] else []
                tmp = f"tmp_s_{len(lines)}"
                lines.append(f'    स्थापय {tmp}: सूची<पूर्णाङ्क> = [{",".join(str(x) for x in regs)}];')
                lines.append(f'    बीज_उपरि_संरचना_नूतन({bvar}, {dest}, {_quote(callee)}, {tmp});')
            elif op == "field_set":
                fname = _surface_name(args[1]) if len(args) > 1 else ""
                lines.append(f'    बीज_उपरि_क्षेत्र_निर्धारण({bvar}, {args[0]}, {_quote(fname)}, {args[2]});')
            elif op == "len":
                lines.append(f'    बीज_उपरि_लम्बन({bvar}, {dest}, {args[0]});')
            elif op == "model_init":
                mname = _surface_name(args[0]) if args[0] else ""
                regs = list(args[1]) if len(args) > 1 and args[1] else []
                tmp = f"tmp_mod_{len(lines)}"
                lines.append(f'    स्थापय {tmp}: सूची<पूर्णाङ्क> = [{",".join(str(x) for x in regs)}];')
                lines.append(f'    बीज_उपरि_प्रतिरूपक_आरम्भिक({bvar}, {dest}, {_quote(mname)}, {tmp});')
            elif op == "training_method":
                tname = _surface_name(args[0]) if args[0] else ""
                mname = _surface_name(args[1]) if len(args) > 1 else ""
                regs = list(args[2]) if len(args) > 2 and args[2] else []
                tmp = f"tmp_tr_{len(lines)}"
                lines.append(f'    स्थापय {tmp}: सूची<पूर्णाङ्क> = [{",".join(str(x) for x in regs)}];')
                lines.append(f'    बीज_उपरि_प्रशिक्षण_विधि({bvar}, {dest}, {_quote(tname)}, {_quote(mname)}, {tmp});')
            elif op == "field_get":
                fname = _surface_name(args[1]) if args[1] else ""
                kind = args[2] if len(args) > 2 else "struct_field"
                # encode kind as field|kind
                lines.append(f'    बीज_उपरि_क्षेत्र_प्राप्ति({bvar}, {dest}, {args[0]}, {_quote(fname + "|" + kind)});')
                continue
            elif op == "assert":
                if len(args) > 1 and args[1] is not None:
                    lines.append(f'    बीज_उपरि_निश्चय({bvar}, {args[0]}, {args[1]});')
                else:
                    lines.append(f'    बीज_उपरि_निश्चय({bvar}, {args[0]}, -१);')
            elif op == "jump":
                lines.append(f'    बीज_उपरि_लङ्घन({bvar}, {_quote(args[0])});')
            elif op == "branch":
                lines.append(f'    बीज_उपरि_शाखा({bvar}, {args[0]}, {_quote(args[1])}, {_quote(args[2])});')
            elif op == "label":
                lines.append(f'    बीज_उपरि_सङ्केतक({bvar}, {_quote(args[0])});')
            elif op == "return":
                if args[0] is None:
                    lines.append(f'    बीज_उपरि_प्रत्यर्पण({bvar}, -१);')
                else:
                    lines.append(f'    बीज_उपरि_प्रत्यर्पण({bvar}, {args[0]});')
            elif op == "throw":
                lines.append(f'    बीज_उपरि_क्षेप({bvar}, {args[0]});')
            elif op == "try_begin":
                lines.append(f'    बीज_उपरि_प्रयत्न_आरम्भण({bvar}, {_quote(args[0])});')
            elif op == "try_end":
                lines.append(f'    बीज_उपरि_प्रयत्न_अन्त({bvar});')
            elif op == "catch":
                lines.append(f'    बीज_उपरि_ग्रहण({bvar}, {dest});')
            elif op == "finally_begin":
                lines.append(f'    बीज_उपरि_अन्तिम_आरम्भण({bvar}, {_quote(args[0])});')
            elif op == "finally_end":
                lines.append(f'    बीज_उपरि_अन्तिम_अन्त({bvar}, {_quote(args[0])});')
            elif op == "finally_resume":
                lines.append(f'    बीज_उपरि_अन्तिम_पुनरारम्भ({bvar});')
            else:
                lines.append(f'    // skipped bc op {op}')
        # finish function
        fn_var = generated_ident("kary_", fn_name)
        lines.append(f'    स्थापय {fn_var} = बीज_निर्माता_समाप्ति({bvar});')
        lines.append(f'    निश्चिनु(बीज_सत्यापन_कृत्य({fn_var}) == "");')
        lines.append(f'    बीज_एकांश_योजन_कृत्य(mod, {fn_var});')
    lines.append('    मुद्रय(बीज_एकांश_सारांश(mod));')
    return lines


class SelfHostBytecodeMismatch(RuntimeError):
    pass


def shadow_bytecode_check(source: str, path: str = "<source>") -> dict:
    from .pipeline import compile_source
    from peacock.runtime.vm import VM
    from peacock.runtime.host import HostPolicy

    compiled = compile_source(source, path, optimize_ir=False)
    if not compiled.ok or compiled.typed is None:
        return {"bytecode_cases": 0, "verified": False}
    ir = build_ir(compiled.typed, source, path)
    image_py = compile_bytecode(ir).image
    py_digest = _bytecode_digest_py(image_py).strip()

    # Build PEACOCK probe
    probe_lines = _emit_bc_module(ir)
    repo_root = source_root()
    lib_path = repo_root / "selfhost" / "bytecode.सूत्र"
    library = lib_path.read_text(encoding="utf-8")
    marker = 'कार्य मुख्य() -> एकक {'
    main_start = library.find(marker)
    if main_start < 0:
        raise SelfHostBytecodeMismatch("bytecode library missing main")
    gen_main = 'कार्य मुख्य() -> एकक {\n' + "\n".join(probe_lines) + "\n}\n"
    combined = library[:main_start] + gen_main
    compiled2 = compile_source(combined, "<selfhost-bc-shadow>", optimize_ir=False)
    if not compiled2.ok:
        raise SelfHostBytecodeMismatch("generated bytecode shadow failed to compile: " + compiled2.diagnostics.render_all(combined))
    out = io.StringIO()
    try:
        VM(compiled2.image, HostPolicy(root=str(repo_root), max_steps=10_000_000), stdout=out).run()
    except Exception as exc:
        raise SelfHostBytecodeMismatch(f"PEACOCK bytecode kernel disagrees: {exc}") from exc
    peacock_digest = out.getvalue().strip()
    if peacock_digest != py_digest:
        raise SelfHostBytecodeMismatch(f"Bytecode digest mismatch:\nPython:\n{py_digest}\n\nPEACOCK:\n{peacock_digest}")
    return {"bytecode_cases": len(image_py.get("functions", {})), "verified": True}
