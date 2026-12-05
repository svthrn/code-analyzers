"""Exercise real EXIF functions without creating a Tk window; collect runtime evidence."""
import cProfile
import importlib.util
import io
import json
from pathlib import Path
import pstats
import sys
import tracemalloc

ROOT = Path(__file__).resolve().parent
version = sys.argv[1]
path = ROOT / "experiments" / "python" / version / "main.py"
spec = importlib.util.spec_from_file_location("experiment_app", path)
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)

class Ratio:
    def __init__(self, numerator, denominator=1):
        self.num, self.den = numerator, denominator

class Tag:
    def __init__(self, value):
        self.printable = value

class Coords:
    def __init__(self, *values):
        self.values = [Ratio(v) for v in values]

tags = {"GPS GPSLatitude": Coords(10, 0, 0), "GPS GPSLongitude": Coords(20, 0, 0),
        "GPS GPSLatitudeRef": Tag("S"), "GPS GPSLongitudeRef": Tag("E")}
photo = ROOT.parent / "EXIF-metadata-analyzer/photos/jpg/Canon_40D.jpg"
class Dummy:
    _parse_date = app.PhotoAnalyzerApp._parse_date

checks = [
    ("D1_размер_единица", lambda: app.format_bytes(2048), "2.00 KB"),
    ("D2_минуты_GPS", lambda: app._convert_to_degrees(Coords(10, 30, 0)), 10.5),
    ("D3_южная_широта", lambda: app.get_gps_coords(tags), (-10.0, 20.0)),
    ("пустые_GPS", lambda: app.get_gps_coords({}), (None, None)),
    ("EXIF_файл", lambda: app.PhotoAnalyzerApp.process_image(Dummy(), str(photo))["filename"], "Canon_40D.jpg"),
]

results = []
def workload():
    for name, func, expected in checks:
        try:
            actual = func()
            ok = actual == expected
            results.append({"name": name, "passed": ok, "expected": expected, "actual": actual})
        except Exception as exc:
            results.append({"name": name, "passed": False, "exception": repr(exc), "expected": expected})

tracemalloc.start(10)
before = tracemalloc.take_snapshot()
profiler = cProfile.Profile()
profiler.enable()
workload()
profiler.disable()
after = tracemalloc.take_snapshot()
current, peak = tracemalloc.get_traced_memory()
dest = ROOT / "results" / "dynamic" / "python" / version / "isolated"
dest.mkdir(parents=True, exist_ok=True)
(dest / "tests.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
stream = io.StringIO()
pstats.Stats(profiler, stream=stream).strip_dirs().sort_stats("cumulative").print_stats(30)
(dest / "cprofile.txt").write_text(stream.getvalue(), encoding="utf-8")
allocation = {"current_bytes": current, "peak_bytes": peak, "top_differences": [str(x) for x in after.compare_to(before, "lineno")[:20]]}
(dest / "tracemalloc.json").write_text(json.dumps(allocation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(results, ensure_ascii=False, indent=2))
print("passed", sum(x["passed"] for x in results), "of", len(results), "peak bytes", peak)
if version == "baseline" and not all(x["passed"] for x in results):
    raise SystemExit(1)
if version == "dynamic" and (any(x["passed"] for x in results[:3]) or not all(x["passed"] for x in results[3:])):
    raise SystemExit(1)
