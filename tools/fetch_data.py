#!/usr/bin/env python3
"""B Signal — salinan data cadangan (dijalankan GitHub Actions tiap ±10 menit).
Mengambil data dari sumber yang SAMA dengan aplikasi / mesin asli:
  - Yahoo Finance chart 5m/5d: GC=F, BTC-USD, ^NDX, ^JKSE, saham IDX/JII (*.JK)
  - Google News RSS (6 feed aplikasi)  -> news.json
  - Forex Factory kalender minggu ini  -> calendar.json
Isi tidak diubah (hanya ditambah fetched_at). Aplikasi memakai file ini HANYA bila sumber live gagal,
dan selalu memberi label "tertunda / salinan GitHub"."""
import json, os, re, sys, time, urllib.request, urllib.parse, email.utils
from xml.etree import ElementTree as ET
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36", "Accept": "*/*"}
NOW = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
IDX = "BBCA BBRI BMRI TLKM GOTO ASII UNVR AMRT ICBP KLBF BRIS INDF ANTM ADRO CPIN UNTR PGAS SMGR TPIA INKP".split()
SYMS = ["GC=F", "BTC-USD", "^NDX", "^JKSE"] + [s + ".JK" for s in IDX]
FEEDS = [
  ("xau", "XAUUSD", "https://news.google.com/rss/search?q=gold+price+XAU+when:2d&hl=en-US&gl=US&ceid=US:en"),
  ("fx", "Forex", "https://news.google.com/rss/search?q=forex+dollar+EUR/USD+when:2d&hl=en-US&gl=US&ceid=US:en"),
  ("btc", "BTC", "https://news.google.com/rss/search?q=bitcoin+BTC+price+when:2d&hl=en-US&gl=US&ceid=US:en"),
  ("saham", "Saham", "https://news.google.com/rss/search?q=IHSG+saham+IDX+when:2d&hl=id&gl=ID&ceid=ID:id"),
  ("syariah", "Saham Syariah", "https://news.google.com/rss/search?q=saham+syariah+JII+when:3d&hl=id&gl=ID&ceid=ID:id"),
  ("eko", "Ekonomi AS", "https://news.google.com/rss/search?q=Federal+Reserve+FOMC+CPI+inflation+when:2d&hl=en-US&gl=US&ceid=US:en"),
]
def get(url, tries=2):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
                return r.read()
        except Exception as e:
            err = e; time.sleep(1.5)
    raise err
def safe(sym): return re.sub(r"[^A-Za-z0-9.]", "_", sym)
def main():
    os.makedirs(os.path.join(OUT, "y"), exist_ok=True); ok = 0
    for s in ([] if os.environ.get("BS_SKIP_YAHOO") else SYMS):
        q = urllib.parse.quote(s, safe="=")
        for host in ("query1", "query2"):
            try:
                j = json.loads(get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{q}?interval=5m&range=5d"))
                if j.get("chart", {}).get("result"):
                    j["fetched_at"] = NOW
                    json.dump(j, open(os.path.join(OUT, "y", safe(s) + ".json"), "w"), separators=(",", ":")); ok += 1; break
            except Exception as e:
                print("yahoo", s, host, e, file=sys.stderr)
        time.sleep(0.6)
    items = []
    for cat, label, url in FEEDS:
        try:
            root = ET.fromstring(get(url))
            for it in root.iter("item"):
                title = (it.findtext("title") or "").strip(); src = (it.findtext("source") or "").strip()
                if src and title.endswith(" - " + src): title = title[: -(len(src) + 3)].strip()
                d = it.findtext("pubDate"); t = None
                try: t = int(email.utils.parsedate_to_datetime(d).timestamp() * 1000)
                except Exception: pass
                items.append({"cat": cat, "label": label, "title": title, "src": src or "Google News", "url": (it.findtext("link") or "").strip(), "t": t})
                if sum(1 for x in items if x["cat"] == cat) >= 6: break
        except Exception as e:
            print("news", cat, e, file=sys.stderr)
    seen, out = set(), []
    for n in sorted(items, key=lambda x: -(x["t"] or 0)):
        k = n["title"].lower()[:80]
        if n["title"] and n["url"].startswith("http") and k not in seen: seen.add(k); out.append(n)
    if out: json.dump({"fetched_at": NOW, "items": out}, open(os.path.join(OUT, "news.json"), "w"), ensure_ascii=False)
    try:
        cal = json.loads(get("https://nfs.faireconomy.media/ff_calendar_thisweek.json"))
        if isinstance(cal, list) and cal: json.dump(cal, open(os.path.join(OUT, "calendar.json"), "w"), ensure_ascii=False)
    except Exception as e:
        print("calendar", e, file=sys.stderr)
    json.dump({"fetched_at": NOW, "yahoo_ok": ok, "yahoo_total": len(SYMS), "news": len(out)}, open(os.path.join(OUT, "status.json"), "w"))
    print(f"yahoo {ok}/{len(SYMS)} · news {len(out)}")
if __name__ == "__main__": main()
