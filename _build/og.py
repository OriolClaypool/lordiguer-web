#!/usr/bin/env python3
"""Imatges per compartir (Open Graph, 1200 × 630) de les pàgines que no en tenen.

Fan servir el títol per compartir de cada pàgina ("og_title"), amb l'última paraula en terracota,
i l'etiqueta de dalt a la dreta (la de la pàgina o, als articles, la categoria).
La imatge final és assets/og/<id>.png, que la web ja fa servir sola.

Cal Playwright amb Chromium:
    python3 _build/og.py                 (les pàgines i articles que encara no en tenen)
    python3 _build/og.py el-permanyer     (només aquestes, encara que ja en tinguin)
"""

import asyncio
import html
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "_build"
OUT = ROOT / "assets" / "og"
sys.path.insert(0, str(SRC))
import build  # noqa: E402

FOOT = {"ca": "Fotografia · Vídeo · Xarxes · Web", "es": "Fotografía · Vídeo · Redes · Web"}


def sources():
    items = []
    for folder, lang in (("pages", "ca"), ("diari", "ca"), ("es/pages", "es")):
        for path in sorted((SRC / folder).glob("*.html")):
            meta, body = build.read_source(path)
            if meta.get("noindex"):
                continue
            if folder == "diari":
                label = meta.get("category", "Guia")
            else:
                m = re.search(r'<p class="eyebrow"[^>]*>(.*?)</p>', body, re.S)
                label = build.plain(m.group(1)) if m else ("Estudio" if lang == "es" else "Estudi")
            items.append({"id": meta["id"], "title": build.plain(meta.get("og_title", meta["title"])),
                          "label": label, "lang": lang})
    return items


def page_html(item):
    words = item["title"].split()
    cut = -2 if len(words) > 2 and words[-2].isdigit() else -1  # «20 minuts» no es parteix
    head, last = " ".join(words[:cut]), "\u00a0".join(words[cut:])
    fonts = (ROOT / "assets" / "fonts").as_uri()
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: 'Display'; src: url({fonts}/libre-caslon-display-latin-400-normal.woff2) format('woff2'); }}
@font-face {{ font-family: 'Display'; src: url({fonts}/libre-caslon-display-latin-ext-400-normal.woff2) format('woff2'); unicode-range: U+0100-02BA; }}
@font-face {{ font-family: 'Sans'; font-weight: 400; src: url({fonts}/source-sans-3-latin-400-normal.woff2) format('woff2'); }}
@font-face {{ font-family: 'Sans'; font-weight: 600; src: url({fonts}/source-sans-3-latin-600-normal.woff2) format('woff2'); }}
* {{ margin: 0; box-sizing: border-box; }}
body {{ width: 1200px; height: 630px; background: #F6F3EE; color: #1C1C1A; font-family: 'Sans'; position: relative; }}
.top {{ position: absolute; left: 72px; right: 72px; top: 56px; height: 62px; border-bottom: 1px solid #1C1C1A;
       display: flex; justify-content: space-between; align-items: flex-start; }}
.logo {{ display: flex; align-items: center; gap: 16px; }}
.logo b {{ font-family: 'Display'; font-weight: 400; font-size: 38px; line-height: 1; }}
.logo i {{ width: 1px; height: 30px; background: #1C1C1A; opacity: .35; }}
.logo span {{ font-size: 15px; letter-spacing: .2em; }}
.label {{ font-size: 15px; font-weight: 600; letter-spacing: .2em; text-transform: uppercase; color: #9A4A30; padding-top: 10px; }}
h1 {{ position: absolute; left: 72px; right: 210px; top: 50%; transform: translateY(-38%); font-family: 'Display'; font-weight: 400;
     font-size: 70px; line-height: 1.1; letter-spacing: -0.01em; }}
h1 em {{ font-style: normal; color: #C46A4A; }}
.foot {{ position: absolute; left: 72px; right: 72px; bottom: 58px; display: flex; justify-content: space-between; font-size: 18px; letter-spacing: .03em; color: #5A5752; }}
.foot span:first-child::before {{ content: ""; display: inline-block; width: 12px; height: 12px; border-radius: 50%; background: #C46A4A; margin-right: 12px; }}
</style></head><body>
<div class="top"><div class="logo"><b>L’Ordiguer</b><i></i><span>ESTUDI</span></div><div class="label">{html.escape(item['label'])}</div></div>
<h1>{html.escape(head)} <em>{html.escape(last)}</em></h1>
<div class="foot"><span>lordiguer.cat</span><span>{FOOT[item['lang']]}</span></div>
</body></html>"""


async def render(items):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1200, "height": 630})
        for item in items:
            tmp = OUT / f".{item['id']}.html"
            tmp.write_text(page_html(item), encoding="utf-8")
            await page.goto(tmp.as_uri())
            await page.wait_for_timeout(150)
            await page.screenshot(path=str(OUT / f"{item['id']}.png"))
            tmp.unlink()
            print("og:", item["id"])
        await browser.close()


if __name__ == "__main__":
    wanted = set(sys.argv[1:])
    items = [i for i in sources()
             if (i["id"] in wanted) if wanted] if wanted else [i for i in sources() if not (OUT / f"{i['id']}.png").exists()]
    asyncio.run(render(items))
