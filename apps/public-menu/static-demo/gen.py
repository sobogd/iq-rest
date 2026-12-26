#!/usr/bin/env python3
"""Static HTML+CSS replica of the public-menu demo (love-eatery / Noir & Ember).

Reads menu.json (GET /api/public/menu/love-eatery) + locale jsons, emits
site/{en,es,ru}/{index,menu,contacts,reserve}.html. Design classes copied
verbatim from apps/public-menu components; CSS = deployed tailwind bundle
(assets/menu.css) + custom style.css. JS = enhancement only (enhance.js).
"""
import json, os, html

HERE = os.path.dirname(os.path.abspath(__file__))
LOCALES_DIR = os.path.normpath(os.path.join(HERE, "..", "src", "locales"))
if not os.path.isdir(LOCALES_DIR):
    LOCALES_DIR = "/data/user/0/dev.pitunnel.boxdev/files/projects/iq-rest/apps/public-menu/src/locales"
LANGS = ["en", "es", "ru"]
OUT = os.path.join(HERE, "site")

menu = json.load(open(os.path.join(HERE, "menu.json")))
R = menu["restaurant"]
CATS = menu["categories"]
ITEMS = menu["items"]
ACCENT = R.get("accentColor") or "#000000"
LOC = {L: json.load(open(os.path.join(LOCALES_DIR, L + ".json")))["publicMenu"] for L in LANGS}
PR = {L: json.load(open(os.path.join(LOCALES_DIR, L + ".json")))["publicReserve"] for L in LANGS}
OPEN_MENU_LABEL = {"en": "Open Menu", "es": "Abrir menú", "ru": "Открыть меню"}

# ---------------------------------------------------------------- icons
ALLERGEN_ICONS = {
    "gluten": '<path d="M12 3v18"/><path d="M12 7c1.5-1.5 3.5-1.5 4.5-.5-.5 2-2.5 3-4.5 3"/><path d="M12 7c-1.5-1.5-3.5-1.5-4.5-.5.5 2 2.5 3 4.5 3"/><path d="M12 12c1.5-1.5 3.5-1.5 4.5-.5-.5 2-2.5 3-4.5 3"/><path d="M12 12c-1.5-1.5-3.5-1.5-4.5-.5.5 2 2.5 3 4.5 3"/><path d="M12 17c1.5-1.5 3.5-1.5 4.5-.5-.5 2-2.5 3-4.5 3"/><path d="M12 17c-1.5-1.5-3.5-1.5-4.5-.5.5 2 2.5 3 4.5 3"/>',
    "crustaceans": '<path d="M3 13c0-3 2.5-5 5.5-5H15c2 0 3.5 1.5 3.5 3.5S17 15 15 15h-2"/><path d="M3 13c0 3 2.5 5 5.5 5H10"/><path d="M9 18l-1.5 3"/><path d="M11 18l-.5 3"/><circle cx="16" cy="10.5" r=".7" fill="currentColor"/><path d="M18.5 10l3-2"/><path d="M18.5 11l3 2"/>',
    "eggs": '<ellipse cx="12" cy="13" rx="6" ry="8"/>',
    "fish": '<path d="M3 12c0-2.5 3.5-6 8.5-6S19 9.5 19 12s-2.5 6-7.5 6S3 14.5 3 12z"/><path d="M19 9.5l3-3v11l-3-3"/><circle cx="14" cy="11" r=".7" fill="currentColor"/>',
    "peanuts": '<path d="M12 2.5c-2.5 0-4 2-4 4s1.5 3 1.5 5c0 1-1.5 2-1.5 4.5 0 3 2 5 4 5s4-2 4-5c0-2.5-1.5-3.5-1.5-4.5 0-2 1.5-3 1.5-5s-1.5-4-4-4z"/><path d="M9 11.5c2 .5 4 .5 6 0"/>',
    "soybeans": '<path d="M3.5 17C3 11 8 5.5 14 5c2.5-.2 4.5.5 5.5 1.5C20 12.5 15 18 9 18.5c-2.5.2-4.5-.5-5.5-1.5z"/><circle cx="8" cy="14" r="1.4"/><circle cx="12" cy="11" r="1.4"/><circle cx="16" cy="8.5" r="1.4"/>',
    "dairy": '<path d="M8 3h8v3l2 3v12a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V9l2-3V3z"/><path d="M6 9h12"/><path d="M9.5 13.5h5"/>',
    "nuts": '<path d="M12 4c-4.5 0-8 3.5-8 8s3.5 9 8 9 8-4.5 8-9-3.5-8-8-8z"/><path d="M12 4c-1.5 1-1.5 4 0 5 1.5-1 1.5-4 0-5z"/><path d="M7 13c1 0 2 1 2 2"/><path d="M17 13c1 0 2 1 2 2"/>',
    "celery": '<path d="M12 22V9"/><path d="M12 9C9 6 5 6 4 8c1 3 4 5 8 5"/><path d="M12 9c3-3 7-3 8-1-1 3-4 5-8 5"/><path d="M12 6c-.5-1.5-1-2.5-1-4"/><path d="M12 6c.5-1.5 1-2.5 1-4"/>',
    "mustard": '<path d="M10 2h4v3h-4z"/><path d="M8 5h8v3H8z"/><path d="M7 8h10v13a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1V8z"/><path d="M9.5 14h5"/><path d="M9.5 17h5"/>',
    "sesame": '<ellipse cx="7" cy="9" rx="2" ry="3" transform="rotate(-30 7 9)"/><ellipse cx="13" cy="6.5" rx="2" ry="3" transform="rotate(20 13 6.5)"/><ellipse cx="17.5" cy="12" rx="2" ry="3" transform="rotate(-20 17.5 12)"/><ellipse cx="9" cy="16" rx="2" ry="3" transform="rotate(35 9 16)"/><ellipse cx="15" cy="18" rx="2" ry="3" transform="rotate(-30 15 18)"/>',
    "sulphites": '<path d="M7 3h10l-1 7a4 4 0 0 1-8 0l-1-7z"/><path d="M12 14v6"/><path d="M8 20h8"/>',
    "lupin": '<path d="M12 22V10"/><ellipse cx="10" cy="10" rx="2" ry="1.4"/><ellipse cx="14" cy="10" rx="2" ry="1.4"/><ellipse cx="10.5" cy="7" rx="1.7" ry="1.2"/><ellipse cx="13.5" cy="7" rx="1.7" ry="1.2"/><ellipse cx="12" cy="4" rx="1.5" ry="1.1"/><path d="M14.5 17l3-2"/><path d="M9.5 17l-3-2"/>',
    "molluscs": '<path d="M3 13c0-5 4-9 9-9s9 4 9 9c-2 1-5 1.5-9 1.5S5 14 3 13z"/><path d="M12 4v10.5"/><path d="M9 4.5v9.5"/><path d="M15 4.5v9.5"/><path d="M6 6.5v7"/><path d="M18 6.5v7"/>',
}
ALLERGEN_FALLBACK = '<circle cx="12" cy="12" r="9"/><path d="M12 8v4"/><path d="M12 16h.01"/>'
DIET_ICONS = {
    "vegan": '<path d="M4 20c1-9 8-15 17-15-.5 10-8 16-17 15z"/><path d="M4 20l10-11"/>',
    "vegetarian": '<path d="M8 21l-4-4c-1-1-1-2 0-3l9-9 7 7-9 9c-1 1-2 1-3 0z"/><path d="M15 6c1-1 3-1 4 0 .5.5.5 1.5 0 2L17 9.5"/><path d="M19 5c0-1 .5-2 1.5-2"/>',
    "pescatarian": '<path d="M3 12c0-3 4-6.5 9-6.5S19.5 9 19.5 12s-2.5 6.5-7.5 6.5S3 15 3 12z"/><path d="M19.5 9l3-3v12l-3-3"/><circle cx="15" cy="11" r="1" fill="currentColor"/>',
    "gluten_free": '<path d="M12 3v18"/><path d="M12 7c2-2 4.5-2 5.5-1-.5 2.5-3 4-5.5 4"/><path d="M12 7c-2-2-4.5-2-5.5-1 .5 2.5 3 4 5.5 4"/><path d="M12 13c2-2 4.5-2 5.5-1-.5 2.5-3 4-5.5 4"/><path d="M12 13c-2-2-4.5-2-5.5-1 .5 2.5 3 4 5.5 4"/><path d="M4 20L20 4" stroke-width="2.5"/>',
    "lactose_free": '<path d="M9 2h6v3l1.8 2.5V21a1 1 0 0 1-1 1H8.2a1 1 0 0 1-1-1V7.5L9 5V2z"/><path d="M7.2 9h9.6"/><path d="M9.5 14h5"/><path d="M4 20L20 4" stroke-width="2.5"/>',
    "nut_free": '<path d="M12 3c-3 0-5 2.5-5 5 0 2 1 3 1 5s-1 3-1 5c0 1.5 2 3 5 3s5-1.5 5-3c0-2-1-3-1-5s1-3 1-5c0-2.5-2-5-5-5z"/><path d="M9 10c2 .5 4 .5 6 0"/><path d="M9 15c2 .5 4 .5 6 0"/><path d="M4 20L20 4" stroke-width="2.5"/>',
    "sugar_free": '<rect x="5" y="5" width="14" height="14" rx="2"/><circle cx="9" cy="9" r=".7" fill="currentColor"/><circle cx="15" cy="9" r=".7" fill="currentColor"/><circle cx="9" cy="15" r=".7" fill="currentColor"/><circle cx="15" cy="15" r=".7" fill="currentColor"/><circle cx="12" cy="12" r=".7" fill="currentColor"/><path d="M4 20L20 4" stroke-width="2.5"/>',
    "low_carb": '<path d="M3 12c0-3 3-5 9-5s9 2 9 5v5a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1z"/><path d="M8 11v3"/><path d="M12 11v3"/><path d="M16 11v3"/>',
    "keto": '<path d="M12 3c-3.5 0-6 3-6 8s2.5 10 6 10 6-5 6-10-2.5-8-6-8z"/><ellipse cx="12" cy="13" rx="2.6" ry="3.6" fill="currentColor"/>',
    "halal": '<path d="M17 4a8 8 0 1 0 0 16 7 7 0 0 1 0-16z"/><path d="M19 7l.8 1.7L21.5 9l-1.7.6L19 11.5l-.8-1.9L16.5 9l1.7-.3z" fill="currentColor"/>',
    "kosher": '<path d="M12 3l3.5 6h-7z"/><path d="M12 21l-3.5-6h7z"/><path d="M2.5 9h19"/><path d="M2.5 15h19"/>',
    "spicy": '<path d="M15 3.5c-1 1.5-1 3 0 4.5" stroke-width="2"/><path d="M15 8c-5 0-9 4-9 9 0 2 1 3 3 3 5 0 11-4 11-10 0-1.5-2-2-5-2z"/>',
    "organic": '<circle cx="12" cy="12" r="9"/><path d="M7 15c2-6 6-8 10-8-1 6-4 10-10 10z"/><path d="M7 17l5-5"/>',
}
DIET_FALLBACK = '<circle cx="12" cy="12" r="9"/><path d="M8 12l3 3 5-6"/>'
import re

PKG_ICONS = os.path.join(HERE, "node_modules")


def pkg_icon(pkg, name, cls="", style="", sw=2, fill=False):
    """Icon straight from the npm package (lucide-static / simple-icons)."""
    with open(f"{PKG_ICONS}/{pkg}/icons/{name}.svg", encoding="utf-8") as f:
        s = f.read().strip()
    s = re.sub(r"\s+", " ", s)
    s = s[s.index("<svg"):]
    s = s.replace('width="24" height="24" ', "")
    s = re.sub(r'\sclass="[^"]*"', "", s, count=1)
    s = s.replace("<svg ", f'<svg class="{cls}" ' + (f'style="{style}" ' if style else ""), 1)
    if fill:
        s = s.replace("<svg ", '<svg fill="currentColor" ', 1)
    if sw != 2:
        s = s.replace('stroke-width="2"', f'stroke-width="{sw}"')
    return s


def svg(name, cls="", style="", sw=2):
    return pkg_icon("lucide-static", name, cls, style, sw)


def brand(name, cls=""):
    return pkg_icon("simple-icons", name, cls, fill=True)


def diet_svg(code, cls, style=""):
    inner = DIET_ICONS.get(code, DIET_FALLBACK)
    return (f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" class="{cls}"'
            + (f' style="{style}"' if style else "") + f'>{inner}</svg>')


def allergen_svg(code, cls):
    inner = ALLERGEN_ICONS.get(code, ALLERGEN_FALLBACK)
    return (f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" class="{cls}">{inner}</svg>')


def social_row():
    """Contacts (except map coords) as icon buttons under the hero subtitle;
    each opens the service in a new tab (or the native app for tel:)."""
    items = []
    if R.get("phone"):
        items.append((svg("phone", "h-5 w-5"), f"tel:{R['phone'].replace(' ', '')}", R["phone"]))
    if R.get("whatsapp"):
        items.append((brand("whatsapp", "h-5 w-5"), f"https://wa.me/{R['whatsapp'].replace('+', '').replace(' ', '')}", R["whatsapp"]))
    if R.get("instagram"):
        items.append((brand("instagram", "h-5 w-5"), f"https://instagram.com/{R['instagram']}", "@" + R["instagram"]))
    if R.get("vkontakte"):
        items.append((brand("vk", "h-5 w-5"), f"https://vk.com/{R['vkontakte']}", "@" + R["vkontakte"]))
    if not items:
        return ""
    links = "".join(
        f'<a href="{e(href)}" rel="noopener" class="hero-social" aria-label="{e(label)}">{ic}</a>'
        for ic, href, label in items)
    return f'\n      <div class="flex gap-3">{links}</div>'


def tfield(rec, field, lang):
    tr = (rec.get("translations") or {}).get(lang) or {}
    return tr.get(field) or rec.get(field) or ""


def price(amount):
    amt = float(amount)
    s = f"{amt:.2f}".rstrip("0").rstrip(".")
    return f"{s} €"


def e(s):
    return html.escape(str(s), quote=True)


def page(lang, title, body, extra_head=""):
    pm = LOC[lang]
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow">
<title>{e(title)}</title>
<link rel="stylesheet" href="../assets/menu.css?v=5">
<link rel="stylesheet" href="../assets/style.css?v=16">
{extra_head}</head>
<body>
{body}
<script src="../assets/enhance.js?v=7" defer></script>
</body>
</html>
"""


# ---------------------------------------------------------------- home

def hero_block(lang):
    title = R["title"]
    desc = R["description"]
    scale = R.get("titleScale") or "large"
    title_cls = {"small": "text-3xl", "medium": "text-4xl"}.get(scale, "text-5xl")
    desc_cls = {"small": "text-base", "medium": "text-lg"}.get(scale, "text-xl")
    return f"""
  <div class="flex-1 relative overflow-hidden min-h-[50vh]">
    <video src="{e(R['source'])}" autoplay muted loop playsinline preload="metadata"
      class="absolute inset-0 w-full h-full object-cover"></video>
    <div class="absolute inset-0 bg-black/40 z-[2]"></div>
    <div class="absolute inset-0 z-10 flex items-center justify-center px-[8%]">
      <div class="max-w-[440px] w-full flex flex-col items-center text-center gap-4">
        {social_row()}
        <h1 class="{title_cls} font-black text-white break-words mt-2">{e(title)}</h1>
        <p class="{desc_cls} text-white/90">{e(desc)}</p>
        <a href="reserve.html" class="hero-cta mt-2">{svg("calendar-days", "h-5 w-5")}{e(LOC[lang]["reserve"])}</a>
        <a href="menu.html" class="hero-cta">{e(OPEN_MENU_LABEL[lang])}{svg("arrow-right", "h-5 w-5")}</a>
      </div>
    </div>
    <a href="language.html" class="lang-fab" aria-label="{e(LOC[lang]["language"])}">{svg("globe", "h-5 w-5")}</a>
  </div>"""


def nav_block(lang, reserve_href="reserve.html"):
    pm = LOC[lang]
    return f"""
  <nav class="bg-white">
    <a href="{reserve_href}" class="border-t border-gray-300/25 flex justify-center px-[8%]">
      <span class="max-w-[440px] w-full py-[22px] flex items-center gap-3 text-black font-semibold">
        {svg("calendar-days", "h-5 w-5")}{e(pm["reserve"])}
      </span>
    </a>
  </nav>"""


def cta_block(lang, menu_href="menu.html"):
    pm = LOC[lang]
    return f"""
  <a href="{menu_href}" class="flex justify-center px-[8%]" style="background-color:{ACCENT}">
    <span class="max-w-[440px] w-full py-8 flex items-center justify-between text-white font-bold uppercase text-xl">
      {e(pm["onlineMenu"])}{svg("arrow-right", "h-6 w-6", sw=3)}
    </span>
  </a>"""


def home(lang):
    body = f'<div class="h-dvh flex flex-col">{hero_block(lang)}{nav_block(lang)}{cta_block(lang)}</div>'
    return page(lang, R["title"], body)


def main_page(lang):
    """Main page: full-viewport video background with centered hero content
    (contacts, title, description, Book a Table, Open Menu). The menu lives on
    its own page (menu.html); nothing else is appended here."""
    body = f'<section id="top" class="h-dvh flex flex-col">{hero_block(lang)}</section>'
    return page(lang, R["title"], body, '<link rel="prefetch" href="language.html">')


LANG_NAMES = {"en": "English", "es": "Español", "ru": "Русский"}


def language_page(lang):
    pm = LOC[lang]
    rows = "".join(
        f'<a href="../{M}/index.html" class="flex justify-center">'
        f'<span class="max-w-[440px] w-full py-3 flex items-center gap-3 text-lg font-semibold {"text-black" if M == lang else "text-gray-400"}">'
        f'<span class="lang-chip shrink-0 text-sm font-bold uppercase tracking-wide">{M}</span>{e(LANG_NAMES[M])}'
        + ('<span class="ml-auto text-sm font-bold uppercase tracking-wide text-black">\u2713</span>' if M == lang else "")
        + f'</span></a>'
        for M in LANGS)
    body = f"""
<div class="min-h-dvh flex flex-col">
  <header class="shrink-0 flex flex-col justify-end px-5 sticky top-0 z-20" style="min-height:65px;background-color:#262626">
    <div class="max-w-[440px] w-full flex items-center gap-2 mx-auto py-1.5" style="min-height:65px">
      <a href="index.html" class="p-2 -ml-2 text-white shrink-0" aria-label="Back">{svg("arrow-left", "h-6 w-6")}</a>
      <h1 class="flex-1 min-w-0 text-center text-lg font-semibold text-white leading-tight">{e(pm["language"])}</h1>
      <div class="shrink-0 w-10"></div>
    </div>
  </header>
  <div class="flex-1 bg-white">
    <div class="px-5">
      <div class="max-w-[440px] mx-auto pt-3">{rows}</div>
    </div>
  </div>
</div>"""
    return page(lang, pm["language"], body,
                "".join(f'<link rel="prefetch" href="../{M}/index.html">' for M in LANGS))


# ---------------------------------------------------------------- menu
def menu_body(lang, back_href="index.html", embed=False):
    pm = LOC[lang]
    is_leaf = lambda c: not c["isGroup"]
    leaf_ids = {c["id"] for c in CATS if is_leaf(c)}
    cats_with_items = [c for c in CATS if is_leaf(c) and any(i["categoryId"] == c["id"] for i in ITEMS)]

    tabs = "".join(
        f'<a href="#cat-{c["id"]}" role="tab" data-cat="{c["id"]}" '
        f'{"aria-current=\"true\" " if n == 0 else ""}'
        f'class="menu-tab relative px-4 py-3 text-sm font-semibold whitespace-nowrap shrink-0 min-h-[44px]">{e(tfield(c, "name", lang))}</a>'
        for n, c in enumerate(cats_with_items))

    sections = ""
    for c in cats_with_items:
        items = [i for i in ITEMS if i["categoryId"] == c["id"]]
        rows = ""
        for it in items:
            name = tfield(it, "name", lang)
            desc = tfield(it, "description", lang)
            diets = it.get("diets") or []
            allergens = it.get("allergens") or []
            img = ""
            if it.get("imageUrl"):
                img = (f'<div class="relative aspect-square w-full min-[440px]:rounded-lg overflow-hidden">'
                       f'<div class="absolute inset-0 bg-gray-200"></div>'
                       f'<img src="{e(it["imageUrl"])}" alt="{e(name)}" loading="lazy" decoding="async" '
                       f'class="absolute inset-0 w-full h-full object-cover"></div>')
            diet_row = ""
            if diets:
                diet_row = ('<div class="mb-2 flex flex-wrap items-center gap-2">'
                            + "".join(diet_svg(d, "w-[18px] h-[18px]", f'color:{ACCENT}') for d in diets)
                            + "</div>")
            price_html = (f'<span class="font-bold text-lg shrink-0 text-black">{e(price(it["price"]))}</span>'
                          if float(it["price"]) > 0 else "")
            desc_html = f'<p class="mt-2 text-sm text-gray-500 whitespace-pre-line">{e(desc)}</p>' if desc else ""
            all_row = ""
            if allergens:
                all_row = ('<div class="mt-2 flex flex-wrap gap-x-3 gap-y-1">'
                           + "".join(
                               f'<span class="text-sm text-gray-500 inline-flex items-center gap-1" title="{e(LOC[lang]["allergenNames"].get(a, a))}">'
                               + allergen_svg(a, "w-4 h-4 shrink-0")
                               + f'<span class="leading-none">{e(LOC[lang]["allergenNames"].get(a, a))}</span></span>'
                               for a in allergens)
                           + "</div>")
            rows += (f'<article class="item" data-diet="{e(" ".join(diets))}">{img}'
                     f'<div class="{"p-5" if img else "px-5 pb-5"}">{diet_row}'
                     f'<div class="flex justify-between items-start gap-4">'
                     f'<h3 class="font-semibold text-lg text-black flex-1 min-w-0">{e(name)}</h3>{price_html}</div>'
                     f'{desc_html}{all_row}</div></article>\n')
        sections += (f'<section id="cat-{c["id"]}" class="space-y-5">{rows}</section>\n')

    back_html = (f'<a href="{back_href}" class="p-2 -ml-2 text-white shrink-0" aria-label="Back">{svg("arrow-left", "h-6 w-6")}</a>'
                 if not embed else '<div class="shrink-0 w-10"></div>')
    header = "" if embed else f"""  <header class="shrink-0 flex flex-col justify-end px-5" style="min-height:65px;background-color:#262626">
    <div class="max-w-[440px] w-full flex items-center gap-2 mx-auto py-1.5" style="min-height:65px">
      {back_html}
      <h1 class="flex-1 min-w-0 text-center text-lg font-semibold text-white leading-tight">{e(pm["onlineMenu"])}</h1>
      <div class="shrink-0 w-10"></div>
    </div>
  </header>"""
    body = f"""
{header}
<div class="sticky top-0 z-20">
  <div class="flex justify-center relative" style="background-color:#fff">
    <div class="absolute bottom-0 left-0 right-0 h-px" style="background-color:#e5e7eb"></div>
    <div role="tablist" class="flex gap-2 px-5 overflow-x-auto hide-scrollbar max-w-[440px] w-full mx-auto">{tabs}</div>
  </div>
</div>
<div class="feedwrap flex-1" style="background-color:#fff">
  <div class="flex justify-center px-0 min-[440px]:px-5">
    <div class="max-w-[440px] w-full space-y-5 pt-5 min-[440px]:pt-5 pb-[60vh]">{sections}</div>
  </div>
</div>"""
    return body


def menu_page(lang):
    return page(lang, LOC[lang]["onlineMenu"], menu_body(lang))


# ---------------------------------------------------------------- contacts
def contacts_inner(lang, back_href):
    pm = LOC[lang]
    rows = []
    if R.get("phone"):
        rows.append(("phone", R["phone"], f"tel:{R['phone'].replace(' ', '')}"))
    if R.get("whatsapp"):
        rows.append(("whatsapp", R["whatsapp"], f"https://wa.me/{R['whatsapp'].replace('+', '').replace(' ', '')}"))
    if R.get("instagram"):
        rows.append(("instagram", "@" + R["instagram"], f"https://instagram.com/{R['instagram']}"))
    if R.get("x") and R.get("y"):
        rows.append(("map-pin", f"{R['x']}, {R['y']}", f"https://maps.google.com/?q={R['x']},{R['y']}"))
    def icon(ic):
        return brand(ic, "h-5 w-5 shrink-0") if ic in ("whatsapp", "instagram", "vk") \
            else svg(ic, "h-5 w-5 shrink-0")
    links = "".join(
        f'<a href="{e(href)}" class="border-t border-gray-100 flex justify-center px-[8%]">'
        f'<span class="max-w-[440px] w-full py-[22px] flex items-center gap-3 text-black font-semibold break-all">'
        f'{icon(ic)}{e(label)}</span></a>' for ic, label, href in rows)
    return f"""
  <header class="shrink-0 flex flex-col justify-end px-5 sticky top-0 z-20" style="min-height:56px;background-color:{ACCENT}">
    <div class="min-h-14 max-w-[440px] w-full flex items-center gap-2 mx-auto py-1.5">
      <a href="{back_href}" class="p-2 -ml-2 text-white shrink-0" aria-label="Back">{svg("arrow-left", "h-6 w-6")}</a>
      <h1 class="flex-1 min-w-0 text-center text-base font-semibold text-white leading-tight">{e(pm["contacts"])}</h1>
      <div class="shrink-0 w-10 flex justify-end">
        <a href="language.html" class="p-2 -mr-2 text-white" aria-label="{e(pm["language"])}">{svg("globe", "h-5 w-5")}</a>
      </div>
    </div>
  </header>
  <div class="flex-1 bg-white">
    <div class="flex justify-center px-0 min-[440px]:px-5">
      <div class="max-w-[440px] w-full pt-5">{links}</div>
    </div>
  </div>"""


def contacts(lang):
    return page(lang, LOC[lang]["contacts"], f'<div class="min-h-dvh flex flex-col">{contacts_inner(lang, "index.html")}</div>')


def contacts_section(lang):
    return f'<section id="contacts" class="bg-white border-t border-gray-200">{contacts_inner(lang, "#top")}</section>'


# ---------------------------------------------------------------- reserve
def _mins(t):
    h, m = t.split(":")[:2]
    return int(h) * 60 + int(m)


def slot_list():
    sched = (R.get("reservationSchedule") or [{}])[0]
    frm, to = sched.get("from") or "10:00", sched.get("to") or "23:00"
    step = int(R.get("reservationSlotMinutes") or 90)
    lf, lt = sched.get("lunchFrom"), sched.get("lunchTo")
    out = []
    t = _mins(frm)
    while t + step <= _mins(to):
        if not (lf and lt and t < _mins(lt) and t + step > _mins(lf)):
            out.append(f"{t // 60:02d}:{t % 60:02d}")
        t += step
    return out


def reserve_inner(lang, back_href):
    pm = LOC[lang]
    pr = PR[lang]
    slots = "".join(
        f'<label class="chip"><input type="radio" name="slot" value="{s}"><span>{s}</span></label>'
        for s in slot_list())
    guest_max = min(8, int(R.get("eventMaxGuestsPerBooking") or 8))
    guests = "".join(
        f'<label class="chip"><input type="radio" name="guests" value="{n}"{" checked" if n == 2 else ""}>\n<span>{n}</span></label>'
        for n in range(1, guest_max + 1))
    return f"""
  <header class="shrink-0 flex flex-col justify-end px-5 sticky top-0 z-20" style="min-height:65px;background-color:#262626">
    <div class="max-w-[440px] w-full flex items-center gap-2 mx-auto py-1.5" style="min-height:65px">
      <a href="{back_href}" class="p-2 -ml-2 text-white shrink-0" aria-label="Back">{svg("arrow-left", "h-6 w-6")}</a>
      <h1 class="flex-1 min-w-0 text-center text-lg font-semibold text-white leading-tight">{e(pm["reserve"])}</h1>
      <div class="shrink-0 w-10"></div>
    </div>
  </header>
  <div class="flex-1 bg-white">
    <div class="px-5">
      <div class="max-w-[440px] mx-auto pt-3">
      <form class="reserve-form space-y-5 pb-8" method="get" action="#">
        <div>
          <span class="block text-base font-semibold text-black mb-2">{e(pr["selectDate"])}</span>
          <input name="date" type="date" required class="field">
        </div>
        <div>
          <span class="block text-base font-semibold text-black mb-2">{e(pr["selectTime"])}</span>
          <div class="chip-grid">{slots}</div>
        </div>
        <div>
          <span class="block text-base font-semibold text-black mb-2">{e(pr["selectGuests"])}</span>
          <div class="chip-grid">{guests}</div>
        </div>
        <div>
          <span class="block text-base font-semibold text-gray-700 mb-1">{e(pr["name"])}</span>
          <input name="name" required class="field">
        </div>
        <div>
          <span class="block text-base font-semibold text-gray-700 mb-1">{e(pr["phone"].split(" (")[0])}</span>
          <input name="phone" type="tel" required class="field">
        </div>
        <button type="submit" class="reserve-submit">{e(pr["submit"])}</button>
      </form>
      <div id="reserve-success" class="hidden pt-10 text-center">
        <h3 class="text-2xl font-bold text-black">{e(pr["success"])}</h3>
        <p class="text-gray-600 mt-2">{e(pr["successAuto"])}</p>
        <a href="{back_href}" class="inline-block mt-4 px-5 py-3 rounded-lg text-white font-semibold" style="background-color:#262626">{e(pr["back"])}</a>
      </div>
      </div>
    </div>
  </div>"""


def reserve(lang):
    return page(lang, LOC[lang]["reserve"], f'<div class="min-h-dvh flex flex-col">{reserve_inner(lang, "index.html")}</div>')


def reserve_section(lang):
    return f'<section id="reserve" class="bg-white border-t border-gray-200">{reserve_inner(lang, "#top")}</section>'


for lang in LANGS:
    d = os.path.join(OUT, lang)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w").write(main_page(lang))
    open(os.path.join(d, "language.html"), "w").write(language_page(lang))
    open(os.path.join(d, "menu.html"), "w").write(menu_page(lang))
    open(os.path.join(d, "contacts.html"), "w").write(contacts(lang))
    open(os.path.join(d, "reserve.html"), "w").write(reserve(lang))
print("ok", OUT)