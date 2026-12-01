"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import project_data as pd  # noqa: E402

PKG = pd.PKG
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")


def main():
    data = json.load(open(DIST, encoding="utf-8"))
    problems = []
    body = json.dumps({k: v for k, v in data.items() if k != "data_sha256"}, sort_keys=True)
    if hashlib.sha256(body.encode()).hexdigest() != data.get("data_sha256"):
        problems.append("data_sha256 does not match the body")
    claims = {c["id"]: c for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif src["text"] != c["text"] or src["display_values"] != c["display_values"]:
            problems.append(f"claim {c['id']} differs from claims.json")
    if len(data["claims"]) != len(claims):
        problems.append("data.json does not carry every claim")

    metrics = json.load(open(os.path.join(PKG, pd.METRICS)))
    prim, sec = metrics["primary"], metrics["secondary"]
    placebo = [v["delta_macro_f1_201"] for v in sec["placebo"].values()]
    expect = {
        "full": (prim["delta_macro_f1_201"], prim["ci95"][0], prim["ci95"][1]),
        "half": (sec["half_correction"]["delta_macro_f1_201"], sec["half_correction"]["ci95"][0], sec["half_correction"]["ci95"][1]),
        "placebo": (None, min(placebo), max(placebo)),
    }
    for row in data["chart"]["rows"]:
        want = expect[row["key"]]
        got = (row["delta"]["value"] if row["delta"] else None, row["low"]["value"], row["high"]["value"])
        if got != want:
            problems.append(f"chart row {row['key']} differs from metrics.json: {got} != {want}")
        for part in ("delta", "low", "high"):
            p = row[part]
            if p and p["text"].lstrip("+") not in claims[p["claim"]]["display_values"]:
                problems.append(f"chart {row['key']} {part} text {p['text']} is not a display value of {p['claim']}")
    if data["chart"]["tie_margin"]["value"] != 0.005:
        problems.append("tie margin differs from the protocol")

    arrays = pd.load_predictions(os.path.join(PKG, pd.NPZ))
    codes = arrays["codes"]
    appendix = pd.read_appendix(os.path.join(PKG, pd.APPENDIX))
    tar_path = os.path.join(pd.TOOLKIT_ROOT, json.load(open(os.path.join(PKG, "environment", "inputs.json")))["flores200"]["cache_path"])
    sentences = pd.flores_sentences(tar_path, sorted({c["gold"] for c in data["cases"]}))
    for case in data["cases"]:
        row = codes.index(case["gold"]) * pd.SPLIT_LINES + case["line_id"]
        vals = pd.row_values(arrays, row)
        if codes[vals["true"]] != case["gold"] or vals["id"] != case["line_id"]:
            problems.append(f"case {case['key']}: row does not match")
            continue
        stored = {"none": codes[vals["control"]], "half": codes[vals["corrected_half"]], "full": codes[vals["corrected"]]}
        if stored != case["decisions"]:
            problems.append(f"case {case['key']}: decisions differ from the npz")
        if [codes[i] for i in vals["top_idx"]] != [c["code"] for c in case["candidates"]]:
            problems.append(f"case {case['key']}: candidate order differs")
        if vals["top_logp"] != [c["logp"] for c in case["candidates"]]:
            problems.append(f"case {case['key']}: log-probabilities differ")
        for c in case["candidates"]:
            n = int(appendix[c["code"]]["train_lines"])
            if c["train_lines"] != n or c["shift"] != pd.PRIOR_EXPONENT * math.log(n) or c["name"] != appendix[c["code"]]["language"]:
                problems.append(f"case {case['key']}: {c['code']} prior fields differ from Appendix B")
        for strength, name in ((0.0, "none"), (0.5, "half"), (1.0, "full")):
            if pd.decide(case["candidates"], strength) != stored[name]:
                problems.append(f"case {case['key']}: {name} decision not reproduced")
        if sentences[case["gold"]][case["line_id"]] != case["sentence"]:
            problems.append(f"case {case['key']}: sentence differs from FLORES-200 devtest")
    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS", f"({len(data['cases'])} cases, {len(data['chart']['rows'])} chart rows, {len(data['claims'])} claims)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
