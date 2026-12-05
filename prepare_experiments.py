"""Create bounded, isolated experiment copies from pinned source files."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent
OUT = ROOT / "experiments"


def transform(text, edits):
    for old, new in edits:
        count = text.count(old)
        if count != 1:
            raise ValueError(f"Expected one match, got {count}: {old!r}")
        text = text.replace(old, new, 1)
    return text


py_static = [
    ("import csv\n", "import csv\nimport math  # S1: unused import\n"),
    ("    power = 2 ** 10\n", "    unused_limit = 7  # S2: unused local\n    power = 2 ** 10\n"),
    ("    n = 0\n    power_labels", "    n = unknown_unit  # S3: undefined name\n    power_labels"),
    ("    return f\"{size:.2f} {power_labels[n]}\"\n", "    assert size >= 0  # S4: assert in production\n    return f\"{size:.2f} {power_labels[n]}\"\n"),
    ("    return d + (m / 60.0) + (s / 3600.0)\n", "    eval('1+1')  # S5: dynamic evaluation\n    return d + (m / 60.0) + (s / 3600.0)\n"),
]
py_dynamic = [
    ("    power = 2 ** 10\n", "    power = 2 ** 9  # D1: wrong unit conversion\n"),
    ("    return d + (m / 60.0) + (s / 3600.0)\n", "    return d + (m / 100.0) + (s / 3600.0)  # D2: wrong GPS minute divisor\n"),
    ("            if tags.get('GPS GPSLatitudeRef', '').printable == 'S': lat = -lat\n", "            if tags.get('GPS GPSLatitudeRef', '').printable == 'N': lat = -lat  # D3: wrong hemisphere\n"),
]
js_static = [
    ('  const VIEWER_TIMEOUT_MS = 4000;\n', '  const staticUnused = 5; // S1: unused binding\n  const VIEWER_TIMEOUT_MS = 4000;\n'),
    ('    const query = state.search.trim().toLowerCase();\n', '    staticUnknown(); // S2: undefined name\n    const query = state.search.trim().toLowerCase();\n'),
    ('    return state.cart.reduce((sum, row) => sum + row.qty, 0);\n', '    return state.cart.reduce((sum, row) => sum + row.qty, 0);\n    console.log("unreachable"); // S3: unreachable\n'),
    ('    const query = state.search.trim().toLowerCase();\n', '    if (true) { console.log("constant"); } // S4: constant condition\n    const query = state.search.trim().toLowerCase();\n'),
    ('      const matchesCategory =\n', '      debugger; // S5: debugger statement\n      const matchesCategory =\n'),
]
js_dynamic = [
    ('      const matchesPrice = product.price <= state.maxPrice;\n', '      const matchesPrice = product.price < state.maxPrice; // D1: excludes boundary\n'),
    ('    return state.cart.reduce((sum, row) => sum + row.qty, 0);\n', '    return state.cart.reduce((sum, row) => sum + 1, 0); // D2: count rows not items\n'),
    ('      return product ? sum + product.price * row.qty : sum;\n', '      return product ? sum + product.price + row.qty : sum; // D3: wrong cart total\n'),
]


def main():
    specs = [
        ("python", SOURCE / "EXIF-metadata-analyzer/main.py", "main.py", py_static, py_dynamic),
        ("javascript", SOURCE / "furniture-webar-shop/js/app.js", "app.js", js_static, js_dynamic),
    ]
    manifest = {}
    for language, source, name, static, dynamic in specs:
        content = source.read_text(encoding="utf-8")
        manifest[language] = {"source": str(source.relative_to(SOURCE)), "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
        for version, text in [("baseline", content), ("static", transform(content, static)), ("dynamic", transform(content, dynamic))]:
            path = OUT / language / version / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                raise FileExistsError(f"Refusing to overwrite {path}")
            path.write_text(text, encoding="utf-8")
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
