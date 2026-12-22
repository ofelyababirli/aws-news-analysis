"""Make the charts and tables for the README.

Run from the repo root:
    uv run python make_charts.py

Inputs (downloaded from the app):
    all_results.csv  - one row per analyzed article (from the 'Saved in S3' tab;
                            the english_text column is removed so no article text is committed)
    call_log.csv     - every AWS call (from the 'Under the hood' panel; two app sessions combined)
Outputs:
    1_sentiment_per_article.png
    2_positive_by_language.png
    3_calls_cost_latency.png
    tables.md
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent   # all files live in the repo root
OUT = ROOT


LANG_NAMES = {"en": "USA (English)", "tr": "Türkiye (Turkish)", "ru": "Russia (Russian)",
              "fr": "France (French)", "de": "Germany (German)", "az": "Azerbaijan (Azerbaijani)"}
LANG_COLORS = {"en": "#257de0", "tr": "#f47230", "ru": "#00b894", "fr": "#6a4ce2",
               "de": "#ee7fac", "az": "#008a17"}
SENT_COLORS = {"positive": "#257de0", "neutral": "#c9c9c9", "negative": "#f47230", "mixed": "#f2a600"}
TEXT, MUTED = "#191919", "#666666"

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": "#cccccc", "axes.labelcolor": TEXT,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
    "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlesize": 12,
})

# ---------------------------------------------------------------- data
res = pd.read_csv(ROOT / "all_results.csv")
res["title"] = res["title"].str.split().str.join(" ")          # tidy double spaces
res = res.sort_values("timestamp").drop_duplicates("title", keep="last")  # AP was analyzed twice
res["language"] = res["source_language"].map(LANG_NAMES).fillna(res["source_language"])
lang_order = ["en", "tr", "ru", "fr", "de", "az"]
res["lang_rank"] = res["source_language"].map({l: i for i, l in enumerate(lang_order)})
res = res.sort_values(["lang_rank", "title"])

calls = pd.read_csv(ROOT / "call_log.csv")

# ---------------------------------------------------------------- chart 1
fig, ax = plt.subplots(figsize=(9, 0.42 * len(res) + 1.6))
left = pd.Series(0.0, index=res.index)
for col in ["positive", "neutral", "mixed", "negative"]:
    ax.barh(res["title"], res[col], left=left, color=SENT_COLORS[col],
            edgecolor="white", linewidth=1.5, label=col.capitalize(), height=0.7)
    left += res[col]
ax.invert_yaxis()
ax.set_xlim(0, 1)
ax.set_xlabel("Comprehend sentiment score (sums to 1)")
fig.suptitle("Sentiment of each G20 article (after translation to English)",
             x=0.01, ha="left", fontweight="bold")
ax.legend(ncol=4, frameon=False, loc="lower left", bbox_to_anchor=(0, 1.01), fontsize=9)
fig.tight_layout()
fig.savefig(OUT / "1_sentiment_per_article.png", dpi=150)
plt.close(fig)

# ---------------------------------------------------------------- chart 2 (one panel per score)
by_lang = (res.groupby("source_language")
              .agg(language=("language", "first"), articles=("title", "count"),
                   positive=("positive", "mean"), negative=("negative", "mean"),
                   neutral=("neutral", "mean"), mixed=("mixed", "mean"))
              .reindex([l for l in lang_order if l in set(res["source_language"])]))
score_panels = [("positive", "Positive"), ("negative", "Negative"), ("mixed", "Mixed")]
fig, axes = plt.subplots(1, 3, figsize=(11, 3.4))
colors = [LANG_COLORS[l] for l in by_lang.index]
for ax, (col, title) in zip(axes, score_panels):
    vals = by_lang[col].values
    ax.barh(by_lang["language"], vals, color=colors, height=0.55)
    ax.invert_yaxis()
    vmax = vals.max()
    for i, v in enumerate(vals):
        ax.text(v + vmax * 0.03, i, f"{v:.3f}", va="center", color=TEXT, fontsize=10)
    ax.set_xlim(0, vmax * 1.4)
    ax.set_title(f"{title} (average)", loc="left", fontsize=11, color=TEXT)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=10, labelcolor=TEXT)
for ax in axes[1:]:
    ax.set_yticklabels([])
fig.suptitle("Average sentiment scores by country (3 articles each; neutral is the rest, 0.77-0.98)",
             x=0.01, ha="left", fontweight="bold", fontsize=12)
fig.text(0.01, 0.01, "Each panel has its own scale: negative scores are much smaller than positive ones.",
         color=MUTED, fontsize=9)
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig(OUT / "2_positive_by_language.png", dpi=150)
plt.close(fig)

# ---------------------------------------------------------------- chart 3 (three panels, one measure each)
svc = (calls[calls["status"] == "OK"].groupby("service")
          .agg(calls=("service", "size"), cost_usd=("est_cost_usd", "sum"),
               avg_latency_ms=("latency_ms", "mean"))
          .reindex(["translate", "comprehend", "s3"]))
names = ["Translate", "Comprehend", "S3"]
svc_colors = ["#257de0", "#f47230", "#00b894"]          # one fixed color per service


def fmt_cost(v):
    return "< $0.001" if v < 0.001 else f"${v:.3f}"


panels = [
    ("calls", "Successful calls", lambda v: f"{v:.0f}"),
    ("cost_usd", "Estimated cost (USD)", fmt_cost),
    ("avg_latency_ms", "Average latency (ms)", lambda v: f"{v:.0f} ms"),
]
fig, axes = plt.subplots(1, 3, figsize=(11, 3.2))
for ax, (col, title, fmt) in zip(axes, panels):
    vals = svc[col].values
    ax.barh(names, vals, color=svc_colors, height=0.55)
    ax.invert_yaxis()
    vmax = vals.max()
    for i, v in enumerate(vals):
        ax.text(v + vmax * 0.03, i, fmt(v), va="center", color=TEXT, fontsize=10)
    ax.set_xlim(0, vmax * 1.35)
    ax.set_title(title, loc="left", fontsize=11, color=TEXT)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=10, labelcolor=TEXT)
for ax in axes[1:]:
    ax.set_yticklabels([])
fig.suptitle("How the app used AWS (56 logged calls, about $0.92)", x=0.01, ha="left",
             fontweight="bold", fontsize=12)
fig.tight_layout()
fig.savefig(OUT / "3_calls_cost_latency.png", dpi=150)
plt.close(fig)

# ---------------------------------------------------------------- tables
t1 = res[["title", "language", "sentiment", "positive", "negative", "neutral", "mixed"]]
t2 = by_lang.drop(columns=[]).round(3)
t3 = svc.round({"cost_usd": 4, "avg_latency_ms": 0})
with open(OUT / "tables.md", "w") as f:
    f.write("### Articles\n\n" + t1.to_markdown(index=False, floatfmt=".3f") + "\n\n")
    f.write("### Average scores by country\n\n" + t2.to_markdown(index=False) + "\n\n")
    f.write("### AWS calls by service\n\n" + t3.to_markdown() + "\n")
print(open(OUT / "tables.md").read())
print("Total successful calls:", int(svc["calls"].sum()), " total est. cost: $%.4f" % svc["cost_usd"].sum())
