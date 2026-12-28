import re
from pathlib import Path
from urllib.parse import urljoin
from xml.sax.saxutils import escape
import requests
from django.conf import settings
from django.core.management.base import BaseCommand
from circuits.track_info import DEFAULT_TRACK, TRACKS

WIKI_HEADERS = {'User-Agent': 'RevLineApp/1.0 (https://github.com/Powercube7/RevLine)'}
WEB_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
}

CIRCUITS = [
    ('motorpark-romania', 'MotorPark Romania', [('ro', 'MotorPark_România'), ('en', 'MotorPark_Romania')], 'https://motorparkromania.ro/'),
    ('transilvania-motor-ring', 'Transilvania Motor Ring', [('ro', 'Transilvania_Motor_Ring'), ('en', 'Transilvania_Motor_Ring')], 'https://transilvaniamotorring.com/'),
    ('mugello', 'Autodromo Internazionale del Mugello', [('en', 'Mugello_Circuit'), ('it', 'Autodromo_internazionale_del_Mugello')], 'https://www.mugellocircuit.com/en/'),
    ('brno', 'Brno Circuit', [('en', 'Brno_Circuit'), ('cs', 'Masarykův_okruh')], 'https://www.automotodrombrno.cz/en/'),
    ('red-bull-ring', 'Red Bull Ring', [('en', 'Red_Bull_Ring'), ('de', 'Red_Bull_Ring')], 'https://www.redbullring.com/en/'),
    ('monza', 'Autodromo Nazionale Monza', [('en', 'Monza_Circuit'), ('it', 'Autodromo_nazionale_di_Monza')], 'https://www.monzanet.it/en/'),
    ('estoril', 'Autodromo do Estoril', [('en', 'Circuito_do_Estoril'), ('pt', 'Autódromo_do_Estoril')], 'https://www.circuito-estoril.pt/en/'),
    ('lusail', 'Lusail International Circuit', [('en', 'Lusail_International_Circuit')], 'https://www.lcsc.qa/'),
    ('spa-francorchamps', 'Circuit de Spa-Francorchamps', [('en', 'Circuit_de_Spa-Francorchamps'), ('fr', 'Circuit_de_Spa-Francorchamps')], 'https://www.spa-francorchamps.be/en'),
    ('portimao', 'Algarve International Circuit', [('en', 'Algarve_International_Circuit'), ('pt', 'Autódromo_Internacional_do_Algarve')], 'https://autodromodoalgarve.com/en/'),
    ('jerez', 'Circuito de Jerez - Angel Nieto', [('en', 'Circuito_de_Jerez'), ('es', 'Circuito_de_Jerez')], 'https://www.circuitodejerez.com/en/'),
    ('misano', 'Misano World Circuit Marco Simoncelli', [('en', 'Misano_World_Circuit_Marco_Simoncelli'), ('it', 'Misano_World_Circuit_Marco_Simoncelli')], 'https://www.misanocircuit.com/en/'),
    ('motorland-aragon', 'MotorLand Aragon', [('en', 'MotorLand_Aragón'), ('es', 'MotorLand_Aragón')], 'https://www.motorlandaragon.com/en'),
    ('imola', 'Autodromo Enzo e Dino Ferrari (Imola)', [('en', 'Imola_Circuit'), ('it', 'Autodromo_Enzo_e_Dino_Ferrari')], 'https://www.autodromoimola.it/en/'),
    ('vallelunga', 'Autodromo Vallelunga Piero Taruffi', [('en', 'Vallelunga_Circuit'), ('it', 'Autodromo_di_Vallelunga')], 'https://www.vallelunga.it/en/'),
    ('cremona', 'Cremona Circuit', [('en', 'Cremona_Circuit'), ('it', 'Cremona_Circuit')], 'https://www.cremonacircuit.it/en/'),
    ('varano', 'Autodromo Riccardo Paletti (Varano)', [('en', 'Autodromo_Riccardo_Paletti'), ('it', 'Autodromo_Riccardo_Paletti')], 'https://www.varano.it/'),
    ('assen', 'TT Circuit Assen', [('en', 'TT_Circuit_Assen'), ('nl', 'TT_Circuit_Assen')], 'https://www.ttcircuit.com/en/'),
    ('barcelona-catalunya', 'Circuit de Barcelona-Catalunya', [('en', 'Circuit_de_Barcelona-Catalunya'), ('es', 'Circuito_de_Barcelona-Cataluña')], 'https://www.circuitcat.com/en/'),
    ('sachsenring', 'Sachsenring', [('en', 'Sachsenring'), ('de', 'Sachsenring')], 'https://www.sachsenring-circuit.com/en/'),
    ('hungaroring', 'Hungaroring', [('en', 'Hungaroring'), ('hu', 'Hungaroring')], 'https://hungaroring.hu/site/en/'),
    ('slovakia-ring', 'Slovakia Ring', [('en', 'Automotodróm_Slovakia_Ring'), ('sk', 'Slovakia_Ring')], 'https://slovakiaring.sk/en/'),
]

IGNORE_WIKI_IMG = re.compile(
    r'(commons-logo|wikipedia|wikibooks|wikinews|wikiquote|wikisource|wiktionary|'
    r'wikidata|flag_of|question_book|ambox|padlock|edit-clear|folder_hexagonal|'
    r'symbol_|nuvola_|crystal_|gnome-|portal-|stub|icon|increase|decrease|'
    r'formula_one|formula1|f1_logo|motogp_logo|worldsbk|wsbk|fim_logo|fia_logo|'
    r'6_hours|24_hours|12_hours|gt_world|elms|wec_logo|dtm_logo|ferrari|red_bull_racing)',
    re.IGNORECASE,
)

BAD_SITE_IMG = (
    'sponsor', 'partner', 'cookie', 'facebook', 'instagram', 'youtube',
    'twitter', 'tiktok', 'linkedin', 'whatsapp', 'flag', 'lang', 'cart',
    'login', 'search', 'arrow', 'close', 'menu', 'fia', 'fim', 'motogp',
    'pirelli', 'michelin', 'dunlop', 'brembo', 'monster', 'heineken',
)


def fetch_wiki_page_logo(session, lang, title):
    api = f'https://{lang}.wikipedia.org/w/api.php'
    try:
        r = session.get(
            api,
            params={
                'action': 'query',
                'format': 'json',
                'redirects': 1,
                'titles': title,
                'prop': 'images|pageprops',
                'imlimit': 50,
            },
            headers=WIKI_HEADERS,
            timeout=10,
        )
        if r.status_code != 200:
            return None, None
        pages = (r.json().get('query') or {}).get('pages') or {}
    except Exception:
        return None, None

    qid = None
    logo_files = []

    for page in pages.values():
        qid = qid or (page.get('pageprops') or {}).get('wikibase_item')
        for img in page.get('images') or []:
            fname = img.get('title', '')
            low = fname.lower()
            if IGNORE_WIKI_IMG.search(low):
                continue
            if any(k in low for k in ('logo', 'emblem', 'wordmark', 'logotipo', 'marchio')):
                logo_files.append(fname)

    for fname in logo_files:
        try:
            r2 = session.get(
                api,
                params={
                    'action': 'query',
                    'format': 'json',
                    'titles': fname,
                    'prop': 'imageinfo',
                    'iiprop': 'url|mime|size',
                    'iiurlwidth': 800,
                },
                headers=WIKI_HEADERS,
                timeout=10,
            )
            if r2.status_code != 200:
                continue
            p2 = (r2.json().get('query') or {}).get('pages') or {}
            for page in p2.values():
                info = (page.get('imageinfo') or [{}])[0]
                url = info.get('thumburl') or info.get('url')
                if url:
                    return (url, f'WIKI-{lang.upper()} {fname}'), qid
        except Exception:
            continue

    return None, qid


def fetch_wikidata_logo(session, qid):
    if not qid:
        return None
    try:
        wd = session.get(
            'https://www.wikidata.org/w/api.php',
            params={
                'action': 'wbgetclaims',
                'format': 'json',
                'entity': qid,
                'property': 'P154',
            },
            headers=WIKI_HEADERS,
            timeout=10,
        )
        if wd.status_code != 200:
            return None
        claims = (wd.json().get('claims') or {}).get('P154') or []
        if not claims:
            return None
        fname = claims[0].get('mainsnak', {}).get('datavalue', {}).get('value')
        if not fname or IGNORE_WIKI_IMG.search(fname):
            return None

        r = session.get(
            'https://commons.wikimedia.org/w/api.php',
            params={
                'action': 'query',
                'format': 'json',
                'titles': f'File:{fname}',
                'prop': 'imageinfo',
                'iiprop': 'url|mime',
                'iiurlwidth': 800,
            },
            headers=WIKI_HEADERS,
            timeout=10,
        )
        if r.status_code != 200:
            return None
        for page in ((r.json().get('query') or {}).get('pages') or {}).values():
            info = (page.get('imageinfo') or [{}])[0]
            url = info.get('thumburl') or info.get('url')
            if url:
                return url, f'WIKIDATA {fname}'
    except Exception:
        return None
    return None


def scrape_official_logo(session, site_url):
    try:
        r = session.get(site_url, headers=WEB_HEADERS, timeout=10, allow_redirects=True)
        if r.status_code != 200:
            return []
        html = r.text
        base = r.url
    except Exception:
        return []

    header_match = re.search(r'<header[^>]*>(.*?)</header>', html, re.IGNORECASE | re.DOTALL)
    zones = [header_match.group(1), html[:18000]] if header_match else [html[:18000]]

    urls = []
    seen = set()
    for zone in zones:
        for img_tag in re.findall(r'<img[^>]+>', zone, re.IGNORECASE):
            low = img_tag.lower()
            if 'logo' not in low and 'brand' not in low:
                continue
            if any(b in low for b in BAD_SITE_IMG):
                continue
            m = re.search(r'(?:src|data-src|data-lazy-src)=["\']([^"\']+)["\']', img_tag, re.IGNORECASE)
            if not m:
                continue
            raw = m.group(1).strip()
            if raw.startswith('data:') or raw.lower().endswith('.ico'):
                continue
            full = urljoin(base, raw)
            if full not in seen:
                seen.add(full)
                urls.append(full)
    return urls


def download_logo(session, url, headers):
    try:
        r = session.get(url, headers=headers, timeout=15)
        r.raise_for_status()
        ctype = (r.headers.get('Content-Type') or '').lower()
        if not ctype.startswith('image/'):
            return None, None
        if 'svg' in ctype or url.lower().split('?')[0].endswith('.svg'):
            if len(r.content) < 200 or b'<svg' not in r.content.lower():
                return None, None
            return r.content, 'svg'
        if len(r.content) < 1200:
            return None, None
        if 'png' in ctype:
            return r.content, 'png'
        if 'webp' in ctype:
            return r.content, 'webp'
        return r.content, 'jpg'
    except Exception:
        return None, None


def build_fallback_badge_svg(name):
    meta = TRACKS.get(name, DEFAULT_TRACK)
    code = escape(meta['code'])
    svg_path = meta['svg_path']
    short_name = name.split('(')[0].strip()
    if len(short_name) > 26:
        parts = short_name.split()
        mid = len(parts) // 2
        line1 = escape(' '.join(parts[:mid]).upper())
        line2 = escape(' '.join(parts[mid:]).upper())
        title_svg = (
            f'<text x="200" y="138" text-anchor="middle" fill="#0f172a" font-family="Arial,Helvetica,sans-serif" font-size="16" font-weight="900" letter-spacing="1.2">{line1}</text>'
            f'<text x="200" y="158" text-anchor="middle" fill="#dc2626" font-family="Arial,Helvetica,sans-serif" font-size="15" font-weight="800" letter-spacing="1.2">{line2}</text>'
        )
    else:
        line1 = escape(short_name.upper())
        title_svg = (
            f'<text x="200" y="148" text-anchor="middle" fill="#0f172a" font-family="Arial,Helvetica,sans-serif" font-size="18" font-weight="900" letter-spacing="1.4">{line1}</text>'
        )

    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 180">'
        '<g transform="translate(100,12) scale(1.0)">'
        f'<path d="{svg_path}" fill="none" stroke="#dc2626" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" opacity="0.25"/>'
        f'<path d="{svg_path}" fill="none" stroke="#0f172a" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
        '</g>'
        f'{title_svg}'
        f'<text x="200" y="172" text-anchor="middle" fill="#64748b" font-family="Arial,Helvetica,sans-serif" font-size="10" font-weight="700" letter-spacing="2">OFFICIAL CIRCUIT · {code}</text>'
        '</svg>'
    )
    return svg.encode('utf-8')


class Command(BaseCommand):
    def handle(self, *args, **options):
        out_dir = Path(settings.BASE_DIR) / 'static' / 'img' / 'circuits'
        out_dir.mkdir(parents=True, exist_ok=True)
        session = requests.Session()

        for slug, name, wiki_pages, site_url in CIRCUITS:
            data = None
            ext = None
            source = ''
            qid = None

            for lang, title in wiki_pages:
                found, page_qid = fetch_wiki_page_logo(session, lang, title)
                qid = qid or page_qid
                if found:
                    data, ext = download_logo(session, found[0], WIKI_HEADERS)
                    if data:
                        source = found[1]
                        break

            if not data and qid:
                wd = fetch_wikidata_logo(session, qid)
                if wd:
                    data, ext = download_logo(session, wd[0], WIKI_HEADERS)
                    if data:
                        source = wd[1]

            if not data:
                for logo_url in scrape_official_logo(session, site_url):
                    data, ext = download_logo(session, logo_url, WEB_HEADERS)
                    if data:
                        source = f'SITE {logo_url}'
                        break

            if not data:
                data = build_fallback_badge_svg(name)
                ext = 'svg'
                source = 'SVG-BADGE'

            for old in list(out_dir.glob(f'{slug}.*')) + list(out_dir.glob(f'{slug}-logo.*')):
                old.unlink()

            filename = f'{slug}-logo.{ext}'
            (out_dir / filename).write_bytes(data)
            self.stdout.write(f'OK   {filename} <- {source}')
        
    

 