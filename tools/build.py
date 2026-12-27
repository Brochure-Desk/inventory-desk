"""Builds one permanent page per storage box from data.json.

Usage: python3 tools/build.py
Each box keeps the address /<box number in lower case>/ for good, because
printed QR labels point there. Never rename or remove a box folder.
data.json holds only what may be public: no home locations, no serial numbers.
"""
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
COLOURS = {"A": ("#1B5FAA", "#fff"), "B": ("#C4391D", "#fff"), "C": ("#2C6E3F", "#fff"),
           "D": ("#F2B400", "#141414"), "E": ("#7A3E9D", "#fff"), "F": ("#0C7480", "#fff")}
CSS = """:root{color-scheme:light dark}*{box-sizing:border-box;min-width:0}
body{margin:0;font:17px/1.5 Barlow,system-ui,Arial,sans-serif;background:light-dark(#fff,#141414);color:light-dark(#141414,#f4f2ee)}
header{background:var(--r);color:var(--on);padding:24px max(5vw,16px,calc(50vw - 550px + 5vw))}header b{display:block;font:800 88px/.9 'Barlow Condensed','Arial Narrow',sans-serif}
h1{font-size:26px;line-height:1.2;margin:10px 0 0}header p{margin:6px 0 0}
main{max-width:1100px;margin:auto;padding:22px max(5vw,16px) 60px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(280px,100%),1fr));gap:28px 20px}
.pics{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:8px}.pics a{flex:0 0 100%;scroll-snap-align:start}.many a{flex-basis:88%}
img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:8px;display:block}
h2{font-size:19px;line-height:1.3;margin:10px 0 2px}p{margin:2px 0;overflow-wrap:anywhere}.s{font-weight:600}.m{color:light-dark(#55534f,#b3afa8)}
.plain{padding:0;margin:26px 0 0;list-style:none}.plain li{border-top:1px solid light-dark(#d9d6d0,#3a3835);padding:12px 0}.plain h2{margin-top:0}"""


def e(v):
    return html.escape(str(v or ""), quote=True)


def page(title, body, code=""):
    bg, on = COLOURS.get(code[:1], ("#141414", "#fff"))
    return f"""<!DOCTYPE html>
<html lang="en" style="--r:{bg};--on:{on}"><head><meta charset="utf-8"><title>{e(title)}</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;600&family=Barlow+Condensed:wght@800&display=swap">
<style>{CSS}</style></head><body>{body}</body></html>
"""


def facts(i):
    spec = " · ".join(x for x in [i.get("output") and "Output " + i["output"], i.get("input") and "Input " + i["input"],
                                  i.get("connector")] if x)
    fits = ", ".join(i.get("fits") or [])
    fits = fits and "For: " + fits + ("" if i.get("fitsBasis") == "printed" else " (best guess)")
    more = ". ".join(x for x in [" ".join(filter(None, [i.get("brand"), i.get("model")])), i.get("notes")] if x)
    return "".join(f'<p class="{c}">{e(t)}</p>' for c, t in (("s", spec), ("", fits), ("m", more)) if t)


def item(i, code):
    qty = f' ({i["qty"]})' if (i.get("qty") or 1) > 1 else ""
    head = f'<h2>{e(i["name"])}{qty}</h2>{facts(i)}'
    pics = [p for p in i.get("photos") or [] if (ROOT / "photos" / p).is_file()]
    if not pics:
        return False, f"<li>{head}</li>"
    links = "".join(f'<a href="../photos/{e(p)}"><img src="../photos/{e(p)}" alt="{e(i["name"])}" loading="lazy"></a>' for p in pics)
    return True, f'<article><div class="pics{" many" if len(pics) > 1 else ""}">{links}</div>{head}</article>'


def main():
    data = json.loads((ROOT / "data.json").read_text())
    for box in data["boxes"]:
        code = box["id"]
        assert re.fullmatch(r"[A-Z]\d{1,3}", code), code
        mine = sorted((i for i in data["items"] if i["box"] == code), key=lambda i: i["name"].lower())
        done = [item(i, code) for i in mine]
        cards = "".join(h for ok, h in done if ok)
        rows = "".join(h for ok, h in done if not ok)
        total = sum(i.get("qty") or 1 for i in mine)
        count = f'{total} item{"" if total == 1 else "s"}'
        body = f'<header><b>{code}</b><h1>{e(box.get("title") or "Box " + code)}</h1><p>{count}</p></header><main>'
        body += f'<div class="grid">{cards}</div>' if cards else ""
        body += f'<ul class="plain">{rows}</ul>' if rows else ""
        body += "" if mine else "<p>Nothing is listed for this box yet.</p>"
        out = ROOT / code.lower()
        out.mkdir(exist_ok=True)
        (out / "index.html").write_text(page(f"Box {code}", body + "</main>", code))
    simple = "<header><h1>{}</h1><p>{}</p></header>"
    (ROOT / "index.html").write_text(page("Inventory Desk", simple.format("Inventory Desk", "Scan the code on a box to see what is in it.")))
    (ROOT / "404.html").write_text(page("Box not listed", simple.format("This box is not listed yet", "Its page appears here once the box has been added.")))
    (ROOT / ".nojekyll").touch()


if __name__ == "__main__":
    main()
