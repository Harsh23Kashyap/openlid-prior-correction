"""Predict one FLORES-200* split with the released OpenLID model and store per-line decisions (write-once)."""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import lid_eval as le  # noqa: E402

sys.path.insert(0, le.TOOLKIT)
from prt import integrity  # noqa: E402

PLACEBO_SEEDS = (0, 1, 2, 3, 4)
TOP_K_STORED = 20


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=sorted(le.SPLIT_SIZES), required=True)
    ap.add_argument("--arms", choices=("control", "all"), required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    import fasttext

    codes = le.class_codes()
    lines, true, ids = le.load_split(args.split, codes)
    model = fasttext.load_model(le.MODEL_PATH)
    if sorted(model.get_labels()) != sorted(f"__label__{c}" for c in codes):
        sys.exit("model label set differs from the 201 FLORES-200* classes")
    logp = le.predict_logp(model, lines, codes)
    out = {"codes": np.array(codes), "true": true.astype(np.uint8), "ids": ids.astype(np.int16),
           "control": le.decide(logp, np.zeros(len(codes))).astype(np.uint8)}
    if args.arms == "all":
        shift = le.training_log_prior(codes)
        out["corrected"] = le.decide(logp, shift).astype(np.uint8)
        out["corrected_half"] = le.decide(logp, 0.5 * shift).astype(np.uint8)
        for seed in PLACEBO_SEEDS:
            out[f"placebo_{seed}"] = le.decide(logp, np.random.default_rng(seed).permutation(shift)).astype(np.uint8)
        order = np.argsort(-logp, axis=1)
        out["top_idx"] = order[:, :TOP_K_STORED].astype(np.uint8)
        out["top_logp"] = np.take_along_axis(logp, order[:, :TOP_K_STORED], axis=1)
        out["corrected_rank"] = np.argmax(order == out["corrected"][:, None].astype(order.dtype), axis=1).astype(np.uint8)
    with integrity.open_new(args.out, "xb") as f:
        np.savez_compressed(f, **out)
    print(f"wrote {args.out}: {len(lines)} lines, {len(codes)} classes")


if __name__ == "__main__":
    main()
