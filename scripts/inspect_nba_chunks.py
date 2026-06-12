import re
import urllib.request
from pathlib import Path
from urllib.parse import urljoin


HEADERS = [
    ("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"),
    ("Accept", "*/*"),
    ("Accept-Language", "en-US,en;q=0.9"),
]


def fetch(url):
    opener = urllib.request.build_opener()
    opener.addheaders = HEADERS
    with opener.open(url, timeout=60) as r:
        return r.read().decode("utf-8", "ignore")


for html_path in ["data/2025/raw/anthro.html", "data/2025/raw/agility.html"]:
    html = Path(html_path).read_text(encoding="utf-8")
    print(f"\n== {html_path} ==")
    chunks = re.findall(r'src="([^"]+\.js)"', html)
    for chunk in chunks:
        if "combine" in chunk or "pages/stats/draft" in chunk:
            url = urljoin("https://www.nba.com", chunk)
            print("chunk", url)
            js = fetch(url)
            out = Path("data/2025/raw") / Path(chunk).name
            out.write_text(js, encoding="utf-8")
            for pat in ["draftcombine", "DraftCombine", "SeasonYear", "anthro", "agility", "drill", "resultSets"]:
                pos = [m.start() for m in re.finditer(pat, js, re.I)][:10]
                if pos:
                    print(pat, pos)
            for match in re.finditer(r"[A-Za-z0-9_]*(?:draft|combine|anthro|drill|agility)[A-Za-z0-9_]*", js, re.I):
                start = max(0, match.start() - 120)
                end = min(len(js), match.end() + 200)
                print(js[start:end].replace("\n", " ")[:500])
                break
