"""Measures every switch on synthetic footage with exact ground truth. Writes analysis/results.json.

python analysis/run_ablation.py [--seeds 5] [--frames 400]
"""
import argparse, json, pathlib, platform, sys, time
import cv2, numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from planar_track import corner_error, render, track

CONFIGS = {  # name -> switches. First four are the cumulative chain, the rest leave one switch out of the full tracker.
    "KLT only": dict(subpix=False, magsac=False, redetect=False),
    "+ subpixel": dict(subpix=True, magsac=False, redetect=False),
    "+ MAGSAC": dict(subpix=True, magsac=True, redetect=False),
    "+ redetect (all on)": dict(subpix=True, magsac=True, redetect=True),
    "all on, no subpixel": dict(subpix=False, magsac=True, redetect=True),
    "all on, no MAGSAC": dict(subpix=True, magsac=False, redetect=True),
    "all on, no redetect": dict(subpix=True, magsac=True, redetect=False),
}


def summarize(e):
    x = np.arange(len(e))
    return dict(mean=float(e.mean()), p95=float(np.percentile(e, 95)), max=float(e.max()),
                last50=float(e[-50:].mean()), drift_px_per_100f=float(np.polyfit(x, e, 1)[0] * 100))


def fps(reps=3):
    """Tracking speed only (frames already in memory), 1920x1080, 120 frames; best of `reps`, after a warm-up."""
    fr, _, _ = render(120, (1920, 1080), 0)
    track(fr[:15])
    out = {}
    for name in list(CONFIGS)[:4]:
        best = min(_timed(fr, CONFIGS[name]) for _ in range(reps))
        out[name] = round(len(fr) / best, 2)
        print("fps", name, out[name], flush=True)
    return out


def _timed(fr, sw):
    t0 = time.perf_counter()
    track(fr, **sw)
    return time.perf_counter() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--frames", type=int, default=400)
    ap.add_argument("--fps-only", action="store_true", help="re-measure speed and update an existing results.json")
    ap.add_argument("--out", default=str(pathlib.Path(__file__).with_name("results.json")))
    a = ap.parse_args()
    if a.fps_only:
        res = json.loads(pathlib.Path(a.out).read_text())
        res["fps_1080p"] = fps()
        pathlib.Path(a.out).write_text(json.dumps(res, indent=1))
        return
    res = dict(machine=dict(cpu=platform.processor(), python=platform.python_version(), opencv=cv2.__version__,
                            numpy=np.__version__, threads=cv2.getNumThreads(), date=time.strftime("%Y-%m-%d")),
               frames=a.frames, size=[960, 540], seeds=a.seeds, configs={}, info={})
    errs = {k: [] for k in CONFIGS}
    for seed in range(a.seeds):
        fr, Ht, info = render(a.frames, (960, 540), seed)
        res["info"] = {k: v for k, v in info.items() if k != "corners"}
        for name, sw in CONFIGS.items():
            Hs, log = track(fr, **sw)
            e = corner_error(Hs, Ht, info["corners"])
            errs[name].append(e)
            print(f"seed {seed} {name:22s} mean {e.mean():.2f} max {e.max():.2f} last {e[-1]:.2f}", flush=True)
    for name, es in errs.items():
        es = np.array(es)
        res["configs"][name] = dict(switches=CONFIGS[name], per_seed=[summarize(e) for e in es],
                                    mean_curve=es.mean(0).round(4).tolist(),
                                    summary={k: float(np.mean([summarize(e)[k] for e in es])) for k in summarize(es[0])},
                                    summary_std={k: float(np.std([summarize(e)[k] for e in es])) for k in summarize(es[0])})
    res["fps_1080p"] = fps()
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
