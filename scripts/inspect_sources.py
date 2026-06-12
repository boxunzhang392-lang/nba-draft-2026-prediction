import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path


URLS = {
    "anthro": "https://www.nba.com/stats/draft/combine-anthro?season=2025-26",
    "agility": "https://www.nba.com/stats/draft/combine-strength-agility?season=2025-26",
    "prospects": "https://www.nba.com/draft/2025/prospects",
    "ncaa": "https://www.ncaa.com/stats/basketball-men/d1/player/2024-25",
    "sports_ref": "https://www.sports-reference.com/cbb/seasons/2025.html",
}


HEADERS = [
    ("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"),
    ("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"),
    ("Accept-Language", "en-US,en;q=0.9"),
    ("Connection", "close"),
]


def fetch(url):
    opener = urllib.request.build_opener()
    opener.addheaders = HEADERS
    last = None
    for _ in range(4):
        try:
            with opener.open(url, timeout=60) as r:
                raw = r.read()
                enc = r.headers.get_content_charset() or "utf-8"
                return r.status, r.geturl(), raw.decode(enc, "ignore")
        except Exception as exc:
            last = exc
            time.sleep(2)
    raise last


def walk(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk(v, f"{path}.{k}" if path else str(k))
    elif isinstance(obj, list):
        if obj and (isinstance(obj[0], dict) or isinstance(obj[0], list)):
            yield path, obj
        for i, v in enumerate(obj[:5]):
            yield from walk(v, f"{path}[{i}]")


def main():
    out = Path("data/2025/raw")
    out.mkdir(parents=True, exist_ok=True)
    for name, url in URLS.items():
        print(f"\n== {name} ==")
        try:
            status, final_url, text = fetch(url)
            print(status, final_url, len(text), "tables", text.lower().count("<table"), "next", "__NEXT_DATA__" in text)
            (out / f"{name}.html").write_text(text, encoding="utf-8")
            m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', text)
            if m:
                data = json.loads(m.group(1))
                (out / f"{name}_next.json").write_text(json.dumps(data, ensure_ascii=False, indent=2)[:2_000_000], encoding="utf-8")
                for p, arr in walk(data):
                    if len(arr) > 10:
                        sample = arr[0]
                        print("list", p, "len", len(arr), "sample_type", type(sample).__name__, "sample", str(sample)[:300])
        except urllib.error.HTTPError as exc:
            print("HTTPError", exc.code, exc.reason)
            try:
                body = exc.read().decode("utf-8", "ignore")
                print(body[:500])
            except Exception:
                pass
        except Exception as exc:
            print(type(exc).__name__, exc)


if __name__ == "__main__":
    main()
