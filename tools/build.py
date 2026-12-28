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
.plain{padding:0;margin:26px 0 0;list-style:none}.plain li{border-top:1px solid light-dark(#d9d6d0,#3a3835);padding:12px 0}.plain h2{margin-top:0}
table{width:100%;border-collapse:collapse;margin:0 0 36px;line-height:1.35}th,td{text-align:left;vertical-align:top;padding:10px 14px 10px 0;border-bottom:1px solid light-dark(#d9d6d0,#3a3835);overflow-wrap:break-word}
th{font-weight:600;border-bottom:2px solid currentColor}th:first-child,td:first-child{width:3em;font-variant-numeric:tabular-nums}td:last-child,th:last-child{padding-right:0}td a{color:inherit;font-weight:600;text-underline-offset:3px;text-decoration-color:light-dark(#9a968f,#77736c)}td small{display:none}.ty{width:8.5em}
@media(max-width:640px){table{font-size:16px}th:first-child,td:first-child{width:2.8em;padding-right:8px}.wide{display:none}td small{display:block;font-size:15px;color:light-dark(#55534f,#b3afa8)}.ty{width:24%}.le{width:25%}}
.t{font-size:24px;margin:0 0 8px}article,.plain li{scroll-margin-top:16px}"""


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
    size = i.get("length") and "Length: " + i["length"] + (" (estimate)" if "about" in i["length"] else "")
    more = ". ".join(x for x in [" ".join(filter(None, [i.get("brand"), i.get("model")])), i.get("notes")] if x)
    return "".join(f'<p class="{c}">{e(t)}</p>' for c, t in (("s", spec), ("", size), ("", fits), ("m", more)) if t)


def table(mine, linked):
    """The skimmable list at the top of a page, one row per entry. Columns with nothing in them are left out."""
    cols = [("Type", "ty", lambda i: i.get("category")), ("Length", "le", lambda i: i.get("length")),
            ("Plug", "wide", lambda i: i.get("connector")), ("Power", "wide", power)]
    cols = [c for c in cols if any(c[2](i) for i in mine)]
    head = "".join(f'<th scope="col" class="{c}">{t}</th>' for t, c, _ in cols)
    rows = ""
    for n, i in enumerate(mine):
        name = f'<a href="#i{n}">{e(i["name"])}</a>' if linked(i) else e(i["name"])
        extra = " · ".join(x for x in (i.get("connector"), power(i)) if x)
        rows += (f'<tr><td>{i.get("qty") or 1}</td><td>{name}{f"<small>{e(extra)}</small>" if extra else ""}</td>'
                 + "".join(f'<td class="{c}">{e(f(i))}</td>' for _, c, f in cols) + "</tr>")
    note = '<p class="m" style="margin:-24px 0 36px">Lengths marked “about” are estimated from the photos.</p>' if any("about" in (i.get("length") or "") for i in mine) else ""
    return f'<h2 class="t">What’s in this box</h2><table><thead><tr><th scope="col">Qty</th><th scope="col">Item</th>{head}</tr></thead><tbody>{rows}</tbody></table>{note}'


def power(i):
    return i.get("output") or (i.get("input") and "Input " + i["input"]) or ""


def item(i, n):
    qty = f' ({i["qty"]})' if (i.get("qty") or 1) > 1 else ""
    head = f'<h2>{e(i["name"])}{qty}</h2>{facts(i)}'
    pics = [p for p in i.get("photos") or [] if (ROOT / "photos" / p).is_file()]
    if not pics:
        return False, f'<li id="i{n}">{head}</li>'
    links = "".join(f'<a href="../photos/{e(p)}"><img src="../photos/{e(p)}" alt="{e(i["name"])}" loading="lazy"></a>' for p in pics)
    return True, f'<article id="i{n}"><div class="pics{" many" if len(pics) > 1 else ""}">{links}</div>{head}</article>'


def main():
    data = json.loads((ROOT / "data.json").read_text())
    for box in data["boxes"]:
        code = box["id"]
        assert re.fullmatch(r"[A-Z]\d{1,3}", code), code
        mine = sorted((i for i in data["items"] if i["box"] == code), key=lambda i: (not i.get("category"), i.get("category") or "", i["name"].lower()))
        seen = lambda i: bool(i.get("photos") or facts(i))
        done = [item(i, n) for n, i in enumerate(mine) if seen(i)]
        cards = "".join(h for ok, h in done if ok)
        rows = "".join(h for ok, h in done if not ok)
        total = sum(i.get("qty") or 1 for i in mine)
        count = f'{total} item{"" if total == 1 else "s"}'
        body = f'<header><b>{code}</b><h1>{e(box.get("title") or "Box " + code)}</h1><p>{count}</p></header><main>'
        body += table(mine, seen) if mine else ""
        body += f'<h2 class="t">{"Photos and details" if cards else "Details"}</h2>' if done else ""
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
