"""Human-readable disassembly of PEACOCK bytecode images.

Opcode names are the stable bytecode instruction set. Source-level identifiers,
types, capabilities, layer activations, and training options are rendered in the
canonical Sanskrit surface vocabulary.
"""

from __future__ import annotations

from peacock.sanskrit import source_name, surface, surface_enum, surface_type


def _label_targets(image: dict) -> dict[tuple[str, int], str]:
    labels: dict[tuple[str, int], str] = {}
    for name, fn in image["functions"].items():
        for ip, instr in enumerate(fn["code"]):
            if instr[0] in ("JUMP", "JUMP_IF_FALSE"):
                target = instr[1]
                labels.setdefault((name, target), f"L_{target}")
            elif instr[0] in ("TRY_BEGIN", "FINALLY_BEGIN"):
                prefix = "CATCH" if instr[0] == "TRY_BEGIN" else "FINALLY"
                labels.setdefault((name, instr[1]), f"{prefix}_{instr[1]}")
            elif instr[0] == "FINALLY_END":
                labels.setdefault((name, instr[1]), f"END_FINALLY_{instr[1]}")
    return labels


def _source_argument(opcode: str, index: int, arg, kind: str | None = None):
    """Translate standard names only; user symbols are stored as written."""

    if index == 1 and opcode in {"CALL", "PUSH_FUNCTION"}:
        return source_name(arg)
    if index == 1 and opcode in {"CALL_NATIVE", "METHOD"}:
        return surface(arg)
    if index == 1 and opcode == "FIELD_GET" and kind != "struct_field":
        return surface(arg)
    if index == 2 and opcode == "TRAINING_METHOD":
        return surface(arg)
    return arg


def disassemble(image: dict) -> str:
    labels = _label_targets(image)
    lines: list[str] = []
    lines.append(f"; PEACOCK bytecode {image.get('language_version')} module={image.get('module', '')!r}")
    lines.append(f"; source={image.get('source_path')} sha256={image.get('source_sha256', '')[:16]}...")
    order = sorted(image["functions"], key=lambda n: (n != "main", n))
    for name in order:
        fn = image["functions"][name]
        params = ", ".join(fn.get("params", []))
        caps = ", ".join(surface(capability) for capability in fn["caps"]) or "none"
        lines.append("")
        lines.append(
            f"function {source_name(name)}({params}) -> "
            f"{surface_type(fn.get('return_type', 'Unit'))}"
        )
        lines.append(f"  slots={fn['slots']} capabilities={caps}")
        for ip, instr in enumerate(fn["code"]):
            if (name, ip) in labels:
                lines.append(f"{labels[(name, ip)]}:")
            line, column = fn["lines"][ip]
            args = []
            for index, arg in enumerate(instr[1:], start=1):
                if instr[0] in ("JUMP", "JUMP_IF_FALSE") and index == 1:
                    args.append(labels.get((name, arg), str(arg)))
                elif instr[0] in ("TRY_BEGIN", "FINALLY_BEGIN", "FINALLY_END") and index == 1:
                    args.append(labels.get((name, arg), str(arg)))
                else:
                    args.append(repr(_source_argument(instr[0], index, arg, instr[2] if len(instr) > 2 else None)))
            rendered = instr[0]
            if args:
                rendered += " " + ", ".join(args)
            lines.append(f"  {ip:5d}  {line:>4}:{column:<3} {rendered}")
    lines.append("")
    models = image.get("models", {})
    if models:
        lines.append("models:")
        for name, spec in sorted(models.items()):
            parts = []
            for entry in spec["layers"]:
                if isinstance(entry, dict):
                    t = entry.get("type")
                    if t == "layernorm":
                        parts.append(
                            f"{surface('LayerNorm')}({entry.get('normalized_dim')})"
                        )
                    elif t == "attention":
                        causal = ",causal" if entry.get("is_causal") else ""
                        parts.append(
                            f"{surface('Attention')}({entry.get('d_model')},{entry.get('num_heads')}{causal})"
                        )
                    elif t == "transformer":
                        parts.append(
                            f"{surface('Transformer')}({entry.get('d_model')},{entry.get('num_heads')})"
                        )
                    elif t == "decoder":
                        parts.append(
                            f"{surface('Decoder')}({entry.get('d_model')},{entry.get('num_heads')})"
                        )
                    elif t in ("cross_attention", "crossattention"):
                        parts.append(
                            f"{surface('CrossAttention')}({entry.get('d_model')},{entry.get('num_heads')})"
                        )
                    else:
                        parts.append(
                            f"{surface('Dense')}({entry.get('units')},{surface_enum(entry.get('activation', 'linear'))})"
                        )
                else:
                    units, activation = entry
                    parts.append(f"{surface('Dense')}({units},{surface_enum(activation)})")
            layers = " -> ".join(parts)
            lines.append(
                f"  {name}: [{surface_type(spec['input_dtype'])}{spec['input_shape']}] -> "
                f"[{surface_type(spec['output_dtype'])}{spec['output_shape']}] {layers}"
            )
    trainings = image.get("trainings", {})
    if trainings:
        lines.append("training declarations:")
        for name, config in sorted(trainings.items()):
            options = ", ".join(
                f"{surface(key)}={surface_enum(value) if isinstance(value, str) else value!r}"
                for key, value in sorted(config.items())
            )
            lines.append(f"  {name}: {options}")
    if image.get("uses"):
        lines.append(f"uses: {', '.join(surface(use) for use in image['uses'])}")
    return "\n".join(lines)
