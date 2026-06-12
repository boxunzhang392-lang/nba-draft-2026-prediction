from pathlib import Path


for file_name, needles in {
    "data/2025/raw/combine-anthro-a651a10e1347dcda.js": [
        "draftcombineplayeranthro",
        "HEIGHT_WO_SHOES",
        "HAND_LENGTH",
    ],
    "data/2025/raw/combine-strength-agility-50586ff3a80157ad.js": [
        "draftcombinedrillresults",
        "LANE_AGILITY_TIME",
        "BENCH_PRESS",
    ],
}.items():
    js = Path(file_name).read_text(encoding="utf-8")
    print(f"\n== {file_name} ==")
    for needle in needles:
        pos = js.find(needle)
        print(f"\n-- {needle} @ {pos} --")
        if pos >= 0:
            print(js[max(0, pos - 1000):pos + 1200])
