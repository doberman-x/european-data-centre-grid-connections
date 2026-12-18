"""Integrity checks for the versioned public evidence format."""
from datetime import date
import ipaddress
from pathlib import Path
import re
from urllib.parse import urlsplit

from evidence_core import CLAIM_FIELDS, need, parse_dataset, read_json, sha, valid_url

FILES = frozenset({
    "claims.json", "claims.csv", "claims.schema.json", "claim-to-source.csv",
    "project-registry.json", "source-registry.json", "research-index.json",
})
VERSION_FILES = FILES | {"manifest.json", "SHA256SUMS"}
VERSION = r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)"
HEX = r"[a-f0-9]{64}"
SCHEMA_VERSION = "1.0.0"
PUBLIC_STATUS = "approved_public_release"
MANIFEST_FIELDS = {"status", "version", "schema_version", "dataset_id", "title", "edition_date",
                   "research_cutoff_date", "canonical_base", "coverage", "files"}


def version_ok(value):
    return isinstance(value, str) and re.fullmatch(VERSION, value)


def digest_ok(value):
    return isinstance(value, str) and re.fullmatch(HEX, value)


def public_base(url):
    if not valid_url(url):
        return False
    p = urlsplit(url)
    host = p.hostname
    try:
        ipaddress.ip_address(host)
        return False
    except ValueError:
        pass
    return (not p.query and not p.fragment and not p.netloc.endswith(":443")
            and re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", host)
            and not host.endswith((".test", ".example", ".invalid", ".localhost", ".local",
                                   "example.com", "example.net", "example.org", "dobermanx.com"))
            and re.fullmatch(r"(?:/[A-Za-z0-9][A-Za-z0-9._-]*)*", p.path)
            and url == ("https://" + host + p.path))


def normalized_date(value):
    return isinstance(value, str) and date.fromisoformat(value).isoformat() == value


def file_bytes(directory, name):
    path = directory / name
    need(path.is_file() and not path.is_symlink(), f"{name}: expected regular file")
    return path.read_bytes()


def checksums(payload):
    return "".join(f"{sha(blob)}  {name}\n" for name, blob in sorted(payload.items())).encode()


def read_manifest(directory, pin, archived=False):
    directory = Path(directory)
    expected = VERSION_FILES | ({"index.html"} if archived else set())
    need(directory.is_dir() and not directory.is_symlink() and
         {p.name for p in directory.iterdir()} == expected, "snapshot file allowlist mismatch")
    raw = file_bytes(directory, "manifest.json")
    need(digest_ok(pin) and sha(raw) == pin, "manifest.json SHA-256 mismatch")
    manifest = read_json(raw)
    return read_json(raw), raw


def verify_payload(directory, manifest, raw):
    need(normalized_date(manifest["edition_date"]) and normalized_date(manifest["research_cutoff_date"]) and
         manifest["research_cutoff_date"] <= manifest["edition_date"], "invalid release dates")
    need(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)+", manifest["dataset_id"]) and manifest["title"].strip(),
         "missing dataset identity")
    need(manifest["files"].keys() == FILES, "unexpected manifest file set")
    payload = {name: file_bytes(directory, name) for name in sorted(FILES)}
    need(all(manifest["files"][name] == {"sha256": sha(blob), "bytes": len(blob)}
             for name, blob in payload.items()), "snapshot file integrity mismatch")
    payload["manifest.json"] = raw
    sums = file_bytes(directory, "SHA256SUMS")
    need(sums == checksums(payload), "snapshot SHA256SUMS mismatch")
    result = parse_dataset(manifest, payload)
    need(all(row.keys() == set(CLAIM_FIELDS) | {"sources", "research"} for row in result["claims"]),
         "unexpected published claim fields")
    need(all(row.keys() == {"id", "label", "country", "aliases"} for row in result["projects"].values()),
         "unexpected published project fields")
    need(all(row.keys() == {"id", "title", "url"} for row in result["research"].values()),
         "unexpected published research fields")
    source_fields = {"source_id", "publisher", "document_label", "source_type", "url", "document_date",
                     "verified_on", "source_notes", "rights_basis", "source_asset_reuse", "source_open_licence", "policy_urls"}
    need(all(row.keys() <= source_fields for row in result["sources"].values()),
         "unexpected published source fields")
    result["payload"]["SHA256SUMS"] = sums
    result["manifest_filename"] = "manifest.json"
    return result


def load_version(directory, pin, archived=False):
    directory = Path(directory)
    manifest, raw = read_manifest(directory, pin, archived)
    need(manifest.keys() == MANIFEST_FIELDS | {"license"} and
         manifest["schema_version"] == SCHEMA_VERSION and manifest["status"] == PUBLIC_STATUS and
         version_ok(manifest["version"]) and public_base(manifest["canonical_base"]),
         "release metadata does not match the public profile")
    need(valid_url(manifest["license"]), "data license reference is missing")
    result = verify_payload(directory, manifest, raw)
    result["citation"] = {"edition_date": manifest["edition_date"],
                          "canonical_base": manifest["canonical_base"], "test": False}
    return result
