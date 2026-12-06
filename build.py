#!/usr/bin/env python3
"""
build.py — controleert de bronbestanden en bouwt alitunc.net in dist/.

GEBRUIK
    python build.py            controleren + bouwen naar dist/
    python build.py --list     idem, en daarna de inhoud van dist/ tonen
    Lokaal bekijken:  python -m http.server 8000 -d dist

WAT HET DOET
    1. CONTROLE  Alle bronnen worden eerst gecontroleerd. Bij één of meer fouten
                 toont build.py ze allemaal en stopt het met exit code 1, zonder
                 dist/ aan te raken. Op Netlify mislukt de deploy dan en blijft
                 de vorige versie online.
    2. BOUWEN    content/nl/*.json + templates/  →  dist/*.html     (Nederlands)
                 content/en/*.json + templates/  →  dist/en/*.html  (Engels)
                 notes/nl/*.md, notes/en/*.md → dist/lab-notes/, dist/en/lab-notes/
                 templates/404.html → dist/404.html en dist/en/404.html (zie 404-PAGINA)
                 + de bestanden uit STATIC (whitelist) worden naar dist/ gekopieerd.
                 Er wordt eerst in .dist-tmp/ gebouwd; pas als alles gelukt is,
                 vervangt die map dist/.

    Elke pagina krijgt automatisch: <html lang>, canonical, hreflang-tags
    en de taalwisselaar in de nav die naar dezelfde pagina in de andere taal wijst.

    dist/ staat niet in git. Netlify voert `python3 build.py` zelf uit
    (zie netlify.toml); de GitHub Action doet hetzelfde als controle.

WERKWIJZE
    - Tekst aanpassen      → via het CMS (/admin) of content/<taal>/<bestand>.json
                             (site.json = nav, footer, contactblok, lab-notes-teksten;
                             home/expertise/about/projects/cv/contact.json = die pagina + 'seo')
    - Opmaak/structuur     → templates/_layout.html (nav, footer) of templates/<pagina>.html
    - Nieuwe pagina        → rij toevoegen in PAGES hieronder + templates/<id>.html
                             + content/<taal>/<bestand>.json met 'seo' (title, description)
                             + een regel in PAGE_FILES
    - Nieuw statisch bestand of nieuwe map voor de site → toevoegen aan STATIC.
      Wat niet in STATIC staat, komt niet online (bv. notes/, templates/, build.py).

CONTROLES (elke fout stopt de build)
    content/nl/*.json, content/en/*.json
      - precies de bestanden uit PAGE_FILES + site.json, geen andere; elk met 'seo'
      - geldige JSON (met regel/kolom bij een fout)
      - exact dezelfde sleutels, lijstlengtes en types in beide talen
      - geen lege tekst, behalve in velden met een naam uit OPTIONAL_EMPTY;
        zo'n veld moet dan in beide talen leeg of in beide talen ingevuld zijn
      - pages.<id>.title en .description voor elke pagina in PAGES
      - HTML in tekst: alleen <strong>, <em>, <br>, <code> zonder attributen
      - home.topology.nodes: elke id moet bestaan in json/topology.json
      - lopende tekst (PROSE_KEYS, ≥ 40 tekens) die in NL en EN identiek is → "niet vertaald"
      - volgorde gelijk in beide talen voor lijsten met een vast anker (ORDER_ANCHORS):
        domeinen (icoon + nummer), cijfers (getal), topologie-nodes (id)
      - terminal: snelknoppen en help-commando's moeten bestaande commando's zijn;
        {placeholders} gelijk in NL en EN, verplichte ({cmd}, {lang}, {target}) blijven staan
    json/topology.json, json/globe.json, json/news.json
      - geldige JSON en de velden die de scripts op de site verwachten
    notes/<taal>/*.md (lab notes)
      - bestandsnaam = slug: alleen a-z, 0-9 en koppeltekens (bv. vlan-hopping.md)
      - draft: true of false verplicht; concepten (true) worden overgeslagen
      - kopblok (--- … ---) met precies title, date, description, draft, niet leeg;
        geen onbekende of dubbele sleutels; date is een echte datum JJJJ-MM-DD
      - tekst onder het kopblok mag niet leeg zijn
      - links: alleen https://, mailto: of /pad (zie LAB NOTES)
      - elk artikel bestaat in BEIDE talen met dezelfde bestandsnaam
    images/uploads/
      - alleen .jpg .jpeg .png .webp .avif, max. 5 MB, en de inhoud moet
        echt dat formaat zijn (geen hernoemde SVG/HTML)
      - geen EXIF/XMP/IPTC-metadata (GPS-locatie, camera, …)
    verboden inhoud (content-denylist.txt, wordt niet gepubliceerd)
      - termen en reguliere expressies (werkgever, adres, telefoon, e-mail, …)
      - in content/, gepubliceerde lab notes en alle eigen tekst in dist/ (HTML, JSON,
        YAML, TXT, XML; niet vendor/ en json/news|globe|topology.json)
      - treffers worden in de log half getoond; het bestand ontbreekt → fout
    netlify.toml (zie SECURITY HEADERS)
      - geldige TOML; geen redirect met force = true; /en/* → /en/404.html is de laatste
      - elk pad uit doc_header_paths() (/, /en/, elke pagina uit PAGES met .html én zonder,
        /lab-notes/*, /en/lab-notes/*) heeft precies één headerregel; alle paginaregels zijn
        identiek, met precies één CSP-header (Content-Security-Policy of …-Report-Only) = SITE_CSP
      - een * in een headerpad alleen in ALLOWED_WILDCARDS (geen "/*", geen "/*.html")
      - elke paginaregel heeft precies één Strict-Transport-Security = SITE_HSTS; HSTS
        nergens anders en nooit met preload
    .well-known/security.txt (RFC 9116, zie SECURITY.TXT)
      - UTF-8 zonder BOM, alleen LF (geen CR), geen tabs/stuurtekens, eindigt op een regeleinde
      - alleen bekende velden; geen PGP-handtekening
      - Contact: minstens één, alleen https:// (geen e-mail); een adres op deze site moet
        een bestaande pagina zijn
      - Expires: precies één, datum-tijd met tijdzone (bv. 2027-11-30T23:00:00Z);
        verlopen of meer dan 365 dagen vooruit → fout; binnen 30 dagen → WAARSCHUWING
        (de build gaat dan wel door)
      - Canonical: bevat https://alitunc.net/.well-known/security.txt
      - Preferred-Languages: hoogstens één keer
    algemeen
      - geen symbolische links in wat naar dist/ gaat
      - elke template-sleutel moet bestaan

LAB NOTES (artikels)
    Eén Markdown-bestand per artikel en per taal, met dezelfde bestandsnaam:
        notes/nl/vlan-hopping.md      notes/en/vlan-hopping.md
    Bovenaan elk bestand:
        ---
        title: VLAN hopping in het lab
        date: 2026-12-01
        description: Eén zin voor de lijst en voor zoekmachines.
        draft: false
        ---
    draft: true = concept: wordt niet gebouwd en niet gecontroleerd (blokkeert de deploy niet).
    draft: false = publiceren: alle controles. draft ontbreekt of ongeldig → fout (nooit per
    ongeluk publiceren). NL en EN moeten allebei draft: false zijn om te publiceren.
    Waarden op één regel; tekst met ": " of een ' wordt tussen aanhalingstekens gezet
    (zoals het CMS dat doet): title: 'VLAN: Ali''s lab'. Meerregelige waarden (| of >) niet.
    Daaronder gewone Markdown: ## en ### koppen, alinea's, lijsten (- of 1.),
    > citaten, ```codeblokken```, `code`, **vet**, *cursief* of _cursief_, backslash-escapes
    en [links](https://…).
    Veiligheid: HTML in een artikel wordt nooit uitgevoerd maar als tekst getoond (ook in
    code). Links: alleen https://, mailto: of een pad vanaf de root (/…); al het andere
    (javascript:, data:, http://, //host, …) stopt de build met bestandsnaam en regel.
    Zolang er geen gepubliceerde artikels zijn (alleen concepten of niets), maakt build.py
    geen lab-notes-pagina's en staat er geen link in de nav. Met het eerste gepubliceerde
    artikel verschijnen beide vanzelf.

404-PAGINA
    Netlify toont dist/404.html voor elk onbekend adres; voor /en/… stuurt de laatste
    redirect-regel in netlify.toml naar dist/en/404.html (status 404). Teksten: blok
    'notfound' in content/<taal>/site.json (CMS: Pagina's → Algemeen).
    De 404 kan op elke diepte verschijnen (/a/b/c), daarom gebruiken deze twee pagina's
    absolute paden (/css/…, /en/…). Geen canonical/hreflang, wel noindex.

SECURITY HEADERS
    De site-headers (CSP, X-Frame-Options, …) staan in netlify.toml, alleen op expliciete
    paden van pagina's (doc_header_paths()): elke pagina met .html en zonder (Netlify toont
    contact.html ook op /contact). Nooit "/*" of "/*.html": op Netlify past * ook over "/"
    heen, dus zo'n regel raakt ook /admin (twee CSP's → het CMS breekt). Een nieuwe pagina
    in PAGES = twee nieuwe headerregels in netlify.toml (de build zegt welke ontbreken).
    HSTS (Strict-Transport-Security) staat ook op die paginaregels: SITE_HSTS, 1 jaar +
    includeSubDomains, NOOIT preload (de build weigert preload).
    De CSP staat op één plek als bron: SITE_CSP hieronder. De build controleert dat
    netlify.toml exact dezelfde CSP gebruikt.
    Onbekende adressen passen op geen headerregel; daarom krijgen ALLEEN de twee
    404-pagina's dezelfde CSP als <meta http-equiv> (zonder frame-ancestors: niet
    toegestaan in meta). De gewone pagina's krijgen geen meta-CSP.

SECURITY.TXT
    .well-known/security.txt vertelt onderzoekers hoe ze een beveiligingsprobleem melden
    (RFC 9116). Contact = de contactpagina's (NL/EN), geen e-mailadres. Expires moet ELK JAAR
    vooruit worden gezet: 30 dagen ervoor toont de build een WAARSCHUWING, na de datum
    stopt de build (en dus elke deploy) tot de datum is aangepast.

TEMPLATE-SYNTAX (bewust minimaal, alleen de standaardbibliotheek van Python)
    {{ pad.naar.sleutel }}                tekst, HTML wordt ge-escaped
    {{{ pad.naar.sleutel }}}              ruwe HTML (alleen voor tekst met <strong> e.d.)
    {% for x in pad.naar.lijst %} … {% endfor %}
    {% if pad.naar.sleutel %} … {% endif %}     (leeg/ontbrekend = niet tonen)
"""
import datetime
import html
import json
import re
import shutil
import sys
import tomllib
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / 'dist'
TMP = ROOT / '.dist-tmp'
SITE_URL = 'https://alitunc.net'
DEFAULT_LANG = 'nl'                 # staat in de root; andere talen in /<taal>/
LANGS = ('nl', 'en')
NOTES_DIR = 'lab-notes'             # uitvoermap voor artikels (bron: notes/<taal>/*.md)

# pagina-id → bestandsnaam per taal
# Optioneel per pagina: 'styles' (extra css), 'modules' (extra ES-modules) en
# 'preloads' (afbeeldingen om vroeg te laden), paden vanaf de root.
PAGES = {
    'home':     {'nl': 'index.html',     'en': 'index.html',
                 'styles': ['css/scenes.css'],
                 # hero-foto vroeg laten ophalen (staat in de CSS, dus anders laat ontdekt)
                 'preloads': [
                     {'href': 'images/network_with_military_green.webp', 'media': '(min-width: 901px)'},
                     {'href': 'images/network_with_military_green-960.webp', 'media': '(max-width: 900px)'},
                 ],
                 'modules': ['js/terminal.js', 'js/lazy-3d.js', 'js/news.js']},
    'services': {'nl': 'expertise.html', 'en': 'expertise.html'},
    'about':    {'nl': 'over-mij.html',  'en': 'about.html'},
    'projects': {'nl': 'projecten.html', 'en': 'projects.html'},
    'contact':  {'nl': 'contact.html',   'en': 'contact.html'},
    'cv':       {'nl': 'cv.html',        'en': 'cv.html'},
}

# WHITELIST: alleen deze bestanden/mappen gaan naar dist/ (paden vanaf de root).
# True = verplicht (ontbreekt → fout), False = optioneel (wordt gekopieerd als het bestaat).
STATIC = {
    'css':                       True,
    'js':                        True,
    'images':                    True,
    'vendor/three.bundle.min.js': True,
    'vendor/LICENSE-three.txt':  True,
    'vendor/fonts':              True,
    'vendor/sveltia-cms':        True,    # CMS-script voor /admin (zie vendor/README.md)
    'json/topology.json':        True,
    'json/globe.json':           True,
    'json/news.json':            True,
    'admin':                     True,    # CMS (Sveltia), zie admin/config.yml
    'robots.txt':                False,
    'favicon.ico':               False,
    '.well-known':               True,    # security.txt (RFC 9116), zie SECURITY.TXT
}
# Nooit kopiëren, ook niet binnen een map uit STATIC
IGNORED_NAMES = {'Thumbs.db', 'desktop.ini', '.DS_Store', '.gitkeep'}

# Tekstvelden die leeg mogen zijn (naam van het laatste deel van het sleutelpad)
OPTIONAL_EMPTY = {'note', 'result', 'level'}

# Inhoud per taal: content/<taal>/<bestand>.json (dezelfde bestanden in elke taal).
# site.json bevat gedeelde blokken; elk paginabestand bevat de sectie + 'seo' (title, description).
CONTENT_DIR = 'content'
SITE_FILE = 'site'
SITE_KEYS = ('nav', 'footer', 'cta', 'notes', 'notfound')
PAGE_FILES = {          # bestand → (sectie in de teksten, pagina-id in PAGES)
    'home':      ('home', 'home'),
    'expertise': ('services', 'services'),
    'about':     ('about', 'about'),
    'projects':  ('projects', 'projects'),
    'cv':        ('cv', 'cv'),
    'contact':   ('contact', 'contact'),
}
SECTION_FILE = {section: fname for fname, (section, _) in PAGE_FILES.items()}
PID_FILE = {pid: fname for fname, (_, pid) in PAGE_FILES.items()}

# Verboden inhoud (werkgever, adres, telefoon, e-mail, …): zie content-denylist.txt.
# Content-Security-Policy van de site (bron voor netlify.toml en de <meta> op de 404-pagina's).
# Alles van de eigen origin; geen inline scripts of stijlen, geen externe domeinen.
SITE_CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; "
            "font-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; "
            "base-uri 'none'; object-src 'none'")
# Zelfde beleid voor <meta>: frame-ancestors werkt daar niet (browser waarschuwt)
CSP_META = '; '.join(d for d in SITE_CSP.split('; ') if not d.startswith('frame-ancestors'))
NETLIFY_TOML = 'netlify.toml'
# Headerpaden in netlify.toml met een * die mogen (beginnen elk met hun eigen map en
# raken elkaar dus niet). Alle andere paden zijn exact (zie SECURITY HEADERS).
ALLOWED_WILDCARDS = {'/admin/*', '/images/uploads/*', f'/{NOTES_DIR}/*', f'/en/{NOTES_DIR}/*',
                     '/css/*', '/js/*', '/json/*', '/vendor/*', '/.well-known/*'}
CSP_HEADERS = ('Content-Security-Policy', 'Content-Security-Policy-Report-Only')
# HSTS op alle paginaregels: 1 jaar + subdomeinen, NOOIT preload (zie SECURITY HEADERS)
SITE_HSTS = 'max-age=31536000; includeSubDomains'
HSTS_HEADER = 'Strict-Transport-Security'

SECURITY_TXT = '.well-known/security.txt'
SECURITY_TXT_FIELDS = {'acknowledgments', 'canonical', 'contact', 'csaf', 'encryption', 'expires',
                       'hiring', 'policy', 'preferred-languages'}
SECURITY_TXT_MAX_DAYS = 365          # Expires hoogstens zo ver vooruit (RFC 9116: < 1 jaar)
SECURITY_TXT_WARN_DAYS = 30          # waarschuwing zo lang vóór Expires
RFC3339 = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$')
LANG_TAG = re.compile(r'^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$')

DENYLIST = 'content-denylist.txt'
# dist/-bestanden die op verboden inhoud gecontroleerd worden (naast de HTML-pagina's)
SCAN_EXT = {'.html', '.json', '.yml', '.yaml', '.txt', '.xml'}
# Niet scannen: externe/automatische data en bibliotheken (geen eigen tekst; geen valse alarmen)
SCAN_SKIP = ('vendor/', 'json/news.json', 'json/globe.json', 'json/topology.json')
# HTML die in json-tekst mag staan (zonder attributen)
ALLOWED_TAGS = {'strong', 'em', 'br', 'code'}

UPLOADS = 'images/uploads'
UPLOAD_MAX_BYTES = 5 * 1024 * 1024
UPLOAD_TYPES = {'.jpg': 'jpeg', '.jpeg': 'jpeg', '.png': 'png', '.webp': 'webp', '.avif': 'avif'}

NOTE_KEYS = ('title', 'date', 'description', 'draft')
SLUG = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')

GENERATED_NOTE = '<!-- GEGENEREERD door build.py (templates/ + json/) — niet rechtstreeks bewerken -->'


# ── Foutverzameling ───────────────────────────────────────────
class Errors(list):
    def add(self, msg):
        self.append(msg)


class BuildError(Exception):
    pass


def rel(path):
    return path.relative_to(ROOT).as_posix()


# ── Mini template-engine ──────────────────────────────────────
TOKEN = re.compile(r'(\{\{\{.*?\}\}\}|\{\{.*?\}\}|\{%.*?%\})', re.S)
FOR = re.compile(r'^for\s+(\w+)\s+in\s+([\w.]+)$')
IF = re.compile(r'^if\s+([\w.]+)$')


def parse(tokens, i=0, closing=None):
    """Zet tokens om in een boom:
    ('text', s) | ('var', pad, raw) | ('for', naam, pad, kinderen) | ('if', pad, kinderen)."""
    nodes = []
    while i < len(tokens):
        tok = tokens[i]
        i += 1
        if tok.startswith('{{{'):
            nodes.append(('var', tok[3:-3].strip(), True))
        elif tok.startswith('{{'):
            nodes.append(('var', tok[2:-2].strip(), False))
        elif tok.startswith('{%'):
            stmt = tok[2:-2].strip()
            if stmt in ('endfor', 'endif'):
                if stmt != closing:
                    raise SyntaxError(f'Onverwachte {{% {stmt} %}}')
                return nodes, i
            m_for, m_if = FOR.match(stmt), IF.match(stmt)
            if m_for:
                body, i = parse(tokens, i, 'endfor')
                nodes.append(('for', m_for.group(1), m_for.group(2), body))
            elif m_if:
                body, i = parse(tokens, i, 'endif')
                nodes.append(('if', m_if.group(1), body))
            else:
                raise SyntaxError(f'Onbekende template-instructie: {tok}')
        elif tok:
            nodes.append(('text', tok))
    if closing:
        raise SyntaxError(f'{{% {closing} %}} ontbreekt')
    return nodes, i


def lookup(ctx, path):
    cur = ctx
    for part in path.split('.'):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            raise KeyError(path)
    return cur


def evaluate(nodes, ctx):
    out = []
    for node in nodes:
        kind = node[0]
        if kind == 'text':
            out.append(node[1])
        elif kind == 'var':
            value = str(lookup(ctx, node[1]))
            out.append(value if node[2] else html.escape(value, quote=True))
        elif kind == 'for':
            _, name, path, body = node
            for item in lookup(ctx, path):
                out.append(evaluate(body, {**ctx, name: item}))
        else:                                   # if: leeg of ontbrekend = overslaan
            try:
                value = lookup(ctx, node[1])
            except KeyError:
                value = None
            if value:
                out.append(evaluate(node[2], ctx))
    return ''.join(out)


_TEMPLATES = {}


def render(template_name, ctx):
    if template_name not in _TEMPLATES:
        path = ROOT / 'templates' / template_name
        if not path.is_file():
            raise BuildError(f'templates/{template_name} bestaat niet')
        try:
            _TEMPLATES[template_name] = parse(TOKEN.split(path.read_text(encoding='utf-8')))[0]
        except SyntaxError as e:
            raise BuildError(f'templates/{template_name}: {e}')
    try:
        return evaluate(_TEMPLATES[template_name], ctx)
    except KeyError as e:
        raise BuildError(f'sleutel {e} ontbreekt (template {template_name}, taal {ctx["lang"]})')


# ── JSON laden en controleren ─────────────────────────────────
def load_json(path, errors):
    if not path.is_file():
        errors.add(f'{rel(path)} ontbreekt')
        return None
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except UnicodeDecodeError:
        errors.add(f'{rel(path)}: geen geldige UTF-8')
    except json.JSONDecodeError as e:
        errors.add(f'{rel(path)}: ongeldige JSON op regel {e.lineno}, kolom {e.colno}: {e.msg}')
    return None


def leaves(value, prefix=''):
    """(sleutelpad, waarde) voor elk blad; lijsten met index."""
    if isinstance(value, dict):
        for k, v in value.items():
            yield from leaves(v, f'{prefix}{k}.')
    elif isinstance(value, list):
        if not value:
            yield prefix.rstrip('.'), value
        for n, v in enumerate(value):
            yield from leaves(v, f'{prefix}{n}.')
    else:
        yield prefix.rstrip('.'), value


TAG = re.compile(r'<\s*(/?)\s*([a-zA-Z][\w-]*)([^>]*)>')


def where(lang, key):
    """Sleutelpad in de samengevoegde teksten → 'content/<taal>/<bestand>.json → pad in dat bestand'."""
    first, _, rest = key.partition('.')
    if first in SITE_KEYS:
        return f'{CONTENT_DIR}/{lang}/{SITE_FILE}.json → {key}'
    if first == 'pages':
        pid, _, field = rest.partition('.')
        fname = PID_FILE.get(pid, pid)
        return f'{CONTENT_DIR}/{lang}/{fname}.json → seo' + (f'.{field}' if field else '')
    fname = SECTION_FILE.get(first, first)
    return f'{CONTENT_DIR}/{lang}/{fname}.json → {rest or "(hele bestand)"}'


def load_texts(lang, errors):
    """Leest content/<taal>/*.json en voegt alles samen tot één structuur
    (zoals de templates die verwachten). Geeft None bij een fout."""
    folder = ROOT / CONTENT_DIR / lang
    expected = {f'{SITE_FILE}.json'} | {f'{f}.json' for f in PAGE_FILES}
    if not folder.is_dir():
        errors.add(f'{CONTENT_DIR}/{lang}/ ontbreekt')
        return None
    present = {p.name for p in folder.iterdir() if p.name not in IGNORED_NAMES}
    for name in sorted(present - expected):
        errors.add(f'{CONTENT_DIR}/{lang}/{name}: onbekend bestand (verwacht: {", ".join(sorted(expected))})')
    ok = True
    data = {}
    for name in sorted(expected):
        path = folder / name
        if path.is_symlink():
            errors.add(f'{rel(path)}: symbolische links zijn niet toegestaan')
            ok = False
            continue
        d = load_json(path, errors)
        if not isinstance(d, dict):
            if d is not None:
                errors.add(f'{rel(path)}: moet een JSON-object zijn')
            ok = False
            continue
        data[name[:-5]] = d
    if not ok:
        return None
    texts = {'pages': {}}
    site = data[SITE_FILE]
    for key in SITE_KEYS:
        if key not in site:
            errors.add(f'{CONTENT_DIR}/{lang}/{SITE_FILE}.json: "{key}" ontbreekt')
            ok = False
        else:
            texts[key] = site[key]
    for key in sorted(set(site) - set(SITE_KEYS)):
        errors.add(f'{CONTENT_DIR}/{lang}/{SITE_FILE}.json: onbekende sleutel "{key}"')
    for fname, (section, pid) in PAGE_FILES.items():
        d = dict(data[fname])
        seo = d.pop('seo', None)
        if not isinstance(seo, dict):
            errors.add(f'{CONTENT_DIR}/{lang}/{fname}.json: "seo" (title, description) ontbreekt')
            ok = False
            seo = {}
        texts['pages'][pid] = seo
        texts[section] = d
    return texts if ok else None


# Onzichtbare en verborgen tekens: nooit toegestaan in eigen inhoud (content/*.json, lab notes):
# stuurtekens (Unicode-categorie Cc, plus U+2028/U+2029) en opmaaktekens (categorie Cf: breedte nul,
# leesrichting, zachte afbreking, tag-tekens …). U+00A0 (vaste spatie) mag wel; een regeleinde (\n)
# alleen in velden die over meerdere regels gaan.
# LET OP: widget: text-veld toegevoegd of verwijderd in admin/config.yml? Werk dan ook MULTILINE_KEYS bij.
MULTILINE_KEYS = {'sub', 'intro', 'desc', 'text', 'problem', 'approach', 'result', 'note', 'caption',
                  'fallback', 'disclaimer', 'sample', 'privacy', 'description', 'paragraphs', 'profile',
                  'role'}                    # = de velden met widget: text in admin/config.yml
CONTROL_NAMES = {0x09: 'TAB', 0x0A: 'LF, regeleinde', 0x0D: 'CR, regeleinde', 0x00: 'NUL'}


def char_label(ch):
    cp = ord(ch)
    name = CONTROL_NAMES.get(cp) or unicodedata.name(ch, 'unnamed')
    return f'U+{cp:04X} {name}'


def bad_chars(value, multiline=False, edges=True):
    """Meldingen voor verborgen tekens (één per soort) en, met edges=True, witruimte aan begin/einde."""
    found = []
    seen = set()
    if edges and value != value.strip():
        edge, side = (value[0], 'begint') if value[0].isspace() else (value[-1], 'eindigt')
        found.append(f'{side} met witruimte ({char_label(edge)}); verwijder die')
        seen.add(ord(edge))                          # hetzelfde teken niet twee keer melden
    for ch in value:
        cp = ord(ch)
        if ch == '\n' and multiline:
            continue
        cat = unicodedata.category(ch)
        if cat == 'Cc' or cp in (0x2028, 0x2029):
            kind = 'stuurteken'
        elif cat == 'Cf':
            kind = 'onzichtbaar opmaakteken'
        else:
            continue
        if cp in seen:
            continue
        seen.add(cp)
        found.append(f'bevat een {kind} ({char_label(ch)}); verwijder dat (vaak meegekomen bij plakken)')
    return found


def is_multiline(key):
    names = [p for p in key.split('.') if not p.isdigit()]
    return bool(names) and names[-1] in MULTILINE_KEYS


def check_texts(texts, errors, skip=frozenset()):
    flat = {lang: dict(leaves(texts[lang])) for lang in LANGS}
    base = flat[DEFAULT_LANG]

    # 1. zelfde sleutels, lijstlengtes en types in beide talen
    def list_lengths(v, prefix=''):
        if isinstance(v, dict):
            for k, x in v.items():
                yield from list_lengths(x, f'{prefix}{k}.')
        elif isinstance(v, list):
            yield prefix.rstrip('.'), len(v)
            for n, x in enumerate(v):
                yield from list_lengths(x, f'{prefix}{n}.')

    base_lists = dict(list_lengths(texts[DEFAULT_LANG]))
    for lang in LANGS:
        if lang == DEFAULT_LANG:
            continue
        other_lists = dict(list_lengths(texts[lang]))
        diff_lists = sorted(k for k in base_lists.keys() & other_lists.keys() if base_lists[k] != other_lists[k]
                            and not any(k.startswith(m + '.') for m in skip))
        for key in diff_lists:
            errors.add(f'{where(lang, key)}: lijst heeft {other_lists[key]} item(s) in {lang}, '
                       f'maar {base_lists[key]} in {DEFAULT_LANG} (voeg toe/verwijder in beide talen)')

        def covered(key):                       # al gemeld (lijst met andere lengte of volgorde)
            return any(key.startswith(d + '.') for d in list(diff_lists) + list(skip))

        for key in sorted(base.keys() - flat[lang].keys()):
            if not covered(key):
                errors.add(f'{where(lang, key)}: ontbreekt (bestaat wel in {DEFAULT_LANG})')
        for key in sorted(flat[lang].keys() - base.keys()):
            if covered(key):
                continue
            errors.add(f'{where(lang, key)}: bestaat niet in {DEFAULT_LANG} (NL en EN moeten dezelfde velden en lijstlengtes hebben)')
        for key in sorted(base.keys() & flat[lang].keys()):
            if covered(key):
                continue
            a, b = base[key], flat[lang][key]
            if type(a) is not type(b):
                errors.add(f'{where(lang, key)}: type verschilt met {DEFAULT_LANG} ({type(a).__name__} ↔ {type(b).__name__})')

    for lang in LANGS:
        for key, value in flat[lang].items():
            src = where(lang, key)
            last = key.rsplit('.', 1)[-1]
            # 2. lege waarden
            if value in ('', None, [], {}):
                if last not in OPTIONAL_EMPTY:
                    errors.add(f'{src}: is leeg (verplicht veld)')
            elif not isinstance(value, (str, int, float, bool)):
                errors.add(f'{src}: heeft een ongeldig type')
            # 3. toegestane HTML
            if isinstance(value, str):
                for m in TAG.finditer(value):
                    if m.group(2).lower() not in ALLOWED_TAGS or m.group(3).strip(' /'):
                        errors.add(f'{src}: bevat niet-toegestane HTML: {m.group(0)} (toegestaan: <strong>, <em>, <br>, <code> zonder attributen)')
                if re.search(r'<!--|<!\[|javascript:', value, re.I):
                    errors.add(f'{src}: bevat niet-toegestane inhoud')
                # 4. witruimte aan begin/einde en verborgen tekens
                for problem in bad_chars(value, multiline=is_multiline(key)):
                    errors.add(f'{src}: {problem}')

    # 5. optionele velden: leeg in beide talen of ingevuld in beide
    for key in sorted(base):
        if key.rsplit('.', 1)[-1] in OPTIONAL_EMPTY:
            filled = {lang: bool(flat[lang].get(key)) for lang in LANGS if key in flat[lang]}
            if len(set(filled.values())) > 1:
                detail = ', '.join(f'{l}: {"ingevuld" if f else "leeg"}' for l, f in filled.items())
                errors.add(f'{where(DEFAULT_LANG, key)}: in de ene taal ingevuld, in de andere leeg ({detail})')

    # 6. pagina-metadata (leeg wordt hierboven al gemeld; hier alleen: ontbreekt)
    for lang in LANGS:
        for pid in PAGES:
            for field in ('title', 'description'):
                if f'pages.{pid}.{field}' not in flat[lang]:
                    errors.add(f'{where(lang, f"pages.{pid}.{field}")}: ontbreekt')


# Terminal op de homepage: commando's bestaan in js/terminal.js; placeholders worden daar ingevuld.
TERMINAL_COMMANDS = {'help', 'whoami', 'skills', 'projects', 'contact', 'lang', 'clear', 'sudo', 'nmap'}
REQUIRED_PLACEHOLDERS = {
    'home.terminal.cmd.not_found': {'cmd'},
    'home.terminal.cmd.lang_current': {'lang'},
    'home.terminal.cmd.lang_switch': {'lang'},
    'home.terminal.cmd.nmap_scope': {'target'},
}
PLACEHOLDER = re.compile(r'\{(\w+)\}')


def check_code_bound(texts, errors):
    """Teksten die aan code gebonden zijn: terminalcommando's en {placeholders}."""
    for lang in LANGS:
        try:
            term = texts[lang]['home']['terminal']
            chips, help_rows = term['chips'], term['cmd']['help']
        except (KeyError, TypeError):
            continue                                    # al gemeld door check_texts
        for i, chip in enumerate(chips):
            if not isinstance(chip, str) or chip.split()[:1] and chip.split()[0] not in TERMINAL_COMMANDS:
                errors.add(f'{where(lang, f"home.terminal.chips.{i}")}: "{chip}" is geen terminalcommando '
                           f'({", ".join(sorted(TERMINAL_COMMANDS))})')
        for i, row in enumerate(help_rows):
            c = row.get('c', '') if isinstance(row, dict) else ''
            if not isinstance(c, str) or not c.split() or c.split()[0] not in TERMINAL_COMMANDS:
                errors.add(f'{where(lang, f"home.terminal.cmd.help.{i}.c")}: "{c}" is geen terminalcommando')
    flat = {lang: dict(leaves(texts[lang])) for lang in LANGS}
    for key, value in flat[DEFAULT_LANG].items():
        if not isinstance(value, str):
            continue
        base = set(PLACEHOLDER.findall(value))
        for lang in LANGS:
            other = flat[lang].get(key)
            if not isinstance(other, str):
                continue
            found = set(PLACEHOLDER.findall(other))
            need = REQUIRED_PLACEHOLDERS.get(key, set())
            if need - found:
                errors.add(f'{where(lang, key)}: ' + ', '.join('{' + n + '}' for n in sorted(need - found))
                           + ' moet in de tekst blijven (wordt door de site ingevuld)')
            elif lang != DEFAULT_LANG and found != base:
                errors.add(f'{where(lang, key)}: placeholders verschillen met {DEFAULT_LANG} '
                           f'({", ".join(sorted(base)) or "geen"} ↔ {", ".join(sorted(found)) or "geen"})')


# Lopende tekst die vertaald moet zijn: identiek in NL en EN (en lang genoeg) = vergeten te vertalen.
# Niet voor technologieopsommingen (tech, value, tags) of namen (rights): die zijn vaak gelijk.
PROSE_KEYS = {'sub', 'intro', 'desc', 'text', 'problem', 'approach', 'result', 'note', 'caption',
              'fallback', 'disclaimer', 'sample', 'privacy', 'description', 'paragraphs', 'profile',
              'role', 'sudo', 'contact_text'}
UNTRANSLATED_MIN = 40
# Lijsten met een veld dat in elke taal gelijk is: daarmee wordt ook de volgorde gecontroleerd.
ORDER_ANCHORS = {                       # pad naar de lijst → functie die het anker van een item geeft
    'services.cards': lambda item: (item.get('icon'), str(item.get('id', ''))[:3]),
    'home.stats': lambda item: item.get('n'),
    'home.topology.nodes': lambda item: item.get('id'),
}


def check_untranslated(texts, errors):
    flat = {lang: dict(leaves(texts[lang])) for lang in LANGS}
    for key, value in flat[DEFAULT_LANG].items():
        if not isinstance(value, str) or len(value) < UNTRANSLATED_MIN:
            continue
        if not set(key.split('.')) & PROSE_KEYS:
            continue
        for lang in LANGS:
            if lang != DEFAULT_LANG and flat[lang].get(key) == value:
                errors.add(f'{where(lang, key)}: lijkt niet vertaald (identiek aan {DEFAULT_LANG})')


def check_order(texts, errors):
    """Geeft de paden terug van items die in een andere volgorde staan (om vervolgfouten te onderdrukken)."""
    moved = set()
    for path, anchor_of in ORDER_ANCHORS.items():
        lists = {}
        for lang in LANGS:
            cur = texts[lang]
            for part in path.split('.'):
                cur = cur.get(part) if isinstance(cur, dict) else None
            lists[lang] = cur if isinstance(cur, list) else None
        base = lists[DEFAULT_LANG]
        for lang in LANGS:
            other = lists[lang]
            if lang == DEFAULT_LANG or base is None or other is None or len(base) != len(other):
                continue                                   # lengteverschil wordt elders gemeld
            for n, (a, b) in enumerate(zip(base, other)):
                if isinstance(a, dict) and isinstance(b, dict) and anchor_of(a) != anchor_of(b):
                    errors.add(f'{where(lang, f"{path}.{n}")}: volgorde verschilt met {DEFAULT_LANG} '
                               f'(item {n + 1}: {anchor_of(a)} in {DEFAULT_LANG}, {anchor_of(b)} in {lang})')
                    moved.add(path)
                    break
    return moved


def check_runtime_json(texts, errors):
    """De json-bestanden die js/ op de site zelf inleest."""
    topo = load_json(ROOT / 'json' / 'topology.json', errors)
    if topo is not None:
        nodes = topo.get('nodes') if isinstance(topo, dict) else None
        if not isinstance(nodes, list) or not nodes:
            errors.add('json/topology.json: "nodes" moet een niet-lege lijst zijn')
            nodes = []
        ids = set()
        for i, n in enumerate(nodes):
            if not (isinstance(n, dict) and isinstance(n.get('id'), str) and n['id']):
                errors.add(f'json/topology.json: nodes.{i} heeft geen id')
                continue
            if n['id'] in ids:
                errors.add(f'json/topology.json: dubbele id "{n["id"]}"')
            ids.add(n['id'])
            pos = n.get('pos')
            if not (isinstance(pos, list) and len(pos) == 3 and all(isinstance(p, (int, float)) for p in pos)):
                errors.add(f'json/topology.json: nodes.{i} ({n["id"]}): pos moet [x, y, z] zijn')
        for i, link in enumerate(topo.get('links', []) if isinstance(topo, dict) else []):
            ends = list(link.values()) if isinstance(link, dict) else link if isinstance(link, list) else []
            for end in ends:
                if isinstance(end, str) and end not in ids:
                    errors.add(f'json/topology.json: links.{i} verwijst naar onbekende node "{end}"')
        for lang in LANGS:
            try:
                text_nodes = texts[lang]['home']['topology']['nodes']
            except (KeyError, TypeError):
                continue
            for i, n in enumerate(text_nodes):
                if isinstance(n, dict) and n.get('id') not in ids:
                    errors.add(f'{where(lang, f"home.topology.nodes.{i}.id")}: "{n.get("id")}" '
                               f'bestaat niet in json/topology.json (id niet wijzigen)')

    globe = load_json(ROOT / 'json' / 'globe.json', errors)
    if globe is not None:
        for key in ('cities', 'arcs', 'dots'):
            if not isinstance(globe, dict) or not isinstance(globe.get(key), list):
                errors.add(f'json/globe.json: "{key}" moet een lijst zijn')

    news = load_json(ROOT / 'json' / 'news.json', errors)
    if news is not None:
        items = news.get('items') if isinstance(news, dict) else None
        if not isinstance(items, list):
            errors.add('json/news.json: "items" moet een lijst zijn')
            items = []
        for i, item in enumerate(items):
            for field in ('source', 'url', 'title'):
                if not (isinstance(item, dict) and isinstance(item.get(field), str) and item[field].strip()):
                    errors.add(f'json/news.json: items.{i}.{field} ontbreekt of is leeg')
            if isinstance(item, dict) and isinstance(item.get('url'), str) \
                    and not item['url'].startswith('https://'):
                errors.add(f'json/news.json: items.{i}.url moet met https:// beginnen')


# ── Mini-Markdown voor lab notes ──────────────────────────────
# Veiligheid: alle tekst wordt ge-escaped (ruwe HTML in een artikel blijft zichtbare tekst),
# ook in code. Links worden vóór het bouwen gecontroleerd (check_links): alleen
# https://, een pad vanaf de root (/…) en mailto: zijn toegestaan.
LINK = re.compile(r'\[((?:[^\]\\]|\\.)*)\]\(((?:[^()]|\([^()]*\))*)\)')
CODE_SPAN = re.compile(r'`([^`]+)`')
ESCAPABLE = re.compile(r'\\([!"#$%&\'()*+,\-./:;<=>?@\[\\\]^_`{|}~])')


def normalize_url(raw):
    """URL zoals een browser hem leest: entiteiten weg, alle witruimte/stuurtekens weg."""
    url = html.unescape(raw)
    return re.sub(r'[\x00-\x20\x7f-\x9f]', '', url)


def link_problem(raw):
    """Geeft een reden terug als de link niet mag, anders None."""
    url = normalize_url(raw)
    low = url.lower()
    if not url:
        return 'lege link'
    scheme = re.match(r'^([a-z][a-z0-9+.\-]*):', low)
    allowed = (low.startswith('https://') and len(low) > 8) \
        or (low.startswith('mailto:') and '@' in low) \
        or (url.startswith('/') and not url.startswith(('//', '/\\')))
    if not allowed:
        if scheme:
            return f'schema "{scheme.group(1)}:" is niet toegestaan (alleen https://, mailto: of /pad)'
        return 'alleen https://, mailto: of een pad vanaf de root (/…) is toegestaan'
    if url != html.unescape(raw).strip():
        return 'spaties of onzichtbare tekens in de link'
    return None


def check_links(body, first_line, name, errors):
    """Controleert alle [tekst](url)-links buiten code. first_line = regelnummer van de body."""
    in_code = False
    for n, line in enumerate(body.split('\n'), start=first_line):
        if line.startswith('```'):
            in_code = not in_code
            continue
        if in_code:
            continue
        line = CODE_SPAN.sub('', ESCAPABLE.sub('', line))
        for m in LINK.finditer(line):
            problem = link_problem(m.group(2))
            if problem:
                errors.add(f'{name}, regel {n}: link "{m.group(2)}" geweigerd: {problem}')


def md_emphasis(text):
    text = re.sub(r'\*\*(?!\s)(.+?)(?<!\s)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'(?<![\w_])__(?!\s)(.+?)(?<!\s)__(?![\w_])', r'<strong>\1</strong>', text)
    text = re.sub(r'(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])', r'<em>\1</em>', text)
    text = re.sub(r'(?<![\w_])_(?!\s)(.+?)(?<!\s)_(?![\w_])', r'<em>\1</em>', text)
    return text


def md_inline(text):
    """Inline-opmaak: `code`, \\-escapes, [links](…), **vet**/__vet__, *cursief*/_cursief_."""
    stash = []

    def keep(html_snippet):
        stash.append(html_snippet)
        return f'\x00{len(stash) - 1}\x00'

    text = CODE_SPAN.sub(lambda m: keep(f'<code>{html.escape(m.group(1), quote=True)}</code>'), text)
    text = ESCAPABLE.sub(lambda m: keep(html.escape(m.group(1), quote=True)), text)
    text = html.escape(text, quote=True)

    def link(m):
        url = html.unescape(m.group(2)).strip()
        if link_problem(m.group(2)):            # wordt al als fout gemeld; nooit als link uitvoeren
            return m.group(0)
        ext = ' rel="noopener noreferrer"' if url.lower().startswith('https://') else ''
        return keep(f'<a href="{html.escape(url, quote=True)}"{ext}>{md_emphasis(m.group(1))}</a>')

    text = LINK.sub(link, text)
    text = md_emphasis(text)
    while '\x00' in text:                       # geneste plaatshouders (link met code erin)
        text = re.sub(r'\x00(\d+)\x00', lambda m: stash[int(m.group(1))], text)
    return text


def md_to_html(src):
    out, para, items, list_tag, quote = [], [], [], None, []

    def flush():
        nonlocal para, items, list_tag, quote
        if para:
            out.append(f'<p>{md_inline(" ".join(para))}</p>')
        if items:
            lis = ''.join(f'<li>{md_inline(i)}</li>' for i in items)
            out.append(f'<{list_tag}>{lis}</{list_tag}>')
        if quote:
            out.append(f'<blockquote><p>{md_inline(" ".join(quote))}</p></blockquote>')
        para, items, list_tag, quote = [], [], None, []

    lines = src.replace('\r\n', '\n').split('\n')
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if line.startswith('```'):
            flush()
            lang = re.sub(r'[^\w-]', '', line[3:].strip())
            code = []
            while i < len(lines) and not lines[i].startswith('```'):
                code.append(lines[i])
                i += 1
            i += 1
            cls = f' class="language-{lang}"' if lang else ''
            out.append(f'<pre><code{cls}>{html.escape(chr(10).join(code))}</code></pre>')
            continue
        m_head = re.match(r'^(#{1,3})\s+(.*)$', line)
        m_ul = re.match(r'^\s*[-*]\s+(.*)$', line)
        m_ol = re.match(r'^\s*\d+[.)]\s+(.*)$', line)
        if not line.strip():
            flush()
        elif m_head:
            flush()
            level = 3 if len(m_head.group(1)) == 3 else 2    # h1 is de titel van de pagina
            out.append(f'<h{level}>{md_inline(m_head.group(2))}</h{level}>')
        elif m_ul or m_ol:
            tag = 'ul' if m_ul else 'ol'
            if para or quote or (list_tag and list_tag != tag):
                flush()
            list_tag = tag
            items.append((m_ul or m_ol).group(1))
        elif line.startswith('>'):
            if para or items:
                flush()
            quote.append(line.lstrip('> ').strip())
        elif items and line.startswith(('  ', '\t')):
            items[-1] += ' ' + line.strip()                 # vervolgregel van een lijstitem
        else:
            if items or quote:
                flush()
            para.append(line.strip())
    flush()
    return '\n'.join(out)


# ── Lab notes laden en controleren ────────────────────────────
def yaml_scalar(value):
    """Eén YAML-waarde op één regel, zoals het CMS ze schrijft: gewoon, 'enkel' of "dubbel".
    Geeft (tekst, None) of (None, foutmelding)."""
    v = value.strip()
    if not v:
        return '', None
    if v[0] in '|>':
        return None, 'waarde over meerdere regels (| of >) wordt niet ondersteund; schrijf ze op één regel'
    if v[0] == "'":
        if len(v) < 2 or v[-1] != "'" or "'" in v[1:-1].replace("''", ''):
            return None, "ongeldige tekst tussen enkele aanhalingstekens"
        return v[1:-1].replace("''", "'"), None
    if v[0] == '"':
        try:
            parsed = json.loads(v)
        except json.JSONDecodeError:
            return None, 'ongeldige tekst tussen dubbele aanhalingstekens'
        if not isinstance(parsed, str):
            return None, 'ongeldige tekst tussen dubbele aanhalingstekens'
        return parsed, None
    if v[0] in '[]{}&*!%@`,?' or v.startswith(('- ', ': ')):
        return None, f'waarde begint met "{v[0]}": zet ze tussen aanhalingstekens'
    v = re.sub(r'\s+#.*$', '', v)               # YAML-commentaar
    if ': ' in v:
        return None, 'een ": " in de waarde moet tussen aanhalingstekens staan'
    return v, None



def load_notes(lang, errors, drafts):
    """Leest notes/<taal>/*.md → lijst van gepubliceerde notities (dicts), nieuwste eerst.
    Concepten (draft: true) worden overgeslagen en in drafts[lang] genoteerd (slug → bestand);
    hun overige fouten blokkeren de build niet. Ontbreekt draft of is de waarde ongeldig,
    dan is dat wél een fout: liever geen deploy dan per ongeluk publiceren."""
    notes = []
    folder = ROOT / 'notes' / lang
    if not folder.is_dir():
        return notes
    for path in sorted(folder.iterdir()):
        name = rel(path)
        if path.name in IGNORED_NAMES:
            continue
        if path.is_symlink() or not path.is_file() or path.suffix != '.md':
            errors.add(f'{name}: alleen .md-bestanden horen in notes/{lang}/')
            continue
        if not SLUG.match(path.stem):
            errors.add(f'{name}: bestandsnaam moet een slug zijn (a-z, 0-9, koppeltekens), bv. vlan-hopping.md')
            continue
        try:
            # read_bytes: read_text zou CRLF en losse CR stilzwijgend in LF omzetten
            original = path.read_bytes().decode('utf-8').lstrip('﻿')
        except UnicodeDecodeError:
            errors.add(f'{name}: geen geldige UTF-8')
            continue
        raw = original.replace('\r\n', '\n')
        m = re.match(r'^---\n(.*?)\n---[ \t]*(?:\n(.*))?$', raw, re.S)
        if not m:
            errors.add(f'{name}: kopblok ontbreekt of is niet afgesloten (--- … --- bovenaan)')
            continue

        ferr = []                                   # fouten van dit bestand (genegeerd bij een concept)
        if '\r\n' in original:
            line_no = original[:original.index('\r\n')].count('\n') + 1
            ferr.append(f'{name}, regel {line_no}: Windows-regeleinden (CRLF, U+000D U+000A); '
                        f'sla het bestand op met LF-regeleinden')
        meta = {}
        for n, line in enumerate(m.group(1).split('\n'), start=2):
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            if line[0] in ' \t':
                ferr.append(f'{name}, regel {n}: waarde over meerdere regels wordt niet ondersteund; '
                            f'schrijf ze op één regel')
                continue
            if ':' not in line:
                ferr.append(f'{name}, regel {n}: verwacht "sleutel: waarde", gevonden: {line.strip()!r}')
                continue
            key, value = line.split(':', 1)
            key = key.strip()
            if key not in NOTE_KEYS:
                ferr.append(f'{name}, regel {n}: onbekende sleutel "{key}" (toegestaan: {", ".join(NOTE_KEYS)})')
            elif key in meta:
                ferr.append(f'{name}, regel {n}: sleutel "{key}" staat er twee keer')
            else:
                parsed, problem = yaml_scalar(value)
                if problem:
                    ferr.append(f'{name}, regel {n} ({key}): {problem}')
                    meta[key] = None                    # al gemeld: niet nog eens als "ontbreekt"
                else:
                    meta[key] = parsed
                    for problem in (bad_chars(parsed) if isinstance(parsed, str) else []):
                        ferr.append(f'{name}, regel {n} ({key}): {problem}')

        # 1. Concept of niet? (fail closed: ontbreekt/ongeldig → fout, niet publiceren)
        draft = meta.get('draft')
        if draft not in ('true', 'false'):
            errors.add(f'{name}: "draft:" ontbreekt of is ongeldig (moet true of false zijn)')
            for e in ferr:
                errors.add(e)
            continue
        if draft == 'true':
            drafts[lang][path.stem] = name
            continue

        # 2. Gepubliceerd: alle controles
        for key in NOTE_KEYS:
            if key in meta and meta[key] is None:
                continue
            if not meta.get(key):
                ferr.append(f'{name}: "{key}:" ontbreekt of is leeg in het kopblok')
        if meta.get('date'):
            try:
                datetime.date.fromisoformat(meta['date'])
                if not re.match(r'^\d{4}-\d{2}-\d{2}$', meta['date']):
                    raise ValueError
            except ValueError:
                ferr.append(f'{name}: date "{meta["date"]}" is geen geldige datum (JJJJ-MM-DD)')
        raw_body = m.group(2) or ''
        body_start = len(m.group(1).split('\n')) + 3
        for n, line in enumerate(raw_body.split('\n'), start=body_start):
            for problem in bad_chars(line.rstrip(' '), edges=False):   # spaties aan regeleinden mogen
                ferr.append(f'{name}, regel {n}: {problem}')
        link_errors = Errors()
        check_links(raw_body, len(m.group(1).split('\n')) + 3, name, link_errors)
        ferr.extend(link_errors)
        body = raw_body.strip()
        if not body:
            ferr.append(f'{name}: de tekst onder het kopblok is leeg')
        if ferr:
            for e in ferr:
                errors.add(e)
            continue
        slug = path.stem
        meta = {k: v for k, v in meta.items() if k != 'draft'}
        notes.append({**meta, 'slug': slug, 'file': f'{slug}.html', 'body': md_to_html(body),
                      'source': name, 'raw': raw})
    return sorted(notes, key=lambda n: (n['date'], n['slug']), reverse=True)


def check_notes_parity(notes, drafts, errors):
    """Elke gepubliceerde notitie moet in alle talen gepubliceerd zijn."""
    slugs = {lang: {n['slug'] for n in notes[lang]} for lang in LANGS}
    for lang in LANGS:
        for other in LANGS:
            if other == lang:
                continue
            for slug in sorted(slugs[lang] - slugs[other]):
                if slug in drafts[other]:
                    errors.add(f'notes/{lang}/{slug}.md is gepubliceerd (draft: false), maar '
                               f'notes/{other}/{slug}.md is nog een concept (draft: true)')
                else:
                    errors.add(f'notes/{lang}/{slug}.md heeft geen vertaling: notes/{other}/{slug}.md ontbreekt')


# ── Verboden inhoud (denylist) ────────────────────────────────
def load_denylist(errors):
    """Leest content-denylist.txt: één term per regel (hoofdletterongevoelig, op woordgrenzen)
    of re:<reguliere expressie>. Ontbreekt het bestand, dan is dat een fout (fail closed)."""
    path = ROOT / DENYLIST
    if not path.is_file():
        errors.add(f'{DENYLIST} ontbreekt (verplicht: lijst met verboden inhoud)')
        return []
    rules = []
    for n, line in enumerate(path.read_text(encoding='utf-8').splitlines(), start=1):
        t = line.strip()
        if not t or t.startswith('#'):
            continue
        if t.startswith('re:'):
            try:
                rx = re.compile(t[3:], re.I)
            except re.error as e:
                errors.add(f'{DENYLIST}, regel {n}: ongeldige reguliere expressie ({e})')
                continue
            rules.append((rx, f'patroon op regel {n}'))
        else:
            rules.append((re.compile(r'(?<!\w)' + re.escape(t) + r'(?!\w)', re.I), f'term op regel {n}'))
    return rules


def masked(text):
    """Treffer half tonen in de log (geen volledige telefoonnummers of adressen in logs)."""
    return f'"{text[:2]}…" ({len(text)} tekens)'


def deny_hits(rules, text):
    """Eerste treffer (één melding per veld of regel, ook als meerdere regels passen)."""
    for rx, label in rules:
        m = rx.search(text)
        if m:
            yield m.group(0), label
            return


def scan_sources(rules, texts, notes, errors):
    """Eigen inhoud: content/<taal>/*.json (met veldpad) en gepubliceerde lab notes (met regel)."""
    for lang in LANGS:
        for key, value in leaves(texts[lang]):
            if isinstance(value, str):
                for hit, label in deny_hits(rules, value):
                    errors.add(f'{where(lang, key)}: verboden inhoud {masked(hit)} ({label} in {DENYLIST})')
        for note in notes[lang]:
            for n, line in enumerate(note['raw'].split('\n'), start=1):
                for hit, label in deny_hits(rules, line):
                    errors.add(f'{note["source"]}, regel {n}: verboden inhoud {masked(hit)} ({label} in {DENYLIST})')


def scan_output(rules, pages, files, errors):
    """Vangnet op wat online komt: alle HTML-pagina's en eigen tekstbestanden in dist/
    (ook tekst die rechtstreeks in templates of admin/config.yml staat)."""
    def scan(name, text):
        for n, line in enumerate(text.split('\n'), start=1):
            for hit, label in deny_hits(rules, line):
                errors.add(f'dist/{name}, regel {n}: verboden inhoud {masked(hit)} ({label} in {DENYLIST})')
    for path, html_text in pages.items():
        scan(path, html_text)
    for src, dest in files:
        if Path(dest).suffix.lower() in SCAN_EXT and not dest.startswith(SCAN_SKIP):
            scan(dest, src.read_text(encoding='utf-8', errors='replace'))


# ── Uploads en statische bestanden ────────────────────────────
def sniff(data):
    if data[:3] == b'\xff\xd8\xff':
        return 'jpeg'
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return 'png'
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return 'webp'
    if data[4:8] == b'ftyp' and data[8:12] in (b'avif', b'avis'):
        return 'avif'
    return None


def find_metadata(data, kind):
    """Zoekt EXIF/XMP/IPTC-blokken (o.a. GPS, camera). Geeft een lijst namen terug; leeg = schoon.
    Alleen de standaardbibliotheek: de containerstructuur van elk formaat wordt doorlopen."""
    found = []
    if kind == 'jpeg':
        i = 2
        while i + 4 <= len(data) and data[i] == 0xFF:
            marker = data[i + 1]
            if marker == 0xFF:                       # opvulbyte
                i += 1
                continue
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            if marker in (0xDA, 0xD9):               # begin beelddata / einde: geen metadata meer
                break
            length = int.from_bytes(data[i + 2:i + 4], 'big')
            body = data[i + 4:i + 2 + length]
            if marker == 0xE1 and body.startswith(b'Exif\x00'):
                found.append('EXIF')
            elif marker == 0xE1 and body.startswith((b'http://ns.adobe.com/xap/1.0/', b'http://ns.adobe.com/xmp/')):
                found.append('XMP')
            elif marker == 0xED:
                found.append('IPTC/Photoshop')
            i += 2 + length
    elif kind == 'png':
        i = 8
        while i + 8 <= len(data):
            length = int.from_bytes(data[i:i + 4], 'big')
            ctype = data[i + 4:i + 8]
            body = data[i + 8:i + 8 + length]
            if ctype == b'eXIf':
                found.append('EXIF')
            elif ctype in (b'iTXt', b'tEXt', b'zTXt') and body.startswith((b'XML:com.adobe.xmp', b'Raw profile type exif')):
                found.append('XMP' if body.startswith(b'XML') else 'EXIF')
            if ctype == b'IEND':
                break
            i += 12 + length
    elif kind == 'webp':
        i = 12
        while i + 8 <= len(data):
            ctype = data[i:i + 4]
            length = int.from_bytes(data[i + 4:i + 8], 'little')
            if ctype == b'EXIF':
                found.append('EXIF')
            elif ctype == b'XMP ':
                found.append('XMP')
            i += 8 + length + (length & 1)
    elif kind == 'avif':
        # Metadata staat als item in de 'meta'-box: item_type 'Exif' of 'mime' (XMP) in een 'infe'-box
        for m in re.finditer(rb'infe', data[:65536]):
            window = data[m.end():m.end() + 24]
            if b'Exif' in window:
                found.append('EXIF')
            elif b'mime' in window and b'rdf+xml' in data[m.end():m.end() + 64]:
                found.append('XMP')
    return sorted(set(found))


def check_uploads(errors):
    folder = ROOT / UPLOADS
    if not folder.exists():
        return
    for path in sorted(folder.rglob('*')):
        name = rel(path)
        if path.name in IGNORED_NAMES or path.is_dir() and not path.is_symlink():
            continue
        if path.is_symlink():
            errors.add(f'{name}: symbolische links zijn niet toegestaan')
            continue
        ext = path.suffix.lower()
        if ext not in UPLOAD_TYPES:
            errors.add(f'{name}: bestandstype niet toegestaan (alleen {", ".join(sorted(UPLOAD_TYPES))})')
            continue
        size = path.stat().st_size
        if size > UPLOAD_MAX_BYTES:
            errors.add(f'{name}: {size / 1048576:.1f} MB, maximum is {UPLOAD_MAX_BYTES // 1048576} MB')
            continue
        data = path.read_bytes()
        kind = sniff(data[:16])
        if kind != UPLOAD_TYPES[ext]:
            errors.add(f'{name}: inhoud is geen echte {ext[1:].upper()}-afbeelding')
            continue
        meta = find_metadata(data, kind)
        if meta:
            errors.add(f'{name}: bevat metadata ({", ".join(meta)}), mogelijk met GPS-locatie of '
                       f'cameragegevens. Verwijder die eerst (bv. opnieuw opslaan als webp via het CMS).')


def static_files(errors):
    """Alle bestanden uit STATIC als (bron, doel-pad in dist)."""
    files = []
    for entry, required in STATIC.items():
        src = ROOT / entry
        if src.is_symlink():
            errors.add(f'{entry}: symbolische links zijn niet toegestaan')
            continue
        if not src.exists():
            if required:
                errors.add(f'{entry} ontbreekt (verplicht in STATIC)')
            continue
        if src.is_file():
            files.append((src, entry))
            continue
        for path in sorted(src.rglob('*')):
            parts = path.relative_to(ROOT).parts
            if any(p in IGNORED_NAMES for p in parts):
                continue
            if path.is_symlink():
                errors.add(f'{rel(path)}: symbolische links zijn niet toegestaan')
            elif path.is_file():
                files.append((path, rel(path)))
    return files


# ── URL-helpers ───────────────────────────────────────────────
def lang_dir(lang):
    return '' if lang == DEFAULT_LANG else f'{lang}/'


def json_block(data):
    """JSON voor in een <script type="application/json"> (geen uitvoerbare code)."""
    return json.dumps(data, ensure_ascii=False).replace('</', '<\\/')


def terminal_data(t, urls):
    """Alles wat js/terminal.js nodig heeft, in de taal van de pagina."""
    return json_block({
        **t['home']['terminal']['cmd'],
        'whoami': t['home']['terminal']['whoami'],
        'skills': t['home']['terminal']['skills'],
        'projects': [c['title'] for group in t['projects']['groups'] for c in group['cards']],
        'urls': {'projects': urls['projects'], 'contact': urls['contact']},
    })


# ── netlify.toml: security headers + redirects ────────────────
def doc_header_paths():
    """Alle paden die de site-headers moeten krijgen: /, /en/, elke pagina uit PAGES met
       .html en zonder (index alleen met .html; /index stuurt Netlify zelf door naar /),
       en de lab notes."""
    paths = []
    for lang in LANGS:
        d = f'/{lang_dir(lang)}'
        paths.append(d)
        for names in PAGES.values():
            name = names[lang]
            paths.append(d + name)
            if name != 'index.html':
                paths.append(d + name[:-len('.html')])
        paths.append(f'{d}{NOTES_DIR}/*')
    return paths


def check_netlify(errors):
    path = ROOT / NETLIFY_TOML
    try:
        conf = tomllib.loads(path.read_text(encoding='utf-8'))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
        errors.add(f'{NETLIFY_TOML}: niet te lezen ({e})')
        return
    rules = conf.get('headers', [])
    redirects = conf.get('redirects', [])
    if not isinstance(rules, list) or not isinstance(redirects, list):
        errors.add(f'{NETLIFY_TOML}: [[headers]] en [[redirects]] moeten lijsten zijn')
        return

    # Headers: joker alleen waar toegelaten; elk paginapad precies één keer en allemaal gelijk
    for r in rules:
        f = r.get('for', '')
        if '*' in f and f not in ALLOWED_WILDCARDS:
            errors.add(f'{NETLIFY_TOML}: headerregel "{f}" met * is niet toegelaten '
                       f'(kan /admin of /images/uploads raken; gebruik exacte paden)')
    first = None
    for p in doc_header_paths():
        found = [r for r in rules if r.get('for') == p]
        if len(found) != 1:
            errors.add(f'{NETLIFY_TOML}: headerregel voor "{p}" moet precies één keer bestaan '
                       f'(nu {len(found)}×)')
            continue
        values = found[0].get('values', {})
        csp = [k for k in values if k in CSP_HEADERS]
        if len(csp) != 1:
            errors.add(f'{NETLIFY_TOML}: "{p}" moet precies één van {", ".join(CSP_HEADERS)} hebben')
        elif values[csp[0]] != SITE_CSP:
            errors.add(f'{NETLIFY_TOML}: CSP voor "{p}" is niet gelijk aan SITE_CSP in build.py')
        hsts = [k for k in values if k.lower() == HSTS_HEADER.lower()]
        if hsts != [HSTS_HEADER] or values[HSTS_HEADER] != SITE_HSTS:
            errors.add(f'{NETLIFY_TOML}: "{p}" moet precies één {HSTS_HEADER} = "{SITE_HSTS}" hebben')
        if first is None:
            first = (p, values)
        elif values != first[1]:
            errors.add(f'{NETLIFY_TOML}: headers voor "{p}" verschillen van die voor "{first[0]}"')

    # HSTS: nooit preload, en alleen op de paginaregels (één plek, één waarde)
    pages = set(doc_header_paths())
    for r in rules:
        for k, v in r.get('values', {}).items():
            if k.lower() != HSTS_HEADER.lower():
                continue
            if 'preload' in str(v).lower():
                errors.add(f'{NETLIFY_TOML}: {HSTS_HEADER} voor "{r.get("for")}" bevat preload '
                           f'(niet toegestaan: moeilijk terug te draaien)')
            if r.get('for') not in pages:
                errors.add(f'{NETLIFY_TOML}: {HSTS_HEADER} alleen op de paginaregels, niet op "{r.get("for")}"')

    # Redirects: nooit force; /en/* als laatste
    for r in redirects:
        if r.get('force'):
            errors.add(f'{NETLIFY_TOML}: redirect {r.get("from")} heeft force = true (niet toegestaan)')
    if not redirects or redirects[-1].get('from') != '/en/*':
        errors.add(f'{NETLIFY_TOML}: de redirect /en/* → /en/404.html moet de laatste regel zijn')


# ── .well-known/security.txt (RFC 9116) ───────────────────────
def check_security_txt(errors, warnings, now=None):
    path = ROOT / SECURITY_TXT
    if not path.is_file():
        return                                       # ontbreken meldt static_files() al
    name = SECURITY_TXT
    raw = path.read_bytes()
    if raw.startswith(b'\xef\xbb\xbf'):
        errors.add(f'{name}: begint met een BOM (opslaan als UTF-8 zonder BOM)')
    if b'\r' in raw:
        errors.add(f'{name}: bevat CR (Windows-regeleinden); alleen LF')
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError as e:
        errors.add(f'{name}: geen geldige UTF-8 ({e})')
        return
    if not text.endswith('\n'):
        errors.add(f'{name}: moet eindigen op een regeleinde')

    fields = {}
    for n, line in enumerate(text.lstrip('\ufeff').split('\n'), 1):
        if any(ord(c) < 32 and c not in '\r' or c == '\x7f' for c in line):
            errors.add(f'{name}, regel {n}: tab of stuurteken')
            continue
        line = line.rstrip('\r')
        if not line.strip() or line.startswith('#'):
            continue
        if line.startswith('-----'):
            errors.add(f'{name}, regel {n}: PGP-handtekening hoort hier niet (niet gebruikt)')
            continue
        key, sep, value = line.partition(':')
        key, value = key.strip().lower(), value.strip()
        if not sep or not value or ' ' in key:
            errors.add(f'{name}, regel {n}: verwacht "Veld: waarde"')
        elif key not in SECURITY_TXT_FIELDS:
            errors.add(f'{name}, regel {n}: onbekend veld "{key}"')
        else:
            fields.setdefault(key, []).append((n, value))

    page_urls = {f'{SITE_URL}/{lang_dir(lang)}{names[lang]}' for lang in LANGS for names in PAGES.values()}
    contacts = fields.get('contact', [])
    if not contacts:
        errors.add(f'{name}: Contact ontbreekt (verplicht)')
    for n, v in contacts:
        if not v.startswith('https://'):
            errors.add(f'{name}, regel {n}: Contact alleen als https://-adres (geen e-mail)')
        elif v.startswith(SITE_URL + '/') and v not in page_urls:
            errors.add(f'{name}, regel {n}: Contact {v} is geen pagina van de site')

    expires = fields.get('expires', [])
    if len(expires) != 1:
        errors.add(f'{name}: Expires moet precies één keer voorkomen (nu {len(expires)}×)')
    else:
        n, v = expires[0]
        if not RFC3339.match(v):
            errors.add(f'{name}, regel {n}: Expires "{v}" is geen datum-tijd zoals 2027-11-30T23:00:00Z')
        else:
            when = datetime.datetime.fromisoformat(v.replace('Z', '+00:00'))
            now = now or datetime.datetime.now(datetime.timezone.utc)
            days = (when - now).total_seconds() / 86400
            if days <= 0:
                errors.add(f'{name}, regel {n}: Expires {v} is verstreken — zet de datum vooruit '
                           f'(hoogstens {SECURITY_TXT_MAX_DAYS} dagen)')
            elif days > SECURITY_TXT_MAX_DAYS:
                errors.add(f'{name}, regel {n}: Expires {v} ligt meer dan {SECURITY_TXT_MAX_DAYS} '
                           f'dagen vooruit (RFC 9116: minder dan een jaar)')
            elif days <= SECURITY_TXT_WARN_DAYS:
                warnings.append(f'{name}: Expires {v} verloopt over {int(days)} dag(en) — '
                                f'zet de datum vooruit, anders stopt de build na die datum')

    canonical = f'{SITE_URL}/{SECURITY_TXT}'
    if canonical not in [v for _, v in fields.get('canonical', [])]:
        errors.add(f'{name}: Canonical {canonical} ontbreekt')
    langs = fields.get('preferred-languages', [])
    if len(langs) > 1:
        errors.add(f'{name}: Preferred-Languages hoogstens één keer')
    for n, v in langs:
        if not all(LANG_TAG.match(t.strip()) for t in v.split(',')):
            errors.add(f'{name}, regel {n}: Preferred-Languages "{v}" is geen lijst van taalcodes')


# ── Pagina's renderen (in het geheugen) ───────────────────────
def render_page(texts, lang, rel_path, template, alt_paths, extra, page_opts=None, active=None, hreflangs=LANGS,
                error_page=False):
    """Rendert één pagina en geeft (pad in dist, html) terug.
       rel_path   : pad binnen de taalmap (bv. 'cv.html' of 'lab-notes/x.html')
       alt_paths  : {taal: pad binnen díe taalmap} voor de taalwisselaar
       hreflangs  : talen waarvoor alt_paths een echte vertaling is (hreflang-tags)
       error_page : 404-pagina: absolute paden, geen canonical/hreflang, noindex
    """
    page_opts = page_opts or {}
    if error_page:
        root = '/'                                         # werkt op elke diepte (/a/b/c)
        base = f'/{lang_dir(lang)}'
    else:
        depth = rel_path.count('/')
        base = '../' * depth                               # terug naar de taalmap
        root = base + ('' if lang == DEFAULT_LANG else '../')   # terug naar de site-root

    def absolute(l, path):
        path = re.sub(r'(^|/)index\.html$', r'\1', path)
        return f'{SITE_URL}/{lang_dir(l)}{path}'

    ctx = {
        **texts[lang],
        'lang': lang,
        'root': root,
        'base': base,
        # links naar de andere pagina's in dezelfde taal
        'url': {pid: n[lang] for pid, n in PAGES.items()},
        'notes_url': f'{NOTES_DIR}/index.html',
        'active': {pid: ' class="active" aria-current="page"' if pid == active else ''
                   for pid in list(PAGES) + ['notes']},
        'cta_current': ' aria-current="page"' if active == 'contact' else '',
        'extra_styles': page_opts.get('styles', []),
        'extra_modules': page_opts.get('modules', []),
        'preloads': page_opts.get('preloads', []),
        # SEO: canonical + hreflang (absolute URL's)
        'canonical': absolute(lang, rel_path),
        'alts': [{'lang': l, 'href': absolute(l, alt_paths[l])} for l in hreflangs],
        'x_default': absolute(DEFAULT_LANG, alt_paths[DEFAULT_LANG]) if DEFAULT_LANG in hreflangs else '',
        # taalwisselaar: zelfde pagina in de andere taal (relatief pad)
        'switch': {l: f'{root}{lang_dir(l)}{p}' for l, p in alt_paths.items()},
        'lang_current': {l: ' aria-current="true"' if l == lang else '' for l in LANGS},
        'generated_note': GENERATED_NOTE,
        **extra,
    }
    if error_page:
        ctx.update(canonical='', alts=[], x_default='', noindex=True, csp_meta=CSP_META)
    try:
        ctx['terminal_json'] = terminal_data(texts[lang], ctx['url'])
    except (KeyError, TypeError) as e:
        raise BuildError(f'{CONTENT_DIR}/{lang}/home.json: gegevens voor de terminal ontbreken ({e})')
    ctx['content'] = render(template, ctx).rstrip('\n')
    return f'{lang_dir(lang)}{rel_path}', render('_layout.html', ctx)


def render_site(texts, notes, errors):
    pages = {}

    def add(*args, **kwargs):
        try:
            path, out = render_page(*args, **kwargs)
            pages[path] = out
        except BuildError as e:
            errors.add(str(e))

    for lang in LANGS:
        common = {'has_notes': bool(notes[lang])}       # nav-link alleen als er artikels zijn

        # Gewone pagina's
        for page_id, names in PAGES.items():
            add(texts, lang, names[lang], f'{page_id}.html',
                alt_paths={l: names[l] for l in LANGS},
                extra={**common, 'page': texts[lang]['pages'][page_id]},
                page_opts=names, active=page_id)

        # Lab notes: lijst + één pagina per artikel (elk artikel bestaat in alle talen)
        if notes[lang]:
            add(texts, lang, f'{NOTES_DIR}/index.html', 'notes-index.html',
                alt_paths={l: f'{NOTES_DIR}/index.html' for l in LANGS},
                extra={**common, 'notes_list': notes[lang],
                       'page': {'title': f'{texts[lang]["notes"]["title"]} — Ali Tunç',
                                'description': texts[lang]['notes']['intro']}},
                active='notes')
            for note in notes[lang]:
                add(texts, lang, f'{NOTES_DIR}/{note["file"]}', 'note.html',
                    alt_paths={l: f'{NOTES_DIR}/{note["file"]}' for l in LANGS},
                    extra={**common, 'note': note,
                           'page': {'title': f'{note["title"]} — Ali Tunç',
                                    'description': note['description']}},
                    active='notes')

        # 404 (zie 404-PAGINA bovenaan); taalwisselaar → homepage van elke taal
        nf = texts[lang]['notfound']
        add(texts, lang, '404.html', '404.html',
            alt_paths={l: '' for l in LANGS},
            extra={**common, 'page': {'title': f'{nf["label"]} — {nf["title"]} — Ali Tunç',
                                      'description': nf['text']}},
            error_page=True)
    return pages


# ── Schrijven naar dist/ ──────────────────────────────────────
def write_dist(pages, files):
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir()
    for path, content in pages.items():
        out = TMP / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding='utf-8', newline='\n')
    for src, dest in files:
        out = TMP / dest
        if out.exists():
            raise BuildError(f'{dest}: botst met een gegenereerde pagina')
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, out)
    if DIST.exists():
        shutil.rmtree(DIST)
    TMP.rename(DIST)


def build(list_output=False):
    errors = Errors()

    # 1. Controle
    texts = {lang: load_texts(lang, errors) for lang in LANGS}
    texts_ok = all(isinstance(t, dict) for t in texts.values())
    if texts_ok:
        moved = check_order(texts, errors)
        check_texts(texts, errors, skip=moved)
        check_code_bound(texts, errors)
        check_untranslated(texts, errors)
        check_runtime_json(texts, errors)
    drafts = {lang: {} for lang in LANGS}
    notes = {lang: load_notes(lang, errors, drafts) for lang in LANGS}
    check_notes_parity(notes, drafts, errors)
    check_uploads(errors)
    check_netlify(errors)
    warnings = []
    check_security_txt(errors, warnings)
    files = static_files(errors)
    deny = load_denylist(errors)
    if deny and texts_ok:
        scan_sources(deny, texts, notes, errors)

    # 2. Renderen (alleen als de teksten bruikbaar zijn; template-fouten worden ook verzameld)
    pages = render_site(texts, notes, errors) if texts_ok and not errors else {}
    if deny and pages and not errors:
        scan_output(deny, pages, files, errors)        # vangnet: ook tekst in templates en config

    concept_lines = [f'  concept (niet gepubliceerd): {f}' for lang in LANGS for f in drafts[lang].values()]

    if errors:
        print(f'BUILD MISLUKT — {len(errors)} fout(en):', file=sys.stderr)
        for e in errors:
            print(f'  FOUT: {e}', file=sys.stderr)
        print('dist/ is niet aangepast.', file=sys.stderr)
        for w in warnings:
            print(f'  WAARSCHUWING: {w}', file=sys.stderr)
        for line in concept_lines:
            print(line, file=sys.stderr)
        sys.exit(1)

    # 3. Schrijven
    try:
        write_dist(pages, files)
    except (BuildError, OSError) as e:
        shutil.rmtree(TMP, ignore_errors=True)
        print(f'BUILD MISLUKT bij het schrijven: {e}', file=sys.stderr)
        print('Tip: staat dist/ nog open in een server of verkenner? Sluit die en probeer opnieuw.',
              file=sys.stderr)
        sys.exit(1)

    out_files = sorted(p for p in DIST.rglob('*') if p.is_file())
    size = sum(p.stat().st_size for p in out_files)
    print(f'OK: {len(pages)} pagina\'s ({", ".join(LANGS)}) + {len(files)} statische bestanden '
          f'→ dist/ ({len(out_files)} bestanden, {size / 1024:.0f} KB)')
    for w in warnings:
        print(f'  WAARSCHUWING: {w}')
    for line in concept_lines:
        print(line)
    if list_output:
        for p in out_files:
            print(f'  {p.relative_to(DIST).as_posix():60} {p.stat().st_size:>9}')


if __name__ == '__main__':
    args = sys.argv[1:]
    if any(a not in ('--list',) for a in args):
        sys.exit('Gebruik: python build.py [--list]')
    build(list_output='--list' in args)
