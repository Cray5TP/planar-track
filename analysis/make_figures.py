"""Draws the README figures from analysis/results.json into assets/."""
import sys
import json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
R = json.loads((ROOT / "analysis" / "results.json").read_text())
OUT = ROOT / "assets"
KO = "--ko" in sys.argv                      # python <this script> --ko -> writes *.ko.png only, Korean labels
T = (lambda en, ko: ko) if KO else (lambda en, ko: en)
BG, PANEL, LINE, TXT, DIM = "#0b0c0e", "#191919", "#2c2c2c", "#efefef", "#9c9c9c"
CHAIN = ["KLT only", "+ subpixel", "+ MAGSAC", "+ redetect (all on)"]
COL = {"KLT only": "#9c9c9c", "+ subpixel": "#d28e05", "+ MAGSAC": "#338ced", "+ redetect (all on)": "#00a888",
       "all on, no subpixel": "#d28e05", "all on, no MAGSAC": "#338ced", "all on, no redetect": "#e76624"}
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": PANEL, "axes.edgecolor": LINE, "axes.labelcolor": DIM,
                     "xtick.color": DIM, "ytick.color": DIM, "text.color": TXT, "font.family": ["Noto Sans KR", "Malgun Gothic", "DejaVu Sans"] if KO else "DejaVu Sans",
                     "axes.grid": True, "axes.axisbelow": True, "grid.color": "#2a2a2a", "axes.spines.top": False, "axes.spines.right": False})
C = R["configs"]
KO_NAME = {"KLT only": "KLT만", "+ subpixel": "+ 서브픽셀", "+ MAGSAC": "+ MAGSAC", "+ redetect (all on)": "+ 재검출 (모두 켬)",
           "all on, no subpixel": "모두 켬, 서브픽셀 뺌", "all on, no MAGSAC": "모두 켬, MAGSAC 뺌", "all on, no redetect": "모두 켬, 재검출 뺌"}
N = lambda n: KO_NAME.get(n, n) if KO else n
SUB = T(f'synthetic footage, {R["frames"]} frames at {R["size"][0]}x{R["size"][1]}, mean of {R["seeds"]} seeds, exact ground truth', f'합성 영상, {R["size"][0]}x{R["size"][1]} 해상도 {R["frames"]}프레임, 시드 {R["seeds"]}개 평균, 정확한 정답 기준')


def bands(ax, ymax):
    ev = ((R["info"]["shake"], T("shake + blur", "흔들림 + 번짐"), .97), (R["info"]["occlusion"], T("occluder", "가리는 물체"), .97), (R["info"]["light"], T("light drop", "밝기 하락"), .91))
    for (a, b), name, y in ev:
        ax.axvspan(a, b, color="#ffffff", alpha=.06, lw=0)
        ax.text(b + 3 if name == T("light drop", "밝기 하락") else (a + b) / 2, ymax * y, name, ha="left" if name == T("light drop", "밝기 하락") else "center",
                va="top", fontsize=8.5, color=DIM)


def bars(ax, names, key="mean", fmt="{:.2f}"):
    v = [C[n]["summary"][key] for n in names]
    s = [C[n]["summary_std"][key] for n in names]
    ax.barh(range(len(names)), v, xerr=s, color=[COL[n] for n in names], height=.62,
            error_kw=dict(ecolor=TXT, lw=1, capsize=3))
    ax.set_yticks(range(len(names)), [N(n) for n in names])
    ax.invert_yaxis()
    for i, (a, b) in enumerate(zip(v, s)):
        ax.text(a + b + max(v) * .02, i, fmt.format(a) + " px", va="center", fontsize=10, color=TXT)
    ax.set_xlim(0, max(x + y for x, y in zip(v, s)) * 1.3)
    ax.grid(axis="y", visible=False)


def save(fig, name):
    name = name.replace(".png", ".ko.png") if KO else name
    fig.savefig(OUT / name, dpi=150, facecolor=BG)
    plt.close(fig)
    print("wrote", name)


# 1 headline: switch ablation
fig, (a, b) = plt.subplots(1, 2, figsize=(12.8, 5.2), gridspec_kw=dict(width_ratios=[1.7, 1]))
ymax = max(max(C[n]["mean_curve"]) for n in CHAIN) * 1.15
for n in CHAIN:
    a.plot(C[n]["mean_curve"], color=COL[n], lw=1.6, label=N(n))
bands(a, ymax)
a.set_ylim(0, ymax); a.set_xlim(0, R["frames"] - 1)
a.set_xlabel(T("frame", "프레임")); a.set_ylabel(T("corner reprojection error (px)", "모서리 재투영 오차 (px)"))
a.legend(loc="upper left", frameon=False, fontsize=9.5, bbox_to_anchor=(0, .86))
a.set_title(T("Error per frame", "프레임별 오차"), loc="left", fontsize=12, color=TXT)
bars(b, CHAIN)
b.set_xlabel(T("mean error over the clip (px), bar = std over seeds", "클립 평균 오차 (px), 막대 = 시드 간 표준편차"))
b.set_title(T("Each switch added in turn", "스위치를 차례로 추가"), loc="left", fontsize=12, color=TXT)
fig.suptitle(T("Switch ablation: floor-plane tracker error vs. exact ground truth", "스위치 절제 실험: 바닥면 트래커 오차 vs 정확한 정답"), x=.01, y=.985, ha="left", fontsize=14, fontweight="bold")
fig.text(.01, .925, SUB, fontsize=9.5, color=DIM)
fig.tight_layout(rect=(0, 0, 1, .9))
save(fig, "ablation.png")

# 2 leave one out
names = ["+ redetect (all on)", "all on, no subpixel", "all on, no MAGSAC", "all on, no redetect", "KLT only"]
fig, ax = plt.subplots(figsize=(6.4, 3.6))
bars(ax, names)
ax.set_xlabel(T("mean corner error (px)", "모서리 평균 오차 (px)"))
ax.set_title(T("Leave one switch out", "스위치를 하나씩 뺐을 때"), loc="left", fontsize=12)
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
    ax.plot(x, k * x + c0, color=COL[n], lw=2.4, label=f"{N(n)}: {k * 100:+.2f} px / 100 " + T("frames", "프레임"))
ax.set_xlabel(T("frame", "프레임")); ax.set_ylabel(T("error (px)", "오차 (px)")); ax.set_ylim(bottom=0)
ax.legend(frameon=False, fontsize=9.5, loc="lower left")
ax.set_title(T(f"Drift after the shake (frames {x0}-{R['frames'] - 1}, linear fit)", f"흔들림 뒤 표류 (프레임 {x0}-{R['frames'] - 1}, 직선 맞춤)"), loc="left", fontsize=12)
fig.tight_layout()
save(fig, "drift.png")

# 4 fps
fig, ax = plt.subplots(figsize=(6.4, 3.6))
f = R["fps_1080p"]
ax.barh(range(len(f)), list(f.values()), color=[COL[n] for n in f], height=.62)
ax.set_yticks(range(len(f)), [N(n) for n in f]); ax.invert_yaxis(); ax.grid(axis="y", visible=False)
for i, v in enumerate(f.values()):
    ax.text(v + max(f.values()) * .02, i, f"{v:.1f} fps", va="center", fontsize=10)
ax.set_xlim(0, max(f.values()) * 1.25)
ax.set_xlabel(T(f"tracking speed at 1920x1080, CPU only ({R['machine']['threads']} OpenCV threads)", f"1920x1080 추적 속도, CPU만 사용 (OpenCV 스레드 {R['machine']['threads']}개)"))
ax.set_title(T("Speed at 1080p", "1080p 속도"), loc="left", fontsize=12)
fig.tight_layout()
save(fig, "fps.png")
