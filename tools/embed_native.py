"""Pack immutable PEACOCK modules into the bootstrap virtual filesystem."""
import json
from pathlib import Path


def render(root):
    chunks = []
    for name in ("गति", "गणनयन्त्र", "अभिकर्तृ", "तन्त्रजाल", "आलेखम्", "ध्यानम्", "शिक्षणम्", "मात्रिकाः", "रङ्ग", "चित्र", "दृश्य", "त्रिअयाम", "व्याकरण", "सेवक", "महासङ्ख्या", "प्राचीनगणितम्"):
        text = (root / "portable" / (name + ".सूत्र")).read_text(encoding="utf8")
        chunks.append(f'if (path->length == sizeof(":{name}")-1 && !memcmp(path->data, ":{name}", path->length)) return p_cstring(')
        chunks.extend(json.dumps(line, ensure_ascii=False).replace("?", "\\?")
                      for line in text.splitlines(keepends=True))
        chunks.append(");")
    return "\n".join(chunks) + "\n"


if __name__ == "__main__":
    folder = Path(__file__).resolve().parents[1] / "bootstrap"
    (folder / "library.inc").write_bytes(render(folder).encode())
    src = (folder.parent / "selfhost/formatter.सूत्र").read_text(encoding="utf8")
    lines = [json.dumps(line, ensure_ascii=False).replace("?", "\\?")
             for line in src.splitlines(keepends=True)]
    (folder / "formatter.inc").write_bytes(("\n".join(lines) + "\n").encode())
