"""Pre-seal baseline on the development slice (FLORES-200 dev split): control arm only, plus the discriminating-power check.

Usage: <venv python> scripts/run_baseline_dev.py <run name>. Refuses to reuse an existing run directory.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import lid_eval as le  # noqa: E402

sys.path.insert(0, le.TOOLKIT)
from prt import integrity  # noqa: E402

CLEAN_ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C.UTF-8", "PYTHONHASHSEED": "0"}
COHORT_SIZES = (100, 250, 500, 997)


def spearman(a, b):
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


def main():
    run = sys.argv[1]
    run_dir = os.path.join(le.PKG, "results", "dev", run)
    os.makedirs(run_dir)
    progress = os.path.join(run_dir, "progress.jsonl")
    npz = os.path.join(run_dir, "predictions-dev-control.npz")
    integrity.append_progress(progress, {"step": "predict", "state": "start"})
    rec = integrity.run_with_receipt(
        [sys.executable, os.path.join(le.PKG, "scripts", "predict.py"), "--split", "dev", "--arms", "control", "--out", npz],
        os.path.join(run_dir, "receipt-predict.json.gz"), cwd=le.PKG, timeout=3600, env=CLEAN_ENV,
        inputs=(le.MODEL_PATH, le.APPENDIX_TSV))
    integrity.append_progress(progress, {"step": "predict", "state": "end", "returncode": rec["returncode"], "seconds": rec["seconds"]})
    if rec["returncode"] != 0:
        sys.exit(f"predict failed, see {run_dir}/receipt-predict.json.gz")

    d = np.load(npz, allow_pickle=False)
    codes = [str(c) for c in d["codes"]]
    true, pred, ids = d["true"].astype(np.int64), d["control"].astype(np.int64), d["ids"].astype(np.int64)
    c = len(codes)
    pc = le.per_class(true, pred, c)
    paper = le.read_appendix()
    paper_f1 = np.array([float(paper[x]["f1_ours"]) for x in codes])
    idx = {x: i for i, x in enumerate(codes)}
    dial = [idx[x] for x in le.ARABIC_DIALECTS]
    rest = [i for i in range(c) if i not in dial]
    yue = idx["yue_Hant"]
    yue_rows = true == yue
    chinese = {t: {p: int(np.sum((true == idx[t]) & (pred == idx[p]))) for p in ("zho_Hans", "zho_Hant", "yue_Hant")}
               for t in ("zho_Hans", "zho_Hant", "yue_Hant")}
    sets = {k: float(v) for k, v in le.macro_sets(true, pred, codes).items()}

    tables = le.id_tables(true, pred, ids, c)
    all_cls = np.arange(c)
    power = {}
    for n in COHORT_SIZES:
        w = le.bootstrap_weights(int(ids.max()) + 1, 1000, seed=7, n_draw=n)
        se = float(np.std(le.macro_f1_weighted(w, tables, all_cls), ddof=1))
        power[str(n)] = {"se_macro_f1_one_arm": se, "conservative_paired_half_width": 1.96 * 2 * se}

    ordering = {
        "f1_201_below_f1_193_both_readings": sets["f1_201"] < min(sets["f1_193_on_201_test"], sets["f1_193_dialect_tests_removed"]),
        "max_dialect_f1": float(pc["f1"][dial].max()),
        "mean_dialect_f1": float(pc["f1"][dial].mean()),
        "mean_other_f1": float(pc["f1"][rest].mean()),
        "yue_hant_f1": float(pc["f1"][yue]),
        "yue_hant_share_predicted_zho_hant": float(np.mean(pred[yue_rows] == idx["zho_Hant"])),
        "spearman_dev_f1_vs_paper_devtest_f1": spearman(pc["f1"], paper_f1),
        "mean_abs_diff_dev_f1_vs_paper_devtest_f1": float(np.mean(np.abs(pc["f1"] - paper_f1))),
    }
    result = {
        "split": "dev", "lines": int(len(true)), "classes": c, "sentence_ids": int(ids.max()) + 1,
        "predict_seconds": rec["seconds"], "macro": sets, "ordering": ordering, "chinese_confusion": chinese,
        "discriminating_power": power,
        "per_class": {x: {"f1": float(pc["f1"][i]), "fpr": float(pc["fpr"][i]), "recall": float(pc["recall"][i]),
                          "paper_devtest_f1": float(paper_f1[i])} for i, x in enumerate(codes)},
    }
    with integrity.open_new(os.path.join(run_dir, "metrics.json")) as f:
        json.dump(result, f, indent=1)
    integrity.append_progress(progress, {"step": "metrics", "state": "end"})
    print(json.dumps({k: result[k] for k in ("lines", "macro", "ordering", "chinese_confusion", "discriminating_power")}, indent=1))


if __name__ == "__main__":
    main()
