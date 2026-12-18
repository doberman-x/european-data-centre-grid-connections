#!/usr/bin/env python3
"""Query and cite an explicit, checksummed snapshot without network access."""
import argparse
from datetime import date
import json
from hashlib import sha256
from pathlib import Path
import re
import sys
import unicodedata

from evidence_core import InvalidSnapshot, valid_url

PACKAGE = Path(__file__).resolve().parents[1]


def normalize(value):
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    text = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+", text))


def project_matches(data, query):
    needle = normalize(query)
    matches = []
    suggestions = []
    country_words = {"finland": "FI", "fi": "FI", "ireland": "IE", "ie": "IE"}
    words = needle.split()
    country = country_words.get(words[-1]) if words else None
    partial = " ".join(words[:-1]) if country else needle
    for p in data["projects"].values():
        names = {normalize(v) for v in (p["id"], p["label"], *p["aliases"])}
        if needle in names:
            matches.append(p)
        if partial and (not country or p["country"] == country) and any(
                n == partial or n.startswith(partial + " ") for n in names):
            suggestions.append(p)
    return matches, suggestions


def select_claims(data, project=None, country=None, phase=None, metric=None, as_of=None):
    if project:
        matches, suggestions = project_matches(data, project)
        if len(matches) != 1:
            candidates = matches or suggestions
            return {"status": "clarify" if candidates else "no_match",
                    "question": "Which project and phase do you mean?" if candidates else None,
                    "available": [{"project": p, "phases": list(dict.fromkeys(
                        c["phase_id"] for c in data["claims"] if c["project_id"] == p["id"]))}
                                  for p in candidates], "claims": []}
        project = matches[0]["id"]
    result = []
    for c in data["claims"]:
        p = data["projects"][c["project_id"]]
        if ((project and c["project_id"] != project) or (country and p["country"] != country) or
                (phase and c["phase_id"] != phase) or (metric and c["metric_basis"] != metric)):
            continue
        if as_of:
            primary = [s for s in c["sources"] if s["role"] == "primary"]
            if c["as_of"] > as_of or any(
                    (data["sources"][s["source_id"]]["document_date"] or c["as_of"]) > as_of for s in primary):
                continue
        result.append(c)
    return {"status": "ok" if result else "no_match", "claims": result}


def source_refs(data, claim, as_of=None):
    output = []
    for evidence in claim["sources"]:
        source = data["sources"][evidence["source_id"]]
        if as_of and (source["document_date"] or claim["as_of"]) > as_of:
            continue
        output.append({**evidence, **{key: source[key] for key in
                      ("publisher", "document_label", "document_date", "url", "verified_on")}})
    return output


def cite(data, claim, base=None):
    version = data["manifest"]["version"]
    path = f'releases/{version}/#{claim["claim_id"]}'
    release = data.get("citation", {})
    citation_base = release.get("canonical_base", base)
    return {**data.get("release_ref", {}), **release, "creator": "DOBERMAN X", "title": data["manifest"]["title"], "version": version,
            "cutoff": data["manifest"]["research_cutoff_date"], "claim_id": claim["claim_id"],
            "publication_status": data["manifest"]["status"], "version_path": path,
             "version_url": citation_base.rstrip("/") + "/" + path if citation_base else None,
            "manifest_sha256": sha256(data["payload"][data["manifest_filename"]]).hexdigest()}


def present(data, c, base=None, as_of=None):
    sources = source_refs(data, c, as_of)
    source_ids = {s["source_id"] for s in sources}
    return {**c, "project": data["projects"][c["project_id"]],
            "source_citations": sources,
            "research": [{**data["research"][r["id"]], "relationship": r["relationship"]}
                         for r in c["research"]] if not as_of else [],
            "sources": [s for s in c["sources"] if s["source_id"] in
                        source_ids],
            "dataset_citation": cite(data, c, base)}


def compare(left, right):
    mismatches = [field for field in ("unit", "metric_basis", "scope", "phase_id",
                                    "number_operator", "evidence_stage", "as_of") if left[field] != right[field]]
    if left["value"] is None or right["value"] is None:
        mismatches.append("missing_numeric_value")
    if left["comparison_group_id"] and left["comparison_group_id"] == right["comparison_group_id"] and left["phase_id"] != right["phase_id"]:
        mismatches.append("mutually_exclusive_options")
    return {"status": "incomparable" if mismatches else "compatible_basis", "differences": mismatches}


def run(load_snapshot):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=PACKAGE / "assets" / "snapshot")
    parser.add_argument("--base-url", help="Explicit HTTPS site root for a versioned citation")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("validate")
    query = commands.add_parser("query")
    query.add_argument("--project")
    query.add_argument("--country", type=str.upper, choices=("FI", "IE"))
    query.add_argument("--phase")
    query.add_argument("--metric")
    query.add_argument("--as-of", type=date.fromisoformat)
    commands.add_parser("cite").add_argument("claim_id")
    commands.add_parser("sources").add_argument("claim_id")
    pair = commands.add_parser("compare")
    pair.add_argument("claim_ids", nargs=2)
    args = parser.parse_args()
    if args.base_url and (not valid_url(args.base_url) or "?" in args.base_url or "#" in args.base_url):
        parser.error("--base-url must be an HTTPS root URL without a query or fragment")
    try:
        data = load_snapshot(args.snapshot)
        bound_base = data.get("citation", {}).get("canonical_base")
        if bound_base and args.base_url and args.base_url.rstrip("/") != bound_base:
            raise InvalidSnapshot("Base URL differs from the pinned release")
        version = data["manifest"]["version"]
        if args.command == "validate":
            output = {"status": "ok", "version": version, "coverage": data["manifest"]["coverage"]}
        elif args.command == "query":
            cutoff = args.as_of.isoformat() if args.as_of else None
            output = select_claims(data, args.project, args.country, args.phase, args.metric, cutoff)
            output["claims"] = [present(data, c, args.base_url, cutoff) for c in output["claims"]]
        else:
            ids = args.claim_ids if args.command == "compare" else [args.claim_id]
            lookup = {c["claim_id"]: c for c in data["claims"]}
            if any(cid not in lookup for cid in ids):
                output = {"status": "no_match", "missing_ids": [cid for cid in ids if cid not in lookup]}
            elif args.command == "compare":
                claims = [lookup[cid] for cid in ids]
                output = {**compare(*claims), "claims": [present(data, c, args.base_url) for c in claims]}
            else:
                claim = lookup[args.claim_id]
                output = {"status": "ok", "dataset_citation": cite(data, claim, args.base_url),
                          "primary_and_supporting": source_refs(data, claim)}
                if args.command == "cite":
                    output["editorial_context"] = present(data, claim)["research"]
        print(json.dumps({"version": version, **output}, ensure_ascii=False, indent=2))
    except (OSError, InvalidSnapshot, KeyError, ValueError) as error:
        print(f"Snapshot unavailable or invalid: {error}", file=sys.stderr)
        return 2
    return 0
