#!/usr/bin/env python3
"""Read the pinned local research candidate offline."""
from pathlib import Path
import sys
from evidence_core import need
from grid_core import run
from public_snapshot import MANIFEST_FIELDS, SCHEMA_VERSION, read_manifest, verify_payload

ROOT = Path(__file__).resolve().parents[1]
PIN = "a98ac2c74c32d37de818153b86be05936fbf8350e4a9a9b057ec14155a816bfe"

def load(path):
    manifest, raw = read_manifest(path, PIN)
    need(manifest.keys() == MANIFEST_FIELDS and manifest["status"] == "local_review_candidate"
         and manifest["schema_version"] == SCHEMA_VERSION and manifest["canonical_base"] is None,
         "unexpected local candidate metadata")
    data = verify_payload(Path(path), manifest, raw)
    data["citation"] = {"edition_date": manifest["edition_date"], "canonical_base": None, "test": True}
    return data

if __name__ == "__main__":
    if "--snapshot" not in sys.argv:
        sys.argv[1:1] = ["--snapshot", str(ROOT / "data")]
    sys.exit(run(load))
