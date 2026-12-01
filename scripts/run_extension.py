"""Sealed extension run on FLORES-200* devtest: control, prior-corrected and placebo decisions, then the PROTOCOL.md analysis.

Usage: <venv python> scripts/run_extension.py
Refuses to start unless results/freeze.json matches every sealed file and results/extension/ does not exist yet.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import lid_eval as le  # noqa: E402

sys.path.insert(0, le.TOOLKIT)
from prt import integrity  # noqa: E402

OUT_REL = os.path.join("results", "extension")
N_BOOT = 2000
SEED = 20261201
CLEAN_ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C.UTF-8", "PYTHONHASHSEED": "0"}
TABLE1 = {"f1_201": 0.927, "fpr_201": 0.033}


def preflight(pkg):
    if not os.path.exists(os.path.join(pkg, "results", "freeze.json")):
        return ["no seal: results/freeze.json is missing"]
    problems = integrity.check_seal(pkg)
    if os.path.exists(os.path.join(pkg, OUT_REL)):
        problems.append(f"{OUT_REL} exists; results are never overwritten (write AMENDMENT-<n>.md and a new run directory)")
    return problems


def interval(boot_delta):
    lo, hi = np.percentile(boot_delta, [2.5, 97.5])
    return float(lo), float(hi)


def analyse(d):
    codes = [str(c) for c in d["codes"]]
    c = len(codes)
    true, ids = d["true"].astype(np.int64), d["ids"].astype(np.int64)
    arms = ["control", "corrected", "corrected_half"] + sorted(k for k in d.files if k.startswith("placebo_"))
    pred = {a: d[a].astype(np.int64) for a in arms}
    cls = np.arange(c)
    weights = le.bootstrap_weights(int(ids.max()) + 1, N_BOOT, SEED)
    boot = {a: le.macro_f1_weighted(weights, le.id_tables(true, pred[a], ids, c), cls) for a in arms}
    sets = {a: {k: float(v) for k, v in le.macro_sets(true, pred[a], codes).items()} for a in arms}
    pcs = {a: le.per_class(true, pred[a], c) for a in arms}

    delta = sets["corrected"]["f1_201"] - sets["control"]["f1_201"]
    lo, hi = interval(boot["corrected"] - boot["control"])
    ok_c, ok_t = pred["control"] == true, pred["corrected"] == true
    discordant = int(np.sum(ok_c != ok_t))
    primary = {"delta_macro_f1_201": delta, "ci95": [lo, hi], "discordant_lines": discordant,
               "control_only_correct": int(np.sum(ok_c & ~ok_t)), "corrected_only_correct": int(np.sum(ok_t & ~ok_c)),
               "outcome": le.outcome(delta, lo, hi, discordant)}

    idx = {x: i for i, x in enumerate(codes)}
    low = [idx[x] for x in le.CONFUSION_LOW]
    high = [idx[x] for x in le.CONFUSION_HIGH]
    other = [i for i in range(c) if i not in low and i not in high]
    mechanism = {
        "mean_recall_low_count_confusion_classes": {a: float(pcs[a]["recall"][low].mean()) for a in ("control", "corrected")},
        "false_positives_into_arb_Arab_and_zho_Hant": {a: int(pcs[a]["fp"][high].sum()) for a in ("control", "corrected")},
        "mean_f1_other_192_classes": {a: float(pcs[a]["f1"][other].mean()) for a in ("control", "corrected")},
    }
    secondary = {
        "half_correction": {"delta_macro_f1_201": sets["corrected_half"]["f1_201"] - sets["control"]["f1_201"],
                            "ci95": list(interval(boot["corrected_half"] - boot["control"]))},
        "placebo": {a: {"delta_macro_f1_201": sets[a]["f1_201"] - sets["control"]["f1_201"],
                        "ci95": list(interval(boot[a] - boot["control"]))} for a in arms if a.startswith("placebo_")},
        "macro_sets": sets,
        "corrected_label_rank_in_control_order": {
            "max": int(d["corrected_rank"].max()), "lines_at_rank_19_or_deeper": int(np.sum(d["corrected_rank"] >= 19))},
    }
    paper = le.read_appendix()
    paper_f1 = np.array([float(paper[x]["f1_ours"]) for x in codes])
    fidelity = {
        "control_f1_201": sets["control"]["f1_201"], "control_fpr_201": sets["control"]["fpr_201"],
        "abs_diff_vs_table1": {k: abs(sets["control"][k] - v) for k, v in TABLE1.items()},
        "mean_abs_per_class_f1_diff_vs_appendix_b": float(np.mean(np.abs(pcs["control"]["f1"] - paper_f1))),
    }
    fidelity["within_tolerance"] = (max(fidelity["abs_diff_vs_table1"].values()) <= 0.002
                                    and fidelity["mean_abs_per_class_f1_diff_vs_appendix_b"] <= 0.005)
    per_class = {x: {a: {"f1": float(pcs[a]["f1"][i]), "recall": float(pcs[a]["recall"][i]), "fpr": float(pcs[a]["fpr"][i])}
                     for a in ("control", "corrected")} for i, x in enumerate(codes)}
    return {"lines": int(len(true)), "classes": c, "sentence_ids": int(ids.max()) + 1, "n_boot": N_BOOT, "seed": SEED,
            "primary": primary, "mechanism": mechanism, "secondary": secondary, "fidelity": fidelity, "per_class": per_class}


def main():
    problems = preflight(le.PKG)
    if problems:
        sys.exit("refusing to start:\n" + "\n".join(problems))
    with open(le.INPUTS_JSON) as f:
        want = json.load(f)["model"]["sha256"]
    if integrity.sha256_file(le.MODEL_PATH) != want:
        sys.exit("model.bin sha256 differs from environment/inputs.json")
    out_dir = os.path.join(le.PKG, OUT_REL)
    os.makedirs(out_dir)
    progress = os.path.join(out_dir, "progress.jsonl")
    npz = os.path.join(out_dir, "predictions-devtest.npz")
    integrity.append_progress(progress, {"step": "predict", "state": "start"})
    rec = integrity.run_with_receipt(
        [sys.executable, os.path.join(le.PKG, "scripts", "predict.py"), "--split", "devtest", "--arms", "all", "--out", npz],
        os.path.join(out_dir, "receipt-predict.json.gz"), cwd=le.PKG, timeout=3600, env=CLEAN_ENV,
        inputs=(le.MODEL_PATH, le.APPENDIX_TSV))
    integrity.append_progress(progress, {"step": "predict", "state": "end", "returncode": rec["returncode"], "seconds": rec["seconds"]})
    record = {"ran": True, "exit_code": rec["returncode"], "outputs": [], "failure_kept": rec["returncode"] != 0}
    if rec["returncode"] == 0:
        result = analyse(np.load(npz, allow_pickle=False))
        with integrity.open_new(os.path.join(out_dir, "metrics.json")) as f:
            json.dump(result, f, indent=1)
        integrity.append_progress(progress, {"step": "analysis", "state": "end", "outcome": result["primary"]["outcome"]})
        record["outputs"] = [os.path.join(OUT_REL, n) for n in ("predictions-devtest.npz", "metrics.json", "receipt-predict.json.gz")]
        print(json.dumps({k: result[k] for k in ("primary", "mechanism", "fidelity")}, indent=1))
    else:
        record["outputs"] = [os.path.join(OUT_REL, "receipt-predict.json.gz")]
    with integrity.open_new(os.path.join(le.PKG, "results", "extension-run.json")) as f:
        json.dump(record, f, indent=1)
    sys.exit(0 if rec["returncode"] == 0 else 1)


if __name__ == "__main__":
    main()
