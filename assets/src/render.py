"""Renders assets/hero.png from hero.html (numbers filled in from analysis/results.json). Needs playwright."""
import sys
import json, pathlib, sys
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
import ko_util
KO = "--ko" in sys.argv   # python assets/src/render.py --ko -> hero.ko.png
R = json.loads((HERE.parent.parent / "analysis" / "results.json").read_text())
k, a = R["configs"]["KLT only"]["summary"]["mean"], R["configs"]["+ redetect (all on)"]["summary"]["mean"]
html = (HERE / "hero.html").read_text(encoding="utf-8")
if KO:
    html = ko_util.localize(html, [
        ("planar-track · KLT + homography", "planar-track · KLT + 호모그래피"),
        ("Pin text to<br>the floor.<br><em>@@ALL@@ px</em> off.", "바닥에 글자를<br>붙여요.<br>오차 <em>@@ALL@@ px</em>."),
        ("A floor-plane tracker with every stage switchable, measured against exact ground truth on synthetic footage.", "단계마다 켜고 끌 수 있는 바닥면 트래커예요. 합성 영상에서 정확한 정답과 비교해 쟀어요."),
        ("subpixel</span>", "서브픽셀</span>"), ("redetect</span>", "재검출</span>"),
        ("@@SEEDS@@ clips · @@FRAMES@@ frames each · 960x540", "클립 @@SEEDS@@개 · 클립당 @@FRAMES@@프레임 · 960x540"),
        ("lower mean corner error than KLT alone", "KLT만 쓸 때보다 모서리 평균 오차가 낮아요"),
        ("KLT only</span>", "KLT만</span>"), ("all switches on</span>", "모두 켬</span>"),
        ("Synthetic clips: noise, shake blur, an occluder, a light drop. Reproduce:", "합성 클립: 노이즈, 흔들림 번짐, 가리는 물체, 밝기 하락. 재현:"),])
for key, val in dict(ALL=f"{a:.2f}", KLT=f"{k:.2f}", PCT=f"{(1 - a / k) * 100:.0f}%", W=f"{a / k * 100:.0f}",
                     SEEDS=R["seeds"], FRAMES=R["frames"]).items():
    html = html.replace(f"@@{key}@@", str(val))
tmp = HERE / "_hero_filled.html"
tmp.write_text(html, encoding="utf-8")
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1280, "height": 640}, device_scale_factor=2)
    page.goto(tmp.as_uri()); page.wait_for_load_state("networkidle"); page.evaluate("document.fonts.ready")
    page.screenshot(path=str(HERE.parent / ("hero.ko.png" if KO else "hero.png")), clip={"x": 0, "y": 0, "width": 1280, "height": 640})
    b.close()
tmp.unlink()
if KO:
    (HERE / ko_util.CSS).unlink()
print("wrote hero.ko.png" if KO else "wrote hero.png")
