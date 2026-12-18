"""Generate or check deterministic source inventory without timestamps."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "REPOSITORY-MANIFEST.json"

def inventory():
    files = {}
    for p in sorted(ROOT.rglob("*")):
        relative = p.relative_to(ROOT)
        if p == OUT or any(part.startswith(".") or part == "__pycache__" for part in relative.parts):
            continue
        if p.is_symlink():
            raise ValueError("unexpected symlink")
        if p.is_file():
            raw = p.read_bytes()
            files[relative.as_posix()] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    return (json.dumps({"files": files}, indent=2, sort_keys=True) + "\n").encode()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = inventory()
    if args.check:
        if OUT.read_bytes() != content:
            raise SystemExit("manifest mismatch")
        print("Manifest verified")
    else:
        OUT.write_bytes(content)
