"""Draws the README figures from analysis/results.json into assets/."""
import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
R = json.loads((ROOT / "analysis" / "results.json").read_text())
OUT = ROOT / "assets"
BG, PANEL, LINE, TXT, DIM = "#0b0c0e", "#191919", "#2c2c2c", "#efefef", "#9c9c9c"
CHAIN = ["KLT only", "+ subpixel", "+ MAGSAC", "+ redetect (all on)"]
COL = {"KLT only": "#9c9c9c", "+ subpixel": "#d28e05", "+ MAGSAC": "#338ced", "+ redetect (all on)": "#00a888",
       "all on, no subpixel": "#d28e05", "all on, no MAGSAC": "#338ced", "all on, no redetect": "#e76624"}
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": PANEL, "axes.edgecolor": LINE, "axes.labelcolor": DIM,
                     "xtick.color": DIM, "ytick.color": DIM, "text.color": TXT, "font.family": "DejaVu Sans",
                     "axes.grid": True, "axes.axisbelow": True, "grid.color": "#2a2a2a", "axes.spines.top": False, "axes.spines.right": False})
C = R["configs"]
SUB = f'synthetic footage, {R["frames"]} frames at {R["size"][0]}x{R["size"][1]}, mean of {R["seeds"]} seeds, exact ground truth'


def bands(ax, ymax):
    ev = ((R["info"]["shake"], "shake + blur", .97), (R["info"]["occlusion"], "occluder", .97), (R["info"]["light"], "light drop", .91))
    for (a, b), name, y in ev:
        ax.axvspan(a, b, color="#ffffff", alpha=.06, lw=0)
        ax.text(b + 3 if name == "light drop" else (a + b) / 2, ymax * y, name, ha="left" if name == "light drop" else "center",
                va="top", fontsize=8.5, color=DIM)


def bars(ax, names, key="mean", fmt="{:.2f}"):
    v = [C[n]["summary"][key] for n in names]
    s = [C[n]["summary_std"][key] for n in names]
    ax.barh(range(len(names)), v, xerr=s, color=[COL[n] for n in names], height=.62,
            error_kw=dict(ecolor=TXT, lw=1, capsize=3))
    ax.set_yticks(range(len(names)), names)
    ax.invert_yaxis()
    for i, (a, b) in enumerate(zip(v, s)):
        ax.text(a + b + max(v) * .02, i, fmt.format(a) + " px", va="center", fontsize=10, color=TXT)
    ax.set_xlim(0, max(x + y for x, y in zip(v, s)) * 1.3)
    ax.grid(axis="y", visible=False)


def save(fig, name):
    fig.savefig(OUT / name, dpi=150, facecolor=BG)
    plt.close(fig)
    print("wrote", name)


# 1 headline: switch ablation
fig, (a, b) = plt.subplots(1, 2, figsize=(12.8, 5.2), gridspec_kw=dict(width_ratios=[1.7, 1]))
ymax = max(max(C[n]["mean_curve"]) for n in CHAIN) * 1.15
for n in CHAIN:
    a.plot(C[n]["mean_curve"], color=COL[n], lw=1.6, label=n)
bands(a, ymax)
a.set_ylim(0, ymax); a.set_xlim(0, R["frames"] - 1)
a.set_xlabel("frame"); a.set_ylabel("corner reprojection error (px)")
a.legend(loc="upper left", frameon=False, fontsize=9.5, bbox_to_anchor=(0, .86))
a.set_title("Error per frame", loc="left", fontsize=12, color=TXT)
bars(b, CHAIN)
b.set_xlabel("mean error over the clip (px), bar = std over seeds")
b.set_title("Each switch added in turn", loc="left", fontsize=12, color=TXT)
fig.suptitle("Switch ablation: floor-plane tracker error vs. exact ground truth", x=.01, y=.985, ha="left", fontsize=14, fontweight="bold")
fig.text(.01, .925, SUB, fontsize=9.5, color=DIM)
fig.tight_layout(rect=(0, 0, 1, .9))
save(fig, "ablation.png")

# 2 leave one out
names = ["+ redetect (all on)", "all on, no subpixel", "all on, no MAGSAC", "all on, no redetect", "KLT only"]
fig, ax = plt.subplots(figsize=(6.4, 3.6))
bars(ax, names)
ax.set_xlabel("mean corner error (px)")
ax.set_title("Leave one switch out", loc="left", fontsize=12)
fig.tight_layout()
save(fig, "leave-one-out.png")

# 3 drift after the shake: the error steps up during the shake and then creeps; fit the creep (frames >= 170)
fig, ax = plt.subplots(figsize=(6.4, 3.6))
x0 = R["info"]["shake"][1] + 2
x = np.arange(x0, R["frames"])
for n in (CHAIN[0], CHAIN[3]):
    y = np.array(C[n]["mean_curve"])[x0:]
    ax.plot(x, y, color=COL[n], lw=1, alpha=.55)
    k, c0 = np.polyfit(x, y, 1)
    print("drift after shake", n, round(k * 100, 3), "px/100 frames")
    ax.plot(x, k * x + c0, color=COL[n], lw=2.4, label=f"{n}: {k * 100:+.2f} px / 100 frames")
ax.set_xlabel("frame"); ax.set_ylabel("error (px)"); ax.set_ylim(bottom=0)
ax.legend(frameon=False, fontsize=9.5, loc="lower left")
ax.set_title(f"Drift after the shake (frames {x0}-{R['frames'] - 1}, linear fit)", loc="left", fontsize=12)
fig.tight_layout()
save(fig, "drift.png")

# 4 fps
fig, ax = plt.subplots(figsize=(6.4, 3.6))
f = R["fps_1080p"]
ax.barh(range(len(f)), list(f.values()), color=[COL[n] for n in f], height=.62)
ax.set_yticks(range(len(f)), list(f)); ax.invert_yaxis(); ax.grid(axis="y", visible=False)
for i, v in enumerate(f.values()):
    ax.text(v + max(f.values()) * .02, i, f"{v:.1f} fps", va="center", fontsize=10)
ax.set_xlim(0, max(f.values()) * 1.25)
ax.set_xlabel(f"tracking speed at 1920x1080, CPU only ({R['machine']['threads']} OpenCV threads)")
ax.set_title("Speed at 1080p", loc="left", fontsize=12)
fig.tight_layout()
save(fig, "fps.png")
