"""Compare the clean rerun (results/rerun/) with the first run (results/extension/) by the PROTOCOL.md rerun rule.

Same laptop, so the rule is exact: identical decisions, identical macro F1, identical bootstrap interval.
Imports nothing from src/ or scripts/.

Run: environment/.venv/bin/python -B validate/compare_rerun.py --started T --finished T [--out PATH]
"""
import argparse
import gzip
import hashlib
import json
import os

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIRST, RERUN = "results/extension", "results/rerun"
COMMAND = ("cd ../../toolkit && python3 -m prt heavy -- "
           f"{PKG}/environment/.venv/bin/python -B {PKG}/scripts/rerun_extension.py")


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def leaves(obj, prefix=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from leaves(v, f"{prefix}.{k}" if prefix else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from leaves(v, f"{prefix}[{i}]")
    else:
        yield prefix, obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--started", required=True)
    ap.add_argument("--finished", required=True)
    ap.add_argument("--out", default=os.path.join(PKG, "results", "rerun.json"))
    args = ap.parse_args()
    differences, compared = [], []

    with np.load(os.path.join(PKG, FIRST, "predictions-devtest.npz"), allow_pickle=False) as a, \
            np.load(os.path.join(PKG, RERUN, "predictions-devtest.npz"), allow_pickle=False) as b:
        if sorted(a.files) != sorted(b.files):
            differences.append({"field": "predictions-devtest.npz keys", "first": sorted(a.files), "rerun": sorted(b.files)})
        for key in sorted(set(a.files) & set(b.files)):
            compared.append(f"predictions-devtest.npz:{key}")
            x, y = a[key], b[key]
            if x.shape != y.shape or x.dtype != y.dtype or not np.array_equal(x, y):
                n_diff = int((x != y).sum()) if x.shape == y.shape else None
                differences.append({"field": f"predictions-devtest.npz:{key}", "shape": [list(x.shape), list(y.shape)],
                                    "elements_different": n_diff})

    m1 = dict(leaves(json.load(open(os.path.join(PKG, FIRST, "metrics.json")))))
    m2 = dict(leaves(json.load(open(os.path.join(PKG, RERUN, "metrics.json")))))
    for path in sorted(set(m1) | set(m2)):
        if m1.get(path) != m2.get(path):
            differences.append({"field": f"metrics.json:{path}", "first": m1.get(path), "rerun": m2.get(path)})
    compared.append(f"metrics.json: all {len(m1)} leaves (primary, mechanism, secondary, fidelity, per_class)")

    r1 = json.load(gzip.open(os.path.join(PKG, FIRST, "receipt-predict.json.gz")))
    r2 = json.load(gzip.open(os.path.join(PKG, RERUN, "receipt-predict.json.gz")))
    h1 = {os.path.basename(p): h for p, h in r1["input_sha256"].items()}
    h2 = {os.path.basename(p): h for p, h in r2["input_sha256"].items()}
    for field, x, y in (("receipt.input_sha256", h1, h2), ("receipt.returncode", r1["returncode"], r2["returncode"])):
        compared.append(field)
        if x != y:
            differences.append({"field": field, "first": x, "rerun": y})

    record = {
        "label": "clean rerun",
        "environment": ("same locked environment (environment/.venv, CPython 3.11.15, fasttext-wheel 0.9.2, numpy 1.26.4; "
                        "no new build); python -B, PYTHONDONTWRITEBYTECODE=1 and an empty PYTHONPYCACHEPREFIX, so no "
                        "bytecode read or written; prediction subprocess env PATH=/usr/bin:/bin, LC_ALL=C.UTF-8, PYTHONHASHSEED=0; "
                        "no network; model and FLORES-200 read from the shared cache with hashes checked"),
        "commands": [COMMAND],
        "started": args.started,
        "finished": args.finished,
        "output_dir": RERUN,
        "rerun_files_sha256": {f"{RERUN}/{n}": sha256(os.path.join(PKG, RERUN, n))
                               for n in ("predictions-devtest.npz", "metrics.json", "receipt-predict.json.gz")},
        "compared": compared,
        "excluded_fields": ["receipt.seconds", "receipt.cmd (output path and -B flag differ)", "receipt.stdout (output path)",
                            "receipt.stderr", "progress.jsonl (timings)", "npz and receipt file bytes (compressed containers; contents compared instead)"],
        "tolerances": {"decisions, top-20 indices, top-20 log-probabilities": "exact",
                       "metrics.json numbers, including bootstrap intervals": "exact (PROTOCOL.md, Rerun tolerance: same laptop)"},
        "matched": not differences,
        "differences": differences,
    }
    with open(args.out, "x", encoding="utf-8") as f:
        json.dump(record, f, indent=1)
    print(f"matched {record['matched']}: {len(differences)} differences over {len(compared)} compared fields -> {args.out}")


if __name__ == "__main__":
    main()
