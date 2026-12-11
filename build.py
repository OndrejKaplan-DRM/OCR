"""Sestavení jedním příkazem: python build.py  →  dist/OCRboy/ (přenosná složka s modely) a dist/SHA256SUMS.

Sestavuje se pro systém, na kterém příkaz běží; verzi pro Windows vyrábí CI (.github/workflows/build.yml)."""
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    subprocess.check_call([sys.executable, os.path.join(ROOT, "packaging", "get_models.py")])
    subprocess.check_call([sys.executable, "-m", "PyInstaller", os.path.join(ROOT, "packaging", "ocrboy.spec"), "--noconfirm",
                           "--distpath", os.path.join(ROOT, "dist"), "--workpath", os.path.join(ROOT, "dist", "_work")])
    out = os.path.join(ROOT, "dist", "OCRboy")
    shutil.copytree(os.path.join(ROOT, "models"), os.path.join(out, "models"), dirs_exist_ok=True)
    sys.path.insert(0, os.path.join(ROOT, "src"))
    from ocrboy import tool                                   # nastroj.json pro sadu Boy\ (Otevřít v…)
    with open(os.path.join(out, "nastroj.json"), "w", encoding="utf-8") as f:
        json.dump(tool.describe(), f, ensure_ascii=False, indent=1)
    lines = []
    for folder, _dirs, files in os.walk(out):
        for name in sorted(files):
            path = os.path.join(folder, name)
            with open(path, "rb") as f:
                lines.append(f"{hashlib.sha256(f.read()).hexdigest()}  {os.path.relpath(path, out).replace(os.sep, '/')}")
    with open(os.path.join(ROOT, "dist", "SHA256SUMS"), "w", encoding="utf-8") as f:
        f.write("\n".join(sorted(lines, key=lambda s: s.split("  ", 1)[1])) + "\n")
    print(f"hotovo: {out} ({len(lines)} souborů), otisky v dist/SHA256SUMS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
