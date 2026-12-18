"""Shared schema, provenance and parity checks for an evidence snapshot."""
import csv
from collections import Counter
import hashlib
import io
import json
import re
from datetime import date
from urllib.parse import urlsplit

KEYWORDS = frozenset("""
    $schema title type additionalProperties required properties items minItems maxItems
    enum const pattern minimum minLength format contains allOf if then else
""".split())
TYPES = {
    "array": (list,), "object": (dict,), "string": (str,), "null": (type(None),),
    "number": (int, float), "integer": (int,), "boolean": (bool,),
}


class InvalidSnapshot(ValueError):
    """Report one precise failure without returning partially trusted data."""


def need(condition, message):
    if not condition:
        raise InvalidSnapshot(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, f"duplicate JSON key {key}")
        result[key] = value
    return result


def read_json(payload):
    def invalid_constant(value):
        raise InvalidSnapshot(f"non-JSON constant {value}")
    return json.loads(payload, object_pairs_hook=unique_object, parse_constant=invalid_constant)


def valid_url(value):
    try:
        url = urlsplit(value)
        return bool(url.scheme == "https" and url.hostname and
                    not url.username and not url.password and
                    url.port in (None, 443) and
                    not re.search(r"[\s\\\x00-\x1f\x7f]", value))
    except (ValueError, TypeError):
        return False


def matches_schema(value, schema):
    """Evaluate the Draft 2020-12 keywords used by the bundled schema only."""
    declared = schema.get("type", [])
    declared = [declared] if isinstance(declared, str) else declared
    if declared and not any(type(value) in TYPES[t] for t in declared):
        return False
    if "const" in schema and value != schema["const"]:
        return False
    if "enum" in schema and value not in schema["enum"]:
        return False
    if isinstance(value, dict):
        props = schema.get("properties", {})
        if set(schema.get("required", [])) - value.keys():
            return False
        if schema.get("additionalProperties") is False and value.keys() - props.keys():
            return False
        if not all(matches_schema(value[key], props[key]) for key in value.keys() & props.keys()):
            return False
    if isinstance(value, list):
        if not schema.get("minItems", 0) <= len(value) <= schema.get("maxItems", len(value)):
            return False
        if "items" in schema and not all(matches_schema(item, schema["items"]) for item in value):
            return False
        if "contains" in schema and not any(matches_schema(item, schema["contains"]) for item in value):
            return False
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            return False
        if "pattern" in schema and not re.search(schema["pattern"], value):
            return False
        if schema.get("format") == "date":
            try:
                if date.fromisoformat(value).isoformat() != value:
                    return False
            except ValueError:
                return False
    if type(value) in (int, float) and "minimum" in schema and value < schema["minimum"]:
        return False
    if "if" in schema:
        branch = "then" if matches_schema(value, schema["if"]) else "else"
        if not matches_schema(value, schema.get(branch, {})):
            return False
    return all(matches_schema(value, part) for part in schema.get("allOf", []))


def check_schema_vocabulary(schema):
    need(schema.keys() <= KEYWORDS, f"unsupported schema keywords {schema.keys() - KEYWORDS}")
    need(schema.get("format") in (None, "date"), "unsupported schema format")
    for child in schema.get("properties", {}).values():
        check_schema_vocabulary(child)
    for child in schema.get("allOf", []):
        check_schema_vocabulary(child)
    for key in ("items", "contains", "if", "then", "else"):
        if key in schema:
            check_schema_vocabulary(schema[key])


def indexed(rows, key):
    result = {row[key]: row for row in rows}
    need(len(result) == len(rows), f"duplicate {key}")
    return result


def csv_rows(payload):
    return list(csv.DictReader(io.StringIO(payload.decode("utf-8"), newline="")))


CLAIM_FIELDS = (
    "claim_id", "project_id", "phase_id", "comparison_group_id", "scope",
    "metric_basis", "evidence_stage", "number_operator", "value", "unit", "as_of",
    "event_time", "event_precision", "statement_en", "caveat_en", "reviewed_on",
)


def claim_rows(data, fields=CLAIM_FIELDS):
    for c in data["claims"]:
        project = data["projects"][c["project_id"]]
        yield {**{key: c[key] for key in fields},
               "country": project["country"], "project_name": project["label"],
               "primary_source_ids": ";".join(s["source_id"] for s in c["sources"] if s["role"] == "primary"),
               "all_source_ids": ";".join(s["source_id"] for s in c["sources"]),
               "related_research_urls": ";".join(data["research"][r["id"]]["url"] for r in c["research"]),
               "research_relationships": ";".join(r["relationship"] for r in c["research"])}


def matrix_rows(data):
    for c in data["claims"]:
        for evidence in c["sources"]:
            s = data["sources"][evidence["source_id"]]
            yield {"claim_id": c["claim_id"], "claim_statement_en": c["statement_en"],
                   "source_id": s["source_id"], "role": evidence["role"], "source_url": s["url"],
                   "locator": evidence["locator"], "supports": evidence["supports"],
                   "source_date_as_recorded": s["document_date"], "verified_on": s["verified_on"],
                   "rights_basis": s["rights_basis"], "source_asset_reuse": s["source_asset_reuse"],
                   "cannot_establish": c["caveat_en"]}


def normalize_csv(rows):
    return [{key: "" if value is None else str(value) for key, value in row.items()} for row in rows]


def check_records(data):
    claims, sources, projects, research = (data[key] for key in ("claims", "sources", "projects", "research"))
    unique = indexed(claims, "claim_id")
    fingerprints = {(c["project_id"], c["phase_id"], c["scope"], c["metric_basis"], c["as_of"],
                     c["event_time"], c["evidence_stage"], c["value"], c["unit"], c["number_operator"])
                    for c in claims}
    need(len(fingerprints) == len(claims) and
         len({c["statement_en"].casefold().strip() for c in claims}) == len(claims), "duplicate observation")
    for s in sources.values():
        need(s["source_asset_reuse"] == "link_only", f'{s["source_id"]}: source asset reuse')
        need(valid_url(s["url"]) and all(map(valid_url, s.get("policy_urls", []))), "invalid source URL")
    need(len({s["url"] for s in sources.values()}) == len(sources), "duplicate source URL")
    need(all(valid_url(r["url"]) for r in research.values()), "invalid research URL")
    for c in claims:
        cid = c["claim_id"]
        need(c["project_id"] in projects, f"{cid}: unknown project")
        need(c["reviewed_on"] >= c["as_of"], f"{cid}: date order")
        need(all(c[key].strip() for key in ("statement_en", "caveat_en")), f"{cid}: empty record text")
        need(len({s["source_id"] for s in c["sources"]}) == len(c["sources"]), f"{cid}: duplicate source")
        need(len({r["id"] for r in c["research"]}) == len(c["research"]), f"{cid}: duplicate research link")
        for s in c["sources"]:
            need(s["source_id"] in sources, f"{cid}: unknown source")
            need(s["locator"].strip() and s["supports"].strip(), f"{cid}: empty locator or scope")
        need(all(r["id"] in research for r in c["research"]), f"{cid}: unknown research")
        if c["event_precision"] == "day":
            date.fromisoformat(c["event_time"])
    manifest = data["manifest"]
    coverage = manifest["coverage"]
    need(coverage["countries"] == sorted({p["country"] for p in projects.values()}) and
         coverage["counts_by_project"] == Counter(c["project_id"] for c in claims) and
         coverage["claims"] == len(unique) and coverage["projects"] == len(projects) and
         coverage["source_documents"] == len(sources) and
         coverage["claim_source_links"] == sum(len(c["sources"]) for c in claims), "manifest coverage mismatch")


def parse_dataset(manifest, payload, fields=CLAIM_FIELDS):
    schema = read_json(payload["claims.schema.json"])
    need(schema["$schema"] == "https://json-schema.org/draft/2020-12/schema", "unsupported JSON Schema dialect")
    check_schema_vocabulary(schema)
    claims = read_json(payload["claims.json"])
    if not matches_schema(claims, schema):
        failing = [c.get("claim_id", "<unknown>") if isinstance(c, dict) else "<non-object>"
                   for c in claims if not matches_schema(c, schema["items"])] if isinstance(claims, list) else []
        raise InvalidSnapshot(f"claims.json violates JSON Schema ({', '.join(failing) or 'root'})")
    result = {"manifest": manifest, "claims": claims, "payload": payload,
              "projects": indexed(read_json(payload["project-registry.json"]), "id"),
              "sources": indexed(read_json(payload["source-registry.json"]), "source_id"),
              "research": indexed(read_json(payload["research-index.json"]), "id")}
    check_records(result)
    need(csv_rows(payload["claims.csv"]) == normalize_csv(claim_rows(result, fields)), "claims.csv differs from JSON")
    need(csv_rows(payload["claim-to-source.csv"]) == normalize_csv(matrix_rows(result)), "claim-to-source.csv differs from JSON")
    return result
