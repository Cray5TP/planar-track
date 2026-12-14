"""Renders assets/hero.png from hero.html (numbers filled in from analysis/results.json). Needs playwright."""
import json, pathlib
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
R = json.loads((HERE.parent.parent / "analysis" / "results.json").read_text())
k, a = R["configs"]["KLT only"]["summary"]["mean"], R["configs"]["+ redetect (all on)"]["summary"]["mean"]
html = (HERE / "hero.html").read_text(encoding="utf-8")
for key, val in dict(ALL=f"{a:.2f}", KLT=f"{k:.2f}", PCT=f"{(1 - a / k) * 100:.0f}%", W=f"{a / k * 100:.0f}",
                     SEEDS=R["seeds"], FRAMES=R["frames"]).items():
    html = html.replace(f"@@{key}@@", str(val))
tmp = HERE / "_hero_filled.html"
tmp.write_text(html, encoding="utf-8")
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1280, "height": 640}, device_scale_factor=2)
    page.goto(tmp.as_uri()); page.wait_for_load_state("networkidle"); page.evaluate("document.fonts.ready")
    page.screenshot(path=str(HERE.parent / "hero.png"), clip={"x": 0, "y": 0, "width": 1280, "height": 640})
    b.close()
tmp.unlink()
print("wrote hero.png")
