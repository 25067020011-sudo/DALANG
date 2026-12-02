"""Bangkitkan data DUMMY untuk menguji pipeline evaluasi DALANG.

PENTING: semua data di sini palsu (prefiks FAKE_). Tidak ada tweet asli,
tidak ada hasil model sungguhan. Data ini hanya untuk memastikan kode
evaluasi menghitung metrik dengan benar.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20261202
OUT = Path(__file__).parent

STAGE1 = ["human", "classic_bot", "llm"]
MODELS = ["claude", "chatgpt", "gemini", "grok", "deepseek", "open_weight", "unknown"]
TRAIN_MODELS = MODELS[:-1]  # 'unknown' = open-set, tidak ada di data latih
TOPICS = ["anggaran", "keracunan", "sppg", "gizi", "politik", "ekonomi"]
PERTURB = ["none", "truncate", "paraphrase", "typo", "slang"]


def length_bin(n: int) -> str:
    if n <= 10:
        return "1-10"
    if n <= 20:
        return "11-20"
    if n <= 40:
        return "21-40"
    return ">40"


def softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def simulate_probs(rng, y_idx, n_classes, n_words, skill, noise_scale=1.0):
    """Probabilitas palsu: sinyal benar menguat seiring panjang teks (meniru H2)."""
    n = len(y_idx)
    logits = rng.normal(0, noise_scale, size=(n, n_classes))
    strength = skill * np.clip(np.log1p(n_words) / np.log1p(60), 0.15, 1.0)
    logits[np.arange(n), y_idx] += strength * 3.0
    return softmax(logits)


def main() -> None:
    rng = np.random.default_rng(SEED)
    OUT.mkdir(parents=True, exist_ok=True)

    # ---- akun & split per akun --------------------------------------
    n_accounts = 300
    acc_label = rng.choice(STAGE1, size=n_accounts, p=[0.45, 0.20, 0.35])
    acc_split = rng.choice(["train", "val", "test"], size=n_accounts, p=[0.7, 0.15, 0.15])
    accounts = pd.DataFrame(
        {
            "account_id": [f"FAKE_acc_{i:04d}" for i in range(n_accounts)],
            "label_stage1": acc_label,
            "split": acc_split,
        }
    )

    # ---- tweet -------------------------------------------------------
    rows = []
    tid = 0
    for _, a in accounts.iterrows():
        for _ in range(rng.integers(3, 9)):
            n_words = int(
                rng.choice(
                    [rng.integers(3, 11), rng.integers(11, 21), rng.integers(21, 41), rng.integers(41, 70)]
                )
            )
            model = rng.choice(TRAIN_MODELS) if a.label_stage1 == "llm" else None
            rows.append(
                {
                    "tweet_id": f"FAKE_tw_{tid:05d}",
                    "account_id": a.account_id,
                    "split": a.split,
                    "label_stage1": a.label_stage1,
                    "label_model": model,
                    "n_words": n_words,
                    "length_bin": length_bin(n_words),
                    "topic_mbg": rng.choice(TOPICS),
                    "eval_set": "test" if a.split == "test" else a.split,
                    "perturbation_type": "none",
                    "text_clean": f"FAKE teks dummy {n_words} kata tentang MBG",
                }
            )
            tid += 1
    tweets = pd.DataFrame(rows)

    # ---- set ketahanan D6: turunan tweet LLM di test ------------------
    base = tweets[(tweets.split == "test") & (tweets.label_stage1 == "llm")]
    d6 = []
    for _, t in base.iterrows():
        for p in PERTURB[1:]:
            n = max(3, t.n_words // 2) if p == "truncate" else t.n_words
            r = t.copy()
            r["tweet_id"] = f"{t.tweet_id}_{p}"
            r["perturbation_type"] = p
            r["n_words"] = n
            r["length_bin"] = length_bin(n)
            r["eval_set"] = "robust_D6"
            d6.append(r)
    tweets = pd.concat([tweets, pd.DataFrame(d6)], ignore_index=True)

    # ---- set open-set D7: model 'unknown' ----------------------------
    d7 = pd.DataFrame(
        {
            "tweet_id": [f"FAKE_d7_{i:04d}" for i in range(120)],
            "account_id": [f"FAKE_d7acc_{i % 20:03d}" for i in range(120)],
            "split": "field",
            "label_stage1": "llm",
            "label_model": "unknown",
            "n_words": rng.integers(8, 60, size=120),
            "topic_mbg": rng.choice(TOPICS, size=120),
            "eval_set": "openset_D7",
            "perturbation_type": "none",
            "text_clean": "FAKE teks open-set",
        }
    )
    d7["length_bin"] = d7.n_words.map(length_bin)
    tweets = pd.concat([tweets, d7], ignore_index=True)
    tweets.to_csv(OUT / "tweets_fixture.csv", index=False)

    # ---- prediksi dua run palsu (A lebih kuat dari B) ----------------
    preds = []
    for run_id, skill in [("FAKE_run_A", 1.0), ("FAKE_run_B", 0.75)]:
        ev = tweets[tweets.eval_set.isin(["test", "robust_D6", "openset_D7"])].copy()
        pen = ev.perturbation_type.map(
            {"none": 1.0, "truncate": 0.8, "paraphrase": 0.7, "typo": 0.9, "slang": 0.85}
        ).to_numpy()
        y1 = ev.label_stage1.map({c: i for i, c in enumerate(STAGE1)}).to_numpy()
        p1 = simulate_probs(rng, y1, 3, ev.n_words.to_numpy(), skill * pen)
        ev["run_id"] = run_id
        for i, c in enumerate(STAGE1):
            ev[f"p1_{c}"] = p1[:, i].round(4)
        ev["pred_stage1"] = [STAGE1[i] for i in p1.argmax(1)]

        # tahap 2 hanya model yang dilatih (6 kelas); 'unknown' dideteksi lewat skor
        known = ev.label_model.isin(TRAIN_MODELS)
        y2 = ev.label_model.map({c: i for i, c in enumerate(TRAIN_MODELS)}).fillna(0).astype(int)
        p2 = simulate_probs(rng, y2.to_numpy(), 6, ev.n_words.to_numpy(), skill * pen * 0.9)
        # untuk open-set: probabilitas tersebar (tidak ada kelas benar)
        flat = softmax(rng.normal(0, 0.6, size=(len(ev), 6)))
        p2 = np.where(known.to_numpy()[:, None], p2, flat)
        for i, c in enumerate(TRAIN_MODELS):
            ev[f"p2_{c}"] = p2[:, i].round(4)
        ev["pred_model"] = [TRAIN_MODELS[i] for i in p2.argmax(1)]
        ev["max_prob2"] = p2.max(1).round(4)
        preds.append(ev)
    pd.concat(preds).to_csv(OUT / "predictions_fixture.csv", index=False)

    # ---- anotasi dua anotator pada 200 tweet (gold D5 palsu) ----------
    gold = tweets[tweets.eval_set == "test"].sample(200, random_state=SEED)
    a1 = gold.label_stage1.to_numpy().copy()
    a2 = a1.copy()
    flip1 = rng.random(200) < 0.10
    flip2 = rng.random(200) < 0.12
    a1[flip1] = rng.choice(STAGE1, flip1.sum())
    a2[flip2] = rng.choice(STAGE1, flip2.sum())
    pd.DataFrame({"tweet_id": gold.tweet_id, "label_a1": a1, "label_a2": a2}).to_csv(
        OUT / "annotations_fixture.csv", index=False
    )

    meta = {
        "seed": SEED,
        "n_accounts": n_accounts,
        "n_tweets": len(tweets),
        "warning": "DATA DUMMY - bukan hasil riset",
    }
    (OUT / "fixture_meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
