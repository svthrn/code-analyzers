"""Run independent static analyzers and preserve raw stdout, stderr and status."""
from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results" / "static"


def main():
    configs = {
        "python": {
            "pylint": [".venv/bin/pylint", "--output-format=json", "--score=n"],
            "ruff": [".venv/bin/ruff", "check", "--isolated", "--select=E,F,B,S", "--output-format=json"],
            "bandit": [".venv/bin/bandit", "-f", "json", "-q"],
        },
        "javascript": {
            "eslint": ["node_modules/.bin/eslint", "--config", "eslint.config.cjs", "--format", "json"],
            "jshint": ["node_modules/.bin/jshint", "--config", "jshint.json", "--verbose"],
            "biome": ["node_modules/.bin/biome", "lint", "--config-path=biome.json", "--reporter=json", "--max-diagnostics=1000"],
        },
    }
    statuses = []
    for language, tools in configs.items():
        filename = "main.py" if language == "python" else "app.js"
        for version in ("baseline", "static"):
            path = f"experiments/{language}/{version}/{filename}"
            for tool, command in tools.items():
                dest = OUT / language / version
                dest.mkdir(parents=True, exist_ok=True)
                report = dest / (tool + (".txt" if tool == "jshint" else ".json"))
                stderr = dest / (tool + ".stderr.txt")
                if report.exists() or stderr.exists():
                    raise FileExistsError(report)
                args = command + [path]
                result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=180)
                report.write_text(result.stdout, encoding="utf-8")
                stderr.write_text(result.stderr, encoding="utf-8")
                statuses.append({"language": language, "version": version, "tool": tool, "exit": result.returncode, "command": args})
                print(language, version, tool, "exit", result.returncode, "output bytes", len(result.stdout), flush=True)
    (OUT / "statuses.json").write_text(json.dumps(statuses, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if any(item["exit"] not in ((0, 1, 2) if item["tool"] == "jshint" else (0, 1)) for item in statuses if item["tool"] != "pylint") or any(item["exit"] & 33 for item in statuses if item["tool"] == "pylint"):
        raise SystemExit("At least one analyzer had an execution/configuration error")


if __name__ == "__main__":
    main()
