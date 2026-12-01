"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed."""
import ast
import csv
import hashlib
import json
import math
import os
import struct
import tarfile
import zipfile

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
TOOLKIT_ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
NPZ = "results/extension/predictions-devtest.npz"
APPENDIX = "data/paper_appendix_b.tsv"
METRICS = "results/extension/metrics.json"
PRIOR_EXPONENT = 0.3
SPLIT_LINES = 1012
# ISO 639-3 codes that BCP 47 writes with a two-letter subtag.
BCP47 = {"afr": "af"}

# The saved lines: picked from the stored decisions so each one shows a different outcome, all free of digits.
CASES = [
    ("yue_Hant", 511, "yue-fixed", "Yue Chinese read as Traditional Chinese, fixed by the correction", ["C1", "C3", "C9"]),
    ("yue_Hant", 1, "yue-kept", "Yue Chinese read as Traditional Chinese under both rules", ["C1", "C3", "C9"]),
    ("acm_Arab", 916, "dialect-fixed", "Mesopotamian Arabic read as Modern Standard Arabic, fixed by the correction", ["C1", "C3", "C9"]),
    ("arb_Arab", 2, "arb-lost", "Modern Standard Arabic, right before the correction and wrong after it", ["C1", "C3", "C11"]),
    ("ast_Latn", 239, "other-fixed", "Asturian read as Spanish, fixed by the correction", ["C1", "C3", "C10"]),
    ("afr_Latn", 855, "other-lost", "Afrikaans, right before the correction and wrong after it", ["C1", "C3", "C10"]),
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_npy(zf, name):
    """Parse one .npy member without numpy: returns (dtype string, shape, raw bytes of the data)."""
    raw = zf.read(name + ".npy")
    assert raw[:6] == b"\x93NUMPY", f"{name}: not an npy file"
    major = raw[6]
    if major == 1:
        hlen, start = struct.unpack("<H", raw[8:10])[0], 10
    else:
        hlen, start = struct.unpack("<I", raw[8:12])[0], 12
    header = ast.literal_eval(raw[start:start + hlen].decode("latin1"))
    assert not header["fortran_order"], f"{name}: Fortran order"
    return header["descr"], tuple(header["shape"]), raw[start + hlen:]


def load_predictions(path):
    with zipfile.ZipFile(path) as zf:
        descr, shape, data = read_npy(zf, "codes")
        width = int(descr[2:])
        codes = [data[i * 4 * width:(i + 1) * 4 * width].decode("utf-32-le").rstrip("\x00") for i in range(shape[0])]
        arrays = {"codes": codes}
        for name in ("true", "control", "corrected", "corrected_half", "top_idx"):
            descr, shape, data = read_npy(zf, name)
            assert descr in ("|u1", "<u1"), f"{name}: {descr}"
            arrays[name] = (data, shape)
        descr, shape, data = read_npy(zf, "ids")
        assert descr == "<i2"
        arrays["ids"] = (data, shape)
        descr, shape, data = read_npy(zf, "top_logp")
        assert descr == "<f4"
        arrays["top_logp"] = (data, shape)
    return arrays


def row_values(arrays, row):
    k = arrays["top_idx"][1][1]
    top_idx = list(arrays["top_idx"][0][row * k:(row + 1) * k])
    top_logp = list(struct.unpack(f"<{k}f", arrays["top_logp"][0][row * k * 4:(row + 1) * k * 4]))
    line_id = struct.unpack("<h", arrays["ids"][0][row * 2:row * 2 + 2])[0]
    return {
        "true": arrays["true"][0][row], "control": arrays["control"][0][row], "corrected": arrays["corrected"][0][row],
        "corrected_half": arrays["corrected_half"][0][row], "id": line_id, "top_idx": top_idx, "top_logp": top_logp,
    }


def read_appendix(path):
    with open(path, encoding="utf-8") as f:
        return {r["code"]: r for r in csv.DictReader(f, delimiter="\t")}


def flores_sentences(tar_path, codes):
    """Read devtest lines straight from the hash-checked FLORES-200 tarball."""
    want = {f"flores200_dataset/devtest/{c}.devtest": c for c in codes}
    out = {}
    with tarfile.open(tar_path, "r:gz") as tf:
        for member in tf:
            name = member.name[2:] if member.name.startswith("./") else member.name
            if name in want:
                text = tf.extractfile(member).read().decode("utf-8")
                out[want[name]] = text.rstrip("\n").split("\n")
    assert set(out) == set(codes), f"missing devtest files: {set(codes) - set(out)}"
    return out


def decide(cands, strength):
    return max(cands, key=lambda c: c["logp"] - strength * c["shift"])["code"]


def fmt_delta(x, digits=5):
    return f"{x:+.{digits}f}" if x > 0 else f"{x:.{digits}f}"


def main():
    validations = [f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")]
    assert validations, "no validation results"
    for name in validations:
        rec = json.load(open(os.path.join(PKG, "results", name)))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            assert sha256(os.path.join(PKG, rel)) == digest, f"{rel} changed after {name}"
        assert NPZ in rec["inputs"] and APPENDIX in rec["inputs"] and METRICS in rec["inputs"], f"{name} does not cover the projected files"
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    shown = {c["id"]: set(c["display_values"]) for c in claims}

    inputs = json.load(open(os.path.join(PKG, "environment", "inputs.json")))["flores200"]
    tar_path = os.path.join(TOOLKIT_ROOT, inputs["cache_path"])
    assert sha256(tar_path) == inputs["sha256"], "FLORES-200 tarball hash differs from environment/inputs.json"

    metrics = json.load(open(os.path.join(PKG, METRICS)))
    prim, sec = metrics["primary"], metrics["secondary"]
    placebo = [v["delta_macro_f1_201"] for v in sec["placebo"].values()]

    def point(value, claim, digits=5):
        text = f"{abs(value):.{digits}f}"
        assert text in shown[claim] or f"-{text}" in shown[claim], f"{text} is not a display value of {claim}"
        return {"value": value, "text": fmt_delta(value, digits), "claim": claim}

    chart = {
        "tie_margin": point(0.005, "C3", 3),
        "rows": [
            {"key": "full", "label": "Full correction", "delta": point(prim["delta_macro_f1_201"], "C2"),
             "low": point(prim["ci95"][0], "C2"), "high": point(prim["ci95"][1], "C2")},
            {"key": "half", "label": "Half strength", "delta": point(sec["half_correction"]["delta_macro_f1_201"], "C7"),
             "low": point(sec["half_correction"]["ci95"][0], "C7"), "high": point(sec["half_correction"]["ci95"][1], "C7")},
            {"key": "placebo", "label": "Permuted priors, range of 5", "delta": None,
             "low": point(min(placebo), "C6"), "high": point(max(placebo), "C6")},
        ],
    }

    arrays = load_predictions(os.path.join(PKG, NPZ))
    codes = arrays["codes"]
    appendix = read_appendix(os.path.join(PKG, APPENDIX))
    assert codes == list(appendix), "class order differs from Appendix B"
    sentences = flores_sentences(tar_path, sorted({c[0] for c in CASES}))
    cases = []
    for code, line_id, key, title, claim_ids in CASES:
        row = codes.index(code) * SPLIT_LINES + line_id
        vals = row_values(arrays, row)
        assert codes[vals["true"]] == code and vals["id"] == line_id, f"row {row} is not {code} line {line_id}"
        cands = []
        for ci, lp in zip(vals["top_idx"], vals["top_logp"]):
            c = codes[ci]
            n = float(appendix[c]["train_lines"])
            cands.append({"code": c, "name": appendix[c]["language"], "logp": lp, "train_lines": int(n), "shift": PRIOR_EXPONENT * math.log(n)})
        decisions = {"none": codes[vals["control"]], "half": codes[vals["corrected_half"]], "full": codes[vals["corrected"]]}
        for strength, name in ((0.0, "none"), (0.5, "half"), (1.0, "full")):
            assert decide(cands, strength) == decisions[name], f"{key}: stored {name} decision not reproduced from the top 20"
        sentence = sentences[code][line_id]
        assert not any(ch.isdigit() for ch in sentence), f"{key}: sentence has digits"
        script = code.split("_")[1]
        cases.append({
            "key": key, "title": title, "gold": code, "gold_name": appendix[code]["language"], "line_id": line_id,
            "sentence": sentence, "lang": f"{BCP47.get(code.split('_')[0], code.split('_')[0])}-{script}", "dir": "rtl" if script == "Arab" else "ltr",
            "decisions": decisions, "candidates": cands, "claim_ids": claim_ids,
        })

    data = {
        "schema": 1, "package_version": "1.0.0",
        "claims": [{k: c[k] for k in ("id", "text", "display_values")} for c in claims],
        "prior_exponent": PRIOR_EXPONENT, "split": "FLORES-200 devtest", "chart": chart, "cases": cases,
        "sources": {"npz_sha256": sha256(os.path.join(PKG, NPZ)), "metrics_sha256": sha256(os.path.join(PKG, METRICS)),
                    "appendix_sha256": sha256(os.path.join(PKG, APPENDIX)), "flores_tar_sha256": inputs["sha256"]},
    }
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    print("wrote", os.path.relpath(OUT, PKG), len(cases), "cases")


if __name__ == "__main__":
    main()
