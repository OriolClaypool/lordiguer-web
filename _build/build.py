#!/usr/bin/env python3
"""Genera la web de L'Ordiguer.

Executa des de l'arrel del projecte:  python3 _build/build.py

Llegeix les pàgines de _build/pages, els articles de _build/diari i els blocs
compartits de _build/parts, i escriu els .html finals a l'arrel, a més del
mapa del lloc (sitemap.xml), robots.txt i la llista de fotos pendents.
Només fa servir la biblioteca estàndard de Python.
"""

import datetime
import hashlib
import html
import json
import pathlib
import re
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "_build"

SITE = {
    "name": "L’Ordiguer Estudi",
    "base": "https://lordiguer.cat",
    # Correu de l’estudi: surt al peu, a Contacte, a l’avís legal i a les dades per a Google.
    "email": "hola@lordiguer.cat",
    # Adreça on FormSubmit envia els dos formularis (Contacte i Configura). Ja està activada.
    # Si hi poses hola@lordiguer.cat, el primer missatge que arribi demanarà activar-la des d’aquell correu.
    "email_formulari": "agenciaordiguer@gmail.com",
    # Telèfon de l’estudi, amb WhatsApp Business, tal com s’ha de veure: "+34 600 00 00 00".
    # Mentre sigui buit, no surt enlloc: ni al peu, ni a Contacte, ni el botó fix del mòbil.
    "telefon": "",
    "whatsapp": True,  # el número té WhatsApp Business
    # Titular de la web per a l’avís legal (/privacitat/): nom i cognoms, NIF i domicili.
    # Mentre en falti algun, la frase surt sense aquestes dades i el generador ho avisa.
    "titular": "Oriol Cazorla Argenté",
    "nif": "77749931H",
    "domicili": "Av. Reina Elisenda, 5, 08695 Bagà",
    # Fundadors, per a les dades estructurades (JSON-LD).
    "fundadors": [("Oriol", "Vídeo, xarxes i web"), ("Paula", "Fotografia")],
    # Comptes d’Instagram, sense @. El de l’Estudi surt al peu, a Contacte i a les dades per a Google;
    # el de la Comunitat, a la pàgina de la Comunitat i al peu. Mentre l’Estudi no en tingui, deixa-ho buit.
    "instagram_estudi": "estudiordiguer",
    "instagram_comunitat": "lordiguer",
    "description": (
        "Estudi creatiu i agència de contingut en català. Fotografia, vídeo, "
        "xarxes i web per a turisme rural, productors, cooperatives, restaurants "
        "i comerç de proximitat de Catalunya."
    ),
}

# Preus. Tot surt d’aquí: el bloc «Preus» de Serveis i les preguntes «Quant costa?».
# A les pàgines: {{preu:clau}} és el preu d’ara (el d’obertura mentre duri; després, el normal),
# {{preu-normal:clau}} és el normal i <x-obertura>…</x-obertura> només surt durant l’obertura.
# Quan s’acabi l’obertura (o arribin els cinc primers projectes), posa "activa": False i torna a generar la web.
OBERTURA = {"activa": True, "fins": datetime.date(2027, 3, 31), "fins_text": "31 de març del 2027",
            "fins_text_es": "31 de marzo de 2027", "descompte": 20}
PREUS = {
    "per-comencar": {"normal": 490, "obertura": 390},
    "foto-video": {"normal": 890, "obertura": 710},
    "complet": {"normal": 1190, "obertura": 950},
    "xarxes": {"normal": 340},
    "video": {"normal": 1450},
}

NAV = [
    ("serveis", "Serveis", "/serveis/"),
    ("portfolio", "Portfolio", "/portfolio/"),
    ("diari", "Guies", "/diari/"),
    ("qui-som", "Qui som", "/qui-som/"),
]

SECTORS = [
    ("Turisme rural", "/turisme-rural/", "Cases rurals, masies i petits hotels."),
    ("Productors i cellers", "/productors/", "Cellers, formatgeries, obradors i finques."),
    ("Cooperatives", "/cooperatives/", "Cooperatives agràries i agrupacions de productors."),
    ("Restaurants", "/restaurants/", "Cuina de territori i de km 0."),
    ("Comerç de proximitat", "/comerc-proximitat/", "Botigues de producte local i obradors."),
]

SERVICES = [
    ("Fotografia", "/fotografia/", "Espais, producte, retrat i reportatge."),
    ("Vídeo", "/video/", "Reportatge, marca i peces per a xarxes."),
    ("Xarxes socials", "/xarxes-socials/", "Estratègia, contingut i publicació."),
    ("Disseny web", "/disseny-web/", "Webs a mida, ràpides i ben posicionades."),
]

# Pàgines de temporada que surten al peu, a la columna de serveis. Treu-les quan acabi la campanya.
SEASONAL = [
    ("Campanya de Nadal", "/campanya-de-nadal/", ""),
]

# Casos del portfolio. Surten al peu de la versió en castellà i a les crides «Cas següent».
CASES = [
    ("El Permanyer", "/portfolio/el-permanyer/", "Turisme rural · Fotografia, vídeo i perfil"),
    ("La panera de Nadal d’Arrela’t", "/portfolio/panera-de-nadal-arrelat/", "Producte local · Fotografia"),
]

# ---------------------------------------------------------------- castellà
# Les pàgines en castellà són a _build/es/pages (blocs compartits a _build/es/parts). Cada una diu a
# "alt" quina és la seva pàgina en català: el generador hi posa l’hreflang recíproc (ca, es i x-default).
NAV_ES = [
    ("serveis", "Servicios", "/es/servicios/"),
    ("portfolio", "Casos", "/es/#casos"),
]
SECTORS_ES = [
    ("Turismo rural", "/es/turismo-rural/", "Casas rurales, masías y pequeños hoteles."),
    ("Productores y bodegas", "/es/productores/", "Bodegas, queserías, obradores y fincas."),
    ("Cooperativas", "/es/cooperativas/", "Cooperativas agrarias y agrupaciones de productores."),
    ("Restaurantes", "/es/restaurantes/", "Cocina de territorio y de km 0."),
    ("Comercio de proximidad", "/es/comercio-de-proximidad/", "Tiendas de producto local y obradores."),
]
CASES_ES = [
    ("El Permanyer", "/es/portfolio/el-permanyer/", "Turismo rural · Fotografía, vídeo y perfil"),
    ("La cesta de Navidad de Arrela’t", "/es/portfolio/cesta-de-navidad-arrelat/", "Producto local · Fotografía"),
]

# Textos de la capçalera, el peu i el formulari en cada idioma.
UI = {
    "ca": {
        "home": "/", "home_label": "Inici", "contact": "/contacte/", "cta": "Parlem",
        "logo_label": "L’Ordiguer Estudi, inici", "nav_label": "Principal", "menu": "Menú",
        "close": "Tanca", "menu_label": "Menú mòbil", "skip": "Salta al contingut",
        "crumbs": "Ruta", "copy": "Copia", "footer_label": "Peu de pàgina",
        "footer_lead": "Si el teu projecte comparteix aquesta mirada, ens agradarà conèixer-ne la història.",
        "legal": "Avís legal i privacitat", "made": "Fet amb cura al territori català.",
        "big": "Parlem", "big_label": "Parlem?", "view": "Veure", "phone": "Telèfon i WhatsApp",
        "wa_fix": "WhatsApp", "wa_fix_label": "Escriu-nos per WhatsApp",
        "wa_text": "Hola! Us escric des de lordiguer.cat.",
        "lang_other": "es", "lang_short": "ES", "lang_long": "Castellano", "lang_title": "Versión en castellano",
    },
    "es": {
        "home": "/es/", "home_label": "Inicio", "contact": "/es/contacto/", "cta": "Hablemos",
        "logo_label": "L’Ordiguer Estudi, inicio", "nav_label": "Principal", "menu": "Menú",
        "close": "Cerrar", "menu_label": "Menú móvil", "skip": "Saltar al contenido",
        "crumbs": "Ruta", "copy": "Copiar", "footer_label": "Pie de página",
        "footer_lead": "Si tu proyecto comparte esta mirada, nos gustará conocer su historia.",
        "legal": "Aviso legal y privacidad", "made": "Hecho con cuidado en el territorio catalán.",
        "big": "Hablemos", "big_label": "¿Hablemos?", "view": "Ver", "phone": "Teléfono y WhatsApp",
        "wa_fix": "WhatsApp", "wa_fix_label": "Escríbenos por WhatsApp",
        "wa_text": "¡Hola! Os escribo desde lordiguer.cat.",
        "lang_other": "ca", "lang_short": "CA", "lang_long": "Català", "lang_title": "Versió en català",
    },
}

# Pàgines amb el botó fix de WhatsApp al mòbil (només surt si hi ha telèfon a SITE):
# les de servei i de sector, en català i en castellà, i les de servei de cada comarca.
WA_PAGES = ({href for _, href, _ in SECTORS + SERVICES + SEASONAL + SECTORS_ES}
            | {"/serveis/", "/es/servicios/"})

# Adreces de la web anterior que ara redirigeixen a la pàgina nova.
REDIRECTS = {
    "serveis.html": "/serveis/",
    "portfolio.html": "/portfolio/",
    "comunitat.html": "/comunitat/",
    "contacte.html": "/contacte/",
    "arxiu.html": "/diari/",
    "mapa.html": "/comunitat/",
    "client.html": "/portfolio/",
}

ARROW = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
         'stroke-width="1.5" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"></path></svg>')

# Icones de línia pròpies (48 × 48). La classe "acc" és l'accent terracota.
ICONS = {
    "fotografia": '<path d="M7 17.5h7.5l3-5.5h13l3 5.5H41a2 2 0 0 1 2 2V37a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V19.5a2 2 0 0 1 2-2z"/><circle cx="24" cy="28" r="7.5"/><circle class="acc" cx="24" cy="28" r="3.5"/><circle class="dot" cx="37" cy="22.5" r="1.3"/>',
    "video": '<rect x="5" y="14" width="29" height="21" rx="2.5"/><path d="M34 21.5l9-5.5v17l-9-5.5z"/><circle class="acc" cx="11" cy="20" r="2.2"/><path d="M11 29.5h17"/>',
    "xarxes-socials": '<rect x="13" y="4.5" width="22" height="39" rx="4"/><path d="M21.5 8.5h5"/><rect class="acc" x="17" y="14" width="6.5" height="6.5"/><rect x="24.5" y="14" width="6.5" height="6.5"/><rect x="17" y="21.5" width="6.5" height="6.5"/><rect x="24.5" y="21.5" width="6.5" height="6.5"/><path d="M17 33h14"/><circle class="dot" cx="24" cy="38.5" r="1.3"/>',
    "disseny-web": '<rect x="4.5" y="9" width="39" height="30" rx="3"/><path d="M4.5 16h39"/><circle class="dot" cx="9" cy="12.5" r="1"/><circle class="dot" cx="12.5" cy="12.5" r="1"/><circle class="dot" cx="16" cy="12.5" r="1"/><rect class="acc" x="9.5" y="20.5" width="14" height="10"/><path d="M28 21.5h10.5M28 25.5h10.5M28 29.5h7M9.5 34.5h29"/>',
    "turisme-rural": '<path d="M5 22.5L24 8l19 14.5"/><path d="M9.5 19.5V40h29V19.5"/><path d="M31.5 13.7V8.5h4.5v8.6"/><path class="acc" d="M20 40v-7.5a4 4 0 0 1 8 0V40z"/><rect x="13.5" y="24" width="5" height="5"/><rect x="29.5" y="24" width="5" height="5"/>',
    "productors": '<path d="M15.5 5.5h4v7.5c2.8 1.6 4 4 4 7v20.5a1.5 1.5 0 0 1-1.5 1.5h-9a1.5 1.5 0 0 1-1.5-1.5V20c0-3 1.2-5.4 4-7z"/><rect class="acc" x="11.5" y="25" width="12" height="8"/><rect x="27" y="22" width="15" height="20" rx="2.5"/><rect x="28" y="17.5" width="13" height="4.5" rx="1"/><path d="M30.5 30h8"/>',
    "cooperatives": '<circle cx="13" cy="17" r="4"/><circle cx="35" cy="17" r="4"/><circle class="acc" cx="24" cy="14.5" r="4.8"/><path d="M5 36v-2.5A7.5 7.5 0 0 1 12.5 26H14a7.5 7.5 0 0 1 4.6 1.6"/><path d="M43 36v-2.5A7.5 7.5 0 0 0 35.5 26H34a7.5 7.5 0 0 0-4.6 1.6"/><path d="M14.5 40v-3.5a9.5 9.5 0 0 1 19 0V40"/>',
    "restaurants": '<circle cx="24" cy="25" r="11.5"/><circle class="acc" cx="24" cy="25" r="5.5"/><path d="M6 9v8.5a3 3 0 0 0 3 3V41M9 9v8M12 9v8.5a3 3 0 0 1-3 3"/><path d="M42 9c-3 2.5-4.5 7-4.5 12H42v20"/>',
    "comerc-proximitat": '<path d="M6.5 18.5L10 10h28l3.5 8.5z"/><path d="M16.5 10l-1.2 8.5M24 10v8.5M31.5 10l1.2 8.5"/><path d="M6.5 18.5a4.375 4.375 0 0 0 8.75 0a4.375 4.375 0 0 0 8.75 0a4.375 4.375 0 0 0 8.75 0a4.375 4.375 0 0 0 8.75 0"/><path d="M9 23v17h30V23"/><rect class="acc" x="13" y="27" width="10" height="7.5"/><path d="M28 40V28h7v12"/>',
    "parlar": '<path d="M8 9h32a3 3 0 0 1 3 3v17a3 3 0 0 1-3 3H21l-8 7v-7H8a3 3 0 0 1-3-3V12a3 3 0 0 1 3-3z"/><circle class="acc" cx="16" cy="20.5" r="2"/><circle class="acc" cx="24" cy="20.5" r="2"/><circle class="acc" cx="32" cy="20.5" r="2"/>',
    "escoltar": '<circle class="acc" cx="11" cy="24" r="3.2"/><path d="M18.5 16.5a10.5 10.5 0 0 1 0 15"/><path d="M25 11a18 18 0 0 1 0 26"/><path d="M31.5 5.5a25.5 25.5 0 0 1 0 37"/>',
    "entendre": '<path d="M4 24c5-8.5 12-13 20-13s15 4.5 20 13c-5 8.5-12 13-20 13S9 32.5 4 24z"/><circle cx="24" cy="24" r="7"/><circle class="acc" cx="24" cy="24" r="3"/>',
    "pin": '<path d="M24 43s-13-12.6-13-23a13 13 0 0 1 26 0c0 10.4-13 23-13 23z"/><circle class="acc" cx="24" cy="20" r="5"/>',
    "temps": '<path d="M14 6h20M14 42h20"/><path d="M16 6c0 10 8 12 8 18s-8 8-8 18M32 6c0 10-8 12-8 18s8 8 8 18"/><path class="acc" d="M19 39c1.5-4 4-6 5-6s3.5 2 5 6z"/><circle class="dot" cx="24" cy="27" r="1"/>',
    "calendari": '<rect x="6" y="9" width="36" height="32" rx="3"/><path d="M6 17h36M15 5v8M33 5v8"/><rect class="acc" x="27" y="27" width="8" height="7"/><path d="M13 24h4M22 24h4M31 24h4M13 31h4M22 31h4"/>',
}
ICON_FOR_HREF = {
    "/fotografia/": "fotografia", "/video/": "video", "/xarxes-socials/": "xarxes-socials",
    "/disseny-web/": "disseny-web", "/turisme-rural/": "turisme-rural", "/productors/": "productors",
    "/cooperatives/": "cooperatives", "/restaurants/": "restaurants", "/comerc-proximitat/": "comerc-proximitat",
    "/es/turismo-rural/": "turisme-rural", "/es/productores/": "productors", "/es/cooperativas/": "cooperatives",
    "/es/restaurantes/": "restaurants", "/es/comercio-de-proximidad/": "comerc-proximitat",
}


def icon(name, extra=""):
    return (f'<svg class="icon{extra}" viewBox="0 0 48 48" aria-hidden="true" focusable="false">'
            f'{ICONS[name]}</svg>')


def icon_for(href):
    """Icona d’un enllaç de servei o sector (també els de les pàgines locals)."""
    for key, name in ICON_FOR_HREF.items():
        if href == key or (href.startswith("/on-treballem/") and href.endswith(key)):
            return name
    return None


def add_icons(body):
    """Posa la icona que toca a les files de serveis i a les targetes de sector."""
    def svc(m):
        name = icon_for(m.group(2))
        if not name:
            return m.group(0)
        return f'{m.group(1)}<span class="svc__name"><span class="svc__icon">{icon(name)}</span>'
    body = re.sub(r'(<a class="svc__link" href="([^"]+)">)\s*<span class="svc__name">', svc, body)

    def card(m):
        name = icon_for(m.group(2))
        if not name:
            return m.group(0)
        return (f'<a class="link-card link-card--icon" href="{m.group(2)}">'
                f'<span class="link-card__icon">{icon(name)}</span>')
    body = re.sub(r'(<a class="link-card" href="([^"]+)">)', card, body)
    return re.sub(r"\{\{icon:([a-z-]+)\}\}", lambda m: icon(m.group(1)), body)

TODAY = datetime.date.today()
SLOTS = {}  # slot -> {ratio, label, pages, status}
ALTERNATES = {}  # adreça -> {"ca": adreça en català, "es": adreça en castellà}
PAGE_IDS = {}  # adreça -> id de la pàgina (per a les imatges per compartir)


# ---------------------------------------------------------------- utilities

def esc(text):
    return html.escape(str(text), quote=True)


def plain(text):
    """Text sense etiquetes HTML, per a metadades i dades estructurades."""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", html.unescape(text)).strip()
    return re.sub(r" ([.,;:])", r"\1", text)


def asset_version(rel):
    path = ROOT / rel
    if not path.exists():
        return "0"
    return hashlib.md5(path.read_bytes()).hexdigest()[:8]


def read_source(path):
    """Separa el bloc de metadades (JSON dins d'un comentari) del cos HTML."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"\s*<!--\s*(\{.*?\})\s*-->\s*", text, re.S)
    if not m:
        raise SystemExit(f"Falten les metadades a {path}")
    try:
        meta = json.loads(m.group(1))
    except json.JSONDecodeError as err:
        raise SystemExit(f"Metadades mal escrites a {path}: {err}")
    meta["_src"] = path
    return meta, text[m.end():]


def out_path(url_path):
    if url_path.endswith(".html"):
        return ROOT / url_path.lstrip("/")
    return ROOT / url_path.strip("/") / "index.html" if url_path != "/" else ROOT / "index.html"


def lastmod(meta):
    if meta.get("updated"):
        return meta["updated"]
    if meta.get("date"):
        src_date = datetime.date.fromtimestamp(meta["_src"].stat().st_mtime).isoformat()
        return max(meta["date"], src_date)
    return datetime.date.fromtimestamp(meta["_src"].stat().st_mtime).isoformat()


# ---------------------------------------------------------------- image slots

def parse_attrs(raw):
    attrs = {}
    for m in re.finditer(r'([a-z-]+)(?:="([^"]*)")?', raw):
        attrs[m.group(1)] = m.group(2) if m.group(2) is not None else True
    return attrs


def find_media(slot):
    img = None
    sm = None
    for ext in ("webp", "jpg", "jpeg", "png"):
        p = ROOT / "assets" / "img" / f"{slot}.{ext}"
        if p.exists():
            img = f"/assets/img/{slot}.{ext}"
            psm = ROOT / "assets" / "img" / f"{slot}-sm.{ext}"
            if psm.exists():
                sm = f"/assets/img/{slot}-sm.{ext}"
            break
    video = None
    p = ROOT / "assets" / "video" / f"{slot}.mp4"
    if p.exists():
        video = f"/assets/video/{slot}.mp4"
    return img, sm, video


def render_slot(attrs, page_path):
    slot = attrs["slot"]
    ratio = attrs.get("ratio", "4/5")
    alt = attrs.get("alt", "")
    label = attrs.get("label", alt)
    eager = "eager" in attrs
    wants_video = "video" in attrs
    img, sm, video = find_media(slot)

    info = SLOTS.setdefault(slot, {"ratio": ratio, "label": label, "pages": set(),
                                   "video": wants_video})
    info["pages"].add(page_path)

    if wants_video and video:
        info["status"] = "vídeo"
        poster = f' poster="{img}"' if img else ""
        return (f'<video class="fill" autoplay muted loop playsinline preload="metadata"{poster} '
                f'aria-label="{esc(alt)}"><source src="{video}" type="video/mp4"></video>')
    if img:
        info["status"] = "foto"
        try:
            w, h = (float(x) for x in ratio.split("/"))
        except ValueError:
            w, h = 4.0, 5.0
        width = 1600 if w >= h else 1200
        height = round(width * h / w)
        loading = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
        sizes = attrs.get("sizes") or ("(max-width: 760px) 94vw, 1088px" if w > h else "(max-width: 760px) 94vw, 540px")
        srcset = f' srcset="{sm} 800w, {img} {width}w" sizes="{sizes}"' if sm else ""
        return (f'<img class="fill" src="{img}"{srcset} alt="{esc(alt)}" width="{width}" height="{height}" '
                f'{loading} decoding="async">')
    info.setdefault("status", "pendent")
    variant = int(hashlib.md5(slot.encode()).hexdigest(), 16) % 4
    return (f'<div class="ph ph--v{variant} fill" role="img" aria-label="{esc(alt)}">'
            f'<span class="ph__label">{esc(label)}</span></div>')


def expand_slots(body, page_path):
    body = re.sub(r"<x-img\s+([^>]*)></x-img>",
                  lambda m: render_slot(parse_attrs(m.group(1)), page_path), body)
    return hide_pending(body, page_path)


# Contenidors d’una foto: si la foto és pendent, s’amaga tot el contenidor (amb el peu de foto).
PENDING_BOX = re.compile(r'<(?:figure|div|a)\b[^>]*?\bclass="(?:[^"]*\s)?'
                         r'(?:hero-media|plate|frame|person__media|feature__media|post-card__cover|case-card__media|sector-card__media|archive-card)(?=[\s"])')


def hide_pending(body, page_path):
    """Marca amb .is-pending el contenidor de cada foto pendent. A la web publicada no es veu;
    en local (localhost), sí, per revisar on aniran les fotos (vegeu assets/js/site.js)."""
    for ph in reversed(list(re.finditer(r'<div class="ph ', body))):
        boxes = list(PENDING_BOX.finditer(body, 0, ph.start()))
        if not boxes:
            print(f"Avís: a {page_path} hi ha una foto pendent fora d’un contenidor conegut; es veurà el requadre.")
            continue
        box = boxes[-1]
        tag = box.group(0)
        i = tag.rindex('class="') + len('class="')
        body = body[:box.start()] + tag[:i] + "is-pending " + tag[i:] + body[box.end():]
    return body


# ---------------------------------------------------------------- shared blocks

SECTORS_BENTO = {
    "ca": {
        "more": "Veure el sector",
        "top": [
            {
                "n": "01",
                "title": "Turisme rural",
                "href": "/turisme-rural/",
                "icon": "turisme-rural",
                "slot": "el-permanyer-esmorzar-pedra",
                "alt": "Taula d’esmorzar al sol davant el mur de pedra d’una casa rural",
                "text": "Cases rurals, masies i petits hotels que volen ensenyar com es viu l’estada i reforçar la reserva directa.",
                "items": [
                    "Fotografia horitzontal (Booking i web) i vertical",
                    "Reels d’un dia a la casa amb llum natural",
                    "Perfil d’Instagram ordenat i fitxa de Google",
                ],
            },
            {
                "n": "02",
                "title": "Productors i cellers",
                "href": "/productors/",
                "icon": "productors",
                "slot": "panera-arrelat-vi-herba",
                "alt": "Ampolla de vi Ça Liula sobre vímet trenat entre l’herba al sol",
                "text": "Cellers, formatgeries, obradors i finques que volen mostrar d’on surt el que elaboren i qui hi ha darrere.",
                "items": [
                    "Fotografia d’envàs, finca i elaboració",
                    "Campanyes de temporada i lots de venda",
                    "Web de catàleg i venda directa",
                ],
            },
        ],
        "bottom": [
            {
                "n": "03",
                "title": "Restaurants",
                "href": "/restaurants/",
                "icon": "restaurants",
                "text": "Cuina de territori, km 0 i cases de menjar que volen ensenyar el plat i la sala sense aturar el servei.",
                "items": [
                    "Plats, sala i equip amb llum de dia",
                    "Fitxa de Google Maps i ressenyes al dia",
                    "Web ràpida amb carta en text i reserves",
                ],
            },
            {
                "n": "04",
                "title": "Cooperatives",
                "href": "/cooperatives/",
                "icon": "cooperatives",
                "text": "Cooperatives agràries, DOP i agrupacions que donen una mateixa veu a moltes famílies i finques.",
                "items": [
                    "Banc d’imatges de socis, finques i collites",
                    "Vídeo documental i peces per a xarxes",
                    "Web institucional i agrobotiga",
                ],
            },
            {
                "n": "05",
                "title": "Comerç de proximitat",
                "href": "/comerc-proximitat/",
                "icon": "comerc-proximitat",
                "text": "Botigues de producte local, fleques, queviures i obradors amb tracte propi darrere del taulell.",
                "items": [
                    "Fotografia d’aparador, producte i equip",
                    "Horaris i fotos actuals a Google Maps",
                    "Lots, encàrrecs i campanya de Nadal",
                ],
            },
        ],
    },
    "es": {
        "more": "Ver el sector",
        "top": [
            {
                "n": "01",
                "title": "Turismo rural",
                "href": "/es/turismo-rural/",
                "icon": "turisme-rural",
                "slot": "el-permanyer-esmorzar-pedra",
                "alt": "Mesa de desayuno al sol frente al muro de piedra de una casa rural",
                "text": "Casas rurales, masías y pequeños hoteles que quieren enseñar cómo se vive la estancia y reforzar la reserva directa.",
                "items": [
                    "Fotografía horizontal (Booking y web) y vertical",
                    "Reels de un día en la casa con luz natural",
                    "Perfil de Instagram ordenado y ficha de Google",
                ],
            },
            {
                "n": "02",
                "title": "Productores y bodegas",
                "href": "/es/productores/",
                "icon": "productors",
                "slot": "panera-arrelat-vi-herba",
                "alt": "Botella de vino Ça Liula sobre mimbre trenzado entre la hierba al sol",
                "text": "Bodegas, queserías, obradores y fincas que quieren mostrar de dónde sale lo que elaboran y quién está detrás.",
                "items": [
                    "Fotografía de envase, finca y elaboración",
                    "Campañas de temporada y lotes de venta",
                    "Web de catálogo y venta directa",
                ],
            },
        ],
        "bottom": [
            {
                "n": "03",
                "title": "Restaurantes",
                "href": "/es/restaurantes/",
                "icon": "restaurants",
                "text": "Cocina de territorio, km 0 y casas de comidas que quieren enseñar el plato y la sala sin parar el servicio.",
                "items": [
                    "Platos, sala y equipo con luz de día",
                    "Ficha de Google Maps y reseñas al día",
                    "Web rápida con carta en texto y reservas",
                ],
            },
            {
                "n": "04",
                "title": "Cooperativas",
                "href": "/es/cooperativas/",
                "icon": "cooperatives",
                "text": "Cooperativas agrarias, DOP y agrupaciones que dan una misma voz a muchas familias y fincas.",
                "items": [
                    "Banco de imágenes de socios, fincas y cosechas",
                    "Vídeo documental y piezas para redes",
                    "Web institucional y agrotienda",
                ],
            },
            {
                "n": "05",
                "title": "Comercio de proximidad",
                "href": "/es/comercio-de-proximidad/",
                "icon": "comerc-proximitat",
                "text": "Tiendas de producto local, panaderías, ultramarinos y obradores con trato propio detrás del mostrador.",
                "items": [
                    "Fotografía de escaparate, producto y equipo",
                    "Horarios y fotos actuales en Google Maps",
                    "Lotes, encargos y campaña de Navidad",
                ],
            },
        ],
    },
}


def sectors_bento(lang="ca"):
    data = SECTORS_BENTO["es" if lang == "es" else "ca"]
    more = data["more"]

    def items_list(items):
        return '<span class="sector-card__list">' + "".join(f"<span>{esc(x)}</span>" for x in items) + "</span>"

    top_html = []
    for s in data["top"]:
        top_html.append(
            f'<li data-reveal><a class="sector-card sector-card--photo" href="{s["href"]}">'
            f'<span class="sector-card__media"><x-img slot="{s["slot"]}" ratio="2/3" alt="{esc(s["alt"])}" label="{esc(s["title"])}"></x-img></span>'
            f'<span class="sector-card__body">'
            f'<span class="sector-card__head"><span class="sector-card__n">{s["n"]}</span><span class="sector-card__icon">{icon(s["icon"])}</span></span>'
            f'<span class="sector-card__title">{esc(s["title"])}</span>'
            f'<span class="sector-card__text">{esc(s["text"])}</span>'
            f'{items_list(s["items"])}'
            f'<span class="sector-card__more">{esc(more)} {ARROW}</span>'
            f'</span></a></li>'
        )

    bot_html = []
    for s in data["bottom"]:
        bot_html.append(
            f'<li data-reveal><a class="sector-card" href="{s["href"]}">'
            f'<span class="sector-card__body">'
            f'<span class="sector-card__head"><span class="sector-card__n">{s["n"]}</span><span class="sector-card__icon">{icon(s["icon"])}</span></span>'
            f'<span class="sector-card__title">{esc(s["title"])}</span>'
            f'<span class="sector-card__text">{esc(s["text"])}</span>'
            f'{items_list(s["items"])}'
            f'<span class="sector-card__more">{esc(more)} {ARROW}</span>'
            f'</span></a></li>'
        )

    return (
        '<div class="sectors-bento">'
        '<ul class="sectors-bento__top">' + "".join(top_html) + "</ul>"
        '<ul class="sectors-bento__bottom">' + "".join(bot_html) + "</ul>"
        "</div>"
    )


def link_cards(items, current=None, extra_class="", places=False):
    cards = []
    for title, href, text in items:
        if href == current:
            continue
        cards.append(
            f'<li><a class="link-card" href="{href}">'
            f'<span class="link-card__title">{esc(title)} {ARROW}</span>'
            f'<span class="link-card__text">{esc(text)}</span></a></li>')
    if places:
        return '<ul class="link-grid link-grid--places">' + "".join(cards) + "</ul>"
    cols = len(cards)
    return f'<ul class="link-grid link-grid--n{cols} {extra_class}" style="--cols: {cols}">' + "".join(cards) + "</ul>"


def format_date(iso):
    months = ["gener", "febrer", "març", "abril", "maig", "juny", "juliol", "agost",
              "setembre", "octubre", "novembre", "desembre"]
    d = datetime.date.fromisoformat(iso)
    month = months[d.month - 1]
    prep = "d’" if month[0] in "aeiou" else "de "
    return f"{d.day} {prep}{month} de {d.year}"


def reading_minutes(body):
    words = len(plain(body).split())
    return max(1, round(words / 200))


TOPICS = {
    "turisme-rural": "Cases rurals",
    "restaurants": "Restaurants",
    "productors": "Productors i cellers",
    "comerc": "Comerç",
    "fotografia": "Fotografia",
    "xarxes": "Instagram i xarxes",
    "web": "Web i Google",
    "nadal": "Nadal",
}

HOME_GUIDE_IDS = [
    "fitxa-de-google-del-teu-negoci",
    "perfil-instagram-casa-rural-tres-posts-fixos",
    "que-ha-de-tenir-web-restaurant",
    "fotografiar-lots-de-nadal",
]


def topics_html(a):
    names = [TOPICS[t] for t in a.get("tags", []) if t in TOPICS]
    if not names:
        return ""
    return '<p class="topics">' + "".join(f"<span>{esc(n)}</span>" for n in names) + "</p>"


SECTOR_TOPICS = {"turisme-rural", "restaurants", "productors", "comerc"}


def primary_topic(a):
    tags = a.get("tags", [])
    sec = next((t for t in tags if t in SECTOR_TOPICS), None)
    key = sec or next((t for t in tags if t in TOPICS), None)
    if not key:
        return "Guia", "terra"
    tone = "sage" if key in SECTOR_TOPICS else "terra"
    return TOPICS[key], tone


def guide_card(a, num=None, heading="h3"):
    tags = " ".join(a.get("tags", []))
    label, tone = primary_topic(a)
    num_html = f'<span class="guide-card__n">Guia {num:02d}</span>' if num is not None else f'<span class="guide-card__n">{esc(a.get("category", "Guia"))}</span>'
    secondary = [TOPICS[t] for t in a.get("tags", []) if t in TOPICS and TOPICS[t] != label][:2]
    extra_tags = "".join(f'<span class="guide-card__subtag">{esc(x)}</span>' for x in secondary)
    return (
        f'<article class="guide-card guide-card--{tone}" data-tags="{tags}">'
        f'<a class="guide-card__link" href="{a["path"]}">'
        f'<div class="guide-card__meta">{num_html}'
        f'<span class="guide-card__tag guide-card__tag--{tone}">{esc(label)}</span>'
        f'{extra_tags}'
        f'<span class="guide-card__time">{a["minutes"]} min</span></div>'
        f'<{heading} class="guide-card__title">{esc(a["title"])}</{heading}>'
        f'<p class="guide-card__excerpt">{esc(a["description"])}</p>'
        f'<span class="guide-card__more">Llegir la guia {ARROW}</span>'
        f'</a></article>'
    )


def guide_grid(articles, cols=2, numbered=False):
    cards = [guide_card(a, num=(i + 1 if numbered else None)) for i, a in enumerate(articles)]
    return f'<div class="guide-grid guide-grid--{cols}">' + "".join(cards) + "</div>"


def diari_home(articles, limit=4):
    by_id = {a["id"]: a for a in articles}
    chosen = [by_id[gid] for gid in HOME_GUIDE_IDS if gid in by_id]
    for a in articles:
        if len(chosen) >= limit:
            break
        if a not in chosen:
            chosen.append(a)
    rows = []
    for i, a in enumerate(chosen[:limit], start=1):
        label, tone = primary_topic(a)
        rows.append(
            f'<li><a class="guide-row" href="{a["path"]}">'
            f'<span class="guide-row__n">{i:02d}</span>'
            f'<span class="guide-row__tag guide-card__tag--{tone}">{esc(label)}</span>'
            f'<span class="guide-row__main">'
            f'<strong class="guide-row__title">{esc(a["title"])}</strong>'
            f'<span class="guide-row__desc">{esc(a["description"])}</span>'
            f'</span>'
            f'<span class="guide-row__end"><span class="guide-row__time">{a["minutes"]} min</span>'
            f'<span class="svc__arrow" aria-hidden="true">{ARROW}</span></span>'
            f'</a></li>'
        )
    return '<ol class="guide-index">' + "".join(rows) + "</ol>"


def diari_index(articles):
    counts = {k: sum(1 for a in articles if k in a.get("tags", [])) for k in TOPICS}
    chips = ['<button class="filter" type="button" data-filter="*" aria-pressed="true">Tot '
             f'<span class="filter__n">{len(articles)}</span></button>']
    for key, label in TOPICS.items():
        if counts[key]:
            chips.append(f'<button class="filter" type="button" data-filter="{key}" aria-pressed="false">'
                         f'{esc(label)} <span class="filter__n">{counts[key]}</span></button>')
    return f"""<div class="filters-bar">
  <h2 class="eyebrow" id="tots-els-articles">Filtra per tipus de negoci o tema</h2>
  <div class="filters" role="group" aria-label="Filtra les guies per negoci o tema">{''.join(chips)}</div>
</div>
{guide_grid(articles, cols=2, numbered=True)}
<p class="filters__empty" hidden>No hi ha cap guia d’aquest tema.</p>"""


def article_cards(articles, limit):
    return diari_home(articles, limit)


def article_rows(articles):
    return guide_grid(articles, cols=3, numbered=False)


def ig_url(handle):
    return f"https://www.instagram.com/{handle}/"


def ig_link(handle, label):
    return f'<a href="{ig_url(handle)}" rel="noopener">{label} · @{handle}</a>'


def obertura_activa():
    return OBERTURA["activa"] and datetime.date.today() <= OBERTURA["fins"]


def euros(n):
    return f"{n:,}".replace(",", ".") + "\u00a0€"


def preu(clau, quin=None):
    if clau not in PREUS:
        raise SystemExit(f"No trobo el preu «{clau}» (vegeu PREUS a build.py)")
    p = PREUS[clau]
    if quin is None:
        quin = "obertura" if obertura_activa() and "obertura" in p else "normal"
    return euros(p[quin])


def fill_prices(body, lang="ca"):
    body = re.sub(r"\{\{preu:([a-z-]+)\}\}", lambda m: preu(m.group(1)), body)
    body = re.sub(r"\{\{preu-normal:([a-z-]+)\}\}", lambda m: preu(m.group(1), "normal"), body)
    body = body.replace("{{obertura-fins}}", OBERTURA["fins_text_es" if lang == "es" else "fins_text"])
    body = body.replace("{{descompte}}", f"{OBERTURA['descompte']}\u00a0%")
    if obertura_activa():
        return re.sub(r"</?x-obertura>", "", body)
    return re.sub(r"<x-obertura>.*?</x-obertura>", "", body, flags=re.S)


def phone_digits():
    """El telèfon només amb xifres i el prefix (34…), per als enllaços tel: i wa.me."""
    digits = re.sub(r"\D", "", SITE.get("telefon", ""))
    if digits and len(digits) == 9:
        digits = "34" + digits
    return digits


def whatsapp_url(lang="ca"):
    if not (SITE.get("telefon") and SITE.get("whatsapp")):
        return ""
    from urllib.parse import quote
    return f"https://wa.me/{phone_digits()}?text={quote(UI[lang]['wa_text'])}"


def phone_block(lang="ca", cls="contact-direct"):
    """Telèfon i WhatsApp de l’estudi. Sense número a SITE, no surt res."""
    if not SITE.get("telefon"):
        return ""
    tel = f'<a href="tel:+{phone_digits()}">{esc(SITE["telefon"])}</a>'
    wa = ""
    if SITE.get("whatsapp"):
        label = "Escriu-nos per WhatsApp" if lang == "ca" else "Escríbenos por WhatsApp"
        wa = f' <a class="text-link" href="{whatsapp_url(lang)}" rel="noopener">{label} {ARROW}</a>'
    return f'<p class="{cls}"><span class="{cls.split()[-1]}__label">{UI[lang]["phone"]}</span> {tel}{wa}</p>'


def holder_sentence():
    """Primera frase de l’avís legal, amb les dades fiscals de SITE quan hi són totes."""
    t, n, d = SITE.get("titular"), SITE.get("nif"), SITE.get("domicili")
    if t and n and d:
        de = "d’" if t[:1].lower() in "aeiouàèéíïòóúüh" else "de "
        return f"Aquesta web, lordiguer.cat, és {de}{esc(t)}, amb NIF {esc(n)} i domicili a {esc(d)}."
    missing = [k for k, v in (("titular", t), ("NIF", n), ("domicili", d)) if not v]
    print(f"Avís: a l’avís legal hi falten dades del titular ({', '.join(missing)}); omple-les a SITE.")
    return ("Aquesta web, lordiguer.cat, és de L’Ordiguer Estudi."
            f' <span class="is-pending local-note">Falta a SITE: {", ".join(missing)}.</span>')


def expand_parts(body, ctx):
    lang = ctx.get("lang", "ca")

    def part(m):
        attrs = parse_attrs(m.group(1))
        name = attrs["name"]
        if name == "sectors":
            sector_paths = {href for _, href, _ in SECTORS + SECTORS_ES}
            if ctx.get("path") in sector_paths:
                return link_cards(SECTORS_ES if lang == "es" else SECTORS, ctx.get("path"))
            return sectors_bento(lang)
        if name == "sectors-bento":
            return sectors_bento(lang)
        if name == "services":
            return link_cards(SERVICES, ctx.get("path"))
        if name == "cases":
            return link_cards(CASES_ES if lang == "es" else CASES, ctx.get("path"))
        if name == "telefon":
            return phone_block(lang)
        if name == "whatsapp-btn":
            url = whatsapp_url(lang)
            if not url:
                return ""
            label = "O escriu-nos per WhatsApp" if lang == "ca" else "O escríbenos por WhatsApp"
            return f'<a class="text-link" href="{url}" rel="noopener">{label} {ARROW}</a>'
        if name == "titular":
            return holder_sentence()
        if name == "diari-cards" or name == "diari-home":
            return article_cards(ctx["articles"], int(attrs.get("limit", 4)))
        if name == "diari-index":
            return diari_index(ctx["articles"])
        if name == "diari-list":
            arts = ctx["articles"]
            if attrs.get("tag"):
                arts = [a for a in arts if attrs["tag"] in a.get("tags", [])]
            return article_rows(arts)
        if name == "email":
            return SITE["email"]
        if name == "instagram-estudi":
            handle = SITE["instagram_estudi"]
            return f"<p>{ig_link(handle, 'Instagram')}</p>" if handle else ""
        if name == "comarca-options":
            return comarca_options()
        path = SRC / "parts" / f"{name}.html"
        if lang == "es" and (SRC / "es" / "parts" / f"{name}.html").exists():
            path = SRC / "es" / "parts" / f"{name}.html"
        if not path.exists():
            raise SystemExit(f"No trobo el bloc {name} ({path})")
        return path.read_text(encoding="utf-8")
    for _ in range(3):  # blocs dins de blocs
        body = re.sub(r"<x-part\s+([^>]*)></x-part>", part, body)
    body = body.replace("{{ig-comunitat-url}}", ig_url(SITE["instagram_comunitat"]))
    body = body.replace("{{ig-comunitat}}", SITE["instagram_comunitat"])
    body = body.replace("{{ig-estudi-url}}", ig_url(SITE["instagram_estudi"]))
    body = body.replace("{{ig-estudi}}", SITE["instagram_estudi"])
    body = body.replace("{{email-formulari}}", SITE["email_formulari"])
    return fill_prices(body.replace("{{email}}", SITE["email"]).replace("{{arrow}}", ARROW), lang)


# ---------------------------------------------------------------- layout

def lang_link(meta, where="header"):
    """Enllaç a la mateixa pàgina en l’altre idioma, si n’hi ha."""
    lang = meta.get("lang", "ca")
    alts = ALTERNATES.get(meta["path"])
    if not alts:
        return ""
    t = UI[lang]
    other = t["lang_other"]
    href = alts[other]
    if where == "menu":
        return f'<a class="menu__lang" href="{href}" hreflang="{other}" lang="{other}">{t["lang_long"]}</a>'
    return (f'<a class="lang-link" href="{href}" hreflang="{other}" lang="{other}" '
            f'title="{t["lang_title"]}">{t["lang_short"]}</a>')


def header_html(meta):
    current = meta.get("nav")
    lang = meta.get("lang", "ca")
    t = UI[lang]
    nav = NAV_ES if lang == "es" else NAV
    links = []
    for key, label, href in nav:
        cur = ' aria-current="page"' if key == current else ""
        links.append(f'<a href="{href}"{cur}>{label}</a>')
    cta_cur = ' aria-current="page"' if current == "contacte" else ""
    mobile = "".join(f'<a href="{href}">{label}</a>' for _, label, href in nav)
    sub = "Estudi"
    return f"""<header class="site-header" id="capcalera">
  <div class="site-header__inner">
    <a class="logo" href="{t['home']}" aria-label="{t['logo_label']}">
      <span class="logo__name">L’Ordiguer</span>
      <span class="logo__bar" aria-hidden="true"></span>
      <span class="logo__sub">{sub}</span>
    </a>
    <nav class="nav" aria-label="{t['nav_label']}">
      {''.join(links)}
    </nav>
    <div class="site-header__end">
      {lang_link(meta)}
      <a class="cta-link" href="{t['contact']}"{cta_cur}>{t['cta']}</a>
      <button class="menu-btn" id="obre-menu" type="button" aria-expanded="false" aria-controls="menu-mobil">
        {t['menu']}
        <span class="menu-btn__lines" aria-hidden="true"><span></span><span></span></span>
      </button>
    </div>
  </div>
</header>
<div class="menu" id="menu-mobil" hidden>
  <div class="menu__top">
    <span class="logo">
      <span class="logo__name">L’Ordiguer</span>
      <span class="logo__bar" aria-hidden="true"></span>
      <span class="logo__sub">{sub}</span>
    </span>
    <button class="menu__close" id="tanca-menu" type="button">{t['close']}</button>
  </div>
  <nav class="menu__links" aria-label="{t['menu_label']}">
    <a href="{t['home']}">{t['home_label']}</a>
    {mobile}
    <a class="is-cta" href="{t['contact']}">{t['cta']}</a>
  </nav>
  {lang_link(meta, "menu")}
</div>"""


def footer_instagram():
    links = []
    if SITE["instagram_estudi"]:
        links.append(ig_link(SITE["instagram_estudi"], "Estudi"))
    links.append(ig_link(SITE["instagram_comunitat"], "Comunitat"))
    return "".join(f'<p class="footer__small">{l}</p>' for l in links)


def footer_html(lang="ca"):
    t = UI[lang]

    def col(title, items):
        lis = "".join(f'<li><a href="{href}">{esc(label)}</a></li>' for label, href, _ in items)
        return f'<div><p class="footer__h">{title}</p><ul>{lis}</ul></div>'
    if lang == "es":
        where = "Terrassa y Bagà · Cataluña"
        cols = (col("Sectores", SECTORS_ES)
                + col("Casos", CASES_ES)
                + col("L’Ordiguer", [("Servicios", "/es/servicios/", ""), ("Contacto", "/es/contacto/", ""),
                                     ("Web en catalán", "/", "")]))
    else:
        where = "Terrassa i Bagà · Catalunya"
        studio = [("Portfolio", "/portfolio/", ""), ("Comunitat", "/comunitat/", ""),
                  ("Guies", "/diari/", ""), ("On treballem", "/on-treballem/", ""),
                  ("Qui som", "/qui-som/", ""), ("Contacte", "/contacte/", ""),
                  ("Configura el projecte", "/configura/", "")]
        cols = col('Sectors', SECTORS) + col('Serveis', SERVICES + SEASONAL) + col('L’Ordiguer', studio)
    return f"""<footer class="site-footer">
  <div class="site-footer__inner">
    <div class="footer__top">
      <div class="footer__brand">
        <p class="footer__mark">L’Ordiguer <span>Estudi</span></p>
        <p class="footer__where">{where}</p>
        <p class="footer__lead">{t['footer_lead']}</p>
      </div>
      <div class="footer__contact">
        <div class="email">
          <span class="email__addr" data-email>{SITE['email']}</span>
          <button class="copy" type="button" data-copy>{t['copy']}</button>
        </div>
        {phone_block(lang, "footer__small footer__phone")}
        <div class="footer__socials">{footer_instagram()}</div>
      </div>
    </div>
    <nav class="footer__cols" aria-label="{t['footer_label']}">
      {cols}
    </nav>
    <div class="footer__bar">
      <span>© {TODAY.year} L’Ordiguer Estudi</span>
      <a href="/privacitat/">{t['legal']}</a>
      <span>{t['made']}</span>
    </div>
  </div>
</footer>"""


def wa_fixed(meta):
    """Botó fix i discret de WhatsApp al mòbil, a les pàgines de servei i de sector."""
    path = meta["path"]
    local_service = path.startswith(HUB) and path.rstrip("/").rsplit("/", 1)[-1] in SERVICE_KEYS
    if not (path in WA_PAGES or local_service):
        return ""
    url = whatsapp_url(meta.get("lang", "ca"))
    if not url:
        return ""
    t = UI[meta.get("lang", "ca")]
    return (f'<a class="wa-fix" href="{url}" rel="noopener" aria-label="{t["wa_fix_label"]}">'
            f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20l1.3-4A8 8 0 1 1 8 18.8z"/>'
            f'<path d="M9.2 8.6c.2 2.6 3 5.4 5.6 5.6l1-1.2-1.8-.9-.8.8c-1-.4-2-1.4-2.4-2.4l.8-.8-.9-1.8z"/></svg>'
            f'<span>{t["wa_fix"]}</span></a>')


def crumbs_html(crumbs, lang="ca"):
    if not crumbs:
        return ""
    t = UI[lang]
    items = [f'<li><a href="{t["home"]}">{t["home_label"]}</a></li>']
    for label, href in crumbs:
        if href:
            items.append(f'<li><a href="{href}">{esc(label)}</a></li>')
        else:
            items.append(f'<li aria-current="page">{esc(label)}</li>')
    return f'<nav class="crumbs" aria-label="{t["crumbs"]}"><ol>{"".join(items)}</ol></nav>'


def faq_entities(body):
    items = re.findall(r'<details class="faq__item">\s*<summary>(.*?)</summary>\s*<div class="faq__answer">(.*?)</div>\s*</details>', body, re.S)
    return [{"@type": "Question", "name": plain(q),
             "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in items]


BASE_COMARQUES = ["Berguedà", "Osona", "Lluçanès", "Vallès Occidental", "Barcelonès"]


def price_range():
    """Del graó més petit al més gran, amb els preus que es veuen ara a la web."""
    keys = ["per-comencar", "foto-video", "complet"]
    lo, hi = preu(keys[0]), preu(keys[-1])
    return f"{lo} – {hi}".replace(" ", " ")


def business_entity(org_id):
    base = SITE["base"]
    area = [{"@type": "AdministrativeArea", "name": "Catalunya"}]
    area += [{"@type": "AdministrativeArea", "name": n,
              "containedInPlace": {"@type": "AdministrativeArea", "name": "Catalunya"}} for n in BASE_COMARQUES]
    same = [ig_url(h) for h in (SITE["instagram_estudi"],) if h]
    entity = {
        "@type": "ProfessionalService",
        "@id": org_id,
        "name": SITE["name"],
        "alternateName": "L’Ordiguer",
        "url": base + "/",
        "logo": {"@type": "ImageObject", "url": base + "/assets/icons/icon-512.png",
                 "width": 512, "height": 512},
        "image": base + "/assets/og/default.png",
        "email": SITE["email"],
        "description": SITE["description"],
        "areaServed": area,
        "founder": [{"@type": "Person", "name": n, "jobTitle": role} for n, role in SITE["fundadors"]],
        "knowsLanguage": ["ca", "es"],
        "priceRange": price_range(),
        "sameAs": same,
    }
    if SITE.get("telefon"):
        entity["telephone"] = "+" + phone_digits()
    return entity


def structured_data(meta, url, body):
    base = SITE["base"]
    lang = meta.get("lang", "ca")
    org_id = base + "/#organitzacio"
    graph = [
        business_entity(org_id),
        {
            "@type": "WebSite",
            "@id": base + "/#web",
            "url": base + "/",
            "name": SITE["name"],
            "inLanguage": ["ca", "es"],
            "publisher": {"@id": org_id},
        },
    ]
    page = {
        "@type": meta.get("page_type", "WebPage"),
        "@id": url + "#pagina",
        "url": url,
        "name": plain(meta["title"]),
        "description": meta["description"],
        "inLanguage": lang,
        "isPartOf": {"@id": base + "/#web"},
        "about": {"@id": org_id},
    }
    crumbs = meta.get("crumbs")
    if crumbs:
        page["breadcrumb"] = {"@id": url + "#ruta"}
        elements = [{"@type": "ListItem", "position": 1, "name": UI[lang]["home_label"],
                     "item": base + UI[lang]["home"]}]
        for i, (label, href) in enumerate(crumbs, start=2):
            item = {"@type": "ListItem", "position": i, "name": label}
            item["item"] = base + href if href else url
            elements.append(item)
        graph.append({"@type": "BreadcrumbList", "@id": url + "#ruta", "itemListElement": elements})
    graph.append(page)

    service = meta.get("service")
    if service:
        entry = {
            "@type": "Service",
            "@id": url + "#servei",
            "name": service["name"],
            "serviceType": service.get("type", service["name"]),
            "description": meta["description"],
            "url": url,
            "provider": {"@id": org_id},
            "areaServed": service.get("area", {"@type": "AdministrativeArea", "name": "Catalunya"}),
            "availableLanguage": ["ca", "es"],
        }
        if service.get("audience"):
            entry["audience"] = {"@type": "BusinessAudience", "audienceType": service["audience"]}
        graph.append(entry)

    if meta.get("kind") == "article":
        rp = meta.get("real_photo")
        art_img = f"/assets/img/{rp['slot']}.jpg" if rp and (ROOT / "assets" / "img" / f"{rp['slot']}.jpg").exists() else og_image(meta)
        graph.append({
            "@type": "BlogPosting",
            "@id": url + "#article",
            "headline": meta["title"],
            "description": meta["description"],
            "datePublished": meta["date"],
            "dateModified": lastmod(meta),
            "inLanguage": lang,
            "articleSection": meta["category"],
            "wordCount": len(plain(body).split()),
            "mainEntityOfPage": {"@id": url + "#pagina"},
            "author": {"@id": org_id},
            "publisher": {"@id": org_id},
            "image": SITE["base"] + art_img,
        })

    faqs = faq_entities(body)
    if faqs:
        graph.append({"@type": "FAQPage", "@id": url + "#preguntes", "mainEntity": faqs,
                      "inLanguage": lang})

    data = {"@context": "https://schema.org", "@graph": graph}
    return json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")


def og_image(meta):
    ids = [meta["id"]]
    if meta.get("alt") in PAGE_IDS:  # una pàgina en castellà fa servir la imatge de la seva parella en català
        ids.append(PAGE_IDS[meta["alt"]])
    for page_id in ids:
        if (ROOT / "assets" / "og" / f"{page_id}.png").exists():
            return f"/assets/og/{page_id}.png"
    return "/assets/og/default.png"


def hreflang_links(meta):
    alts = ALTERNATES.get(meta["path"])
    if not alts:
        return ""
    base = SITE["base"]
    return (f'<link rel="alternate" hreflang="ca" href="{base}{alts["ca"]}">\n'
            f'<link rel="alternate" hreflang="es" href="{base}{alts["es"]}">\n'
            f'<link rel="alternate" hreflang="x-default" href="{base}{alts["ca"]}">\n')


def layout(meta, body):
    base = SITE["base"]
    lang = meta.get("lang", "ca")
    t = UI[lang]
    url = base + meta["path"]
    css_v = asset_version("assets/css/site.css")
    js_v = asset_version("assets/js/site.js")
    robots = '<meta name="robots" content="noindex, follow">\n' if meta.get("noindex") else ""
    og_type = "article" if meta.get("kind") == "article" else "website"
    og_title = meta.get("og_title", meta["title"])
    article_meta = ""
    if meta.get("kind") == "article":
        article_meta = (f'<meta property="article:published_time" content="{meta["date"]}">\n'
                        f'<meta property="article:section" content="{esc(meta["category"])}">\n')
    locale = "es_ES" if lang == "es" else "ca_ES"
    alt_locale = ""
    if ALTERNATES.get(meta["path"]):
        alt_locale = f'<meta property="og:locale:alternate" content="{"ca_ES" if lang == "es" else "es_ES"}">\n'
    ld = structured_data(meta, url, body)
    body_class = f'page-{meta["id"]}'
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(meta['title'])}</title>
<meta name="description" content="{esc(meta['description'])}">
<meta name="google-site-verification" content="oEAVnYSO-CpscZ7BsTSx1ffOWHXM_ok3HwmSdKp7LBQ">
<link rel="canonical" href="{url}">
{hreflang_links(meta)}{robots}<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="L’Ordiguer Estudi">
<meta property="og:locale" content="{locale}">
{alt_locale}<meta property="og:title" content="{esc(og_title)}">
<meta property="og:description" content="{esc(meta['description'])}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{base}{og_image(meta)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
{article_meta}<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#F6F3EE">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/icons/favicon-32.png">
<link rel="apple-touch-icon" href="/assets/icons/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="preload" href="/assets/fonts/libre-caslon-display-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/source-sans-3-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/css/site.css?v={css_v}">
<script>(function(d){{if(!window.matchMedia('(prefers-reduced-motion: reduce)').matches){{d.classList.add('js-anim');setTimeout(function(){{d.classList.remove('js-anim')}},2500)}}}})(document.documentElement)</script>
<script type="application/ld+json">
{ld}
</script>
</head>
<body class="{body_class}">
<a class="skip" href="#contingut">{t['skip']}</a>
<div class="progress" aria-hidden="true"><span id="progres"></span></div>
{header_html(meta)}
<main id="contingut">
{crumbs_html(meta.get('crumbs'), lang)}
{body}
</main>
{footer_html(lang)}
{wa_fixed(meta)}
<script src="/assets/vendor/gsap.min.js" defer></script>
<script src="/assets/vendor/ScrollTrigger.min.js" defer></script>
<script src="/assets/vendor/lenis.min.js" defer></script>
<script src="/assets/js/site.js?v={js_v}" defer></script>
</body>
</html>
"""


def slugify(text):
    text = unicodedata.normalize("NFD", plain(text).lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def add_heading_ids(body):
    """Dona un id a cada h2 de l’article i en retorna la llista per a l’índex."""
    toc = []

    def h2(m):
        attrs, text = m.group(1), m.group(2)
        if "id=" in attrs:
            return m.group(0)
        slug = slugify(text)
        toc.append((slug, plain(text)))
        return f'<h2{attrs} id="{slug}">{text}</h2>'
    body = re.sub(r"<h2([^>]*)>(.*?)</h2>", h2, body)
    return body, toc


def related(meta, articles, n=3):
    mine = set(meta.get("tags", []))
    others = [a for a in articles if a["path"] != meta["path"]]
    others.sort(key=lambda a: -len(mine & set(a.get("tags", []))))
    return others[:n]


def article_body(meta, body, articles):
    body, toc = add_heading_ids(body)
    more = ""
    rel = related(meta, articles)
    if rel:
        more = f"""<section class="section section--linen" aria-labelledby="mes-diari">
  <div class="section-head">
    <h2 class="eyebrow" id="mes-diari">Altres guies per al teu negoci</h2>
    <a class="text-link" href="/diari/">Totes les guies {ARROW}</a>
  </div>
  {guide_grid(rel, cols=3)}
</section>"""
    toc_html = ""
    if len(toc) > 2:
        items = "".join(f'<li><a href="#{slug}">{esc(text)}</a></li>' for slug, text in toc)
        toc_html = (f'<nav class="toc" aria-label="En aquesta guia"><p class="toc__h">En aquesta guia</p>'
                    f'<ol>{items}</ol></nav>')
    photo_html = ""
    rp = meta.get("real_photo")
    if rp:
        ratio = rp.get("ratio", "3/2")
        cap = esc(rp.get("caption", ""))
        cmeta = esc(rp.get("meta", "Cas real"))
        photo_html = (
            f'\n  <figure class="plate article-photo">'
            f'<div class="plate__media" style="aspect-ratio: {ratio}">'
            f'<x-img slot="{rp["slot"]}" ratio="{ratio}" alt="{esc(rp["alt"])}" label="{esc(rp["alt"])}" eager></x-img>'
            f'</div>'
            f'<figcaption><span class="caption">{cap}</span><span class="caption-meta">{cmeta}</span></figcaption>'
            f'</figure>'
        )
    closing = f"""<section class="closing" aria-labelledby="tancament-guia">
  <p class="eyebrow">L’Ordiguer Estudi</p>
  <h2 class="closing__title" id="tancament-guia">Prefereixes que ho fem nosaltres per al teu negoci?</h2>
  <p class="lead">En una trucada de 20 minuts revisem el teu cas i et diem per on començaríem i què costaria.</p>
  <a class="btn" href="/contacte/">Demana la trucada {ARROW}</a>
</section>"""
    return f"""<article class="article">
  <header class="article-head">
    <p class="post-meta" data-intro><span class="post-meta__cat">{esc(meta['category'])}</span><span>{meta['minutes']} min de lectura</span><span>{format_date(meta['date'])}</span></p>
    <h1 class="article-title">{meta['title']}</h1>
    <p class="article-lead" data-intro>{meta['description']}</p>
    {topics_html(meta)}
  </header>{photo_html}
  <div class="article-body">
    {toc_html}
    <div class="prose">
{body}
    </div>
  </div>
</article>
{more}
{closing}"""


def redirect_stub(target):
    url = SITE["base"] + target
    return f"""<!doctype html>
<html lang="ca">
<head>
<meta charset="utf-8">
<title>L’Ordiguer Estudi</title>
<link rel="canonical" href="{url}">
<meta name="robots" content="noindex, follow">
<meta http-equiv="refresh" content="0; url={target}">
</head>
<body>
<p>Aquesta pàgina s’ha traslladat a <a href="{target}">{url}</a>.</p>
</body>
</html>
"""


# ---------------------------------------------------------------- local pages
# Pàgines «On treballem»: una per comarca (dades a _build/comarques.json) i,
# per a les comarques base, una per servei (textos a _build/serveis-locals.json).

SERVICE_KEYS = ["fotografia", "video", "xarxes-socials", "disseny-web"]
SERVICE_NAMES = {"fotografia": "Fotografia", "video": "Vídeo",
                 "xarxes-socials": "Xarxes socials", "disseny-web": "Disseny web"}
SECTOR_BY_KEY = {href.strip("/"): (title, href) for title, href, _ in SECTORS}
HUB = "/on-treballem/"


def a_place(name):
    """«a» davant d’un nom de lloc: a Berga, al Vendrell, a la Seu d’Urgell."""
    if name.startswith("el "):
        return "al " + name[3:]
    if name.startswith("els "):
        return "als " + name[4:]
    return "a " + name


def de_place(name):
    """«de» davant d’un nom de lloc: de Berga, del Vendrell, d’Igualada."""
    if name.startswith("el "):
        return "del " + name[3:]
    if name.startswith("els "):
        return "dels " + name[4:]
    if unicodedata.normalize("NFD", name[0]).lower()[0] in "aeiou" or name[0] in "Hh":
        return "d’" + name
    return "de " + name


def join_ca(items):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " i " + items[-1]


def sort_key(name):
    return unicodedata.normalize("NFD", name).encode("ascii", "ignore").decode().lower()


def fit_title(*candidates):
    for title in candidates:
        if len(title) <= 65:
            return title
    return candidates[-1]


def capitals(c):
    return c.get("capitals", [c["capital"]])


def comarca_area(c):
    return {"@type": "AdministrativeArea", "name": c["name"],
            "containedInPlace": {"@type": "AdministrativeArea", "name": "Catalunya"}}


def svc_row(name, desc, href=None):
    head = f'<li class="svc"><span class="svc__rule" aria-hidden="true"></span>'
    inner = f'<span class="svc__name">{esc(name)}</span><span class="svc__desc">{desc}</span>'
    if href:
        return (f'{head}<a class="svc__link" href="{href}">{inner}'
                f'<span class="svc__arrow" aria-hidden="true">{ARROW}</span></a></li>')
    return f'{head}<div class="svc__link">{inner}</div></li>'


def faq_block(items):
    rows = "".join(
        f'\n      <details class="faq__item">\n        <summary>{q}</summary>\n'
        f'        <div class="faq__answer">{a}</div>\n      </details>' for q, a in items)
    return f"""<section class="section" aria-labelledby="preguntes">
  <div class="narrow">
    <h2 class="eyebrow section-label" id="preguntes">Preguntes freqüents</h2>
    <div class="faq">{rows}
    </div>
  </div>
</section>"""


def towns_block(c, label="Pobles on treballem"):
    towns = "".join(f"<li>{esc(t)}</li>" for t in c["towns"])
    return f"""<section class="section section--tight" aria-labelledby="pobles">
  <div class="narrow">
    <h2 class="eyebrow section-label" id="pobles">{label}</h2>
    <ul class="moments moments--places">{towns}</ul>
    <p class="lead">{esc(f"I a la resta {c['de']}{c['name']}.")}</p>
  </div>
</section>"""


def closing_block(c):
    return f"""<section class="closing" aria-labelledby="tancament">
  <p class="eyebrow">{esc(c['name'])}</p>
  <h2 class="closing__title" id="tancament">Tens un projecte {c['a']}{esc(c['name'])}?</h2>
  <p class="lead">Comencem per una trucada de 20 minuts per conèixer el negoci i dir-te com ho plantejaríem.</p>
  <a class="btn" href="/contacte/">Demana la trucada {ARROW}</a>
</section>"""


def comarca_page(c, by_slug, local):
    name, slug = c["name"], c["slug"]
    url = f"{HUB}{slug}/"
    caps = capitals(c)
    has_local = slug in local

    if has_local:
        title = fit_title(f"Fotografia, vídeo i xarxes {c['a']}{name} | L’Ordiguer Estudi",
                          f"Fotografia, vídeo i xarxes {c['a']}{name} | L’Ordiguer")
    else:
        cap = " i ".join(caps)
        title = fit_title(f"Fotografia i vídeo {a_place(cap)} i {c['a']}{name} | L’Ordiguer Estudi",
                          f"Fotografia i vídeo {a_place(cap)} i {c['a']}{name} | L’Ordiguer",
                          f"Fotografia, vídeo i xarxes {c['a']}{name} | L’Ordiguer Estudi",
                          f"Fotografia, vídeo i xarxes {c['a']}{name} | L’Ordiguer")
    towns = c["towns"]
    description = ""
    for n in (4, 3, 2):
        description = (f"Fotografia, vídeo, xarxes socials i web per a negocis {c['de']}{name}. "
                       f"Treballem {a_place(towns[0])}, {', '.join(towns[1:n])} i a tota la comarca.")
        if len(description) <= 160:
            break

    meta = {
        "id": f"on-treballem-{slug}", "path": url, "title": title,
        "og_title": f"Fotografia, vídeo i xarxes {c['a']}{name}",
        "description": description,
        "crumbs": [["On treballem", HUB], [name, None]],
        "service": {"name": f"Fotografia, vídeo, xarxes socials i web {c['a']}{name}",
                    "type": "Fotografia, vídeo, xarxes socials i disseny web",
                    "area": comarca_area(c)},
        "priority": 0.6,
        "_src": SRC / "comarques.json",
    }

    cap_label = "Capitals" if len(caps) > 1 else "Capital"
    def dd_list(items):
        return "".join(f"<span>{esc(i)}</span>" for i in items)

    rows = []
    for key in SERVICE_KEYS:
        href = f"{url}{key}/" if has_local else f"/{key}/"
        rows.append(svc_row(SERVICE_NAMES[key], esc(c["focus"][key]), href))

    sectors = [(SECTOR_BY_KEY[k][0], SECTOR_BY_KEY[k][1], note) for k, note in c["sectors"].items()]
    neighbours = sorted((by_slug[n] for n in c["neighbours"]), key=lambda x: sort_key(x["name"]))
    neighbour_cards = [(n["name"], f"{HUB}{n['slug']}/", n["capital"]) for n in neighbours]

    where = join_ca([a_place(x) for x in caps] + [f"a la resta {c['de']}{name}"])
    faq = [[f"Treballeu {esc(where)}?",
            f"Sí. Treballem {a_place(towns[0])}, {esc(join_ca(towns[1:]))}, i ens desplacem a qualsevol punt de la comarca."]]
    faq += c["faq"]

    local_case = ""
    if slug == "llucanes":
        local_case = f"""<section class="section section--ink" aria-labelledby="cas-local">
  <div class="section-head">
    <h2 class="eyebrow" id="cas-local">Feina al Lluçanès</h2>
    <a class="text-link" href="/portfolio/">Tot el portfolio {ARROW}</a>
  </div>
  <article class="story-case">
    <div class="spread spread--9-4">
      <figure class="frame"><a class="frame__media" style="aspect-ratio: 3/2" href="/portfolio/el-permanyer/" tabindex="-1" aria-hidden="true"><x-img slot="el-permanyer-masia" ratio="3/2" alt="La masia de pedra d’El Permanyer a Sant Bartomeu del Grau"></x-img></a></figure>
      <figure class="frame"><a class="frame__media" style="aspect-ratio: 2/3" href="/portfolio/el-permanyer/" tabindex="-1" aria-hidden="true"><x-img slot="el-permanyer-esmorzar-suc" ratio="2/3" alt="Esmorzar al sol a la casa rural El Permanyer"></x-img></a></figure>
    </div>
    <div class="story-case__body">
      <p class="case__meta">Sant Bartomeu del Grau · Turisme rural</p>
      <h3 class="story-case__title"><a href="/portfolio/el-permanyer/">El Permanyer</a></h3>
      <p>Dos dies a la casa per fotografiar i gravar com s’hi està del matí al vespre, i refer el perfil d’Instagram amb tres publicacions fixades i històries de reserves.</p>
      <a class="text-link" href="/portfolio/el-permanyer/">Veure el cas {ARROW}</a>
    </div>
  </article>
</section>"""

    body = f"""<section class="page-hero">
  <div class="page-hero__text">
    <p class="eyebrow" data-intro>{esc(name)} · {esc(c['capital'])}</p>
    <h1 class="page-title">{esc(f"Fotografia, vídeo i xarxes {c['a']}")}<em>{esc(name)}</em>.</h1>
    <p class="page-hero__lead" data-intro>{esc(c['lead'])}</p>
    <a class="btn" href="/contacte/" data-intro>Parlem del teu projecte {ARROW}</a>
  </div>
</section>

<section class="section section--tight" aria-labelledby="territori">
  <div class="narrow">
    <h2 class="eyebrow section-label" id="territori">El territori</h2>
    <p class="editorial-lead">{c['territory']}</p>
  </div>
</section>

<section class="section section--tight" aria-label="La comarca">
  <dl class="facts facts--list">
    <div><dt>{cap_label}</dt><dd>{dd_list(caps)}</dd></div>
    <div><dt>Paisatge i patrimoni</dt><dd>{dd_list(c['landscape'])}</dd></div>
    <div><dt>Producte</dt><dd>{dd_list(c['products'])}</dd></div>
  </dl>
</section>

{local_case}

<section class="section section--sand" aria-labelledby="que-fem">
  <div class="section-head">
    <h2 class="eyebrow" id="que-fem">Què fem {c['a']}{esc(name)}</h2>
    <p class="section-head__note">{esc(c['character'])}.</p>
  </div>
  <ul class="svc-list svc-list--sm">{''.join(rows)}</ul>
</section>

{towns_block(c)}

<section class="section section--linen" aria-labelledby="per-a-qui">
  <div class="section-head">
    <h2 class="eyebrow" id="per-a-qui">Per a qui</h2>
    <a class="text-link" href="/serveis/">Tots els serveis {ARROW}</a>
  </div>
  {link_cards(sectors)}
</section>

{faq_block(faq)}

<section class="section section--tight" aria-labelledby="veines">
  <div class="section-head">
    <h2 class="eyebrow" id="veines">Comarques veïnes</h2>
    <a class="text-link" href="{HUB}">Totes les comarques {ARROW}</a>
  </div>
  {link_cards(neighbour_cards, places=True)}
</section>

{closing_block(c)}"""
    return meta, body


def local_service_page(c, key, texts, services, by_slug):
    name, slug = c["name"], c["slug"]
    svc = services[key]
    url = f"{HUB}{slug}/{key}/"
    caps = capitals(c)

    meta = {
        "id": f"on-treballem-{slug}-{key}", "path": url, "title": texts["title"],
        "og_title": plain(texts["h1"]).rstrip("."),
        "description": texts["description"],
        "crumbs": [["On treballem", HUB], [name, f"{HUB}{slug}/"], [svc["name"], None]],
        "service": {"name": plain(texts["h1"]).rstrip("."), "type": svc["type"],
                    "area": [{"@type": "City", "name": x} for x in caps] + [comarca_area(c)]},
        "priority": 0.6,
        "_src": SRC / "serveis-locals.json",
    }

    items = "".join(svc_row(n, esc(d)) for n, d in svc["items"])
    others = [(SERVICE_NAMES[k], f"{HUB}{slug}/{k}/", c["focus"][k]) for k in SERVICE_KEYS if k != key]

    out_caps = " i ".join(de_place(x) for x in caps)
    rest = [t for t in c["towns"] if t not in caps]
    near = join_ca(by_slug[n]["el"] + by_slug[n]["name"] for n in c["neighbours"])
    faq = list(texts["faq"]) + [[
        f"Treballeu fora {out_caps}?",
        f"Sí. Treballem {a_place(rest[0])}, {esc(join_ca(rest[1:]))}, i també a les comarques veïnes: {esc(near)}."]]

    body = f"""<section class="page-hero">
  <div class="page-hero__text">
    <p class="eyebrow" data-intro>{esc(svc['name'])} · {esc(name)}</p>
    <h1 class="page-title">{texts['h1']}</h1>
    <p class="page-hero__lead" data-intro>{esc(texts['lead'])}</p>
    <a class="btn" href="/contacte/" data-intro>Demana pressupost {ARROW}</a>
  </div>
</section>

<section class="section section--tight" aria-labelledby="context">
  <div class="narrow">
    <h2 class="eyebrow section-label" id="context">{esc(name)}</h2>
    <p class="editorial-lead">{texts['statement']}</p>
  </div>
</section>

<section class="section section--sand" aria-labelledby="que-inclou">
  <div class="section-head">
    <h2 class="eyebrow" id="que-inclou">Què inclou</h2>
    <a class="text-link" href="{svc['general']}">Més sobre {esc(svc['name'].lower())} {ARROW}</a>
  </div>
  <ul class="svc-list svc-list--sm svc-list--static">{items}</ul>
</section>

{towns_block(c, "On treballem")}

{faq_block(faq)}

<section class="section section--linen" aria-labelledby="altres-serveis">
  <div class="section-head">
    <h2 class="eyebrow" id="altres-serveis">Altres serveis {c['a']}{esc(name)}</h2>
    <a class="text-link" href="{HUB}{slug}/">{esc(name)}, tots els serveis {ARROW}</a>
  </div>
  {link_cards(others)}
</section>

{closing_block(c)}"""
    return meta, body


def hub_page(comarques):
    def rows(group):
        items = sorted((c for c in comarques if c["group"] == group), key=lambda c: sort_key(c["name"]))
        return "".join(
            f'<li><a class="place-row" href="{HUB}{c["slug"]}/">'
            f'<span class="place-row__name">{esc(c["name"])}</span>'
            f'<span class="place-row__capital">{esc(c["capital"])}</span>'
            f'<span class="place-row__text">{esc(c["character"])}</span>'
            f'<span class="place-row__arrow" aria-hidden="true">{ARROW}</span></a></li>'
            for c in items), len(items)

    bcn, n_bcn = rows("barcelona")
    near, n_near = rows("veines")
    meta = {
        "id": "on-treballem", "path": HUB, "page_type": "CollectionPage",
        "title": "On treballem: comarques de Catalunya | L’Ordiguer Estudi",
        "og_title": "On treballem, comarca a comarca",
        "description": ("Fotografia, vídeo, xarxes socials i web per a negocis de tot Catalunya. "
                        "Tria la teva comarca."),
        "crumbs": [["On treballem", None]],
        "priority": 0.6,
        "_src": SRC / "comarques.json",
    }
    body = f"""<section class="page-hero">
  <div class="page-hero__text">
    <p class="eyebrow" data-intro>Comarca a comarca</p>
    <h1 class="page-title">On <em>treballem</em>.</h1>
    <p class="page-hero__lead" data-intro>Treballem a tota Catalunya. Aquestes són les comarques que tenim més a prop: cada una amb el seu paisatge, el seu producte i el seu ritme.</p>
  </div>
</section>

<section class="section section--tight" aria-labelledby="provincia">
  <div class="section-head">
    <h2 class="eyebrow" id="provincia">Província de Barcelona</h2>
    <p class="section-head__note">{n_bcn} comarques</p>
  </div>
  <ul class="place-list">{bcn}</ul>
</section>

<section class="section section--sand" aria-labelledby="comarques-veines">
  <div class="section-head">
    <h2 class="eyebrow" id="comarques-veines">Comarques veïnes</h2>
    <p class="section-head__note">{n_near} comarques</p>
  </div>
  <ul class="place-list">{near}</ul>
</section>

<section class="closing" aria-labelledby="tancament">
  <p class="eyebrow">A tota Catalunya</p>
  <h2 class="closing__title" id="tancament">La teva comarca no hi surt?</h2>
  <p class="lead">Ens desplacem a qualsevol punt de Catalunya. Explica’ns el projecte.</p>
  <a class="btn" href="/contacte/">Parlem {ARROW}</a>
</section>"""
    return meta, body


def comarca_options():
    """Opcions del desplegable de comarques del configurador."""
    comarques = json.loads((SRC / "comarques.json").read_text(encoding="utf-8"))
    groups = []
    for group, label in (("barcelona", "Província de Barcelona"), ("veines", "Comarques veïnes")):
        items = sorted((c for c in comarques if c["group"] == group), key=lambda c: sort_key(c["name"]))
        opts = "".join(f'<option value="{esc(c["name"])}" data-slug="{c["slug"]}">{esc(c["name"])}</option>'
                       for c in items)
        groups.append(f'<optgroup label="{label}">{opts}</optgroup>')
    groups.append('<optgroup label="Altres"><option>Una altra comarca de Catalunya</option>'
                  '<option>Fora de Catalunya</option></optgroup>')
    return "".join(groups)


def local_pages():
    path = SRC / "comarques.json"
    if not path.exists():
        return []
    comarques = json.loads(path.read_text(encoding="utf-8"))
    local = json.loads((SRC / "serveis-locals.json").read_text(encoding="utf-8"))
    services = local.pop("_serveis")
    by_slug = {c["slug"]: c for c in comarques}
    pages = [hub_page(comarques)]
    for c in comarques:
        pages.append(comarca_page(c, by_slug, local))
        for key in SERVICE_KEYS:
            if c["slug"] in local and key in local[c["slug"]]:
                pages.append(local_service_page(c, key, local[c["slug"]][key], services, by_slug))
    return pages


# ---------------------------------------------------------------- build

def build():
    written = []

    articles = []
    for path in sorted((SRC / "diari").glob("*.html")):
        meta, body = read_source(path)
        meta["kind"] = "article"
        meta["minutes"] = reading_minutes(body)
        articles.append((meta, body))
    articles.sort(key=lambda mb: mb[0]["date"], reverse=True)
    article_index = [m for m, _ in articles]

    pages = [read_source(p) for p in sorted((SRC / "pages").glob("*.html"))]
    pages += local_pages()

    # Versió en castellà: cada pàgina diu quina és la seva parella en català ("alt").
    ca_paths = {m["path"] for m, _ in pages}
    PAGE_IDS.update({m["path"]: m["id"] for m, _ in pages})
    for path in sorted((SRC / "es" / "pages").glob("*.html")):
        meta, body = read_source(path)
        meta["lang"] = "es"
        alt = meta.get("alt")
        if alt:
            if alt not in ca_paths:
                raise SystemExit(f"{path}: la pàgina en català {alt} no existeix")
            ALTERNATES[alt] = ALTERNATES[meta["path"]] = {"ca": alt, "es": meta["path"]}
        pages.append((meta, body))
    sitemap = []

    for meta, body in pages:
        ctx = {"path": meta["path"], "articles": article_index, "lang": meta.get("lang", "ca")}
        html_body = add_icons(expand_parts(body, ctx))
        html_body = expand_slots(html_body, meta["path"])
        doc = layout(meta, html_body)
        target = out_path(meta["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(doc, encoding="utf-8")
        written.append(target)
        if not meta.get("noindex"):
            sitemap.append((meta["path"], lastmod(meta), meta.get("priority", 0.6)))

    for meta, body in articles:
        meta.setdefault("nav", "diari")
        meta.setdefault("crumbs", [["Guies", "/diari/"], [meta["title"], None]])
        ctx = {"path": meta["path"], "articles": article_index}
        inner = add_icons(expand_parts(body, ctx))
        html_body = add_icons(article_body(meta, inner, article_index))
        html_body = expand_slots(html_body, meta["path"])
        doc = layout(meta, html_body)
        target = out_path(meta["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(doc, encoding="utf-8")
        written.append(target)
        sitemap.append((meta["path"], lastmod(meta), 0.5))

    for old, new in REDIRECTS.items():
        (ROOT / old).write_text(redirect_stub(new), encoding="utf-8")

    def alternates_xml(path):
        alts = ALTERNATES.get(path)
        if not alts:
            return ""
        base = SITE["base"]
        return "".join(f'<xhtml:link rel="alternate" hreflang="{hl}" href="{base}{alts[k]}"/>'
                       for hl, k in (("ca", "ca"), ("es", "es"), ("x-default", "ca")))

    urls = "\n".join(
        f"  <url><loc>{SITE['base']}{path}</loc><lastmod>{mod}</lastmod>"
        f"<priority>{prio}</priority>{alternates_xml(path)}</url>"
        for path, mod, prio in sorted(sitemap, key=lambda s: (-s[2], s[0])))
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        f"{urls}\n</urlset>\n", encoding="utf-8")

    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE['base']}/sitemap.xml\n", encoding="utf-8")

    lines = ["# Fotos i vídeos de la web", "",
             "Generat automàticament per `_build/build.py`. No l’editis a mà.", "",
             "Desa cada foto a `assets/img/<nom>.jpg` (2000 px d’ample, qualitat 80) i cada vídeo a",
             "`assets/video/<nom>.mp4`. Després torna a executar `python3 _build/build.py`.", "",
             "Mentre una foto és pendent, el seu requadre només es veu en local (localhost);",
             "a la web publicada no surt.", "",
             "| Nom | Proporció | Què hi va | On surt | Estat |", "|---|---|---|---|---|"]
    for slot in sorted(SLOTS):
        info = SLOTS[slot]
        kind = " (accepta vídeo)" if info.get("video") else ""
        pages_list = ", ".join(sorted(info["pages"]))
        lines.append(f"| `{slot}`{kind} | {info['ratio']} | {info['label']} | {pages_list} | {info.get('status', 'pendent')} |")
    (SRC / "FOTOS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    pending = sum(1 for s in SLOTS.values() if s.get("status", "pendent") == "pendent")
    print(f"Fet: {len(written)} pàgines, {len(REDIRECTS)} redireccions, "
          f"{len(sitemap)} adreces al sitemap, {pending} fotos pendents, que a la web publicada no surten "
          f"(vegeu _build/FOTOS.md).")


if __name__ == "__main__":
    build()
