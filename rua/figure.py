"""results/summary.json -> media/ladder.png, the chart in the README.  python -m rua.figure"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

NAMES = {"one_shot": "One program, no feedback", "kernel": "+ persistent kernel", "skills": "+ skill library", "tuned": "+ tuned constants",
         "verifier": "+ verifier", "rollback": "+ rollback", "full": "+ failure memory (full)"}
INK, SOFT, BLUE = "#191919", "#666666", "#257de0"


def main():
    d = json.load(open("results/summary.json"))
    plt.rcParams["font.family"] = ["Helvetica Neue", "Arial", "DejaVu Sans"]
    fig, axes = plt.subplots(2, 1, figsize=(10, 6.4), sharex=True, gridspec_kw={"height_ratios": [7, 3], "hspace": .32}, facecolor="white")
    for ax, model, title in zip(axes, ("claude-haiku-5-5", "claude-opus-5-6"), ("Claude Haiku 5.5, 144 episodes per row", "Claude Opus 5.6, 48 episodes per row")):
        arms = d[model]["arms"]
        rows = [k for k in NAMES if k in arms]
        for y, k in enumerate(rows):
            a = arms[k]
            lo, hi = (100 * v for v in a["pass_at_1_ci"])
            ax.plot([lo, hi], [y, y], color=BLUE, alpha=.35, lw=5, solid_capstyle="round")
            ax.plot(100 * a["pass_at_1"], y, "o", color=BLUE, ms=9, mec="white", mew=1.5)
            ax.text(104, y, f"{100 * a['pass_at_1']:.0f}%", va="center", color=INK, fontsize=13, weight="bold")
        full = "Full harness" if len(rows) < len(NAMES) else NAMES["full"]
        ax.set_yticks(range(len(rows)), [full if k == "full" else NAMES[k] for k in rows], fontsize=12, color=INK)
        ax.set(xlim=(0, 102), ylim=(len(rows) - .5, -.5))
        ax.set_title(title, loc="left", fontsize=13, weight="bold", color=INK, pad=8)
        ax.grid(axis="x", color="#e8e8e8")
        ax.set_axisbelow(True)
        ax.tick_params(length=0, labelcolor=INK)
        ax.spines[:].set_visible(False)
    axes[1].set_xticks(range(0, 101, 25), [f"{v}%" for v in range(0, 101, 25)], fontsize=11, color=SOFT)
    fig.text(.5, .015, "Hidden-seed episodes solved, with 95% intervals. Simulation.", ha="center", color=SOFT, fontsize=11)
    fig.savefig("media/ladder.png", dpi=170, bbox_inches="tight", facecolor="white")


if __name__ == "__main__":
    main()
