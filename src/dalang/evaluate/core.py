"""Evaluasi DALANG: metrik per set, per panjang teks, per gangguan, dengan CI bootstrap.

Pemakaian:
    python -m dalang.evaluate.core \
        tests/fixtures/predictions_fixture.csv \
        tests/fixtures/annotations_fixture.csv outputs/reports/
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.metrics import accuracy_score, cohen_kappa_score, confusion_matrix, f1_score, roc_auc_score

STAGE1 = ["human", "classic_bot", "llm"]
TRAIN_MODELS = ["claude", "chatgpt", "gemini", "grok", "deepseek", "open_weight"]
BINS = ["1-10", "11-20", "21-40", ">40"]
N_BOOT = 1000
SEED = 0


# ------------------------------------------------------------------ metrik dasar
def macro_f1(y_true, y_pred, labels) -> float:
    return float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0))


def bootstrap_ci(y_true, y_pred, labels, n_boot=N_BOOT, seed=SEED, alpha=0.05):
    """CI persentil untuk macro-F1 dengan resampling tweet."""
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    rng = np.random.default_rng(seed)
    n = len(y_true)
    stats = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        stats[b] = macro_f1(y_true[idx], y_pred[idx], labels)
    return float(np.quantile(stats, alpha / 2)), float(np.quantile(stats, 1 - alpha / 2))


def ece(probs: np.ndarray, y_idx: np.ndarray, n_bins: int = 10) -> float:
    """Expected Calibration Error (top-label)."""
    conf = probs.max(1)
    correct = (probs.argmax(1) == y_idx).astype(float)
    edges = np.linspace(0, 1, n_bins + 1)
    total = 0.0
    for lo, hi in zip(edges[:-1], edges[1:], strict=True):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            total += m.mean() * abs(correct[m].mean() - conf[m].mean())
    return float(total)


def mcnemar_exact(correct_a: np.ndarray, correct_b: np.ndarray) -> dict:
    """Uji McNemar eksak (binomial) untuk dua classifier pada tweet yang sama."""
    b = int(((correct_a == 1) & (correct_b == 0)).sum())
    c = int(((correct_a == 0) & (correct_b == 1)).sum())
    p = binomtest(b, b + c, 0.5).pvalue if b + c > 0 else 1.0
    return {"a_benar_b_salah": b, "a_salah_b_benar": c, "p_value": float(p)}


def paired_bootstrap_diff(y, pa, pb, labels, n_boot=N_BOOT, seed=SEED):
    y, pa, pb = map(np.asarray, (y, pa, pb))
    rng = np.random.default_rng(seed)
    n = len(y)
    d = np.empty(n_boot)
    for i in range(n_boot):
        idx = rng.integers(0, n, n)
        d[i] = macro_f1(y[idx], pa[idx], labels) - macro_f1(y[idx], pb[idx], labels)
    return float(d.mean()), float(np.quantile(d, 0.025)), float(np.quantile(d, 0.975))


def row(run, eval_set, stage, length_bin, pert, y, p, labels):
    lo, hi = bootstrap_ci(y, p, labels)
    return {
        "run_id": run,
        "eval_set": eval_set,
        "stage": stage,
        "length_bin": length_bin,
        "perturbation_type": pert,
        "n": len(y),
        "macro_f1": round(macro_f1(y, p, labels), 4),
        "ci_low": round(lo, 4),
        "ci_high": round(hi, 4),
        "accuracy": round(float(accuracy_score(y, p)), 4),
    }


# ------------------------------------------------------------------ evaluasi utama
def evaluate(pred_path: Path, ann_path: Path, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(pred_path)
    rows, summary = [], {}

    for run, g in df.groupby("run_id"):
        test = g[g.eval_set == "test"]
        # Tahap 1: keseluruhan + per bin
        rows.append(row(run, "test", "stage1", "all", "none", test.label_stage1, test.pred_stage1, STAGE1))
        for b in BINS:
            s = test[test.length_bin == b]
            if len(s):
                rows.append(row(run, "test", "stage1", b, "none", s.label_stage1, s.pred_stage1, STAGE1))
        # Tahap 2: hanya tweet LLM dengan model dikenal
        t2 = test[test.label_model.isin(TRAIN_MODELS)]
        rows.append(row(run, "test", "stage2", "all", "none", t2.label_model, t2.pred_model, TRAIN_MODELS))
        for b in BINS:
            s = t2[t2.length_bin == b]
            if len(s):
                rows.append(row(run, "test", "stage2", b, "none", s.label_model, s.pred_model, TRAIN_MODELS))
        # Ketahanan D6
        rb = g[g.eval_set == "robust_D6"]
        for pert, s in rb.groupby("perturbation_type"):
            rows.append(
                row(run, "robust_D6", "stage2", "all", pert, s.label_model, s.pred_model, TRAIN_MODELS)
            )

        # Kalibrasi tahap 1
        p1 = test[[f"p1_{c}" for c in STAGE1]].to_numpy()
        y1 = test.label_stage1.map({c: i for i, c in enumerate(STAGE1)}).to_numpy()
        # Open-set: skor "tidak dikenal" = 1 - max_prob2; positif = model unknown
        os_df = pd.concat([g[g.eval_set == "openset_D7"], t2])
        auroc = roc_auc_score((os_df.label_model == "unknown").astype(int), 1 - os_df.max_prob2)
        cm = confusion_matrix(t2.label_model, t2.pred_model, labels=TRAIN_MODELS)
        summary[run] = {
            "ece_stage1": round(ece(p1, y1), 4),
            "auroc_openset": round(float(auroc), 4),
            "confusion_stage2": {"labels": TRAIN_MODELS, "matrix": cm.tolist()},
        }

    metrics = pd.DataFrame(rows)
    metrics.to_csv(out_dir / "metrics.csv", index=False)

    # Perbandingan run A vs B pada tahap 1 (tweet yang sama)
    runs = sorted(df.run_id.unique())
    comparison = {}
    if len(runs) >= 2:
        a = df[(df.run_id == runs[0]) & (df.eval_set == "test")].set_index("tweet_id")
        b = df[(df.run_id == runs[1]) & (df.eval_set == "test")].set_index("tweet_id").loc[a.index]
        ca = (a.pred_stage1 == a.label_stage1).astype(int).to_numpy()
        cb = (b.pred_stage1 == b.label_stage1).astype(int).to_numpy()
        mean, lo, hi = paired_bootstrap_diff(a.label_stage1, a.pred_stage1, b.pred_stage1, STAGE1)
        comparison = {
            "runs": runs,
            "mcnemar": mcnemar_exact(ca, cb),
            "diff_macro_f1": {"mean": round(mean, 4), "ci_low": round(lo, 4), "ci_high": round(hi, 4)},
        }

    # Kappa anotasi
    ann = pd.read_csv(ann_path)
    kappa = round(float(cohen_kappa_score(ann.label_a1, ann.label_a2)), 4)

    result = {
        "warning": "DATA DUMMY - bukan hasil riset",
        "summary": summary,
        "comparison_stage1": comparison,
        "kappa_gold_D5": kappa,
    }
    (out_dir / "eval_summary.json").write_text(json.dumps(result, indent=2))
    write_report(metrics, result, out_dir / "report.md")
    return result


def write_report(metrics: pd.DataFrame, result: dict, path: Path) -> None:
    lines = ["# Laporan evaluasi (DATA DUMMY — bukan hasil riset)", ""]
    for run in sorted(metrics.run_id.unique()):
        m = metrics[metrics.run_id == run]
        s = result["summary"][run]
        lines += [
            f"## {run}",
            "",
            f"- ECE tahap 1: {s['ece_stage1']}",
            f"- AUROC open-set: {s['auroc_openset']}",
            "",
            "| Set | Tahap | Panjang | Gangguan | n | Macro-F1 | CI 95% | Akurasi |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for _, r in m.iterrows():
            lines.append(
                f"| {r.eval_set} | {r.stage} | {r.length_bin} | {r.perturbation_type} | {r.n} | "
                f"{r.macro_f1} | {r.ci_low}–{r.ci_high} | {r.accuracy} |"
            )
        lines.append("")
    c = result["comparison_stage1"]
    if c:
        lines += [
            "## Perbandingan tahap 1",
            "",
            f"- Runs: {c['runs'][0]} vs {c['runs'][1]}",
            f"- McNemar: p = {c['mcnemar']['p_value']:.4g}",
            f"- Selisih macro-F1: {c['diff_macro_f1']['mean']} "
            f"(CI 95% {c['diff_macro_f1']['ci_low']}–{c['diff_macro_f1']['ci_high']})",
            "",
        ]
    lines += ["## Anotasi", "", f"- Cohen's kappa: {result['kappa_gold_D5']}"]
    path.write_text("\n".join(lines))


if __name__ == "__main__":
    evaluate(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
