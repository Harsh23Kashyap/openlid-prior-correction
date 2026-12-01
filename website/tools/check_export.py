"""Check one exported line record against the site's data.json and claims.json. Exit 0 only if every check holds.

Usage: python3 website/tools/check_export.py <export.json> [data.json]
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
STRENGTHS = {"none": 0.0, "half": 0.5, "full": 1.0}


def decide(cands, strength):
    return max(cands, key=lambda c: c["logp"] - strength * c["shift"])["code"]


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    export = json.load(open(sys.argv[1], encoding="utf-8"))
    data_path = sys.argv[2] if len(sys.argv) > 2 else next(
        (p for p in (os.path.join(PKG, "website", "dist", "data.json"), os.path.join(PKG, "website", "public", "data.json")) if os.path.exists(p)), None)
    if not data_path:
        sys.exit("FAIL no data.json found next to the site")
    data = json.load(open(data_path, encoding="utf-8"))
    claims = {c["id"] for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    problems = []

    body = json.dumps({k: v for k, v in data.items() if k != "data_sha256"}, sort_keys=True)
    if hashlib.sha256(body.encode()).hexdigest() != data["data_sha256"]:
        problems.append("data.json body does not match its own data_sha256")
    for key in ("schema", "package_version", "data_sha256", "claim_ids", "exported_at", "case", "strength", "decisions", "candidates"):
        if key not in export:
            problems.append(f"export lacks {key}")
    if problems:
        return finish(problems)
    if export["schema"] != 1:
        problems.append("schema is not 1")
    if export["package_version"] != data["package_version"]:
        problems.append("package_version differs from data.json")
    if export["data_sha256"] != data["data_sha256"]:
        problems.append("data_sha256 differs from data.json")
    missing = [c for c in export["claim_ids"] if c not in claims]
    if missing or not export["claim_ids"]:
        problems.append(f"claim ids not in claims.json: {missing}")
    case = next((c for c in data["cases"] if c["key"] == export["case"].get("key")), None)
    if not case:
        return finish(problems + [f"case {export['case'].get('key')} is not in data.json"])
    for field in ("gold", "line_id", "sentence"):
        if export["case"].get(field) != case[field]:
            problems.append(f"case {field} differs from data.json")
    if export["candidates"] != case["candidates"]:
        problems.append("candidates differ from data.json")
    if export["decisions"] != case["decisions"]:
        problems.append("decisions differ from data.json")
    if export["strength"] not in STRENGTHS:
        problems.append(f"strength {export['strength']} is not one of {sorted(STRENGTHS)}")
    for name, s in STRENGTHS.items():
        if decide(export["candidates"], s) != export["decisions"].get(name):
            problems.append(f"{name} decision is not the argmax of logp minus {s} times the shift")
    if sorted(export["claim_ids"]) != sorted(case["claim_ids"]):
        problems.append("claim ids differ from the case's claim ids")
    return finish(problems)


def finish(problems):
    for p in problems:
        print("FAIL", p)
    print("export check", "FAIL" if problems else "PASS")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
