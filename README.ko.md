<p align="center"><img src="assets/hero.ko.png" alt="바닥에 글자를 붙여요. 0.74 px 오차, 실측." width="100%"></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-191919?style=flat-square" alt="MIT"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-338ced?style=flat-square" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/tests-10_passing-00a888?style=flat-square" alt="테스트 10개 통과">
  <img src="https://img.shields.io/badge/measured-0.74_px_vs_1.75_px-e76624?style=flat-square" alt="실측 0.74 px 대 1.75 px">
</p>

<h1 align="center">📌 일반 KLT는 1.75 px까지 밀리는데<br>이 바닥 추적기는 0.74 px만 벗어나요.</h1>

<h3 align="center">KLT 점, 서브픽셀 보정, MAGSAC 호모그래피, 재검출을 각각 켜고 끌 수 있어요.<br>잡음·흔들림 흐림·가림 물체·조명 변화를 넣은 합성 영상 10개에서 정답과 비교해 쟀어요.</h3>

<br>

<table align="center"><tr>
<td align="center" width="33%"><h2>🎯 −58%</h2><b>평균 모서리 오차</b><br><sub>KLT만 1.75 px, 전부 켜면 0.74 px, 10개 중 9개 영상에서 더 좋아요</sub></td>
<td align="center" width="33%"><h2>🧊 0.01 px</h2><b>흔들림 뒤 100프레임당 밀림</b><br><sub>KLT만 쓰면 100프레임에 0.40 px씩 밀려요</sub></td>
<td align="center" width="33%"><h2>⚡ 39 fps</h2><b>1920x1080, CPU만</b><br><sub>재검출을 끄면 55 fps</sub></td>
</tr></table>

<p align="center"><a href="README.md#-install">🚀 설치</a> · <a href="#-결과">📊 결과</a> · <a href="#%EF%B8%8F-동작-방식">⚙️ 동작 방식</a> · <a href="#%EF%B8%8F-한계">⚠️ 한계</a> · <a href="README.md">🇬🇧 English</a></p>

<p align="center"><img src="assets/ablation.ko.png" alt="스위치별 실험: KLT만, 서브픽셀 추가, MAGSAC 추가, 재검출 추가의 프레임별 오차와 평균 오차" width="100%"></p>

<p align="center"><img src="assets/demo.gif" alt="카메라가 흔들리고 물체가 가리고 조명이 어두워지는 합성 바닥 영상에 글자를 붙인 모습. 초록 테두리가 정답이에요" width="60%"></p>

## 전후 비교

<p align="center"><img src="assets/before-after.ko.png" alt="적용 전과 후 비교" width="100%"></p>

왼쪽은 합성 바닥의 382번째 프레임에, 글자를 0번 프레임 위치에 한 번만 붙인 모습이에요. 오른쪽은 같은 프레임에 `planar_track`이 추정한 호모그래피로 글자를 맞춘 모습이고 모서리 오차는 0.67px예요. `python analysis/before_after.py`로 만들었어요.

## 🤔 왜 만들었나요

바닥에 제목·로고·CG 물체를 붙이려면 프레임마다 호모그래피가 하나 필요해요. 일반 KLT 추적기는 카메라가 흔들려 화면이 번지는 순간 미끄러지고 돌아오지 못해요. 이 저장소는 그 구간을 견디는 작은 추적기(약 80줄)와, 각 단계가 얼마나 도움이 되는지 직접 볼 수 있는 합성 벤치마크를 같이 줘요.

| 스위치 | 하는 일 | 기본값 |
|---|---|:-:|
| `subpix` | 새 점의 서브픽셀 보정, 앞뒤 확인 문턱을 0.7 px로 더 엄격하게 | 켬 |
| `magsac` | 호모그래피를 RANSAC 대신 `cv2.USAC_MAGSAC`으로 계산 | 켬 |
| `redetect` | 10프레임마다 새 점을 뽑아 현재 호모그래피로 0번 프레임 좌표에 붙임 | 켬 |

## 🚀 설치

<p align="center"><img src="assets/terminal.gif" alt="합성 영상 추적, pin_text.py 영상 출력, pytest 통과" width="88%"></p>

```sh
git clone https://github.com/Cray5TP/planar-track
cd planar-track
pip install -r requirements.txt        # numpy + opencv-python
```

```python
import cv2
from planar_track import track, pin, text_overlay

grays = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames]     # 내 프레임들
Hs, log = track(grays)                       # Hs[t]: 0번 프레임 좌표 -> t번 프레임 좌표
# track(grays, subpix=False, magsac=False, redetect=False)가 일반 KLT 기준선이에요

rect = np.float32([[[400, 500], [1000, 500], [1000, 700], [400, 700]]])   # 0번 프레임에서 글자가 놓일 자리
out = pin(frames[t], text_overlay("HELLO"), rect, Hs[t])
```

명령줄로는 `python examples/pin_text.py`(합성 영상, 정답을 초록 선으로 표시), `python examples/pin_text.py --video in.mp4 --rect x0,y0,x1,y1 --text "HELLO"`를 써요.

## 📊 결과

모든 숫자는 `python analysis/run_ablation.py`에서 나왔어요(원본: [analysis/results.json](analysis/results.json)). 영상은 **합성**이에요. 절차적으로 만든 바닥 무늬를 알려진 카메라 경로(이동·회전·확대·원근)로 찍어서 프레임마다 진짜 호모그래피를 정확히 알아요. 영상 하나는 960x540, 400프레임이고 센서 잡음(시그마 4), 모션 블러가 들어간 28프레임 흔들림, 60프레임 동안 바닥을 지나가는 어두운 물체, 조명 하락이 들어 있어요. 영상 10개는 무늬와 카메라 경로가 모두 달라요. 오차는 화면 절반을 덮는 직사각형 네 모서리의 추적 위치와 진짜 위치 사이 평균 거리예요.

| 설정 | 평균 오차 (px) | 95번째 백분위 (px) | 최악 프레임 (px) | KLT만보다 좋은 영상 |
|---|--:|--:|--:|--:|
| KLT만 | 1.75 | 3.54 | 5.78 | - |
| + 서브픽셀 | 1.83 | 3.72 | 6.11 | 10개 중 6개 |
| + MAGSAC | 2.21 | 4.09 | 5.67 | 10개 중 6개 |
| **+ 재검출 (전부 켬)** | **0.74** | **1.32** | **3.07** | **10개 중 9개** |
| 전부 켬, 서브픽셀만 끔 | 0.65 | 1.14 | 3.03 | 10개 중 10개 |
| 전부 켬, MAGSAC만 끔 | 1.47 | 2.70 | 4.32 | 10개 중 6개 |
| 전부 켬, 재검출만 끔 | 2.21 | 4.09 | 5.67 | 10개 중 6개 |

<table><tr>
<td width="50%"><img src="assets/leave-one-out.ko.png" alt="그림 2 하나씩 빼기"><br><sub><b>그림 2</b> 전부 켠 추적기에서 스위치를 하나씩 뺀 결과예요. MAGSAC이나 재검출을 빼면 오차가 두 배 이상이에요.</sub></td>
<td width="50%"><img src="assets/drift.ko.png" alt="그림 3 흔들림 뒤 밀림"><br><sub><b>그림 3</b> 흔들림 뒤(170~399프레임) 밀림: 전부 켜면 100프레임당 +0.01 px, KLT만 쓰면 +0.40 px예요.</sub></td>
</tr><tr>
<td><img src="assets/fps.ko.png" alt="그림 4 1080p 속도"><br><sub><b>그림 4</b> 1920x1080 추적 속도(120프레임, 3번 중 최고). 재검출이 약 30%를 써요.</sub></td>
<td><img src="assets/ablation.ko.png" alt="그림 1 대표 그림"><br><sub><b>그림 1</b> 대표 그림을 다시 보여 줘요: 영상 10개 평균.</sub></td>
</tr></table>

숫자가 말해 주는 것을 꾸미지 않고 적으면 이래요.

- **흔들림 전에는 모든 설정이 0.3 px 아래예요.** 피해는 28프레임 흔들림 동안 생겨요. 오차가 뛰었다가 그 자리에 머물러요. 전부 켜면 약 1.1 px에서 멈추고, KLT만 쓰면 2~3 px에서 조금씩 더 올라가요.
- **MAGSAC과 재검출은 같이 있어야 효과가 나요.** 하나씩 더하면 MAGSAC은 평균을 오히려 나쁘게 했어요(2.21 px, 흔들림에서 11.9 px까지 발산한 영상 하나 때문이고, 나머지 아홉 개 평균은 1.14 px). 재검출까지 얹으면 가장 좋은 조합이에요. 전체에서 둘 중 하나만 빼도 오차가 두 배 이상이에요.
- **서브픽셀 보정은 이 영상들에서 도움이 안 됐어요.** 이것만 끈 전체 추적기가 조금 더 좋아요(0.65 대 0.74 px, KLT만보다 10개 모두 좋음). 이 스위치는 앞뒤 확인 문턱도 0.7 px로 조이기 때문에, 잡음 시그마 4에서는 쓸 만한 점도 더 버려요. 값이 싸서 기본은 켜 뒀지만, 내 영상에서는 꺼 보세요.
- **영상마다 편차가 커요.** 영상 사이 표준편차가 전부 켬 0.32 px, KLT만 0.89 px예요. 영상 하나로는 속기 쉬워요. 10개면 전체 추적기와 KLT만의 순위는 가를 수 있지만 중간 단계끼리의 순위까지는 못 가려요.

측정 환경은 PC 한 대예요: AMD Ryzen(Family 25 Model 97, 스레드 32), Python 3.12.8, OpenCV 5.1.0, NumPy 2.4.6, Windows, 2026-12-14. 속도는 프레임이 메모리에 있는 상태에서 추적만 잰 값이에요. OpenCV가 스레드를 전부 쓰므로 노트북은 더 느려요.

## ⚙️ 동작 방식

1. `cv2.goodFeaturesToTrack`이 0번 프레임에서 모서리를 최대 800개 뽑고, 점마다 0번 프레임 좌표를 기억해요.
2. 프레임마다 피라미드 Lucas-Kanade로 점을 앞으로, 다시 뒤로 옮겨요. 1 px(`subpix`면 0.7 px) 안으로 돌아오지 않는 점은 버려요.
3. `cv2.findHomography`가 0번 프레임 위치에서 현재 위치로 가는 변환을 RANSAC(2 px)이나 MAGSAC(1.5 px)으로 구해요. 이 행렬이 `Hs[t]`예요.
4. 점이 250개 아래로 줄거나(`redetect`면 10프레임마다) 기존 점에서 떨어진 곳에서 새 모서리를 뽑고, 현재 호모그래피의 역변환으로 0번 프레임 좌표에 붙여요.
5. 인라이어가 12개 미만(심한 흐림·가림)이면 직전 프레임 간 움직임을 최대 6프레임 이어 가고, 그 뒤엔 마지막 자세를 유지해요.

`planar_track/synth.py`가 벤치마크 영상을 만들고, `planar_track/pin.py`가 `warpPerspective(overlay, H @ to_ref)`로 BGRA 이미지나 글자를 바닥에 합성해요.

```sh
python -m pytest -q tests                   # 테스트 10개, 오프라인, 약 7초
python analysis/run_ablation.py             # 영상 10개 기준 약 20분, 빨리 보려면 --seeds 2 --frames 200
python analysis/make_figures.py             # matplotlib 필요
```

## ⚠️ 한계

- **합성 영상만 쟀어요.** 바닥 무늬는 절차적 잡음에 타일과 얼룩을 얹은 거예요. 번들거리거나 무늬가 반복되거나 질감이 적은 실제 바닥은 더 어렵고, 실제 영상에서는 재지 않았어요. 예제의 `--video`는 내 영상에도 돌아가지만 정답이 없어요.
- **평면 하나, 기준 프레임 하나예요.** 고리 닫기도, 오래 놓친 뒤 다시 찾는 기능도 없어서 흔들림에서 쌓인 오차가 그대로 남아요. 어려운 샷에는 특징 재매칭이나 영상 직접 정렬이 더 필요해요.
- **재검출은 현재 추정을 거쳐 새 점을 붙여요.** 그래서 점은 늘려 주지만 이미 생긴 어긋남은 못 고쳐요. 흔들림 뒤 오차가 0으로 돌아오지 않고 약 1.1 px에 머무는 이유예요.
- **앞쪽 물체를 마스크하지 않아요.** 여기서 가림 물체는 이상치 제거만으로 견뎌요.
- **스위치를 더하는 순서가 결과에 영향을 줘요.** 중간 단계는 흔들려요(2.21 px 이상치 참고). 하나씩 빼는 줄도 같이 읽으세요.
- CPU만 썼고, PC 한 대에서 쟀고, 속도는 스레드 수에 따라 달라요.

## ⭐ 도움이 됐다면

저장소에 별을 눌러 주시고, 추적이 미끄러진 영상이 있으면 이슈로 알려 주세요.

## 📄 라이선스

MIT. 외부 영상·이미지는 넣지 않았어요. [CREDITS.md](CREDITS.md)를 보세요.
