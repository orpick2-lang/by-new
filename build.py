import json, os, re
from html import escape as e, unescape
from functools import lru_cache
from PIL import Image
from pathlib import Path
from urllib.parse import urlsplit, unquote, quote
from lxml import html, etree
from content import SERVICES, PROJECTS, FEATURED, GUIDES
from navigation import GROUPS, CATEGORY_GUIDE

BASE = 'https://www.by-p.com'
BLOG = '/category/בלוג/'
ABOUT = '/אודות/'
CONTACT = '/יצירת-קשר/'
DIST = Path(os.environ.get('BY_OUTPUT_DIR', 'dist'))
PREVIEW = os.environ.get('BY_BUILD_TARGET') != 'production'
# Preview builds are fully closed to search engines and AI crawlers
PREVIEW_ROBOTS = 'noindex, nofollow, noarchive, nosnippet, noimageindex, noai, noimageai'
EN_BLOG = '/en/category/blog/'
PROJECT_INDEX = '/projects/'
EN_PROJECT_INDEX = '/en/projects/'
PROJECT_REDIRECTS = {'/projects/חנות-פופאפ-תנאור/': '/project_type/ביתנים-ותערוכות/'}
LIVE_FORM = BASE + CONTACT + '#form-field-name'
PHONE_LABEL = '03-9242682'
TEL = '+97239242682'
WP_DATA = Path('wordpress-content.json')
SITE_TITLE = 'B.Y Group'
INTRO = 'הפקת אירועי חברה וכנסים, עיצוב והקמת ביתנים לתערוכות, תוכן ווידאו ופתרונות לחללים מסחריים.'
TOPICS = {'events':'אירועי חברה','booths':'ביתנים ותערוכות','conferences':'כנסים','studio':'תוכן ווידאו','retreat':'נופש חברה','spaces':'חללים מסחריים','other':'עוד מהבלוג'}
PRIMARY = {'events':'events','booths':'booths','conferences':'conferences','studio':'studio','retreat':'retreat','spaces':'spaces','other':'events'}
TAGS = 'p h1 h2 h3 h4 h5 h6 a ul ol li blockquote strong b em i span div img figure figcaption br hr bdi table thead tbody tr td th caption time code pre dl dt dd'.split()

def pretty(value):
    return unescape(value).replace('–','-').replace('—','-').replace('\xa0',' ').strip()

def plain(value):
    try:
        return ' '.join(pretty(html.fragment_fromstring(value, create_parent='div').text_content()).split())
    except etree.ParserError:
        return ''

def wp_path(value):
    return unquote(urlsplit(value).path)

def wp_image(post):
    img = post.get('_embedded', {}).get('wp:featuredmedia', [{}])[0]
    return img.get('media_details', {}).get('sizes', {}).get('large', {}).get('source_url') or img.get('source_url','')

def classify(title, slug):
    exact = {'smart-led':'booths','interactive-exhibition-solutions':'booths','event-branding':'events','company-event-kinneret':'retreat','offsite':'retreat','רעיונות-למסיבת-פורים-לעובדים':'events','פופ-אפ':'booths','תוכן-לאירועים':'studio','תפקיד-הבמאי-באירוע':'events'}
    if slug in exact:
        return exact[slug]
    tests = [('spaces', 'חלל.ם מסחרי|חנויות|חזותי|פופאפ'), ('booths', 'ביתן|ביתנים|תערוכ|מרכז הירידים'), ('studio', 'וידאו|סרטון|סרטונ|אנימצי|אוואטר|פרסומת|פרסומות|בינה מלאכותית'), ('retreat', 'נופש|ריטריט|אופסייט'), ('conferences', 'כנס|כנסים|יום עיון'),('events','אירוע|עובד|גיבוש|הרמת כוסית|השקה|מצטיינים|kick off')]
    return next((key for key, pattern in tests if re.search(pattern,title,re.I)), 'other')

if not WP_DATA.exists():
    raw = json.loads(Path('/tmp/by-posts-all.json').read_text())
    projects = {item['slug']:wp_image(item) for item in json.loads(Path('/tmp/by-projects.json').read_text()) if item['slug'] in PROJECTS}
    content = []
    for item in raw:
        slug = unquote(item['slug'])
        title = plain(item['title']['rendered'])
        content.append({'slug':slug,'path':wp_path(item['link']),'title':title,'date':item['date'],'modified':item['modified'],'image':wp_image(item),'intro':plain(item['excerpt']['rendered']).replace('[…]','').strip(),'body':item['content']['rendered'],'topic':classify(title,slug),'lang':'en' if slug in {'company-event-at-the-beach','employee-experience'} else 'he'})
    WP_DATA.write_text(json.dumps({'posts':content,'projects':projects},ensure_ascii=False,indent=2))

snapshot = json.loads(WP_DATA.read_text())
POSTS = {p['slug']: p for p in snapshot['posts']}
CATEGORIES = {p['path']: p for p in json.loads(Path('categories.json').read_text())}
# Category cover images chosen by the client (used for the hero, the menu, social sharing and related tiles)
# Images shown only in the menu
MENU_COVERS = {'/project_type/תוכן-וקריאייטיב/': '/assets/menu-content-creative.webp', '/project_type/הפקות/': 'https://www.by-p.com/wp-content/uploads/2026/01/DC0_8305-scaled.jpg'}
# Categories with no suitable photo yet: shown as designed typographic cards
NO_IMAGE = {}   # every category now has a real cover
CATEGORY_COVERS = {
    '/project_type/מיתוג-חלל-פנים-חוץ/': 'https://www.by-p.com/wp-content/uploads/2024/02/20231129_162303-scaled.jpg',
    '/project_type/ביתנים-וחללים-מסחריים/': '/assets/פופ-אפ-פקטורי-54.webp',
    '/project_type/הפקות/': 'https://www.by-p.com/wp-content/uploads/2023/12/Tomer-Foltyn-2022_11_29-Mobileye-IPO-0482-scaled.jpg',
    '/project_type/כנסים-ממשלתיים/': '/assets/hybrid-conference-production.webp',
    '/project_type/ביתנים-ותערוכות/': '/assets/roche.webp',
    '/project_type/תוכן-וקריאייטיב/': 'https://www.by-p.com/wp-content/uploads/2025/09/תמונת-רקע-scaled.jpg',
    '/project_type/אירועי-חברה/': 'https://www.by-p.com/wp-content/uploads/2024/05/פוסט-אירוע-מופע-scaled.jpg',
    '/project_type/חללים-מסחריים-חנויות-ופופ-אפים/': 'https://www.by-p.com/wp-content/uploads/2026/01/IMG-20251029-WA0049.jpg',
    '/project_type/מיצגי-במה-ומולטימדיה/': 'https://www.by-p.com/wp-content/uploads/2024/11/Foltyn-2024_11_09-Zohar-Revivo-102-1-scaled.jpg',
    '/project_type/מופעים-ואירועי-קונספט/': 'https://www.by-p.com/wp-content/uploads/2024/01/סייברארק-הזמר-במסכה.jpg',
}
for _path, _cover in CATEGORY_COVERS.items():
    if _path in CATEGORIES:
        CATEGORIES[_path]['og_image'] = _cover


def _landscape(url):
    m = re.search(r'-(\d+)x(\d+)\.\w+$', url)
    return not m or int(m[1]) >= int(m[2])


def _allocate_covers():
    # One distinct cover per category, so tiles and menus never repeat the same photo
    used, covers = set(), {}
    order = sorted(CATEGORIES, key=lambda k: (k not in CATEGORY_COVERS, not CATEGORIES[k].get('og_image')))
    for path in order:
        if path in NO_IMAGE:
            continue
        cat = CATEGORIES[path]
        pics = [cat.get('og_image')] if cat.get('og_image') else []
        projects = [x.get('image') for x in cat.get('projects', []) if x.get('image')]
        pics += [x for x in projects if _landscape(x)] + [x for x in projects if not _landscape(x)]
        choice = next((x for x in pics if x not in used), pics[0] if pics else '')
        if choice:
            used.add(choice)
            covers[path] = choice
    return covers


CATEGORY_COVER = _allocate_covers()
SITE_MEDIA = json.loads(Path('site-media.json').read_text())
CATEGORY_CONTENT = json.loads(Path('category-content.json').read_text())
# Completed English category content (translated from the fuller Hebrew page)
for _path, _c in json.loads(Path('en-category-content.json').read_text()).items():
    CATEGORY_CONTENT.setdefault(_path, {}).update({'intro': _c['intro'], 'blocks': _c['blocks'], 'faq': [{'question': q, 'answer': f'<p>{a}</p>'} for q, a in _c['faq']]})
PROJECT_DATA = {entry['path']: entry for entry in json.loads(Path('projects-content.json').read_text())}
# Completed English translations for projects whose English text was much shorter than the Hebrew
EN_TRANSLATED = set(json.loads(Path('en-translations.json').read_text()))
for _path, _body in json.loads(Path('en-translations.json').read_text()).items():
    if _path in PROJECT_DATA:
        PROJECT_DATA[_path]['body'] = _body
PROJECT_CATEGORIES = {}
TEAM_PAGES = json.loads(Path('team-pages.json').read_text())
CRUMBS = json.loads(Path('crumbs.json').read_text()) if Path('crumbs.json').exists() else {}
ALTERNATES = json.loads(Path('alternates.json').read_text()) if Path('alternates.json').exists() else {}
for _line in Path('en-pairs.tsv').read_text(encoding='utf-8').strip().splitlines():
    _en, _he = _line.split('\t')
    ALTERNATES.setdefault(_en, {'he': _he, 'en': _en}); ALTERNATES.setdefault(_he, {'he': _he, 'en': _en})
for category in CATEGORIES.values():
    for item in category['projects']:
        PROJECT_CATEGORIES.setdefault(item['path'], []).append(category)
def service_path(key): return '/project_type/' + SERVICES[key][1] + '/'
def project_path(key): return '/projects/' + key + '/'
FOOTER_PAGES = json.loads(Path('footer-pages.json').read_text())
FOOTER_PATHS = [x['path'] for x in FOOTER_PAGES['landing'] + FOOTER_PAGES['legal']] + [FOOTER_PAGES['jobs']['path']]
EN_STATIC = ['/en/','/en/about/','/en/contact-us/','/en/jobs/','/en/video-production-with-by-group/','/en/animation-videos-for-businesses/','/en/high-tech-events-with-by-group/','/en/incentive-trips-in-israel-and-abroad/','/en/accessibility-statement/','/en/terms-of-use-for-the-by-productions-website/','/en/privacy-policy/']
LOCAL = {'/', BLOG, *FOOTER_PATHS, *EN_STATIC, EN_BLOG, ABOUT, CONTACT, *(ABOUT+t['slug']+'/' for t in TEAM_PAGES), *PROJECT_DATA, *PROJECT_REDIRECTS, *CATEGORIES, *(p['path'] for p in POSTS.values()), *(service_path(k) for k in SERVICES), *(project_path(k) for k in PROJECTS)}
SITE_ASSET = '/assets/'
import hashlib
ASSET_VERSION = hashlib.md5((Path('dist/assets/site.css').read_bytes()+Path('dist/assets/site.js').read_bytes())).hexdigest()[:10]
ADDRESS = {'@type':'PostalAddress','streetAddress':'המגשימים 20','addressLocality':'פתח תקווה','postalCode':'4934829','postOfficeBoxNumber':'7631','addressCountry':'IL'}
KNOWS = ['הפקת אירועי חברה','הפקת כנסים מקצועיים וממשלתיים','הפקת כנסים רפואיים','אירועי השקה','נופש חברה בארץ ובחו״ל','עיצוב והקמת ביתנים לתערוכות','ביתני LED','מתקני תצוגה','עיצוב חללים מסחריים ופופ-אפים','הפקת סרטוני תדמית','סרטוני AI לחברות','הפקות וידאו 3D','מיצגי במה ומולטימדיה','Corporate event production','Exhibition booth design','Brand video production']
ORGANIZATION = {'@type':['Organization','ProfessionalService'],'@id':BASE+'/#organization','name':SITE_TITLE,'alternateName':['B.Y הפקות ותוכן','B.Y Productions','BY הפקות'],'description':'B.Y Group (B.Y הפקות ותוכן) היא חברת הפקות ישראלית שנוסדה ב-1998: הפקת אירועי חברה וכנסים, עיצוב והקמת ביתנים לתערוכות, תוכן ווידאו ופתרונות לחללים מסחריים.','url':BASE+'/','logo':{'@type':'ImageObject','url':BASE+'/wp-content/uploads/2023/11/Logo-BY_new_V23-1.png'},'image':BASE+'/assets/lilly-rise-beyond-2026.webp','telephone':TEL,'address':ADDRESS,'foundingDate':'1998','founder':{'@type':'Person','name':'אמיר בלכר'},'areaServed':[{'@type':'Country','name':'Israel'},{'@type':'Place','name':'Europe'}],'knowsLanguage':['he','en'],'knowsAbout':KNOWS,'contactPoint':{'@type':'ContactPoint','telephone':TEL,'contactType':'sales','areaServed':'IL','availableLanguage':['Hebrew','English']},'sameAs':['https://www.youtube.com/channel/UChxTBpGmEinNcXTjyPy5NnQ','https://www.instagram.com/by_group/','https://www.linkedin.com/company/byproductions/']}
def faq_schema(faq,path):
    if not faq: return None
    return {'@type':'FAQPage','@id':canonical(path)+'#faq','mainEntity':[{'@type':'Question','name':pretty(r['question']),'acceptedAnswer':{'@type':'Answer','text':plain(r['answer'])}} for r in faq]}
PAGES = set()
INDEXABLE = set()
def path_file(path): return DIST / path.strip('/') / 'index.html'
def href(path): return e(path,quote=True)
def link(label,url,cls=''): return f'<a href="{href(url)}"'+(f' class="{cls}"' if cls else '')+f'>{e(label)}</a>'
@lru_cache(maxsize=None)
def image_dimensions(src):
    if not src.startswith('/assets/'):
        return ''
    path = Path('dist') / src.lstrip('/')
    if not path.is_file():
        return ''
    with Image.open(path) as pic:
        return f' width="{pic.width}" height="{pic.height}"'


def image(src,alt,lazy=True,cls='',srcset='',sizes='100vw'):
    size = image_dimensions(src)
    responsive = f' srcset="{href(srcset)}" sizes="{href(sizes)}"' if srcset else ''
    return f'<img src="{href(src)}" alt="{href(alt)}" decoding="async"{size}{responsive}'+(' loading="lazy"' if lazy else ' fetchpriority="high"')+(f' class="{cls}"' if cls else '')+'>'
def canonical(path): return BASE+quote(path,safe='/-')
def breadcrumbs(rows,lang='he'):
    pairs=[('עמוד הבית','/') if lang=='he' else ('Home','/en/'),*rows]
    nav=f'<nav class="crumb" aria-label="{"מיקום באתר" if lang=="he" else "Breadcrumb"}"><ol>'+''.join(f'<li>{link(label,path) if i<len(pairs)-1 else e(label)}</li>' for i,(label,path) in enumerate(pairs))+'</ol></nav>'
    schema={'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':i+1,'name':label,'item':canonical(path)} for i,(label,path) in enumerate(pairs)]}
    return nav,schema


def related_areas(pairs, hebrew=True):
    """Related categories as image tiles: each with the category's own cover image."""
    tiles = []
    for label, address in pairs:
        if address == '/project_type/חללים-מסחריים-חנויות-ופופ-אפים/':
            label = 'חנויות ופופ-אפים'
        pic = CATEGORY_COVER.get(address, '')
        img = f'<img src="{href(pic)}" alt="" loading="lazy" decoding="async">' if pic else ''
        if not pic:
            img = f'<span class="rel-type" aria-hidden="true" lang="en" dir="ltr">{NO_IMAGE.get(address, "B.Y GROUP")}</span>'
        tiles.append(f'<a class="rel-tile{"" if pic else " no-img"}" href="{href(address)}">{img}<span class="rel-copy"><strong>{e(label)}</strong><span class="rel-go">{"לתחום" if hebrew else "Explore"} <span aria-hidden="true">←</span></span></span></a>')
    if not tiles:
        return ''
    title = 'תחומים קשורים' if hebrew else 'Related areas'
    rail = len(tiles) > 4
    controls = ('<div data-rail-controls hidden class="rel-controls"><button type="button" data-scroll="back" aria-label="הקודם"><span aria-hidden="true">→</span></button>'
                '<button type="button" data-scroll="forward" aria-label="הבא"><span aria-hidden="true">←</span></button></div>') if rail else ''
    return (f'<section class="rel-band"{" data-rail" if rail else ""} aria-label="{title}"><div class="wrap"><div class="rel-head"><div><span class="pband-en" lang="en" dir="ltr">EXPLORE MORE</span><h2>{title}</h2></div>{controls}</div>'
            f'<div class="rel-tiles{" is-rail" if rail else f" count-{len(tiles)}"}"{" data-rail-scroll tabindex=\"0\"" if rail else ""}>{"".join(tiles)}</div></div></section>')

def category_path(slug):
    return slug if slug.startswith('/') else '/project_type/'+slug+'/'


def category_title(slug):
    for label, parent, children in GROUPS:
        if slug == parent:
            return label
        for child_label, child in children:
            if slug == child:
                return child_label
    return CATEGORIES[category_path(slug)]['name']


def form_link():
    return LIVE_FORM if PREVIEW else CONTACT+'#contact-form'


def contact_link(label, placement, css=''):
    return f'<a class="{css}" href="{form_link()}" data-lead data-channel="form_open" data-placement="{placement}" aria-haspopup="dialog">{e(label)}</a>'


def phone_link(placement, css='', label='התקשרו אלינו'):
    return f'<a href="tel:{TEL}" class="mobile-phone {css}" data-channel="phone" data-placement="{placement}"><bdi>{e(label)}</bdi></a>'


def whatsapp_link(placement, css='textlink', label='כתבו לנו בוואטסאפ'):
    return f'<a href="https://wa.me/972524545414" class="whatsapp {css}" data-channel="whatsapp" data-placement="{placement}"><span class="chat-mark" aria-hidden="true"></span>{e(label)}</a>'


def form_html(placement):
    return f'''<form class="lead-form" id="contact-form" method="post" action="/wp-admin/admin-ajax.php" data-live-form data-placement="{placement}">
<input type="hidden" name="action" value="elementor_pro_forms_send_form">
<input type="hidden" name="post_id" value="22"><input type="hidden" name="form_id" value="ab7071e"><input type="hidden" name="queried_id" value="22">
<label>שם מלא <input name="form_fields[name]" autocomplete="name" required></label>
<label>טלפון <input name="form_fields[field_c73883b]" type="tel" autocomplete="tel" inputmode="tel" required></label>
<label>אימייל <input name="form_fields[email]" type="email" autocomplete="email" required></label>
<label>מה אתם מתכננים? <textarea name="form_fields[message]" rows="2"></textarea></label>
<div class="lead-submit"><button class="button" type="submit">שליחת פרטים</button>{link('מדיניות פרטיות',BASE+'/privacy-policy/','textlink')}</div>
<p role="status" data-form-status></p></form>'''


def contact_controls():
    wa_icon = '<svg viewBox="0 0 32 32" width="30" height="30" aria-hidden="true"><path fill="currentColor" d="M16 3C8.8 3 3 8.7 3 15.8c0 2.5.7 4.9 2 7L3 29l6.4-2c2 1.1 4.3 1.7 6.6 1.7 7.2 0 13-5.7 13-12.8S23.2 3 16 3zm0 23.4c-2.1 0-4.1-.6-5.9-1.7l-.4-.3-3.8 1.2 1.2-3.7-.3-.4a10.4 10.4 0 0 1-1.7-5.7C5.1 9.9 10 5.2 16 5.2s10.9 4.7 10.9 10.6S22 26.4 16 26.4zm6-7.9c-.3-.2-1.9-.9-2.2-1-.3-.1-.5-.2-.7.2l-1 1.2c-.2.2-.4.2-.7.1-.3-.2-1.4-.5-2.6-1.6-1-.9-1.6-1.9-1.8-2.2-.2-.3 0-.5.1-.7l.5-.6.3-.5v-.5l-1-2.4c-.3-.6-.5-.5-.7-.5h-.6c-.2 0-.6.1-.9.4-.3.3-1.1 1.1-1.1 2.7s1.2 3.1 1.3 3.3c.2.2 2.3 3.5 5.6 4.9.8.3 1.4.5 1.9.7.8.2 1.5.2 2.1.1.6-.1 1.9-.8 2.2-1.5.3-.7.3-1.4.2-1.5-.1-.2-.3-.3-.6-.4z"/></svg>'
    return f'''<a class="wa-fab" href="https://wa.me/972524545414" data-channel="whatsapp" data-placement="floating" aria-label="שליחת הודעת וואטסאפ ל-B.Y Group">{wa_icon}</a>
<a class="quote-tab" href="{form_link()}" data-lead data-channel="form_open" data-placement="side_tab" aria-haspopup="dialog"><span>דברו איתנו</span></a>
<aside class="contact-float" aria-label="אפשרויות יצירת קשר"><a href="tel:{TEL}" class="float-phone" data-channel="phone" data-placement="floating" aria-label="חיוג ל-B.Y Group {PHONE_LABEL}"><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path fill="currentColor" d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1l-2.3 2.2z"/></svg></a><a href="https://wa.me/972524545414" class="float-wa2" data-channel="whatsapp" data-placement="floating" aria-label="שליחת הודעת וואטסאפ ל-B.Y Group"><svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.3 14.1c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.3-.7a11.4 11.4 0 0 1-4.4-3.9c-.3-.4-1.1-1.5-1.1-2.8s.7-2 .9-2.3c.3-.3.6-.3.8-.3h.6c.2 0 .4 0 .6.5l.9 2.1c.1.2.1.4 0 .6l-.4.6-.4.4c-.1.2-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.3 2.4 1.5.3.1.5.1.7-.1l1-1.2c.2-.3.4-.2.7-.1l2 1c.3.1.5.2.5.3.1.2.1.8-.1 1.4z"/></svg></a><a class="float-lead" href="{form_link()}" data-lead data-channel="form_open" data-placement="floating" aria-haspopup="dialog"><span class="fl-label">לקבלת הצעת מחיר</span><span class="fl-arrow" aria-hidden="true">←</span></a></aside>
<dialog class="lead-dialog lead2" id="lead-dialog" aria-labelledby="lead-title"><div class="lead2-shell" dir="rtl">
<aside class="lead2-side"><img src="https://www.by-p.com/wp-content/uploads/2024/01/Tomer-Foltyn-2022_11_29-Mobileye-IPO-0825-scaled.jpg" alt="" loading="lazy" decoding="async"><div class="lead2-side-in"><span class="lead2-logo">{logo_img()}</span><p class="lead2-quote">חברת הפקה שהיא שותפה לדרך</p>
<ul class="lead2-points"><li>מאז 1998</li><li>הפקה, תוכן ותערוכות</li><li>בארץ ובחו״ל</li></ul>
<div class="lead2-alt"><span>מעדיפים לדבר?</span><a href="tel:{TEL}" dir="ltr" data-channel="phone" data-placement="popup">{PHONE_LABEL}</a>{whatsapp_link('popup','lead2-wa','וואטסאפ')}</div></div></aside>
<div class="lead2-main"><form method="dialog" class="lead2-close"><button class="icon-close" type="submit" aria-label="סגירת חלון הפנייה"><span aria-hidden="true">×</span></button></form>
<h2 id="lead-title">בואו נדבר על הפרויקט</h2><p class="lead-subtitle">ספרו לנו מה אתם מתכננים ונחזור אליכם.</p>
{popup_form()}
<div class="lead2-done" hidden><span class="lead2-check" aria-hidden="true">✓</span><h3>הפרטים התקבלו</h3><p>תודה! צוות B.Y יחזור אליכם בהקדם.</p><form method="dialog"><button class="button" type="submit">סגירה</button></form></div>
</div></div></dialog>'''


def group_links(group, current_path, index=0):
    label, slug, children = group
    parent = category_path(slug)
    pairs = [(caption, category_path(child)) for caption, child in children]
    items = ''.join(f'<li><a href="{href(url)}"' + (' aria-current="page"' if url == current_path else '') + f'>{e(caption)}</a></li>' for caption, url in pairs)
    active = current_path == parent or any(current_path == url for _, url in pairs)
    pic = MENU_COVERS.get(parent) or CATEGORY_COVER.get(parent, '')
    sub_id = f'dw-sub-{index}'
    current = ' aria-current="page"' if current_path == parent else ''
    return (f'<div class="dw-group{" is-active" if active else ""}" data-dw-group>'
            f'<button type="button" class="dw-dept" aria-expanded="{"true" if active else "false"}" aria-controls="{sub_id}">'
            f'<span class="dw-num" aria-hidden="true">{index + 1:02d}</span><span class="dw-label">{e(label)}</span><span class="dw-arrow" aria-hidden="true"></span></button>'
            f'<div class="dw-sub" id="{sub_id}"><div class="dw-sub-in"><a class="dw-all" href="{href(parent)}"{current}><span>{e(label)}</span><small>לכל התחום ←</small></a>'
            f'<ul>{items}</ul></div></div></div>')


def drawer(path):
    groups = ''.join(group_links(group, path, i) for i, group in enumerate(GROUPS))
    utility = ''.join(f'<a href="{href(u)}"' + (' aria-current="page"' if u == path else '') + f'>{e(t)}</a>'
                      for t, u in [('עמוד הבית', '/'), ('אודות', ABOUT), ('בלוג', BLOG), ('יצירת קשר', CONTACT)])
    social = ''.join(f'<a href="{href(u)}" aria-label="{n}" rel="noopener" target="_blank"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{d}"/></svg></a>' for n, u, d in SOCIAL)
    return (
        '<dialog class="drawer dw" id="navigation" aria-labelledby="drawer-heading" dir="rtl"><div class="dw-shell">'
        f'<div class="dw-top"><a class="dw-logo" href="/">{logo_img('B.Y Group – עמוד הבית')}</a>'
        '<p id="drawer-heading" class="dw-title">תפריט</p>'
        '<form method="dialog"><button class="dw-close" type="submit" aria-label="סגירת התפריט"><span aria-hidden="true"></span></button></form></div>'
        '<div class="dw-body"><nav class="dw-nav" aria-label="תפריט ראשי"><p class="dw-eyebrow" lang="en" dir="ltr">OUR DEPARTMENTS</p>'
        f'<div class="dw-groups">{groups}</div></nav>'
        '<aside class="dw-side">'
        '<div class="dw-contact"><p class="dw-eyebrow" lang="en" dir="ltr">LET&#39;S TALK</p>'
        f'<a class="dw-phone mobile-phone" href="tel:{TEL}" data-channel="phone" data-placement="menu"><bdi>{PHONE_LABEL}</bdi></a>'
        '<p class="dw-address">המגשימים 20, פתח תקווה</p>'
        f'<div class="dw-actions">{contact_link("השארת פרטים", "menu", "button")}{whatsapp_link("menu", "button light", "וואטסאפ")}</div>'
        f'<div class="dw-social">{social}</div></div></aside></div>'
        f'<div class="dw-foot"><nav class="dw-utility" aria-label="ניווט כללי">{utility}</nav><span class="dw-copy" lang="en" dir="ltr">B.Y GROUP · SINCE 1998</span></div>'
        '</div></dialog>')



# Meta tags copied from the live by-p.com site (title, description, robots), so the new site keeps them identical
LIVE_META = json.loads(Path('live-meta.json').read_text(encoding='utf-8'))
LIVE_ROBOTS = json.loads(Path('live-robots.json').read_text(encoding='utf-8'))


def logo_img(alt='B.Y Group', priority=False):
    """The B.Y mark as a vector (sharp at any size); same artwork as the favicon."""
    return f'<img src="/assets/logo.svg" alt="{e(alt)}" width="371" height="288" decoding="async"' + (' fetchpriority="high"' if priority else '') + '>'


# Desktop header navigation (old-site structure, refined). The full-screen menu (drawer) is kept as is
# for mobile; set DESKTOP_NAV = False to return to the full-screen menu on desktop too.
DESKTOP_NAV = True
# Header on scroll: True = warm light glass with a black logo; False = the dark glass header (one-line revert)
HEADER_LIGHT = False
DNAV_ALL = {'הפקות': 'לכל תחום ההפקות', 'תוכן וקריאייטיב': 'לכל תחום התוכן והקריאייטיב',
            'חללים מסחריים': 'לכל תחום החללים המסחריים', 'ביתנים לתערוכות': 'לכל תחום הביתנים והתערוכות'}
CHEVRON = '<svg viewBox="0 0 10 6" width="10" height="6" aria-hidden="true"><path d="M1 1l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'


DNAV_INTRO = {
    'הפקות': ('PRODUCTIONS', 'אירועי חברה, כנסים, השקות ונופשים, מהרעיון ועד הרגע שהאורות נדלקים.'),
    'תוכן וקריאייטיב': ('CONTENT & CREATIVE', 'סרטונים, מיצגים ומופעים שמספרים את הסיפור של המותג שלכם.'),
    'חללים מסחריים': ('COMMERCIAL SPACES', 'חנויות, פופ-אפים, מתקני תצוגה ומיתוג חללים שמושכים את העין.'),
    'ביתנים לתערוכות': ('EXHIBITIONS', 'ביתנים בכל קנה מידה, טכנולוגיית LED והפקה טכנית מלאה.'),
    'Productions': ('PRODUCTIONS', 'Company events, conferences, launches and retreats, from concept to the moment the lights go up.'),
    'Video, Content & Creative': ('CONTENT & CREATIVE', 'Films, stage installations and shows that tell your brand story.'),
    'Exhibitions & Visitor Centers': ('EXHIBITIONS', 'Pavilions, retail spaces, display platforms and full technical production.'),
}
DNAV_SUB_EN = {'מסיבות ואירועי פורים לחברות': 'PARTIES & PURIM', 'מיתוג חלל פנים/חוץ': 'SPACE BRANDING', 'מתקני תצוגה': 'DISPLAY UNITS',
               'לוגיסטיקה והפקה טכנית': 'TECHNICAL PRODUCTION', 'סרטונים לאירוע חברה': 'EVENT VIDEOS', 'פרסומות וקליפים': 'COMMERCIALS & CLIPS',
               'תוכן וטכנולוגיה': 'CONTENT & TECH', 'מופעים ואירועי קונספט': 'SHOWS & CONCEPTS', 'מיצגי במה ומולטימדיה': 'STAGE & MULTIMEDIA'}


def desktop_nav(path, lang='he'):
    if not DESKTOP_NAV:
        return ''
    he = lang == 'he'
    groups = ([(label, category_path(slug), [(t, category_path(c)) for t, c in children]) for label, slug, children in GROUPS] if he
              else [(label, url, list(children)) for label, url, children in EN_GROUPS])
    items = []
    for n, (label, url, children) in enumerate(groups):
        current = path == url or any(path == u for _, u in children)
        sub = ''.join(f'<li style="--i:{k}"><a href="{href(u)}"' + (' aria-current="page"' if path == u else '') + f'>{e(t)}</a></li>' for k, (t, u) in enumerate(children))
        all_label = 'לכל התחום' if he else 'View all'
        items.append(
            f'<li class="dnav-item has-sub{" is-current" if current else ""}"><a class="dnav-link" href="{href(url)}"' + (' aria-current="page"' if path == url else '') + f'>{e(label)}</a>'
            f'<button type="button" class="dnav-caret" aria-expanded="false" aria-controls="dnav-{n}" aria-label="{("תת-תפריט " if he else "Submenu: ") + e(label)}">{CHEVRON}</button>'
            f'<div class="dnav-panel dnav-flat" id="dnav-{n}"><div class="df-inner">'
            f'<div class="df-side"><span class="df-label">{e(label)}</span><a class="df-all" href="{href(url)}" aria-label="{e(DNAV_ALL.get(label, all_label) if he else all_label)}">{all_label}</a></div>'
            f'<ul class="df-list{" df-cols" if len(children) > 4 else ""}">{sub}</ul></div></div></li>')
    for label, url in ((('אודות', ABOUT), ('יצירת קשר', CONTACT)) if he else (('About', EN_ABOUT), ('Contact', EN_CONTACT))):
        items.append(f'<li class="dnav-item{" is-current" if path == url else ""}"><a class="dnav-link" href="{href(url)}"' + (' aria-current="page"' if path == url else '') + f'>{e(label)}</a></li>')
    return f'<nav class="dnav" aria-label="{"ניווט ראשי" if he else "Main navigation"}"><ul class="dnav-list">{"".join(items)}</ul></nav>'


def shell(path,title,desc,body,schema=(),lang='he',seo_title='', index=True, social_image='', preload=''):
    PAGES.add(path)
    if path in LIVE_ROBOTS:
        index = 'noindex' not in LIVE_ROBOTS[path]
    brand = logo_img('B.Y Group', True)
    if index:
        INDEXABLE.add(path)
    robots = PREVIEW_ROBOTS if PREVIEW else LIVE_ROBOTS.get(path) or ('index,follow,max-image-preview:large' if index else 'noindex,follow')
    social_image = social_image or '/assets/lilly-rise-beyond-2026.webp'
    if social_image.startswith('/'):
        social_image = BASE + quote(social_image, safe='/')
    if lang=='en':
        heb=re.compile(r'[\u0590-\u05FF]')
        seo_title=(seo_title or '').replace('B.Y Group הפקות','B.Y Group Productions').replace('BY הפקות','BY Productions')
        if heb.search(seo_title): seo_title=''
        if heb.search(desc or ''):
            desc=f'{title} by B.Y Group, an Israeli production company since 1998: corporate events, conferences, exhibition booths, video and creative content.'
    title=pretty(seo_title) if seo_title else title+' | '+(SITE_TITLE if lang=='he' else 'B.Y Group Productions')
    if path in LIVE_META:
        title, desc = LIVE_META[path]['title'], LIVE_META[path]['description']
    schema=[x for x in schema if x]
    pagetypes=('WebPage','AboutPage','CollectionPage','ContactPage','ProfilePage')
    if not any(x.get('@type') in pagetypes for x in schema):
        schema.append({'@type':'WebPage','@id':canonical(path)+'#webpage','url':canonical(path),'name':title,'description':desc,'inLanguage':lang,'isPartOf':{'@id':BASE+'/#website'},'about':{'@id':BASE+'/#organization'},'primaryImageOfPage':social_image})
    structured={'@context':'https://schema.org','@graph':[ORGANIZATION,{'@type':'WebSite','@id':BASE+'/#website','name':SITE_TITLE,'alternateName':'B.Y הפקות ותוכן','url':BASE+'/','inLanguage':['he','en'],'publisher':{'@id':BASE+'/#organization'}},*schema]}
    home=path=='/'
    over_hero=home or bool(re.match(r'\s*<header class="(?:cat-hero|case-hero)"><img ', body))
    pair=ALTERNATES.get(path)
    other_lang='he' if lang=='en' else 'en'
    target=(pair or {}).get(other_lang) or ('/' if lang=='en' else '/en/')
    target_url=target if target in LOCAL else BASE+quote(target,safe='/')
    switch=(f'<a class="lang-switch" href="{href(target_url)}" hreflang="{other_lang}" lang="{other_lang}" '
            + ('aria-label="English version of this page">EN</a>' if other_lang=='en' else 'aria-label="הגרסה העברית של העמוד">עב</a>'))
    hreflang=(f'<link rel="alternate" hreflang="he" href="{canonical(pair["he"])}"><link rel="alternate" hreflang="en" href="{canonical(pair["en"])}"><link rel="alternate" hreflang="x-default" href="{canonical(pair["he"])}">') if pair else ''
    nav_links=''.join(f'<a href="{href(u)}"'+(' aria-current="page"' if u==path else '')+f'>{e(l)}</a>' for l,u in [('הפקות',category_path('הפקות')),('כנסים',category_path('כנסים-ממשלתיים')),('ביתנים ותערוכות',category_path('ביתנים-ותערוכות')),('תוכן ווידאו',category_path('תוכן-וקריאייטיב')),('אודות',ABOUT),('יצירת קשר',CONTACT)])
    destination=path_file(path)
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(f'''<!doctype html>
<html lang="{lang}" dir="{'rtl' if lang=='he' else 'ltr'}"{' class="hdr-light"' if HEADER_LIGHT else ''}>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>{f'<meta name="description" content="{e(desc)}">' if desc else ''}<meta name="robots" content="{robots}">
<link rel="canonical" href="{canonical(path)}">{hreflang}<meta property="og:title" content="{e(title)}">{f'<meta property="og:description" content="{e(desc)}">' if desc else ''}<meta property="og:url" content="{canonical(path)}"><meta property="og:site_name" content="B.Y Group"><meta property="og:image" content="{href(social_image)}">
<meta property="og:type" content="website"><meta property="og:locale" content="{'he_IL' if lang=='he' else 'en_US'}"><meta property="og:image:alt" content="{e(title)}"><meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#0b0c0e"><link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest">
<link rel="preload" href="/assets/heebo-hebrew.woff2" as="font" type="font/woff2" crossorigin>{preload}
<link rel="stylesheet" href="/assets/site.css?v={ASSET_VERSION}"><script defer src="/assets/site.js?v={ASSET_VERSION}"></script>
<script type="application/ld+json">{json.dumps(structured,ensure_ascii=False).replace('<', chr(92)+'u003c')}</script>
</head><body class="{'is-home' if home else 'is-inner'}">
<a class="skip" href="#main">{'דילוג לתוכן' if lang=='he' else 'Skip to content'}</a>
<header class="top{' over-hero' if over_hero else ''}{' has-dnav' if DESKTOP_NAV else ''}" data-top><div class="wrap nav" dir="{'rtl' if lang=='he' else 'ltr'}">
<div class="header-identity"><button type="button" class="menu" data-menu aria-controls="navigation" aria-haspopup="dialog" aria-expanded="false"><span class="menu-icon" aria-hidden="true"><i></i><i></i></span><span class="menu-label">{'תפריט' if lang=='he' else 'MENU'}</span></button></div>
<a class="brand" href="{'/' if lang=='he' else EN_HOME}" aria-label="{'B.Y Group, עמוד הבית' if lang=='he' else 'B.Y Group, home'}">{brand}</a>
{desktop_nav(path, lang)}
<div class="header-actions">{switch}{contact_link('להצעת מחיר','header','header-lead') if lang=='he' else en_contact_link('Get a quote','header','header-lead')}</div></div></header>
{drawer(path) if lang=='he' else en_drawer(path)}
<main id="main" tabindex="-1">{body}</main>
{footer_html(path!=CONTACT) if lang=='he' else en_footer_html(path!=EN_CONTACT)}
{contact_controls() if lang=='he' else en_contact_controls()}
</body></html>''')
    if lang=='en':
        html_text=destination.read_text()
        destination.write_text(html_text.replace('←','→').replace(f'href="{href(form_link())}"', f'href="{en_form_link()}"'))

FOOTER_COLUMNS = [
    ('כללי', [('בלוג','/category/בלוג/'),('אודות','/אודות/'),('יצירת קשר','/יצירת-קשר/'),('הפקות וידאו','/הפקות-וידאו/'),('סרטוני אנימציה לעסקים','/סרטוני-אנימציה-לעסקים/'),('הפקת אירועים לחברות הייטק','/הפקת-אירועים-לחברות-הייטק/'),('טיולי תמריץ ואינסנטיב בארץ ובחו״ל','/טיולי-תמריץ-ואינסנטיב-בארץ-ובחול/'),('דרושים','/jobs/')]),
    ('ביתנים וחללים מסחריים', [('עיצוב חללים מסחריים, חנויות ופופ-אפים','/project_type/חללים-מסחריים-חנויות-ופופ-אפים/'),('מתקני תצוגה לתערוכות','/project_type/מתקני-תצוגה/'),('עיצוב ביתנים לתערוכות','/project_type/ביתנים-ותערוכות/'),('ביתני לד','/project_type/ביתני-לד/'),('ביתני טראס','/project_type/ביתני-טראס/'),('ביתני לייטבוקס','/project_type/ביתני-לייטבוקס/'),('ביתני בינוי','/project_type/ביתני-בינוי/'),('לוגיסטיקה והפקה טכנית','/project_type/לוגיסטיקה-והפקה-טכנית/')]),
    ('הפקות', [('אירועי השקה','/project_type/אירועי-השקה/'),('כנסים וירטואליים ואירועים משודרים','/project_type/אירועים-משודרים/'),('הפקת אירועי חברה, אירועים עסקיים','/project_type/אירועי-חברה/'),('כנסים מקצועיים וממשלתיים','/project_type/כנסים-ממשלתיים/'),('הפקת כנסים רפואיים','/project_type/הפקת-כנסים-רפואיים/'),('נופש חברה','/project_type/נופש-בארץ-ובחו״ל/')]),
    ('תוכן וקריאייטיב', [('הפקות וידאו 3D','/project_type/הפקות-וידאו-3d/'),('מופעים ואירועי קונספט','/project_type/מופעים-ואירועי-קונספט/'),('מיצגי במה ומולטימדיה','/project_type/מיצגי-במה-ומולטימדיה/'),('סרטוני תדמית','/project_type/סרטוני-תדמית-ומוצר/'),('סרטוני מוצר','/project_type/הפקת-סרטוני-מוצר/'),('פרסומות וקליפים','/project_type/פרסומות-וקליפים/'),('תוכן וטכנולוגיה','/project_type/תוכן-וטכנולוגיה/')]),
]
SOCIAL = [('Facebook','https://www.facebook.com/B.Y.Group.poduction/','M14 9h3V5h-3c-2.8 0-4 1.7-4 4v2H7v4h3v9h4v-9h3l1-4h-4V9.5c0-.3.2-.5.5-.5z'),
          ('Instagram','https://www.instagram.com/by_group/','M12 7.3a4.7 4.7 0 1 0 0 9.4 4.7 4.7 0 0 0 0-9.4zm0 7.7a3 3 0 1 1 0-6 3 3 0 0 1 0 6zm6-7.9a1.1 1.1 0 1 1-2.2 0 1.1 1.1 0 0 1 2.2 0zM12 3c-2.4 0-2.7 0-3.7.1C5.3 3.2 3.2 5.3 3.1 8.3 3 9.3 3 9.6 3 12s0 2.7.1 3.7c.1 3 2.2 5.1 5.2 5.2 1 .1 1.3.1 3.7.1s2.7 0 3.7-.1c3-.1 5.1-2.2 5.2-5.2.1-1 .1-1.3.1-3.7s0-2.7-.1-3.7c-.1-3-2.2-5.1-5.2-5.2C14.7 3 14.4 3 12 3z'),
          ('LinkedIn','https://www.linkedin.com/company/byproductions/','M6.9 8.8H3.6V20h3.3V8.8zM5.3 3.5a1.9 1.9 0 1 0 0 3.8 1.9 1.9 0 0 0 0-3.8zM20.4 13.6c0-3-1.6-4.9-4.3-4.9-1.4 0-2.4.8-2.8 1.5V8.8H10V20h3.3v-5.6c0-1.5.3-2.9 2.1-2.9s1.8 1.7 1.8 3V20h3.3v-6.4z'),
          ('YouTube','https://www.youtube.com/channel/UChxTBpGmEinNcXTjyPy5NnQ','M21.6 7.2a2.5 2.5 0 0 0-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4A2.5 2.5 0 0 0 2.4 7.2 26 26 0 0 0 2 12a26 26 0 0 0 .4 4.8 2.5 2.5 0 0 0 1.8 1.8C5.8 19 12 19 12 19s6.2 0 7.8-.4a2.5 2.5 0 0 0 1.8-1.8A26 26 0 0 0 22 12a26 26 0 0 0-.4-4.8zM10 15V9l5.2 3L10 15z')]


def site_url(path):
    return path if path in LOCAL else BASE + quote(path, safe='/')


TOPICS_LEAD = ['הפקת אירוע', 'כנס', 'ביתן לתערוכה', 'תוכן ווידאו', 'חלל מסחרי', 'אחר']


def popup_form():
    action = BASE + '/wp-admin/admin-ajax.php'
    chips = ''.join(f'<button type="button" class="chip" data-topic="{e(t)}" aria-pressed="false">{e(t)}</button>' for t in TOPICS_LEAD)
    return f'''<form class="lead-form2" method="post" action="{href(action)}" data-live-form data-placement="popup"{' data-preview' if PREVIEW else ''}>
<input type="hidden" name="action" value="elementor_pro_forms_send_form"><input type="hidden" name="post_id" value="22"><input type="hidden" name="form_id" value="ab7071e"><input type="hidden" name="queried_id" value="22">
<fieldset class="chips"><legend>מה אתם מתכננים?</legend><div class="chip-row" data-topics>{chips}</div></fieldset>
<div class="lf-grid">
<label class="lf"><input name="form_fields[name]" autocomplete="name" required placeholder=" "><span>שם ושם משפחה</span></label>
<label class="lf"><input name="form_fields[field_c73883b]" type="tel" inputmode="tel" autocomplete="tel" required placeholder=" "><span>טלפון</span></label>
<label class="lf wide"><input name="form_fields[email]" type="email" autocomplete="email" required placeholder=" "><span>אימייל</span></label>
<label class="lf wide"><textarea name="form_fields[message]" rows="3" placeholder=" "></textarea><span>ספרו לנו בקצרה: מועד, מספר משתתפים, מקום</span></label></div>
<div class="lf-submit"><button class="button" type="submit">שליחת פרטים <span aria-hidden="true">←</span></button><p class="lf-note">נחזור אליכם בהקדם. הפרטים נשמרים בהתאם ל{link('מדיניות הפרטיות',site_url('/privacy-policy/'),'textlink')}.</p></div>
<p role="status" class="lf-status" data-form-status></p></form>'''


def contact_page_form():
    action = BASE + '/wp-admin/admin-ajax.php'
    chips = ''.join(f'<button type="button" class="chip" data-topic="{e(t)}" aria-pressed="false">{e(t)}</button>' for t in TOPICS_LEAD)
    return f'''<form class="lead-form2 ct-form" method="post" action="{href(action)}" data-live-form data-placement="contact_page"{' data-preview' if PREVIEW else ''}>
<input type="hidden" name="action" value="elementor_pro_forms_send_form"><input type="hidden" name="post_id" value="22"><input type="hidden" name="form_id" value="ab7071e"><input type="hidden" name="queried_id" value="22">
<fieldset class="chips"><legend>מה אתם מתכננים?</legend><div class="chip-row" data-topics>{chips}</div></fieldset>
<div class="lf-grid">
<label class="lf"><input name="form_fields[name]" autocomplete="name" required placeholder=" "><span>שם ושם משפחה *</span></label>
<label class="lf"><input name="form_fields[field_c73883b]" type="tel" inputmode="tel" autocomplete="tel" required placeholder=" "><span>טלפון *</span></label>
<label class="lf"><input name="form_fields[email]" type="email" autocomplete="email" required placeholder=" "><span>אימייל *</span></label>
<label class="lf"><input data-extra="חברה" autocomplete="organization" placeholder=" "><span>חברה / ארגון</span></label>
<label class="lf"><input data-extra="מועד משוער" placeholder=" "><span>מועד משוער</span></label>
<label class="lf"><input data-extra="מספר משתתפים" inputmode="numeric" placeholder=" "><span>מספר משתתפים</span></label>
<label class="lf wide"><textarea name="form_fields[message]" rows="4" placeholder=" "></textarea><span>ספרו לנו על הפרויקט</span></label></div>
<div class="lf-submit"><button class="button" type="submit">שליחת פרטים <span aria-hidden="true">←</span></button><p class="lf-note">נחזור אליכם בהקדם. הפרטים נשמרים בהתאם ל{link('מדיניות הפרטיות',site_url('/privacy-policy/'),'textlink')}.</p></div>
<p role="status" class="lf-status" data-form-status></p></form>'''


def footer_form():
    action = BASE + '/wp-admin/admin-ajax.php'
    return f'''<form class="foot-form" method="post" action="{href(action)}" data-live-form data-placement="footer"{' data-preview' if PREVIEW else ''}>
<input type="hidden" name="action" value="elementor_pro_forms_send_form"><input type="hidden" name="post_id" value="22"><input type="hidden" name="form_id" value="ab7071e"><input type="hidden" name="queried_id" value="22">
<label class="ff"><input name="form_fields[name]" autocomplete="name" required placeholder=" "><span>שם ושם משפחה</span></label>
<label class="ff"><input name="form_fields[field_c73883b]" type="tel" inputmode="tel" autocomplete="tel" required placeholder=" "><span>טלפון</span></label>
<label class="ff wide"><input name="form_fields[email]" type="email" autocomplete="email" required placeholder=" "><span>אימייל</span></label>
<label class="ff wide"><textarea name="form_fields[message]" rows="3" placeholder=" "></textarea><span>הודעה</span></label>
<div class="ff-submit wide"><button class="button" type="submit">שליחה <span aria-hidden="true">←</span></button><p role="status" data-form-status></p></div></form>'''


def footer_html(with_form=True):
    cols = ''.join(f'<nav class="foot-col" aria-label="{e(h)}"><h4>{e(h)}</h4><ul>' + ''.join(f'<li><a href="{href(site_url(u))}">{e(t)}</a></li>' for t, u in links) + '</ul></nav>' for h, links in FOOTER_COLUMNS)
    social = ''.join(f'<a href="{href(u)}" aria-label="{n}" class="soc"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="{d}"/></svg></a>' for n, u, d in SOCIAL)
    return f'''<footer class="footer" id="contact"><div class="wrap">
<div class="foot-top"><div class="foot-brand"><a class="brand" href="/" aria-label="B.Y Group, עמוד הבית">{logo_img()}</a><p>חברת הפקה שהיא שותפה לדרך</p><div class="foot-social">{social}</div></div>
<section class="foot-contact{"" if with_form else " no-form"}" aria-labelledby="foot-contact-t"><h2 id="foot-contact-t">דברו איתנו</h2>{footer_form() if with_form else ""}
<div class="foot-lines"><a href="tel:{TEL}" class="foot-phone" dir="ltr">{PHONE_LABEL}</a><a href="https://waze.com/ul?q=%D7%94%D7%9E%D7%92%D7%A9%D7%99%D7%9E%D7%99%D7%9D%2020%20%D7%A4%D7%AA%D7%97%20%D7%AA%D7%A7%D7%95%D7%95%D7%94" class="foot-addr"><address>המגשימים 20 פתח תקווה, ת.ד. 7631, מיקוד 4934829</address></a>{whatsapp_link('footer','foot-wa','וואטסאפ')}</div></section></div>
<div class="foot-cols">{cols}</div>
<div class="footer-legal"><span dir="ltr">B.Y Group © 2026</span><nav aria-label="פרטיות ונגישות">{link('הצהרת נגישות',site_url('/הצהרת-נגישות/'))}{link('תנאי שימוש',site_url('/תנאי-שימוש/'))}{link('מדיניות פרטיות',site_url('/privacy-policy/'))}</nav></div></div></footer>'''



# ---------- English site chrome (header, menu, footer, popup, contact controls) ----------
EN_HOME = '/en/'
EN_ABOUT = '/en/about/'
EN_CONTACT = '/en/contact-us/'
EN_JOBS = '/en/jobs/'
EN_GROUPS = [
    ('Productions', '/en/project_type/productions/', [
        ('Company Events Production', '/en/project_type/company-events-production/'),
        ('Launch Events', '/en/project_type/launch-events/'),
        ('Broadcast Events', '/en/project_type/broadcast-events/'),
        ('Government & Professional Conferences', '/en/project_type/government-profesional-conferences/'),
        ('Vacation & Incentive Trips', '/en/project_type/vacation-incentive-trips-in-israel-and-abroad/'),
    ]),
    ('Video, Content & Creative', '/en/project_type/video-content-creative/', [
        ('3D Video Productions', '/en/project_type/3d-video-productions/'),
        ('Shows & Concept Events', '/en/project_type/shows-concept-events/'),
        ('Stage Installations & Multimedia', '/en/project_type/stage-installations-multimedia/'),
        ('Promotional & Product Videos', '/en/project_type/promotional-product-videos/'),
        ('Advertisements & Clips', '/en/project_type/advertisements-clips/'),
        ('Content & Technology', '/en/project_type/content-technology/'),
    ]),
    ('Exhibitions & Visitor Centers', '/en/project_type/exhibitions-visitors-centers/', [
        ('Pavilions & Exhibitions', '/en/project_type/pavilions-exhibitions/'),
        ('Commercial Spaces, Retail Stores & Pop-ups', '/en/project_type/visitors-centers/'),
        ('Display Platforms', '/en/project_type/display-platforms/'),
        ('Logistics & Technical Production', '/en/project_type/logistics-technical-production/'),
    ]),
]
EN_FOOTER_COLUMNS = [
    ('General', [('About us', EN_ABOUT), ('Contact us', EN_CONTACT), ('Video Production', '/en/video-production-with-by-group/'),
                 ('Animation Videos for Businesses', '/en/animation-videos-for-businesses/'), ('High-Tech Events', '/en/high-tech-events-with-by-group/'),
                 ('Incentive Trips', '/en/incentive-trips-in-israel-and-abroad/'), ('Jobs', EN_JOBS), ('Blog', '/en/category/blog/')]),
    ('Productions', [(t, u) for t, u in EN_GROUPS[0][2]]),
    ('Video, Content & Creative', [(t, u) for t, u in EN_GROUPS[1][2]]),
    ('Exhibitions & Visitor Centers', [(t, u) for t, u in EN_GROUPS[2][2]]),
]
TOPICS_LEAD_EN = ['Event', 'Conference', 'Exhibition booth', 'Video & content', 'Commercial space', 'Other']


def en_form_link():
    return EN_CONTACT + '#contact-form'


def en_contact_link(label, placement, css=''):
    return f'<a class="{css}" href="{en_form_link()}" data-lead data-channel="form_open" data-placement="{placement}" aria-haspopup="dialog">{e(label)}</a>'


def en_lead_fields(placement, extra=False, rows=3):
    action = BASE + '/wp-admin/admin-ajax.php'
    chips = ''.join(f'<button type="button" class="chip" data-topic="{e(t)}" aria-pressed="false">{e(t)}</button>' for t in TOPICS_LEAD_EN)
    more = ('<label class="lf"><input data-extra="Company" autocomplete="organization" placeholder=" "><span>Company / organization</span></label>'
            '<label class="lf"><input data-extra="Date" placeholder=" "><span>Approximate date</span></label>'
            '<label class="lf"><input data-extra="Participants" inputmode="numeric" placeholder=" "><span>Participants</span></label>') if extra else ''
    return f'''<form class="lead-form2{" ct-form" if extra else ""}" method="post" action="{href(action)}" data-live-form data-placement="{placement}"{' data-preview' if PREVIEW else ''}>
<input type="hidden" name="action" value="elementor_pro_forms_send_form"><input type="hidden" name="post_id" value="22"><input type="hidden" name="form_id" value="ab7071e"><input type="hidden" name="queried_id" value="22">
<fieldset class="chips"><legend>What are you planning?</legend><div class="chip-row" data-topics>{chips}</div></fieldset>
<div class="lf-grid">
<label class="lf"><input name="form_fields[name]" autocomplete="name" required placeholder=" "><span>Full name *</span></label>
<label class="lf"><input name="form_fields[field_c73883b]" type="tel" inputmode="tel" autocomplete="tel" required placeholder=" "><span>Phone *</span></label>
<label class="lf{"" if extra else " wide"}"><input name="form_fields[email]" type="email" autocomplete="email" required placeholder=" "><span>Email *</span></label>{more}
<label class="lf wide"><textarea name="form_fields[message]" rows="{rows}" placeholder=" "></textarea><span>Tell us briefly: date, number of guests, location</span></label></div>
<div class="lf-submit"><button class="button" type="submit">Send <span aria-hidden="true">→</span></button><p class="lf-note">We'll get back to you shortly. Your details are handled according to our {link('privacy policy', site_url('/privacy-policy/'), 'textlink')}.</p></div>
<p role="status" class="lf-status" data-form-status></p></form>'''


def en_drawer(path):
    groups = []
    for label, parent, children in EN_GROUPS:
        items = ''.join(f'<li><a href="{href(site_url(u))}"' + (' aria-current="page"' if u == path else '') + f'>{e(t)}</a></li>' for t, u in children)
        active = path == parent or any(u == path for _, u in children)
        sid = 'dw-sub-en-' + str(len(groups))
        groups.append(f'<div class="dw-group{" is-active" if active else ""}" data-dw-group><button type="button" class="dw-dept" aria-expanded="{"true" if active else "false"}" aria-controls="{sid}">'
                      f'<span class="dw-num" aria-hidden="true"></span><span class="dw-label">{e(label)}</span><span class="dw-arrow" aria-hidden="true"></span></button>'
                      f'<div class="dw-sub" id="{sid}"><div class="dw-sub-in"><a class="dw-all" href="{href(site_url(parent))}"><span>{e(label)}</span><small>View all →</small></a><ul>{items}</ul></div></div></div>')
    utility = ''.join(f'<a href="{href(site_url(u))}"' + (' aria-current="page"' if u == path else '') + f'>{e(t)}</a>' for t, u in [('Home', EN_HOME), ('About', EN_ABOUT), ('Blog', '/en/category/blog/'), ('Contact', EN_CONTACT)])
    social = ''.join(f'<a href="{href(u)}" aria-label="{n}" rel="noopener" target="_blank"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{d}"/></svg></a>' for n, u, d in SOCIAL)
    return ('<dialog class="drawer dw" id="navigation" aria-labelledby="drawer-heading" dir="ltr"><div class="dw-shell">'
            f'<div class="dw-top"><a class="dw-logo" href="{EN_HOME}">{logo_img('B.Y Group – home')}</a><p id="drawer-heading" class="dw-title">Menu</p>'
            '<form method="dialog"><button class="dw-close" type="submit" aria-label="Close menu"><span aria-hidden="true"></span></button></form></div>'
            f'<div class="dw-body"><nav class="dw-nav" aria-label="Main menu"><p class="dw-eyebrow">OUR DEPARTMENTS</p><div class="dw-groups">{"".join(groups)}</div></nav>'
            '<aside class="dw-side"><div class="dw-contact"><p class="dw-eyebrow">LET&#39;S TALK</p>'
            f'<a class="dw-phone mobile-phone" href="tel:{TEL}" data-channel="phone" data-placement="menu">+972-3-9242682</a>'
            '<p class="dw-address">20 HaMagshimim St., Petah Tikva, Israel</p>'
            f'<div class="dw-actions">{en_contact_link("Get a quote", "menu", "button")}{whatsapp_link("menu", "button light", "WhatsApp")}</div>'
            f'<div class="dw-social">{social}</div></div></aside></div>'
            f'<div class="dw-foot"><nav class="dw-utility" aria-label="General">{utility}</nav><span class="dw-copy">B.Y GROUP · SINCE 1998</span></div></div></dialog>')


def en_footer_html(with_form=True):
    cols = ''.join(f'<nav class="foot-col" aria-label="{e(h)}"><h4>{e(h)}</h4><ul>' + ''.join(f'<li><a href="{href(site_url(u))}">{e(t)}</a></li>' for t, u in links) + '</ul></nav>' for h, links in EN_FOOTER_COLUMNS)
    social = ''.join(f'<a href="{href(u)}" aria-label="{n}" class="soc"><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="{d}"/></svg></a>' for n, u, d in SOCIAL)
    action = BASE + '/wp-admin/admin-ajax.php'
    form = f'''<form class="foot-form" method="post" action="{href(action)}" data-live-form data-placement="footer"{' data-preview' if PREVIEW else ''}>
<input type="hidden" name="action" value="elementor_pro_forms_send_form"><input type="hidden" name="post_id" value="22"><input type="hidden" name="form_id" value="ab7071e"><input type="hidden" name="queried_id" value="22">
<label class="ff"><input name="form_fields[name]" autocomplete="name" required placeholder=" "><span>Full name</span></label>
<label class="ff"><input name="form_fields[field_c73883b]" type="tel" inputmode="tel" autocomplete="tel" required placeholder=" "><span>Phone</span></label>
<label class="ff wide"><input name="form_fields[email]" type="email" autocomplete="email" required placeholder=" "><span>Email</span></label>
<label class="ff wide"><textarea name="form_fields[message]" rows="3" placeholder=" "></textarea><span>Message</span></label>
<div class="ff-submit wide"><button class="button" type="submit">Send <span aria-hidden="true">→</span></button><p role="status" data-form-status></p></div></form>''' if with_form else ''
    return f'''<footer class="footer" id="contact" dir="ltr"><div class="wrap">
<div class="foot-top"><div class="foot-brand"><a class="brand" href="{EN_HOME}" aria-label="B.Y Group, home">{logo_img()}</a><p>A production company that is a true partner</p><div class="foot-social">{social}</div></div>
<section class="foot-contact{"" if with_form else " no-form"}" aria-labelledby="foot-contact-t"><h2 id="foot-contact-t">Let's talk</h2>{form}
<div class="foot-lines"><a href="tel:{TEL}" class="foot-phone">+972-3-9242682</a><a href="https://waze.com/ul?q=%D7%94%D7%9E%D7%92%D7%A9%D7%99%D7%9E%D7%99%D7%9D%2020%20%D7%A4%D7%AA%D7%97%20%D7%AA%D7%A7%D7%95%D7%95%D7%94" class="foot-addr"><address>20 HaMagshimim St., Petah Tikva, Israel · P.O.B. 7631, 4934829</address></a>{whatsapp_link('footer','foot-wa','WhatsApp')}</div></section></div>
<div class="foot-cols">{cols}</div>
<div class="footer-legal"><span>B.Y Group © 2026</span><nav aria-label="Legal">{link('Accessibility Statement',site_url('/en/accessibility-statement/'))}{link('Terms of Use',site_url('/en/terms-of-use-for-the-by-productions-website/'))}{link('Privacy Policy',site_url('/privacy-policy/'))}</nav></div></div></footer>'''


def en_contact_controls():
    wa_icon = '<svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.3 14.1c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.3-.7a11.4 11.4 0 0 1-4.4-3.9c-.3-.4-1.1-1.5-1.1-2.8s.7-2 .9-2.3c.3-.3.6-.3.8-.3h.6c.2 0 .4 0 .6.5l.9 2.1c.1.2.1.4 0 .6l-.4.6-.4.4c-.1.2-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.3 2.4 1.5.3.1.5.1.7-.1l1-1.2c.2-.3.4-.2.7-.1l2 1c.3.1.5.2.5.3.1.2.1.8-.1 1.4z"/></svg>'
    phone_icon = '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path fill="currentColor" d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1l-2.3 2.2z"/></svg>'
    return f'''<a class="wa-fab" href="https://wa.me/972524545414" data-channel="whatsapp" data-placement="floating" aria-label="Message B.Y Group on WhatsApp">{wa_icon}</a>
<a class="quote-tab" href="{en_form_link()}" data-lead data-channel="form_open" data-placement="side_tab" aria-haspopup="dialog"><span>Let's talk</span></a>
<aside class="contact-float" aria-label="Contact options"><a href="tel:{TEL}" class="float-phone" data-channel="phone" data-placement="floating" aria-label="Call B.Y Group">{phone_icon}</a><a href="https://wa.me/972524545414" class="float-wa2" data-channel="whatsapp" data-placement="floating" aria-label="Message B.Y Group on WhatsApp">{wa_icon}</a><a class="float-lead" href="{en_form_link()}" data-lead data-channel="form_open" data-placement="floating" aria-haspopup="dialog"><span class="fl-label">Get a quote</span><span class="fl-arrow" aria-hidden="true">→</span></a></aside>
<dialog class="lead-dialog lead2" id="lead-dialog" aria-labelledby="lead-title"><div class="lead2-shell" dir="ltr">
<aside class="lead2-side"><img src="https://www.by-p.com/wp-content/uploads/2024/01/Tomer-Foltyn-2022_11_29-Mobileye-IPO-0825-scaled.jpg" alt="" loading="lazy" decoding="async"><div class="lead2-side-in"><span class="lead2-logo">{logo_img()}</span><p class="lead2-quote">A production company that is a true partner</p>
<ul class="lead2-points"><li>Since 1998</li><li>Productions, content & exhibitions</li><li>Israel & abroad</li></ul>
<div class="lead2-alt"><span>Prefer to talk?</span><a href="tel:{TEL}" data-channel="phone" data-placement="popup">+972-3-9242682</a>{whatsapp_link('popup','lead2-wa','WhatsApp')}</div></div></aside>
<div class="lead2-main"><form method="dialog" class="lead2-close"><button class="icon-close" type="submit" aria-label="Close"><span aria-hidden="true">×</span></button></form>
<h2 id="lead-title">Let's talk about your project</h2><p class="lead-subtitle">Tell us what you are planning and we will get back to you.</p>
{en_lead_fields('popup')}
<div class="lead2-done" hidden><span class="lead2-check" aria-hidden="true">✓</span><h3>Thank you!</h3><p>The B.Y team will be in touch shortly.</p><form method="dialog"><button class="button" type="submit">Close</button></form></div>
</div></div></dialog>'''


def title_section(title,cta='',body=''):
    return f'<div class="sectionhead"><div><h2>{e(title)}</h2>{f"<p>{e(body)}</p>" if body else ""}</div>{cta}</div>'

def close(title='מתכננים פרויקט?',desc='ספרו לנו מה אתם מתכננים, למי, ובאיזה מועד. משם נוכל לגבש יחד את הפורמט.'):
    return ''
    return f'<section class="closing"><div class="wrap"><div><h2>{e(title)}</h2><p>{e(desc)}</p></div><div class="actions">{contact_link("השאירו פרטים","closing","button")}{whatsapp_link("closing","button light","וואטסאפ")}{phone_link("closing","button light")}</div></div></section>'

def project_tiles(keys):
    parts=[]
    for k in keys:
        name,tag,intro,*_=PROJECTS[k]
        pic=image('/assets/'+k+'.webp',name+' - '+tag)
        parts.append(f'<a class="tile" href="{project_path(k)}"><span class="photo">{pic}</span><div class="tile-copy"><span class="tag">{e(tag)}</span><h3><bdi>{e(name)}</bdi></h3></div></a>')
    return '<div class="cards editorial">'+''.join(parts)+'</div>'

def post_image(post):
    key=post['slug']
    return '/assets/'+key+'.webp' if key in GUIDES else post['image']

def guide_tiles(keys):
    parts=[]
    for key in keys:
        post=POSTS.get(key)
        if not post:
            continue
        pic=post_image(post)
        parts.append(f'<a class="tile" href="{href(post["path"])}">'+(f'<span class="photo">{image(pic,"")}</span>' if pic else '')+f'<div class="tile-copy"><span class="tag">{TOPICS[post["topic"]]}</span><h3>{e(post["title"])}</h3></div></a>')
    return '<div class="cards bloggrid">'+''.join(parts)+'</div>'

def section(title,inside,cta='',desc='',anchor=''):
    marker=f' id="{href(anchor)}"' if anchor else ''
    return f'<section class="section wrap"{marker}>{title_section(title,cta,desc)}{inside}</section>'

def media_rail(title, cards, modifiers, cta='', anchor=''):
    height_class = e(modifiers)
    return f'''<section class="section wrap {height_class}" data-rail id="{anchor}" aria-label="{e(title)}">
{title_section(title,cta)}
<div data-rail-controls hidden class="rail-controls">
<button type="button" data-scroll="back" aria-label="הקודם"><span aria-hidden="true">›</span></button>
<button type="button" data-scroll="forward" aria-label="הבא"><span aria-hidden="true">‹</span></button>
</div>
<div class="rail-track" data-rail-scroll tabindex="0" aria-label="{e(title)}">{cards}</div></section>'''


def category_picture(path, fallback=''):
    cat = CATEGORIES.get(path)
    if path in NO_IMAGE:
        return ''
    if not cat:
        return fallback
    return CATEGORY_COVER.get(path) or cat['og_image'] or next((p['image'] for p in cat['projects'] if p['image']), '') or fallback


PC_EN = {'אירועי חברה':'CORPORATE EVENTS','אירועי השקה':'LAUNCH EVENTS','כנסים וירטואליים ואירועים משודרים':'VIRTUAL & HYBRID','כנסים מקצועיים וממשלתיים':'CONFERENCES','כנסים רפואיים':'MEDICAL CONFERENCES','נופש בארץ ובחו״ל':'COMPANY RETREATS',
    'הפקות וידאו 3D':'3D VIDEO','מופעים ואירועי קונספט':'SHOWS & CONCEPTS','מיצגי במה ומולטימדיה':'STAGE & MULTIMEDIA','סרטוני תדמית':'BRAND FILMS','סרטוני מוצר':'PRODUCT FILMS','סרטוני Ai לחברות':'AI VIDEO','סרטונים לאירוע חברה':'EVENT VIDEOS','פרסומות וקליפים':'COMMERCIALS & CLIPS','תוכן וטכנולוגיה':'CONTENT & TECH',
    'ביתנים לתערוכות':'EXHIBITION BOOTHS','חדש! Smart LED':'SMART LED','עיצוב חללים מסחריים, חנויות ופופ-אפים':'RETAIL & POP-UPS','מתקני תצוגה':'DISPLAY UNITS','מיתוג חלל פנים/חוץ':'SPACE BRANDING','לוגיסטיקה והפקה טכנית':'TECHNICAL PRODUCTION'}


PBAND_LINK = {'productions': 'לתחום ההפקות', 'content': 'לתחום התוכן והקריאייטיב', 'exhibitions': 'לתחום התערוכות ומרכזי המבקרים'}


def pillar_band(anchor, english, title, desc, parent, items, tone, cols, feature=False, rail=False):
    cards = []
    for index, (label, slug) in enumerate(items):
        path = category_path(slug)
        if slug == '/smart-led/':
            pic = POSTS['smart-led']['image'] if 'smart-led' in POSTS else ''
            count = ''
        else:
            pic = category_picture(path, category_picture(category_path(parent)))
            n = len(CATEGORIES.get(path, {}).get('projects', []))
            count = ''
        lead = feature and index == 0
        extra = f'<span class="pc-cta">לכל הביתנים לתערוכות</span>' if lead else ''
        media = image(pic, label, not lead) if pic else f'<span class="pc-type" aria-hidden="true"><span lang="en" dir="ltr">{NO_IMAGE.get(path, "B.Y GROUP")}</span></span>'
        cards.append(f'<a class="pc{" pc-feature" if lead else ""}{"" if pic else " pc-noimg"}" href="{href(path)}"><span class="pc-media">{media}</span>'
                     f'<span class="pc-body">' + (f'<span class="pc-en" lang="en" dir="ltr">{PC_EN[label]}</span>' if label in PC_EN else '') + f'<h3>{e(label)}</h3>{count}{extra}<span class="pc-arrow" aria-hidden="true">←</span></span></a>')
    return (f'<section class="pband {tone}{" pband-rail" if rail else ""}" id="{anchor}" aria-labelledby="{anchor}-t"' + (' data-rail' if rail else '') + '><div class="wrap">'
            f'<header class="pband-head"><div><span class="pband-en" lang="en" dir="ltr">{english}</span>'
            f'<h2 id="{anchor}-t">{e(title)}</h2></div><div class="pband-side"><p>{e(desc)}</p>{link(PBAND_LINK.get(anchor, "לכל " + title), category_path(parent), "textlink")}</div></header>'
            + (f'<div class="pgrid cols-{cols}">{"".join(cards)}</div></div></section>' if not rail else
               f'<div class="pgrid pgrid-rail" data-rail-scroll tabindex="0" aria-label="{e(title)}">{"".join(cards)}</div>'
               '<div class="pband-railfoot"><div data-rail-controls hidden class="rail-controls"><button type="button" data-scroll="back" aria-label="הקודם"><span aria-hidden="true">›</span></button>'
               '<button type="button" data-scroll="forward" aria-label="הבא"><span aria-hidden="true">‹</span></button></div></div></div></section>'))


GOOGLE_G = '<svg viewBox="0 0 48 48" width="{s}" height="{s}" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/><path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/><path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/><path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/></svg>'


def reviews_section():
    data_file = Path('reviews.json')
    if not data_file.exists():
        return '', None
    data = json.loads(data_file.read_text())
    reviews = [r for r in data.get('reviews', []) if r.get('text') and (r.get('rating') or 5) >= 4]
    if not reviews:
        return '', None
    star = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 17.27 18.18 21l-1.64-7.03L22 9.24l-7.19-.61L12 2 9.19 8.63 2 9.24l5.46 4.73L5.82 21z"/></svg>'
    def stars(n, cls='rv-stars'):
        n = round(n or 0)
        return f'<span class="{cls}" role="img" aria-label="{n} מתוך 5 כוכבים">' + ''.join(('<i class="off">' if k >= n else '<i>') + star + '</i>' for k in range(5)) + '</span>'
    def card(i, r):
        name = r.get('author', '')
        avatar = (f'<img src="{href(r["photo"])}" alt="" width="44" height="44" loading="lazy" decoding="async" referrerpolicy="no-referrer">' if r.get('photo')
                  else f'<span class="rv-initial" aria-hidden="true">{e(name[:1] or "?")}</span>')
        who = f'<a href="{href(r["author_url"])}" rel="nofollow noopener" target="_blank">{e(name)}</a>' if r.get('author_url') else f'<span>{e(name)}</span>'
        long = len(r['text']) > 260
        return (f'<figure class="rv-card{" is-long" if long else ""}"><div class="rv-card-top">{stars(r.get("rating"))}'
                f'<span class="rv-g" role="img" aria-label="ביקורת מ-Google">{GOOGLE_G.format(s=18)}</span></div>'
                f'<blockquote class="rv-quote"><p dir="{"rtl" if re.search("[\u0590-\u05FF]", r["text"]) else "ltr"}">{e(r["text"])}</p></blockquote>'
                + '<button type="button" class="rv-more" aria-expanded="false" hidden>להמשך קריאה</button>'
                + f'<figcaption class="rv-by"><span class="rv-avatar">{avatar}</span><span class="rv-name">{who}<small>ביקורת ב-Google</small></span></figcaption></figure>')
    cards = ''.join(card(i, r) for i, r in enumerate(reviews))
    rating, count, url = data.get('rating'), data.get('count'), data.get('url', '')
    badge = (f'<div class="rv-badge"><span class="rv-badge-g">{GOOGLE_G.format(s=30)}</span>'
             f'<div class="rv-badge-score"><strong>{rating:.1f}</strong>{stars(rating, "rv-stars rv-stars-lg")}</div>'
             f'<div class="rv-badge-meta"><span>{count} ביקורות ב-Google</span>'
             + (f'<a class="rv-all" href="{href(url)}" rel="noopener" target="_blank">לכל הביקורות</a>' if url else '') + '</div></div>') if rating else ''
    total = f'{len(reviews):02d}'
    html_out = (f'<section class="section reviews rv2" data-rail aria-labelledby="reviews-t"><div class="wrap">'
                f'<div class="rv-head"><div><span class="pband-en" lang="en" dir="ltr">TESTIMONIALS</span><h2 id="reviews-t">לקוחות מספרים</h2></div>{badge}</div></div>'
                f'<div class="rv-stage"><div class="rail-track rv-track" data-rail-scroll tabindex="0" aria-label="ביקורות לקוחות מ-Google">{cards}</div></div>'
                f'<div class="wrap rv-foot"><div class="rv-progress" aria-hidden="true"><span></span></div><span class="rv-count" aria-hidden="true"><b>01</b> / {total}</span>'
                '<div data-rail-controls hidden class="rail-controls"><button type="button" data-scroll="back" aria-label="הקודם"><span aria-hidden="true">›</span></button>'
                '<button type="button" data-scroll="forward" aria-label="הבא"><span aria-hidden="true">‹</span></button></div></div></section>')
    return html_out, None


def contact_section():
    if PREVIEW:
        form = (f'<div class="contact-frame home-frame"><iframe title="טופס יצירת הקשר של B.Y Group" src="{href(LIVE_FORM)}" loading="lazy"></iframe></div>'
                f'<p class="form-fallback">{link("פתיחת הטופס בחלון מלא", LIVE_FORM, "textlink")}</p>')
    else:
        form = form_html('home')
    return f'''<section class="home-contact" id="contact" aria-labelledby="contact-t"><div class="wrap">
<div class="hc-info"><h2 id="contact-t">דברו איתנו</h2><p>ספרו לנו על האירוע, הכנס, הביתן או הסרטון שאתם מתכננים.</p>
<ul class="hc-lines"><li><span>טלפון</span><a href="tel:{TEL}" dir="ltr">{PHONE_LABEL}</a></li><li><span>וואטסאפ</span>{whatsapp_link('home_contact','textlink','כתבו לנו בוואטסאפ')}</li><li><span>כתובת</span><address>המגשימים 20, פתח תקווה</address></li></ul></div>
<div class="hc-form">{form}</div></div></section>'''


def write_home():
    shot=image('/assets/showreel-poster-1280.webp','שואוריל B.Y Group: אירועים, כנסים, ביתנים ותוכן',False,srcset='/assets/showreel-poster-660.webp 660w, /assets/showreel-poster-1280.webp 1280w',sizes='100vw')
    he_projects=sum(1 for p in PROJECT_DATA.values() if p['lang']=='he')
    stats=[('EXPERIENCE','30','','שנות ניסיון','בהפקות לחברות וארגונים','count'),
           ('PROJECTS','אלפי','','פרויקטים שהפקנו','אירועים, כנסים, ביתנים ותוכן',''),
           ('DEPARTMENTS','3','','מחלקות','הפקות, תוכן ותערוכות','count'),
           ('WORLDWIDE','בארץ','ובחו״ל','פריסה בינלאומית','אירועים, נופשים וביתנים בחו״ל','')]
    stat_html=''.join(f'<li><span class="kpi-en" lang="en" dir="ltr">{en}</span><strong class="kpi-num"><span class="stat-num"'+(f' data-count="{a}"' if c else '')+f'>{e(a)}</span>'+(f'<span class="kpi-unit">{e(u)}</span>' if u else '')+f'</strong><span class="kpi-title">{e(t)}</span><span class="kpi-sub">{e(sub)}</span></li>' for i,(en,a,u,t,sub,c) in enumerate(stats))
    hero=f'''<section class="hero" aria-label="B.Y הפקות ותוכן">
<div class="hero-media"><div class="hero-glow" aria-hidden="true"></div><div class="hero-video" data-video-background="v5xcp3cIclc" aria-hidden="true"></div></div>
<div class="wrap hero-content"><h1><bdi>B.Y</bdi> הפקות ותוכן</h1><p class="hero-tagline">חברת הפקה שהיא שותפה לדרך</p>
<p class="hero-intro">{INTRO}</p>
<div class="actions"><a class="button" href="#contact">דברו איתנו</a></div></div>
<span class="scroll-cue" aria-hidden="true"></span>
</section><section class="stats kpi" aria-label="B.Y Group במספרים"><ul class="wrap">{stat_html}</ul></section>'''
    productions=pillar_band('productions','PRODUCTIONS','הפקות','אירועי חברה, השקות, כנסים ונופשי עובדים. צוות ההפקה מפתח את הקונספט, בונה את התוכנית ומלווה את האירוע עד הביצוע בשטח.','הפקות',
        [('אירועי חברה','אירועי-חברה'),('אירועי השקה','אירועי-השקה'),('כנסים וירטואליים ואירועים משודרים','אירועים-משודרים'),('כנסים מקצועיים וממשלתיים','כנסים-ממשלתיים'),('כנסים רפואיים','הפקת-כנסים-רפואיים'),('נופש בארץ ובחו״ל','נופש-בארץ-ובחו״ל')],'light',3)
    content=pillar_band('content','CONTENT','תוכן וקריאייטיב','סרטוני תדמית ומוצר, סרטוני AI ותוכן לבמה. הסטודיו מרכז את התסריט, הצילום, האנימציה והעריכה.','תוכן-וקריאייטיב',
        [('הפקות וידאו 3D','הפקות-וידאו-3d'),('מופעים ואירועי קונספט','מופעים-ואירועי-קונספט'),('מיצגי במה ומולטימדיה','מיצגי-במה-ומולטימדיה'),('סרטוני תדמית','סרטוני-תדמית-ומוצר'),('סרטוני מוצר','הפקת-סרטוני-מוצר'),('סרטוני Ai לחברות','ai-video'),('סרטונים לאירוע חברה','סרטונים-לאירוע-חברה'),('פרסומות וקליפים','פרסומות-וקליפים'),('תוכן וטכנולוגיה','תוכן-וטכנולוגיה')],'dark',3,rail=True)
    exhibitions=pillar_band('exhibitions','EXHIBITIONS','תערוכות ומרכזי מבקרים','עיצוב והקמת ביתנים, מתקני תצוגה וחללי מותג בארץ ובחו״ל. מהבריף וההדמיה ועד להתקנה.','ביתנים-ותערוכות',
        [('ביתנים לתערוכות','ביתנים-ותערוכות'),('חדש! Smart LED','/smart-led/'),('עיצוב חללים מסחריים, חנויות ופופ-אפים','חללים-מסחריים-חנויות-ופופ-אפים'),('מתקני תצוגה','מתקני-תצוגה'),('מיתוג חלל פנים/חוץ','מיתוג-חלל-פנים-חוץ'),('לוגיסטיקה והפקה טכנית','לוגיסטיקה-והפקה-טכנית')],'light',3,feature=True)
    about=f'''<section class="home-about"><div class="wrap"><div><span class="pband-en" lang="en" dir="ltr">ABOUT B.Y</span><h2>נעים להכיר,<br>אנחנו B.Y</h2><p>מאז 1998 אנחנו מפיקים אירועים וכנסים, יוצרים תוכן ווידאו ומעצבים ביתנים וחללים לחברות ולארגונים. צוותי ההפקה, הקריאייטיב והסטודיו עובדים יחד כדי לפתח רעיון שמתאים למותג ולהוציא אותו לפועל.</p>{link('עוד על B.Y',ABOUT,'textlink')}</div><figure class="hab-media">{image('https://www.by-p.com/wp-content/uploads/2025/09/תמונת-רקע-scaled.jpg','B.Y Group – הפקות ותוכן')}<figcaption class="hab-chip"><span>מאז 1998</span><b>30 שנות ניסיון</b></figcaption></figure></div></section>'''
    media=json.loads(Path('homepage-media.json').read_text())
    named=[i['alt'] for i in media['logos'] if i['alt']]
    def logo_row(items, hidden=False):
        return ''.join(f'<li class="lg"{" aria-hidden=\"true\"" if hidden else ""}>{image(item["file"] or item["src"], "" if hidden else (item["alt"] or "לוגו לקוח"))}</li>' for item in items)
    half=(len(media['logos'])+1)//2
    rows=[media['logos'][:half], media['logos'][half:]]
    marquee=''.join(f'<div class="mq{" mq-rev" if i else ""}"><ul class="mq-track">{logo_row(r)}{logo_row(r,True)}</ul></div>' for i,r in enumerate(rows))
    clients=f'''<section class="clients-band" id="clients" aria-labelledby="clients-t"><div class="wrap clients-head"><span class="pband-en" lang="en" dir="ltr">OUR CLIENTS</span><h2 id="clients-t">בין לקוחותינו</h2><p>חברות, מותגים וארגונים שבחרו ב-B.Y להפקות, לתוכן ולתערוכות.</p></div><div class="mq-wrap">{marquee}</div></section>'''
    reviews,_=reviews_section()
    reels=''.join(f'<a class="social-reel" href="{href(item["url"])}" aria-label="{href(item["name"])}">{image(item["file"] or item["src"],item["name"])}<span class="reel-play" aria-hidden="true">▶</span></a>' for item in media['reels'])
    ig_icon=next(d for n,u,d in SOCIAL if n=='Instagram')
    instagram=f'''<section class="ig-band ig2" id="instagram" aria-labelledby="ig-t" data-rail><div class="wrap">
<div class="ig2-head"><div class="ig2-side"><a class="ig2-badge" href="https://www.instagram.com/by_group/" rel="noopener" target="_blank"><span class="ig2-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="{ig_icon}"/></svg></span><span><strong lang="en" dir="ltr">@by_group</strong><small>Instagram</small></span></a>
<p>מאחורי הקלעים של ההפקות שלנו. כל פרויקט, כפי שהוא נראה ביום עצמו.</p>
<div class="ig2-actions"><a class="button ig2-follow" href="https://www.instagram.com/by_group/" rel="noopener" target="_blank">עקבו אחרינו</a><div data-rail-controls hidden class="rail-controls"><button type="button" data-scroll="back" aria-label="הקודם"><span aria-hidden="true">→</span></button><button type="button" data-scroll="forward" aria-label="הבא"><span aria-hidden="true">←</span></button></div></div></div>
<div class="ig2-title ig3-title"><span class="pband-en" lang="en" dir="ltr">INSTAGRAM</span><h2 id="ig-t">רגעים מהשטח</h2></div></div>
<div class="rail-track ig-track" data-rail-scroll tabindex="0" aria-label="סרטונים מעמוד האינסטגרם של B.Y">{reels}</div></div></section>'''
    qa=[('מה B.Y Group עושה?', INTRO+' החברה פועלת מאז 1998 ומשרדיה בפתח תקווה.'),
        ('מה כוללת הפקת אירוע חברה?', SERVICES['events'][4]),
        ('איך עובד תכנון ביתן לתערוכה?', SERVICES['booths'][4]),
        ('מה מפיק הסטודיו לתוכן ווידאו?', SERVICES['studio'][4]),
        ('אילו כנסים B.Y מפיקה?', SERVICES['conferences'][4]+' '+SERVICES['medical'][4])]
    facts=faq_block([(e(q), f'<p>{e(a)}</p>') for q,a in qa], 'he', anchor='faq', extra_class='home-faq', placement='home_faq')
    home_faq={'@type':'FAQPage','@id':BASE+'/#faq','mainEntity':[{'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':a}} for q,a in qa]}
    webpage={'@type':'WebPage','@id':BASE+'/#webpage','url':BASE+'/','name':'B.Y הפקות ותוכן | הפקת אירועי חברה, כנסים, ביתנים ותוכן','inLanguage':'he','isPartOf':{'@id':BASE+'/#website'},'about':{'@id':BASE+'/#organization'},'primaryImageOfPage':BASE+'/assets/showreel-poster-1280.webp'}
    clientlist={'@type':'ItemList','name':'בין לקוחותינו','itemListElement':[{'@type':'ListItem','position':i+1,'name':n} for i,n in enumerate(named)]}
    shell('/','הפקת אירועי חברה, כנסים, ביתנים ותוכן',INTRO,hero+productions+content+exhibitions+about+clients+instagram+reviews+facts,[webpage,home_faq,clientlist],
          preload='<link rel="preconnect" href="https://www.youtube.com"><link rel="preconnect" href="https://i.ytimg.com">')


def first_sentence(fragment, limit=170):
    """Plain first sentence of an HTML/text fragment, cut at a word boundary."""
    text = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', fragment or '')).strip()
    m = re.match(r'(.{40,}?[.!?])(\s|$)', text)
    out = m.group(1) if m else text
    if len(out) > limit:
        out = out[:limit].rsplit(' ', 1)[0].rstrip(',;:–-') + '…'
    return out


def category_intro(lead_html, lang='he'):
    """The category's full description, as a calm reading band right under the section bar."""
    if not lead_html or not re.sub(r'<[^>]+>|\s', '', lead_html):
        return ''
    return (f'<section class="cat-intro" aria-label="{"על התחום" if lang == "he" else "About"}"><div class="wrap cat-intro-in">'
            f'<span class="pband-en" lang="en" dir="ltr">OVERVIEW</span><div class="cat-intro-text">{lead_html}</div></div></section>')


def portfolio_header(crumb, title, summary, visual='', actions='', kind='', summary_html=''):
    if kind == 'service-header':
        lead = f'<div class="cat-lead category-lead">{summary_html}</div>' if summary_html else (f'<p class="cat-lead">{e(summary)}</p>' if summary else '')
        bg = visual.replace('class="banner"', 'class="cat-hero-bg"') if visual else ''
        return (f'<header class="cat-hero">{bg}<div class="wrap cat-hero-in">{crumb}<div class="cat-hero-grid">'
                f'<div class="cat-hero-title"><h1>{e(title)}</h1>'
                + (f'<p class="cat-hero-sub">{e(summary)}</p>' if summary and not summary_html else '')
                + (f'<div class="actions">{actions}</div>' if actions else '') + '</div>'
                + (f'<div class="cat-hero-panel">{lead}</div>' if summary_html else '') + '</div></div></header>')
    intro = f'<div class="portfolio-intro"><h1>{e(title)}</h1>'
    if summary_html:
        intro += f'<div class="deck category-lead">{summary_html}</div>'
    elif summary:
        intro += f'<p class="deck">{e(summary)}</p>'
    if actions:
        intro += f'<div class="actions">{actions}</div>'
    intro += '</div>'
    return f'<header class="inner wrap portfolio-header {kind}">{crumb}<div class="portfolio-layout">{intro}{visual}</div></header>'



def write_services():
    extras={
        'events':['concept','retreat','conferences'],
        'conferences':['medical','events'],
        'studio':['video','ai','concept'],
        'booths':['spaces'],
        'medical':['conferences'],
        'video':['ai','studio'],
        'ai':['video','studio'],
        'concept':['events','studio'],
        'retreat':['events'],
        'spaces':['booths'],
    }
    for key,(label,_,title,desc,intro,sections,projects,guides) in SERVICES.items():
        path=service_path(key)
        parent={'medical':'conferences','video':'studio','ai':'studio','concept':'events'}.get(key)
        rows=crumb_parent(path)   # sub-categories sit under the home page; booth sub-categories under their main category
        menu_label=next((c_label for _,_,g_children in GROUPS for c_label,c in g_children if category_path(c)==path),label)
        crumb,schema=breadcrumbs([*rows,(menu_label,path)])
        cover=CATEGORY_COVERS.get(path)
        hero=image(cover,title,False,'banner') if cover else image('/assets/'+projects[0]+'.webp',PROJECTS[projects[0]][0],False,'banner')
        actions=contact_link('לתכנון פרויקט','service','button')
        original,lead,original_body,faq=original_category(path)
        top=portfolio_header(crumb,original.get('title') or title,intro,hero,actions,'service-header',summary_html=lead)
        intro_band = ''   # the full description stays in the hero (overview band removed by request)
        info=''.join(f'<section class="detail-card"><h3>{e(head)}</h3><p>{e(text)}</p></section>' for head,text in sections)
        links = {service_path(k):SERVICES[k][0] for k in extras[key]}
        for group_label, head, related_categories in GROUPS:
            family = {category_path(head):group_label} | {category_path(slug):text for text,slug in related_categories}
            if path in family:
                for address,label in family.items():
                    if address != path:
                        links.setdefault(address,label)
        if group_parent(path):
            links = {address: lbl for lbl, address in other_departments(path)} | {service_path(k): SERVICES[k][0] for k in extras[key]}
        related=related_areas([(label,address) for address,label in links.items()])
        details=f'<div class="copy taxonomy-copy">{original_body}</div>' if original_body else (f'<div class="detail-grid">{info}</div>' if not original else '')
        details=service_story(original_body) if original_body else details
        c=section('על השירות',details,anchor='category-details') if details else ''
        related_services=related
        related_posts=section('מדריכים לתכנון',guide_tiles(guides),link('לבלוג',BLOG,'textlink'),anchor='category-guides')
        gallery=category_gallery(path,projects_heading(path),projects)
        body=top+category_navigation(bool(gallery),bool(guides),has_details=bool(c),has_faq=bool(faq))+intro_band+('' if path in SUBCATS_AFTER else subcategory_strip(path))+gallery+(subcategory_strip(path) if path in SUBCATS_AFTER else '')+c+category_faq(faq,path)+related_posts+related_services+close()
        service={'@type':'Service','@id':canonical(path)+'#service','name':title,'serviceType':label,'description':intro,'url':canonical(path),'provider':{'@id':BASE+'/#organization'},'areaServed':ORGANIZATION['areaServed'],'image':BASE+'/assets/'+projects[0]+'.webp'}
        shell(path,title,desc,body,[schema,service,faq_schema(faq,path)],social_image=cover or '/assets/'+projects[0]+'.webp')


def service_story(body, lang='he'):
    """'About the service': a reading layout with a sticky table of contents built from the text's own headings."""
    try:
        tree = html.fragment_fromstring(body, create_parent='div')
    except etree.ParserError:
        return f'<div class="copy svc-copy">{body}</div>'
    # Normalise page-builder markup: text blocks split by <br><br> become real paragraphs
    blocks = {'div', 'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'ul', 'ol', 'table', 'figure', 'blockquote'}
    for div in list(tree.iter('div')):
        if div is tree or any(isinstance(c.tag, str) and c.tag in blocks for c in div):
            continue
        inner = (div.text or '') + ''.join(html.tostring(c, encoding='unicode', method='html') for c in div)
        parts = [x.strip() for x in re.split(r'(?:<br\s*/?>\s*){2,}', inner) if x.strip()]
        new = [html.fragment_fromstring(f'<p>{x}</p>') for x in parts]
        parent = div.getparent()
        if parent is None or not new:
            continue
        idx = parent.index(div)
        tail = div.tail
        parent.remove(div)
        for k, el in enumerate(new):
            parent.insert(idx + k, el)
        if tail:
            new[-1].tail = (new[-1].tail or '') + tail
    for div in list(tree.iter('div')):
        if div is not tree:
            div.drop_tag()
    heads = []
    for i, h in enumerate(tree.iter('h2', 'h3')):
        text = ' '.join(h.text_content().split())
        if not text:
            continue
        anchor = h.get('id') or f'part-{i+1}'
        h.set('id', anchor)
        heads.append((h.tag, text, anchor))
    first = next(tree.iter('p'), None)
    if first is not None:
        first.set('class', (first.get('class', '') + ' svc-lead').strip())
    inner = ''.join(html.tostring(n, encoding='unicode', method='html') for n in tree)
    inner = (tree.text or '') + inner
    if len([h for h in heads if h[0] == 'h2']) < 2 and len(heads) < 3:
        return f'<div class="svc-layout solo"><div class="copy svc-copy">{inner}</div></div>'
    label = 'בעמוד זה' if lang == 'he' else 'On this page'
    toc = ''.join(f'<li class="lvl-{tag}"><a href="#{href(a)}">{e(t)}</a></li>' for tag, t, a in heads)
    return f'<div class="svc-layout"><aside class="svc-toc" aria-label="{label}"><p>{label}</p><ol>{toc}</ol></aside><div class="copy svc-copy" data-toc-body>{inner}</div></div>'

def original_category(path):
    item=CATEGORY_CONTENT.get(path,{})
    lead=sanitize(item['intro'],path) if item.get('intro') else ''
    body=''.join(sanitize(x,path) for x in item.get('blocks',[]))
    faq=item.get('faq',[])
    if faq:
        # the FAQ section below carries its own heading; drop the copy from the page body
        body=re.sub(r'<h[1-6][^>]*>\s*(?:<[^>]+>\s*)*(?:שאלות ותשובות|שאלות נפוצות)[^<]{0,40}(?:</[^>]+>\s*)*</h[1-6]>','',body)
    return item,lead,body,faq


def faq_block(items, lang='he', anchor='', extra_class='', placement='faq', blurb=''):
    """Shared FAQ layout: sticky intro column + refined accordion. items = [(question_html, answer_html)]."""
    he = lang == 'he'
    qa = ''.join(f'<details class="faq-item"{" open" if i == 0 else ""}><summary><span class="faq-q">{q}</span><span class="faq-x" aria-hidden="true"></span></summary><div class="faq-a2">{a}</div></details>' for i, (q, a) in enumerate(items))
    cta = contact_link('דברו איתנו', placement, 'faq-cta') if he else en_contact_link('Talk to us', placement, 'faq-cta')
    blurb = blurb or ('לא מצאתם תשובה לשאלה שלכם? נשמח לענות על כל שאלה ולהתאים פתרון בדיוק לצורך שלכם.' if he else "Didn't find your answer? We'd be happy to help and tailor a solution to your needs.")
    marker = f' id="{anchor}"' if anchor else ''
    return (f'<section class="section faq2{(" " + extra_class) if extra_class else ""}"{marker} aria-labelledby="{anchor or "faq"}-t"><div class="wrap faq2-grid">'
            f'<div class="faq2-head"><span class="pband-en" lang="en" dir="ltr">FAQ</span><h2 id="{anchor or "faq"}-t">{"שאלות ותשובות" if he else "Questions & answers"}</h2>'
            f'<p>{e(blurb)}</p>{cta}</div><div class="faq-list faq2-list">{qa}</div></div></section>')


def category_faq(faq,path,lang='he'):
    if not faq:
        return ''
    return faq_block([(e(pretty(r["question"])), sanitize(r["answer"], path)) for r in faq], lang, anchor='category-faq', placement='category_faq')


CATEGORY_FILTERS = {
    '/project_type/ביתנים-וחללים-מסחריים/': (re.compile(r'חנות|פופ.?אפ|מרכז מבקרים|מרכז מסירת|משרדי|מטה|פופקולנד|showroom', re.I),
                                             ['/project_type/חללים-מסחריים-חנויות-ופופ-אפים/', '/project_type/מיתוג-חלל-פנים-חוץ/']),
}


def group_parent(path):
    for label, slug, children in GROUPS:
        if category_path(slug) == path:
            return label, children
    return None


# Service cards copied from the live category page (title, link, description)
SUBCAT_CARDS = {
    '/project_type/הפקות/': [
        ('אירועי חברה', 'אירועי-חברה', 'מהפקת אירועי בוטיק, להפקת אירועים עסקיים בקנה מידה גדול, ועד למסיבות והופעות ענק עם האמנים הכי מבוקשים בארץ ובעולם.'),
        ('כנסים ממשלתיים', 'כנסים-ממשלתיים', 'כנסים, ימי עיון וסמינרים לגופים ממשלתיים ומקצועיים. ליווי צמוד מרגע הגשת המכרז ועד סיום האירוע.'),
        ('אירועים משודרים', 'אירועים-משודרים', 'הפקת כנסים וירטואליים, בעלי אופי טכנולוגי חדשני ופורץ דרך, המשודרים ״לייב״ לכל מקום בעולם.'),
        ('נופש/אינסנטיב בארץ ובחו"ל', 'נופש-בארץ-ובחו״ל', 'הפקת נופש חברה, טיולים ואירועי אינסנטיב בארץ ובחו״ל, בשילוב אטרקציות, סדנאות, פעילויות ODT ועוד.'),
        ('אירועי השקה', 'אירועי-השקה', 'השקת מוצר/ מיתוג/ פרזנטורים/ פרויקטים חדשים – הפקה המשלבת צרכים לוגיסטיים עם צרכים פירסומיים ושיווקיים.'),
    ],
}


SVC_EN = {'אירועי חברה': 'CORPORATE EVENTS', 'כנסים ממשלתיים': 'GOVERNMENT CONFERENCES', 'אירועים משודרים': 'BROADCAST EVENTS',
          'נופש/אינסנטיב בארץ ובחו"ל': 'RETREATS & INCENTIVES', 'אירועי השקה': 'LAUNCH EVENTS'}


def svc2_band(label, items, more=''):
    n = len(items)
    wide = 2 if n >= 5 and (n - 2) % 3 == 0 else 0
    cards = []
    for i, (title, address, desc, pic, en) in enumerate(items):
        media = (f'<img src="{href(pic)}" alt="" loading="lazy" decoding="async">' if pic else '<i aria-hidden="true"></i>')
        cards.append(f'<li class="svc2-item{" is-wide" if i < wide else ""}"><a class="svc2" href="{href(address)}"><span class="svc2-media">{media}</span>'
                     f'<span class="svc2-body">' + (f'<span class="svc2-meta"><span class="svc2-en" lang="en" dir="ltr">{e(en)}</span></span>' if en else '') + ''
                     f'<h3>{e(title)}</h3>' + (f'<p>{e(desc)}</p>' if desc else '') + '<span class="svc2-go" aria-hidden="true">←</span></span></a></li>')
    return (f'<section class="subcats svc-cards-band svc2-band" aria-labelledby="subcats-t"><div class="wrap"><div class="subcats-head svc2-head"><span class="pband-en" lang="en" dir="ltr">OUR SERVICES</span>'
            f'<h2 id="subcats-t">התחומים שלנו ב{e(label)}</h2></div><ul class="svc2-grid count-{n}" data-rail-scroll>{"".join(cards)}</ul>{more}</div></section>')


def service_cards(path):
    found = group_parent(path)
    label = found[0] if found else ''
    items = []
    for title, slug, desc in SUBCAT_CARDS[path]:
        address = category_path(slug)
        items.append((title, address, desc, CATEGORY_COVER.get(address, ''), SVC_EN.get(title, '')))
    listed = {category_path(slug) for _, slug, _ in SUBCAT_CARDS[path]}
    extra = [(c, category_path(slug)) for c, slug in (found[1] if found else []) if category_path(slug) not in listed]
    more = ('<div class="svc2-more"><span class="svc2-more-t">עוד בתחום</span>' + ''.join(f'<a href="{href(a)}"><span>{e(c)}</span><i aria-hidden="true"></i></a>' for c, a in extra) + '</div>') if extra else ''
    return svc2_band(label, items, more)


SC_EN = {'הפקות וידאו 3D': '3D VIDEO', 'סרטוני תדמית': 'BRAND FILMS', 'סרטוני מוצר': 'PRODUCT FILMS', 'סרטוני AI לחברות': 'AI VIDEO',
         'ביתני לד': 'LED BOOTHS', 'ביתני לייטבוקס': 'LIGHTBOX BOOTHS', 'ביתני בינוי': 'CONSTRUCTED BOOTHS', 'ביתני טראס': 'TRUSS BOOTHS',
         'Smart LED': 'SMART LED', 'חנויות ופופ-אפים': 'RETAIL & POP-UPS'}


# Booth sub-categories show their main category in the breadcrumbs (key SEO page)
BOOTHS_MAIN = ('עיצוב ביתנים לתערוכות', '/project_type/ביתנים-ותערוכות/')


# single sub-categories nested under another category in the breadcrumbs
CRUMB_PARENTS = {'/project_type/הפקת-מסיבות-ואירועי-פורים-לחברות/': ('אירועי חברה', '/project_type/אירועי-חברה/')}


def crumb_parent(path):
    if path in CRUMB_PARENTS:
        return [CRUMB_PARENTS[path]]
    kids = next((g[2] for g in GROUPS if g[0] == 'ביתנים לתערוכות'), [])
    return [BOOTHS_MAIN] if any(category_path(c) == path for _, c in kids) and path != BOOTHS_MAIN[1] else []


# main categories whose sub-category band sits below the projects instead of above them
SUBCATS_AFTER = {'/project_type/ביתנים-ותערוכות/'}


SUB_DESC = {
    'הפקות וידאו 3D': 'הדמיות והנפשות תלת-ממד שמציגות מוצר, חלל או רעיון בצורה מרהיבה ומדויקת.',
    'מופעים ואירועי קונספט': 'מופעים מקוריים ואירועים בנויים סביב רעיון אחד חזק, מהתסריט ועד הבמה.',
    'מיצגי במה ומולטימדיה': 'מיצגים, מסכי LED ותוכן מולטימדיה שהופכים את הבמה לחוויה שזוכרים.',
    'סרטוני תדמית': 'סרטים שמספרים את סיפור החברה, האנשים והערכים, ברמת הפקה גבוהה.',
    'סרטוני מוצר': 'סרטונים שמציגים מוצר ויתרונותיו בצורה ברורה, מדויקת ומושכת.',
    'סרטוני AI לחברות': 'תוכן וידאו בטכנולוגיות AI, במהירות ובגמישות, עם מראה מקצועי.',
    'סרטונים לאירוע חברה': 'פתיחים, סרטוני ברכה ותוכן מותאם שמלווים את האירוע מהרגע הראשון.',
    'פרסומות וקליפים': 'פרסומות וקליפים מקונספט ותסריט ועד צילום ועריכה סופית.',
    'תוכן וטכנולוגיה': 'חוויות אינטראקטיביות ופתרונות טכנולוגיים שמחברים בין תוכן לקהל.',
    'חנויות ופופ-אפים': 'עיצוב והקמה של חנויות ופופ-אפים, כולל בינוי, מולטימדיה ואישורים.',
    'מיתוג חלל פנים/חוץ': 'מיתוג משרדים, קירות, חזיתות ומבנים שמכניס את המותג לכל פינה.',
    'מתקני תצוגה': 'מתקני תצוגה ומעמדים בהתאמה אישית, לחנויות, לובאים ותערוכות.',
    'ביתני לד': 'ביתנים עם מסכי LED ענקיים שמושכים את העין מכל קצה של אולם התערוכה.',
    'ביתני לייטבוקס': 'ביתנים מוארים בהדפסת בד מתוחה, אלגנטיים, מהירים להקמה וחסכוניים.',
    'ביתני בינוי': 'ביתנים בבנייה מלאה בעיצוב ייחודי, לנוכחות מרשימה בתערוכה.',
    'ביתני טראס': 'ביתנים מבוססי טראס, גמישים ומודולריים לכל גודל ותצורה.',
    'Smart LED': 'מערכת LED חכמה ומודולרית לביתנים ולחללים, עם תוכן משתנה בזמן אמת.',
    'לוגיסטיקה והפקה טכנית': 'הובלה, הקמה, פירוק ומעטפת טכנית מלאה, בארץ ובחו״ל.',
}


def subcategory_strip(path):
    """Main categories: their sub-categories as editorial image cards (same design in every main category)."""
    if path in SUBCAT_CARDS:
        return service_cards(path)
    found = group_parent(path)
    if not found:
        return ''
    label, children = found
    items = []
    for caption, slug in children:
        address = category_path(slug)
        pic = CATEGORY_COVER.get(address, '') or (POSTS['smart-led']['image'] if address == '/smart-led/' and 'smart-led' in POSTS else category_picture(address))
        items.append((caption, address, SUB_DESC.get(caption, ''), pic, SC_EN.get(caption) or PC_EN.get(caption) or DNAV_SUB_EN.get(caption, '')))
    return svc2_band(label, items)


def other_departments(path):
    return [(label, category_path(slug)) for label, slug, _ in GROUPS if category_path(slug) != path]


PROJECT_HEADINGS = {category_path(k): v for k, v in {'הפקות': 'אירועים והפקות שהובלנו', 'אירועי-חברה': 'אירועי חברה שהפקנו', 'אירועי-השקה': 'השקות שהפקנו', 'הפקת-מסיבות-ואירועי-פורים-לחברות': 'מסיבות ואירועי פורים שהפקנו', 'נופש-בארץ-ובחו״ל': 'נופשים וטיולי חברה שהפקנו', 'מופעים-ואירועי-קונספט': 'מופעים ואירועי קונספט שיצרנו', 'כנסים-ממשלתיים': 'כנסים שהפקנו', 'הפקת-כנסים-רפואיים': 'כנסים רפואיים שהפקנו', 'אירועים-משודרים': 'כנסים ואירועים ששידרנו', 'ביתנים-ותערוכות': 'ביתנים שתכננו והקמנו', 'ביתני-בינוי': 'ביתני בינוי שהקמנו', 'ביתני-לד': 'ביתני לד שהקמנו', 'ביתני-לייטבוקס': 'ביתני לייטבוקס שהקמנו', 'ביתני-טראס': 'ביתני טראס שהקמנו', 'ביתנים-מודולוריים': 'ביתנים מודולריים שהקמנו', 'מתקני-תצוגה': 'מתקני תצוגה שייצרנו', 'לוגיסטיקה-והפקה-טכנית': 'הפקות טכניות שליווינו', 'ביתנים-וחללים-מסחריים': 'חללים מסחריים שעיצבנו והקמנו', 'חללים-מסחריים-חנויות-ופופ-אפים': 'חנויות ופופ-אפים שעיצבנו', 'מיתוג-חלל-פנים-חוץ': 'חללים שמיתגנו', 'תוכן-וקריאייטיב': 'תוכן ווידאו שיצרנו', 'סרטוני-תדמית-ומוצר': 'סרטוני תדמית שהפקנו', 'הפקת-סרטוני-מוצר': 'סרטוני מוצר שהפקנו', 'ai-video': 'סרטוני AI שיצרנו', 'סרטונים-לאירוע-חברה': 'סרטונים לאירועים שהפקנו', 'הפקות-וידאו-3d': 'הפקות תלת-ממד שיצרנו', 'פרסומות-וקליפים': 'פרסומות וקליפים שהפקנו', 'מיצגי-במה-ומולטימדיה': 'מיצגים ומולטימדיה שיצרנו', 'תוכן-וטכנולוגיה': 'חוויות תוכן וטכנולוגיה שיצרנו'}.items()}


def projects_heading(path):
    return PROJECT_HEADINGS.get(path, 'פרויקטים שהפקנו')

def category_gallery(path,title,curated=(),lang='he'):
    current=CATEGORY_CONTENT.get(path,{}).get('gallery',[])
    source=CATEGORIES[path]['projects']
    complete={card['path']:card for card in source}
    displayed=[]
    used=set()
    for card in [*current,*source]:
        p=card['path']
        if p in used:
            continue
        used.add(p)
        image_url=card.get('image') or complete.get(p,{}).get('image','')
        displayed.append({**card,'image':image_url})
    if path in CATEGORY_FILTERS:
        pattern, sources = CATEGORY_FILTERS[path]
        allowed = {c['path'] for src in sources for c in CATEGORIES.get(src, {}).get('projects', [])}
        displayed = [c for c in displayed if (c['path'] in allowed or pattern.search(c.get('title', ''))) and not re.search(r'אירוע השקת|השקת חנות הדגל', c.get('title', ''))]
    if not displayed and curated:
        return section(title,project_tiles(curated),anchor='category-projects')
    if not displayed:
        return ''
    first=len(current) or 8
    first=min(first,len(displayed))
    if first%3 and len(displayed)>first:
        first=min(len(displayed),first+3-first%3)   # keep full rows of three
    more=''
    if first<len(displayed):
        label='פרויקטים נוספים' if lang=='he' else 'More projects'
        more=f'<details class="category-more"><summary class="button plain">{label}</summary>{taxonomy_tiles(displayed[first:], title)}</details>'
    return (f'<section class="work-band" id="category-projects" aria-labelledby="work-t"><div class="wrap">'
            f'<p class="work-outline" aria-hidden="true" lang="en" dir="ltr">SELECTED WORK</p><h2 id="work-t" class="work-title">{e(title)}</h2>'
            f'{taxonomy_tiles(displayed[:first],title)}{more}</div></section>')

def page_bar(selected, lang='he', label=''):
    """In-page section bar under the hero: full-width, sticky under the header, scroll-spy, compact CTA once stuck."""
    if len(selected) < 2:
        return ''
    he = lang == 'he'
    links = ''.join(f'<a href="{a}">{e(n)}</a>' for n, a in selected)
    cta = contact_link('לתכנון פרויקט', 'section_bar', 'pl2-cta') if he else en_contact_link('Plan a project', 'section_bar', 'pl2-cta')
    return (f'<div class="pl2-bar"><nav class="wrap pl2" aria-label="{e(label or ("ניווט בעמוד" if he else "On this page"))}">'
            f'<span class="pl2-label" lang="en" dir="ltr" aria-hidden="true">ON THIS PAGE</span><div class="pl2-links">{links}</div>{cta}</nav></div>')


def category_navigation(has_projects, has_guides=False, lang='he', has_details=True, has_faq=False):
    if lang=='he':
        items=[('פרויקטים','#category-projects',has_projects),('על השירות','#category-details',has_details),('שאלות ותשובות','#category-faq',has_faq),('מדריכים','#category-guides',has_guides)]
        label='ניווט בעמוד הקטגוריה'
    else:
        items=[('Projects','#category-projects',has_projects),('About the service','#category-details',has_details),('Questions and answers','#category-faq',has_faq)]
        label='On this page'
    selected=[(name,anchor) for name,anchor,show in items if show]
    return page_bar(selected, lang, label)


def project_gallery(name,photos,hebrew=True):
    if not photos:
        return ''
    title='תמונות מהפרויקט' if hebrew else 'Project gallery'
    open_photo='פתיחת תמונה' if hebrew else 'Open image'
    close_photo='סגירת התמונה' if hebrew else 'Close image'
    previous='הקודמת' if hebrew else 'Previous'
    next_photo='הבאה' if hebrew else 'Next'
    separator='מתוך' if hebrew else 'of'
    images=''.join(f'<a href="{href(item["src"])}" data-case-image aria-label="{open_photo} {i+1} {separator} {len(photos)}">{image(item["image"],name)}</a>' for i,item in enumerate(photos))
    dialog=f'''<dialog class="case-dialog" aria-label="{title}" data-case-dialog><div>
    <form method="dialog"><button class="icon-close" type="submit" aria-label="{close_photo}">×</button></form>
    <img alt=""><div class="case-controls"><button type="button" data-case-step="-1">{previous}</button><p aria-live="polite" data-case-status data-separator="{separator}"></p><button type="button" data-case-step="1">{next_photo}</button></div>
    </div></dialog>'''
    return section(title,f'<div class="case-gallery" data-case-gallery>{images}{dialog}</div>')


def video_embed(url):
    parts=urlsplit(url)
    host=(parts.hostname or '').removeprefix('www.')
    if host in {'youtube.com','youtube-nocookie.com','youtu.be','m.youtube.com'}:
        match=re.search(r'(?:v=|youtu\.be/|/embed/|/shorts/)([\w-]{11})',url)
        if match:
            return 'https://www.youtube-nocookie.com/embed/'+match[1]
    if host in {'vimeo.com','player.vimeo.com'}:
        match=re.search(r'/(\d+)(?:$|[/?])',parts.path)
        if match:
            return 'https://player.vimeo.com/video/'+match[1]+('?' + parts.query if parts.query else '')
    return ''


def video_player(url,label):
    embed=video_embed(url)
    if embed:
        return f'<iframe class="case-video" src="{href(embed)}" title="{e(label)}" loading="lazy" referrerpolicy="strict-origin-when-cross-origin" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>'
    if urlsplit(url).path.lower().endswith(('.mp4','.webm')):
        return f'<video class="case-video" src="{href(url)}" controls playsinline preload="none"></video>'
    return ''


def project_video_section(videos,hebrew=True,start=1):
    if not videos:
        return ''
    players=[]
    title='וידאו מהפרויקט' if hebrew else 'Project films'
    open_label='פתיחת הסרטון' if hebrew else 'Open video'
    for number,url in enumerate(videos,start):
        players.append(f'<div>{video_player(url,f"{title} {number}")}{link(open_label,url,"textlink")}</div>')
    return '<div class="film-band">'+section(title,f'<div class="case-videos">{"".join(players)}</div>',anchor='case-video' if start==1 else 'more-videos')+'</div>'


def directory_project(project):
    return {
        'path': project['path'],
        'title': project['title'],
        'image': project.get('thumb') or project.get('image',''),
    }


def related_projects(project, category):
    candidates=[PROJECT_DATA[path] for path in project['related'] if path in PROJECT_DATA and path!=project['path']]
    if category:
        candidates += [PROJECT_DATA[item['path']] for item in category['projects'] if item['path'] in PROJECT_DATA and item['path']!=project['path']]
    related = {item['path']:item for item in candidates if item['lang']==project['lang']}
    return [directory_project(p) for p in list(related.values())[:6]]


def project_category(project):
    path=project['path']
    if not path.startswith('/en/') and (key:=path.removeprefix('/projects/').strip('/')) in PROJECTS:
        category=service_path(PROJECTS[key][-1])
        return CATEGORIES.get(category)
    categories=PROJECT_CATEGORIES.get(path, [])
    return next((x for x in categories if x['lang']==project['lang']), None)


def write_projects():
    for path,project in PROJECT_DATA.items():
        title=pretty(project['title'])
        language=project['lang']
        hebrew=language!='en'
        category=project_category(project)
        live=CRUMBS.get(path)
        if live:
            # the generic projects archive is not part of the hierarchy: leave it out of the breadcrumbs
            kept=[(name,p) for name,p in live['trail'] if name.strip() not in ('פרויקטים','פרוייקטים','Projects') and p.rstrip('/') not in ('/projects','/en/projects')]
            kept=kept[-1:]   # only the project's own (sub-)category, directly under the home page
            trail=[(name,(p if p in LOCAL else BASE+quote(p,safe='/'))) for name,p in kept]
            cr,sc=breadcrumbs(trail+[(pretty(live['label']) or title,path)],lang=language)
            last=kept[-1][1] if kept else ''
            if last in CATEGORIES: category=CATEGORIES[last]
        else:
            cr,sc=breadcrumbs(([(category['name'],category['path'])] if category else [])+[(title,path)],lang=language)
        key=path.removeprefix('/projects/').strip('/')
        cover='/assets/'+key+'.webp' if key in PROJECTS and image_dimensions('/assets/'+key+'.webp') else project['image']
        if not cover and project['images']:
            cover=project['images'][0]['image']
        big=image(cover,title,False,'banner') if cover else ''
        has_content=bool(plain(project['body']))
        excerpt=pretty(project['description'])
        if not excerpt and has_content:
            text=plain(project['body'])
            if len(text)>160:
                text=text[:157].rsplit(' ',1)[0].rstrip('.,:;"')+'…'
            excerpt=text
        action=contact_link('לתכנון פרויקט דומה' if hebrew else 'Discuss a project','project','button')
        if project['videos']:
            action+=link('לסרטוני הפרויקט' if hebrew else 'Project films','#case-video','button plain')
        badge=link(category['name'],category['path'],'textlink') if category else ''
        eyebrow=link(category['name'],category['path'],'case-eyebrow') if category else ''
        top=f'<header class="case-hero">{big}<div class="wrap case-hero-in">{cr}{eyebrow}<h1>{e(title)}</h1><div class="actions">{action}</div></div></header>'
        media_body=sanitize(project['body'],path)
        if not has_content and not media_body.strip().replace('<div>','').replace('</div>','').strip():
            media_body=''
        # project facts from real data: every category it belongs to + what the project contains
        member_of=[c for c in CATEGORIES.values() if c.get('lang', 'he')==language and any(x.get('path')==path for x in (c.get('projects') or []))]
        if category and all(c['path']!=category['path'] for c in member_of): member_of.insert(0, category)
        member_of=sorted(member_of, key=lambda c: c['path']!=(category or {}).get('path'))[:4]
        areas=''.join(link(c['name'],c['path'],'case-chip') for c in member_of)
        n_img=len(project['images'] or []); n_vid=len(project['videos'] or [])
        contains=[]
        if n_img: contains.append((f'גלריה · {n_img} תמונות' if hebrew else f'Gallery · {n_img} photos') if n_img>1 else ('תמונה' if hebrew else 'Photo'))
        if n_vid: contains.append(('סרטון' if hebrew else 'Film') if n_vid==1 else (f'{n_vid} סרטונים' if hebrew else f'{n_vid} films'))
        facts=(f'<div class="case-fact"><span>{"תחומים" if hebrew else "Services"}</span><div class="case-chips">{areas}</div></div>' if areas else '')
        facts+=(f'<div class="case-fact"><span>{"בפרויקט" if hebrew else "Includes"}</span><p>{" · ".join(e(x) for x in contains)}</p></div>' if contains else '')
        label=(f'<aside class="case-service case-facts"><h3>{"פרטי הפרויקט" if hebrew else "Project details"}</h3>{facts}'
               f'{contact_link("לתכנון פרויקט דומה" if hebrew else "Discuss a project","project_aside","button")}</aside>') if (badge or facts) else ''
        side_film=''
        rest_videos=project['videos']
        if media_body and project['videos'] and video_player(project['videos'][0],title):
            side_film=f'<div class="story-film" id="case-video">{video_player(project["videos"][0],title)}</div>'
            rest_videos=project['videos'][1:]
        if side_film:
            story=f'<section class="wrap project-story has-film"><div class="copy project-copy"><h2>{"על הפרויקט" if hebrew else "About the project"}</h2>{media_body}{label}</div>{side_film}</section>'
        else:
            story=f'<section class="wrap project-story"><div class="copy project-copy"><h2>{"על הפרויקט" if hebrew else "About the project"}</h2>{media_body}</div>{label}</section>' if media_body else ''
        related=related_projects(project,category)
        next_steps=section('פרויקטים נוספים' if hebrew else 'More projects',taxonomy_tiles(related),link(category['name'],category['path'],'textlink') if category else '') if related else ''
        metadata={'@type':'CreativeWork','name':title,'url':canonical(path),'creator':{'@id':BASE+'/#organization'}}
        if excerpt: metadata['description']=excerpt
        if cover: metadata['image']=BASE+quote(cover,safe='/%') if cover.startswith('/') else cover
        if category: metadata['genre']=category['name']
        shell(path,title,excerpt,top+story+project_gallery(title,project['images'],hebrew)+project_video_section(rest_videos,hebrew,start=2 if side_film else 1)+next_steps+close(),[sc,metadata],lang=language,seo_title=project['seo_title'],index=(project['original_index'] or project['path'] in EN_TRANSLATED),social_image=cover or '')


def write_project_indexes():
    for language,route,label,description in (
        ('he',PROJECT_INDEX,'פרויקטים','אירועי חברה, ביתנים, כנסים, נופשים והפקות תוכן של B.Y Group.'),
        ('en',EN_PROJECT_INDEX,'Projects','Corporate events, exhibitions, conferences and creative productions by B.Y Group.')
    ):
        projects=[directory_project(project) for project in PROJECT_DATA.values() if project['lang']==language]
        cr,sc=breadcrumbs([(label,route)],lang=language)
        search_label='חיפוש פרויקט' if language=='he' else 'Find a project'
        empty='לא נמצאו פרויקטים שמתאימים לחיפוש.' if language=='he' else 'No projects match your search.'
        tip='שם הפרויקט או הלקוח' if language=='he' else 'Project or client name'
        content=f'<div class="inner wrap archive-header">{cr}<h1>{e(label)}</h1><p class="deck">{e(description)}</p></div>'
        content+=f'<section class="wrap section project-index" data-filter-group data-empty="{e(empty)}"><div class="search"><label for="project-search">{e(search_label)}</label><input type="search" id="project-search" placeholder="{e(tip)}"></div><p role="status" data-status></p>{taxonomy_tiles(projects,searchable=True)}</section>'
        shell(route,label,description,content+close(),[sc],lang=language)


def sanitize(raw, path):
    try:
        tree=html.fragment_fromstring(raw,create_parent='div')
    except etree.ParserError:
        return '<p>'+e(plain(raw))+'</p>'
    seen_ids = {"main", "navigation", "drawer-heading", "lead-dialog", "lead-title", "showreel", "selected", "contact-form", "popup-form"}
    # leftover arrow markers from the old site's call-to-action lines (">>>" renders as "<<<" in RTL)
    arrows = re.compile(r'\s*(?:>{2,}|<{2,}|»{2,}|«{2,})\s*')
    for node in tree.iter():
        if not isinstance(node.tag, str):
            continue
        if node.text and arrows.search(node.text): node.text = arrows.sub(' ', node.text).rstrip() if node.text.strip(' ><»«') else ''
        if node.tail and arrows.search(node.tail): node.tail = arrows.sub(' ', node.tail)
    for node in list(tree.iterdescendants()):
        if not isinstance(node.tag,str):
            if node.getparent() is not None:
                node.getparent().remove(node)
            continue
        if node.tag in {'script','style','noscript','form','button','input'}:
            node.drop_tree()
            continue
        if node.tag == 'iframe':
            src=node.get('src','')
            if urlsplit(src).hostname in {'www.youtube.com','www.youtube-nocookie.com','player.vimeo.com'}:
                replacement=html.Element('a',href=src)
                replacement.text='לצפייה בסרטון'
                node.addnext(replacement)
            node.drop_tree()
            continue
        if node.tag not in TAGS:
            node.drop_tag()
            continue
        attr=dict(node.attrib)
        node.attrib.clear()
        if node.tag=='img':
            src=attr.get('src','')
            if not src or urlsplit(src).scheme not in ('http','https',''):
                node.drop_tree()
                continue
            if src.startswith('/'):
                src=BASE+src
            node.set('src',src)
            node.set('alt',pretty(attr.get('alt','')))
            for size in ('width','height'):
                if attr.get(size,'').isdigit(): node.set(size,attr[size])
            node.set('loading','lazy')
            node.set('decoding','async')
        if node.tag=='a':
            destination=attr.get('href','').strip()
            parsed=urlsplit(destination)
            if not destination or parsed.scheme not in ('','http','https','mailto','tel'):
                node.drop_tag()
                continue
            if (parsed.hostname in {'by-p.com','www.by-p.com'} or destination.startswith('/')) and not destination.startswith('//'):
                local=unquote(parsed.path or '/')
                local_candidate=local if local.endswith('/') else local+'/'
                if local_candidate in LOCAL:
                    suffix=(f'?{parsed.query}' if parsed.query else '')+(f'#{parsed.fragment}' if parsed.fragment else '')
                    destination=local_candidate+suffix
                elif destination.startswith('/'):
                    destination=BASE+destination
            node.set('href',destination)
            if parsed.scheme=='tel':
                node.set('class','mobile-phone')
                node.set('data-channel','phone')
                node.set('data-placement','content')
        anchor = attr.get('id','')
        if anchor not in seen_ids and re.fullmatch(r'[\w-]+',anchor):
            node.set('id',anchor)
            seen_ids.add(anchor)
        if node.tag=='h1': node.tag='h2'
    result=html.tostring(tree,encoding='unicode',method='html')
    return pretty(re.sub(r'(?m)^ +\t[\t ]*(?=<)', '', result))


# ---------- Blog article layout ----------
YT_ID = re.compile(r'(?:youtube(?:-nocookie)?\.com/(?:embed/|watch\?v=|shorts/)|youtu\.be/)([\w-]{11})')
PROJECT_BY_TITLE = {}
for _entry in PROJECT_DATA.values():
    PROJECT_BY_TITLE.setdefault(re.sub(r'\W+', '', _entry['title']).lower(), _entry)


def heading_id(text, used):
    base = re.sub(r'[^\w]+', '-', text).strip('-')[:60] or 'part'
    anchor, n = base, 2
    while anchor in used:
        anchor, n = f'{base}-{n}', n + 1
    used.add(anchor)
    return anchor


def project_card(entry, hebrew=True, inline=True):
    pic = entry.get('thumb') or entry.get('image', '')
    label = 'מהפרויקטים שלנו' if hebrew else 'From our work'
    go = 'לצפייה בפרויקט' if hebrew else 'View project'
    img = f'<span class="pc-img"><img src="{href(pic)}" alt="{href(entry["title"])}" loading="lazy" decoding="async"></span>' if pic else ''
    return (f'<a class="post-project{" inline" if inline else ""}" href="{href(entry["path"])}">{img}'
            f'<span class="pc-copy"><span class="pc-label">{label}</span><strong>{e(entry["title"])}</strong><span class="pc-go">{go} <span aria-hidden="true">←</span></span></span></a>')


def video_facade(vid, title, hebrew=True):
    clean = re.sub(r'^\s*B\.Y Creative\s*&(amp;)?\s*Productions\s*', '', title or '').strip(' -|') or ('סרטון' if hebrew else 'Video')
    play = 'הפעלת הסרטון' if hebrew else 'Play video'
    return (f'<figure class="post-video"><button type="button" class="yt-lite" data-yt="{vid}" aria-label="{play}: {href(clean)}">'
            f'<img src="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" alt="" loading="lazy" decoding="async">'
            f'<span class="yt-play" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M8 5.5v13l11-6.5z"/></svg></span></button>'
            f'<figcaption><span class="yt-badge">VIDEO</span>{e(clean)}</figcaption></figure>'), clean


# In-text links in blog posts that are irrelevant to the surrounding content: removed (text kept)
POST_LINK_REMOVE = {
    '/company-vacation-production/': ['אירועי שטח במדבר'],
    '/exhibition-booth-design-and-production/': ['סרטוני תדמית', 'המגשימים 20'],
    '/איך-מפיקים-אירוע-חברה-מוצלח/': ['חוויית מותג', 'מנחה כנסים מקצועי'],
    '/תוכן-לאירועים/': ['הרצאות'],
    '/מציאות-מדומה-לאירועים/': ['פרסומות בלתי נשכחות'],
}
# Links whose text and target did not match: pointed to the page the text actually talks about
POST_LINK_RETARGET = {
    ('/event-branding/', 'פרויקט השקת המותג של Swish'): '/projects/אירוע-השקה-למותג-swish/',
    ('/conference-production/', 'הפקת כנסים לחברות הייטק'): '/הפקת-אירועים-לחברות-הייטק/',
    ('/פופאפ/', 'ביצירת קונספט, עיצוב והקמה של חנויות'): '/project_type/חללים-מסחריים-חנויות-ופופ-אפים/',
    ('/פופ-אפ/', 'שימוש במתקני פופאפ'): '/project_type/מתקני-תצוגה/',
}


def clean_post_links(tree, post_path):
    """Drop unnecessary in-text links: homepage links, dead old-site URLs, irrelevant targets and repeats of the same target."""
    seen = set()
    links = tree.xpath('.//a[@href][ancestor::p or ancestor::li or ancestor::td or ancestor::h2 or ancestor::h3 or ancestor::h4]')
    # links with visible text win over empty (image-only) duplicates
    links.sort(key=lambda a: 0 if ' '.join(a.text_content().split()) else 1)
    keep_order = {id(a): i for i, a in enumerate(tree.xpath('.//a[@href]'))}
    links.sort(key=lambda a: (0 if ' '.join(a.text_content().split()) else 1, keep_order.get(id(a), 0)))
    for a in links:
        text = ' '.join(a.text_content().split())
        target = unquote(a.get('href')).replace('https://www.by-p.com', '').replace('http://www.by-p.com', '')
        if target.startswith('#') or target.startswith(('tel:', 'mailto:')):
            continue
        for (post, prefix), new in POST_LINK_RETARGET.items():
            if post == post_path and text.startswith(prefix):
                a.set('href', 'https://www.by-p.com' + new); target = new
        local = target.split('#')[0].split('?')[0]
        drop = (local == '/'
                or any(text.startswith(t) for t in POST_LINK_REMOVE.get(post_path, []))
                or (local.startswith('/') and local not in LOCAL and local not in ALTERNATES and not local.startswith('/wp-content/'))
                or (local.startswith('/') and local in seen))
        if drop:
            a.drop_tag()
        elif local.startswith('/'):
            seen.add(local)


def article_layout(post, service_key):
    """Clean the WordPress body and build an editorial reading layout with TOC, videos, project cards and FAQ."""
    hebrew = post['lang'] == 'he'
    raw = post['body']
    try:
        tree = html.fragment_fromstring(raw, create_parent='div')
    except etree.ParserError:
        return {'html': sanitize(raw, post['path']), 'heads': [], 'videos': [], 'faq': [], 'words': len(plain(raw).split())}
    tokens = {}
    def token(markup):
        key = f'@@TOKEN{len(tokens)}@@'
        tokens[key] = markup
        el = html.Element('p'); el.text = key
        return el
    for box in tree.xpath('//*[@id="ez-toc-container"] | //*[contains(@class,"ez-toc-v2_0")]'):
        if box.getparent() is not None:
            box.drop_tree()
    clean_post_links(tree, post['path'])
    for grid in tree.xpath('//*[contains(@data-widget_type,"post_grid")]'):
        cards = []
        for item in grid.find_class('ue_post_grid_item'):
            name = ' '.join(''.join(x.text_content() for x in item.find_class('uc_post_title')).split())
            entry = PROJECT_BY_TITLE.get(re.sub(r'\W+', '', name).lower())
            pic = (item.xpath('.//img/@src') or [''])[0]
            if entry:
                cards.append(project_card({**entry, 'thumb': entry.get('thumb') or pic}, hebrew, False))
            elif name and pic:
                cards.append(f'<div class="post-project"><span class="pc-img"><img src="{href(pic)}" alt="{href(name)}" loading="lazy" decoding="async"></span><span class="pc-copy"><span class="pc-label">{"מהפרויקטים שלנו" if hebrew else "From our work"}</span><strong>{e(name)}</strong></span></div>')
        if cards:
            grid.addprevious(token(f'<div class="post-projects">{"".join(cards)}</div>'))
        grid.drop_tree()
    videos = []
    for frame in list(tree.iter('iframe')):
        m = YT_ID.search(frame.get('src', ''))
        if not m:
            continue
        markup, clean = video_facade(m[1], frame.get('title', ''), hebrew)
        videos.append({'id': m[1], 'name': clean})
        holder = frame.getparent()
        if holder is not None and holder.tag == 'p' and not (holder.text or '').strip() and len(holder) == 1:
            holder.addprevious(token(markup)); holder.drop_tree()
        else:
            frame.addprevious(token(markup)); frame.drop_tree()
    body = sanitize(html.tostring(tree, encoding='unicode', method='html'), post['path'])
    tree = html.fragment_fromstring(body, create_parent='div')
    for div in list(tree.iter('div')):
        if div is not tree:
            div.drop_tag()
    for span in list(tree.iter('span')):
        if not span.text_content().strip():
            span.drop_tree()
    used, heads = set(), []
    for h in list(tree.iter('h2', 'h3')):
        text = ' '.join(h.text_content().split())
        if not text:
            h.drop_tree(); continue
        for sp in h.iter('span'):
            sp.attrib.pop('id', None)
        anchor = heading_id(text, used)
        h.set('id', anchor)
        heads.append((h.tag, text, anchor))
    for table in list(tree.iter('table')):
        wrap = html.Element('div', {'class': 'table-wrap'})
        table.addprevious(wrap); wrap.append(table)
    for para in tree.iter('p'):
        links = para.findall('.//a')
        text = para.text_content().strip()
        if len(links) == 1 and text.endswith('>>>') and links[0].text_content().strip().rstrip('>').strip():
            a = links[0]
            label = a.text_content().strip().rstrip('>').strip()
            for child in list(a): a.remove(child)
            a.text = label
            para.set('class', 'post-cta-line')
    shown = set()
    for para in list(tree.iter('p', 'li')):
        if len(shown) >= 4:
            break
        for a in para.findall('.//a'):
            target = unquote(urlsplit(a.get('href', '')).path)
            entry = PROJECT_DATA.get(target)
            if entry and target not in shown and entry.get('lang', 'he') == post['lang']:
                shown.add(target)
                anchor_el = para if para.tag == 'p' else para.getparent()
                anchor_el.addnext(token(project_card(entry, hebrew)))
                break
    if not shown and hebrew and 'post-projects' not in str(tokens.values()):
        keys = [k for k in SERVICES[service_key][-2] if k in PROJECTS]
        h2s = list(tree.iter('h2'))
        if keys and len(h2s) >= 3:
            entry = PROJECT_DATA.get(project_path(keys[0])) or {'path': project_path(keys[0]), 'title': PROJECTS[keys[0]][0], 'thumb': '/assets/' + keys[0] + '.webp'}
            h2s[len(h2s) // 2].addprevious(token(project_card(entry, hebrew)))
    faq = []
    for h in list(tree.iter('h2')):
        if not re.search(r'שאלות נפוצות|שאלות ותשובות|FAQ', h.text_content(), re.I):
            continue
        box = html.Element('div', {'class': 'post-faq'})
        node = h.getnext()
        items = []
        while node is not None and node.tag != 'h2':
            nxt = node.getnext()
            strong = node[0] if node.tag == 'p' and len(node) and node[0].tag in ('strong', 'b') and not (node.text or '').strip() else None
            if strong is not None and strong.text_content().strip().endswith('?'):
                question = ' '.join(strong.text_content().split())
                rest = (strong.tail or '')
                answer_p = html.Element('p'); answer_p.text = rest.lstrip()
                for child in list(node)[1:]:
                    if child.tag == 'br' and not answer_p.text and not len(answer_p):
                        answer_p.text = (child.tail or '').lstrip(); continue
                    answer_p.append(child)
                det = html.Element('details'); summ = html.Element('summary'); summ.text = question
                det.append(summ); answer = html.Element('div', {'class': 'faq-a'}); answer.append(answer_p); det.append(answer)
                items.append((question, answer)); box.append(det); node.getparent().remove(node)
            elif node.tag == 'h3':
                det = html.Element('details'); summ = html.Element('summary')
                summ.text = ' '.join(node.text_content().split()); summ.set('id', node.get('id', ''))
                det.append(summ); answer = html.Element('div', {'class': 'faq-a'}); det.append(answer)
                items.append((summ.text, answer)); box.append(det); node.getparent().remove(node)
            elif items:
                node.getparent().remove(node); answer = items[-1][1]; answer.append(node)
            node = nxt
        if items:
            h.addnext(box)
            for q, answer in items:
                text = ' '.join(answer.text_content().split())
                if text: faq.append((q, text))
    first = next((x for x in tree.iter('p') if x.text_content().strip() and '@@TOKEN' not in x.text_content()), None)
    if first is not None:
        first.set('class', (first.get('class', '') + ' post-lead').strip())
    words = len(tree.text_content().split())
    out = (tree.text or '') + ''.join(html.tostring(n, encoding='unicode', method='html') for n in tree)
    for key, markup in tokens.items():
        out = re.sub(rf'<p>\s*{re.escape(key)}\s*</p>', lambda _m, mk=markup: mk, out)
    return {'html': pretty(out), 'heads': heads, 'videos': videos, 'faq': faq, 'words': words}


def write_blog():
    cr,sc=breadcrumbs([('בלוג',BLOG)])
    hebrew=[pp for pp in POSTS.values() if pp['lang']=='he']
    def minutes(pp):
        return max(2, round(len(plain(pp['body']).split())/200))
    def excerpt(pp, n=140):
        t=' '.join(pp['intro'].split())
        return t if len(t)<=n else t[:n].rsplit(' ',1)[0]+'…'
    counts={k:sum(1 for pp in hebrew if pp['topic']==k) for k in TOPICS}
    chips='<button type="button" class="bchip" data-bfilter="all" aria-pressed="true">כל הנושאים <span>'+str(len(hebrew))+'</span></button>'+''.join(
        f'<button type="button" class="bchip" data-bfilter="{k}" aria-pressed="false">{v} <span>{counts[k]}</span></button>' for k,v in TOPICS.items() if counts[k])
    def card(pp, cls='bcard'):
        pic=post_image(pp)
        img=f'<span class="bc-img">{image(pic, pp["title"])}</span>' if pic else '<span class="bc-img empty" aria-hidden="true"></span>'
        return (f'<a class="{cls}" href="{href(pp["path"])}" data-topic="{pp["topic"]}" data-search="{href((pp["title"]+" "+pp["intro"]).lower())}">{img}'
                f'<span class="bc-body"><span class="bc-meta"><span class="bc-topic">{TOPICS[pp["topic"]]}</span><span>{minutes(pp)} דקות קריאה</span></span>'
                f'<h3>{e(pp["title"])}</h3><p>{e(excerpt(pp))}</p><span class="bc-go">לקריאה <span aria-hidden="true">←</span></span></span></a>')
    featured=[POSTS[k] for k in GUIDES if k in POSTS][:4]
    lead_post, side_posts = featured[0], featured[1:4]
    hero=(f'<header class="blog-hero"><div class="wrap">{cr}<span class="pband-en" lang="en" dir="ltr">B.Y JOURNAL</span>'
          f'<h1>הבלוג של BY</h1><p class="blog-deck">מדריכים, רעיונות ותכנון מעשי לאירועי חברה, לכנסים, לתערוכות ולהפקות וידאו.</p>'
          f'<label class="blog-search"><span class="bs-ic" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M10.5 3a7.5 7.5 0 0 1 5.9 12.1l4.3 4.3-1.4 1.4-4.3-4.3A7.5 7.5 0 1 1 10.5 3zm0 2a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11z"/></svg></span>'
          f'<span class="sr-only">חיפוש בבלוג</span><input type="search" data-bsearch placeholder="חפשו נושא: תקציב, ביתן, סרטון, כנס…"></label></div></header>')
    feat=(f'<section class="blog-featured wrap" aria-labelledby="feat-t"><h2 id="feat-t" class="blog-sec-t">מדריכים נבחרים</h2>'
          f'<div class="bf-grid">{card(lead_post,"bcard bf-lead")}<div class="bf-side">{"".join(card(x,"bcard bf-small") for x in side_posts)}</div></div></section>')
    allcards=''.join(card(pp) for pp in hebrew)
    listing=(f'<section class="blog-all wrap" id="all-articles" aria-labelledby="all-t" data-blog><div class="ba-head"><h2 id="all-t" class="blog-sec-t">כל המאמרים</h2>'
             f'<div class="ba-chips" role="group" aria-label="סינון לפי נושא">{chips}</div></div>'
             f'<p class="ba-status" role="status" data-bstatus></p><div class="bgrid">{allcards}</div>'
             f'<div class="ba-more"><button type="button" class="button plain" data-bmore>מאמרים נוספים</button></div></section>')
    cta=(f'<section class="blog-cta"><div class="wrap"><div><span class="pband-en" lang="en" dir="ltr">PLANNING SOMETHING?</span><h2>רוצים לתכנן את הפרויקט הבא?</h2>'
         f'<p>ספרו לנו מה אתם מתכננים, ונחזור אליכם עם רעיון, פורמט והצעה.</p></div>{contact_link("לקבלת הצעת מחיר","blog_cta","button")}</div></section>')
    blog_schema={'@type':'Blog','@id':canonical(BLOG)+'#blog','name':'הבלוג של B.Y Group','url':canonical(BLOG),'inLanguage':'he','publisher':{'@id':BASE+'/#organization'},
                 'blogPost':[{'@type':'BlogPosting','headline':pp['title'],'url':canonical(pp['path']),'datePublished':pp['date'][:10]} for pp in hebrew]}
    shell(BLOG,'בלוג ומדריכי הפקה','מדריכים מקצועיים על אירועי חברה, כנסים, ביתנים, נופשי חברה וסרטוני תדמית מבית B.Y Group.',hero+feat+listing+cta,[sc,blog_schema])
    for p in POSTS.values():
        key,pth,title,topic=p['slug'],p['path'],p['title'],p['topic']
        service=next((v for v in SERVICES if key in SERVICES[v][-1]),PRIMARY[topic])
        if key=='ai-video-production-for-organizations': service='ai'
        if key=='promotional-video-production': service='video'
        if key=='הפקת-כנסים-רפואיים': service='medical'
        pic=post_image(p)
        cr,sc=breadcrumbs([('בלוג',BLOG),(title,pth)]) if p['lang']=='he' else breadcrumbs([('Blog',EN_BLOG),(title,pth)],'en')
        t=p['date'][:10]
        published='.'.join(reversed(t.split('-')))
        he = p['lang'] == 'he'
        art = article_layout(p, service)
        minutes = max(2, round(art['words'] / 200))
        mod = p['modified'][:10]
        updated = '.'.join(reversed(mod.split('-')))
        topic_label = TOPICS[topic] if he else 'Blog'
        meta = [f'<span class="pm-by">{"מערכת B.Y Group" if he else "B.Y Group editorial"}</span>']
        meta.append(f'<span>{minutes} {"דקות קריאה" if he else "min read"}</span>')
        if art['videos']:
            n = len(art['videos'])
            meta.append(f'<span class="pm-vid">{("סרטון אחד" if n == 1 else f"{n} סרטונים") if he else str(n) + " video" + ("s" if n > 1 else "")}</span>')
        intro = ' '.join(p['intro'].split())
        deck = f'<p class="post-deck">{e(intro)}</p>' if intro and intro[:40] not in plain(art['html'])[:800] else ''
        head = (f'<header class="post-hero"><div class="wrap post-hero-in">{cr}<a class="post-topic" href="{BLOG if he else EN_BLOG}">{e(topic_label)}</a>'
                f'<h1>{e(title)}</h1>{deck}<p class="post-meta">{"".join(meta)}</p></div>'
                + (f'<div class="wrap post-cover">{image(pic, title, False)}</div>' if pic else '') + '</header>')
        toc_label = 'תוכן עניינים' if he else 'Contents'
        toc_items = ''.join(f'<li class="lvl-{tag}"><a href="#{href(a)}">{e(tx)}</a></li>' for tag, tx, a in art['heads'])
        toc = (f'<aside class="post-toc" aria-label="{toc_label}"><details data-post-toc><summary>{toc_label}<span class="toc-count">{len([h for h in art["heads"] if h[0]=="h2"])}</span></summary>'
               f'<ol>{toc_items}</ol></details><div class="toc-progress" aria-hidden="true"><span data-read-progress></span></div></aside>') if len(art['heads']) >= 3 else ''
        share_url = canonical(pth)
        q = quote(share_url, safe='')
        share = (f'<div class="post-share"><span>{"שתפו את המאמר" if he else "Share"}</span>'
                 f'<a href="https://wa.me/?text={quote(title + " " + share_url, safe="")}" rel="noopener" target="_blank">WhatsApp</a>'
                 f'<a href="https://www.linkedin.com/sharing/share-offsite/?url={q}" rel="noopener" target="_blank">LinkedIn</a>'
                 f'<a href="https://www.facebook.com/sharer/sharer.php?u={q}" rel="noopener" target="_blank">Facebook</a>'
                 f'<button type="button" data-copy-link="{href(share_url)}">{"העתקת קישור" if he else "Copy link"}</button></div>')
        service_box = (f'<aside class="post-service"><span class="pband-en" lang="en" dir="ltr">B.Y GROUP</span><h2>{e(SERVICES[service][2])}</h2>'
                       f'<p>{e(SERVICES[service][3])}</p><div class="actions">{contact_link("לתיאום שיחת ייעוץ", "post_service", "button")}'
                       f'{link("לעמוד השירות", service_path(service), "hero-anchor")}</div></aside>') if he else ''
        author = (f'<div class="post-author"><span class="pa-mark" aria-hidden="true">BY</span><div><strong>{"צוות התוכן של B.Y Group" if he else "The B.Y Group team"}</strong>'
                  f'<p>{"מפיקים אירועי חברה, כנסים, ביתנים ותוכן מאז 1998. המדריכים נכתבים מתוך העבודה בשטח." if he else "Producing corporate events, conferences, exhibition booths and content since 1998."}</p>'
                  + (link('להכיר את הצוות', ABOUT, 'textlink') if he else '') + '</div></div>')
        reading = f'<div class="wrap post-layout{" no-toc" if not toc else ""}">{toc}<div class="post-body" data-toc-body>{art["html"]}{share}{author}{service_box}</div></div>'
        article = f'<article class="post">{head}{reading}</article>'
        adjacent=[x for x in SERVICES[service][-1] if x!=key and x in POSTS]
        if len(adjacent)<2:
            adjacent+= [x for x,p2 in POSTS.items() if p2['topic']==topic and x not in [key,*adjacent]][:2-len(adjacent)]
        articles=section('אולי יעניין אתכם גם',guide_tiles(adjacent),link('לכל המאמרים',BLOG,'textlink')) if adjacent else ''
        projects=section('דוגמה מפרויקטים שלנו',project_tiles(SERVICES[service][-2][:2]))
        desc=p['intro'].rstrip(' .-')[:170].rsplit(' ',1)[0] if len(p['intro'])>170 else p['intro'].strip()
        data={'@type':'BlogPosting','@id':canonical(pth)+'#article','headline':title,'description':pretty(p.get('seo_description') or desc),'datePublished':t,'dateModified':p['modified'][:10],'mainEntityOfPage':canonical(pth),'inLanguage':p['lang'],'author':{'@id':BASE+'/#organization'},'publisher':{'@id':BASE+'/#organization'},'articleSection':TOPICS[topic],'wordCount':art['words'],'timeRequired':f'PT{minutes}M','about':{'@type':'Service','name':SERVICES[service][2],'url':canonical(service_path(service))}}
        if art['heads']: data['hasPart']=[{'@type':'WebPageElement','name':tx,'url':canonical(pth)+'#'+a} for tag,tx,a in art['heads'] if tag=='h2']
        if pic: data['image']=pic if pic.startswith('http') else BASE+pic
        extra=[]
        if art['videos']:
            data['video']=[{'@type':'VideoObject','name':v['name'],'description':f"{v['name']} – {title}",'thumbnailUrl':[f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg"],'uploadDate':t,'embedUrl':f"https://www.youtube-nocookie.com/embed/{v['id']}",'contentUrl':f"https://www.youtube.com/watch?v={v['id']}"} for v in art['videos']]
        if art['faq']:
            extra.append({'@type':'FAQPage','@id':canonical(pth)+'#faq','inLanguage':p['lang'],'mainEntity':[{'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':a}} for q,a in art['faq']]})
        shell(pth,title,pretty(p.get('seo_description') or desc),(article+projects+articles if p['lang']=='he' else article),[sc,data,*extra],lang=p['lang'],seo_title=p.get('seo_title',''),index=True,social_image=p.get('image',''))



# ---------- Footer pages: landing pages, legal pages and jobs ----------
def page_label(address):
    if address in CATEGORIES:
        return category_title(CATEGORIES[address]['slug']) if CATEGORIES[address]['lang'] == 'he' else CATEGORIES[address]['name']
    found = next((x for x in FOOTER_PAGES['landing'] if x['path'] == address), None)
    return found['title'] if found else address.strip('/')


def landing_projects_band(title, paths):
    cards = []
    for address in paths:
        entry = PROJECT_DATA.get(address)
        if entry:
            cards.append({'path': address, 'title': entry['title'], 'image': entry.get('thumb') or entry.get('image', '')})
    if not cards:
        return ''
    first = min(len(cards), 9)
    more = ''
    if len(cards) > first:
        more = f'<details class="category-more"><summary class="button plain">עוד {len(cards) - first} פרויקטים</summary>{taxonomy_tiles(cards[first:])}</details>'
    return (f'<section class="work-band" id="page-projects" aria-labelledby="work-t"><div class="wrap">'
            f'<h2 id="work-t" class="work-title">{e(title)}</h2>{taxonomy_tiles(cards[:first])}{more}</div></section>')


def write_footer_pages():
    # Landing pages
    for page in FOOTER_PAGES['landing']:
        path = page['path']
        crumb, crumb_schema = breadcrumbs([(page['title'], path)])
        cover = page['cover']
        visual = image(cover, page['title'], False, 'banner')
        actions = contact_link('לתכנון פרויקט', 'landing', 'button')
        top = portfolio_header(crumb, page['title'], page['lead'], visual, actions, 'service-header')
        projects = landing_projects_band(page['projects_title'], page['projects'])
        steps = ''
        if page.get('steps'):
            items = ''.join(f'<li><span class="lp-n">{i + 1:02d}</span><h3>{e(t)}</h3><p>{e(d)}</p></li>' for i, (t, d) in enumerate(page['steps']))
            steps = (f'<section class="lp-steps" id="page-process" aria-labelledby="steps-t"><div class="wrap"><span class="pband-en" lang="en" dir="ltr">OUR PROCESS</span>'
                     f'<h2 id="steps-t">{e(page.get("steps_title", "התהליך"))}</h2><ol>{items}</ol></div></section>')
        story = section('על השירות', service_story(sanitize(page['body'], path)), anchor='page-details')
        faq_records = [{'question': q, 'answer': f'<p>{e(a)}</p>'} for q, a in page.get('faq', [])]
        if not faq_records and page.get('service') in SERVICES:
            faq_records = [{'question': q, 'answer': f'<p>{e(a)}</p>'} for q, a in SERVICES[page['service']][5]]
        faq_html = category_faq(faq_records, path)
        nav_items = [('פרויקטים', '#page-projects', bool(projects)), ('התהליך', '#page-process', bool(steps)),
                     ('על השירות', '#page-details', True), ('שאלות ותשובות', '#category-faq', bool(faq_html))]
        nav = page_bar([(n, a) for n, a, show in nav_items if show], 'he')
        related = related_areas([(page_label(a), a) for a in page.get('related', []) if a in LOCAL])
        service = {'@type': 'Service', '@id': canonical(path) + '#service', 'name': page['title'], 'serviceType': page['title'], 'description': page['desc'],
                   'url': canonical(path), 'provider': {'@id': BASE + '/#organization'}, 'areaServed': ORGANIZATION['areaServed'],
                   'image': cover if cover.startswith('http') else BASE + cover}
        body = top + nav + projects + steps + story + faq_html + related
        shell(path, page['title'], page['desc'], body, [crumb_schema, service, faq_schema(faq_records, path)], seo_title=page['seo_title'], social_image=cover)

    # Legal pages
    for page in FOOTER_PAGES['legal']:
        path = page['path']
        crumb, crumb_schema = breadcrumbs([(page['title'], path)])
        contact = ''
        if page.get('contact'):
            rows = ''.join(f'<div><dt>{e(k)}</dt><dd>' + (f'<a href="mailto:{v}">{e(v)}</a>' if '@' in v else (f'<a href="tel:+972{re.sub(r"[^0-9]", "", v)[1:]}" dir="ltr">{e(v)}</a>' if re.fullmatch(r'[0-9-]+', v) else e(v))) + '</dd></div>' for k, v in page['contact']['rows'])
            contact = f'<aside class="legal-contact"><h2>{e(page["contact"]["title"])}</h2><dl>{rows}</dl></aside>'
        top = (f'<header class="legal-hero"><div class="wrap">{crumb}<span class="pband-en" lang="en" dir="ltr">{e(page["eyebrow"])}</span>'
               f'<h1>{e(page["title"])}</h1><p>{e(page["desc"])}</p></div></header>')
        body = top + f'<div class="wrap legal-body">{service_story(sanitize(page["body"], path))}{contact}</div>'
        webpage = {'@type': 'WebPage', 'url': canonical(path), 'name': page['seo_title'], 'inLanguage': 'he', 'isPartOf': {'@id': BASE + '/#website'}, 'publisher': {'@id': BASE + '/#organization'}}
        shell(path, page['title'], page['desc'], body, [crumb_schema, webpage], seo_title=page['seo_title'])

    # Jobs
    jobs = FOOTER_PAGES['jobs']
    path = jobs['path']
    crumb, crumb_schema = breadcrumbs([(jobs['title'], path)])
    cards = []
    for i, job in enumerate(jobs['positions']):
        about = ''.join(f'<p>{e(x)}</p>' for x in job['about'])
        duties = (f'<div><h4>תיאור התפקיד</h4><ul>' + ''.join(f'<li>{e(x)}</li>' for x in job['duties']) + '</ul></div>') if job['duties'] else ''
        reqs = (f'<div><h4>דרישות התפקיד</h4><ul>' + ''.join(f'<li>{e(x)}</li>' for x in job['reqs']) + '</ul></div>') if job['reqs'] else ''
        subject = quote('מועמדות למשרה: ' + job['title'])
        action = BASE + '/wp-admin/admin-ajax.php'
        uid = job['id']
        apply = (f'<div class="job-apply"><div class="job-apply-head"><h4>הגשת מועמדות</h4><p>אפשר גם לשלוח {e(job["apply"])} ל-<a href="mailto:{job["email"]}?subject={subject}" dir="ltr">{e(job["email"])}</a></p></div>'
                 f'<form class="lead-form2 job-form" method="post" enctype="multipart/form-data" action="{href(action)}" data-live-form data-placement="jobs"{" data-preview" if PREVIEW else ""}>'
                 '<input type="hidden" name="action" value="elementor_pro_forms_send_form"><input type="hidden" name="post_id" value="2239"><input type="hidden" name="form_id" value="55a472d">'
                 f'<input type="hidden" name="queried_id" value="{job["queried_id"]}"><input type="hidden" name="referer_title" value="{href(job["referer"] + " | B.Y Group הפקות")}">'
                 '<div class="lf-grid">'
                 f'<label class="lf"><input name="form_fields[name]" autocomplete="name" required placeholder=" "><span>שם ושם משפחה *</span></label>'
                 f'<label class="lf"><input name="form_fields[field_9fac52e]" type="tel" inputmode="tel" autocomplete="tel" required placeholder=" "><span>טלפון *</span></label>'
                 f'<label class="lf wide"><input name="form_fields[email]" type="email" autocomplete="email" required placeholder=" "><span>אימייל *</span></label>'
                 f'<label class="lf wide"><textarea name="form_fields[message]" rows="3" placeholder=" "></textarea><span>ספרו לנו קצת על עצמכם</span></label>'
                 f'<label class="cv-drop wide" for="cv-{uid}"><input id="cv-{uid}" name="form_fields[field_1603db5]" type="file" accept=".pdf,.doc,.docx" data-cv>'
                 '<span class="cv-ic" aria-hidden="true">↑</span><span class="cv-txt"><strong data-cv-name>צירוף קורות חיים</strong><small>PDF או Word</small></span></label></div>'
                 '<div class="lf-submit"><button class="button" type="submit">שליחת מועמדות <span aria-hidden="true">←</span></button>'
                 f'<p class="lf-note">הפרטים נשמרים בהתאם ל{link("מדיניות הפרטיות", site_url("/privacy-policy/"), "textlink")}.</p></div>'
                 '<p role="status" class="lf-status" data-form-status></p></form></div>')
        cards.append(f'<details class="job" id="{job["id"]}"{" open" if i == 0 else ""}><summary><span class="job-n">{i + 1:02d}</span><span class="job-t"><strong>{e(job["title"])}</strong><small>{e(job["team"])}</small></span><span class="job-x" aria-hidden="true"></span></summary>'
                     f'<div class="job-body"><h3>{e(job["headline"])}</h3>{about}<div class="job-cols">{duties}{reqs}</div>{apply}</div></details>')
    top = (f'<header class="legal-hero jobs-hero"><div class="wrap">{crumb}<span class="pband-en" lang="en" dir="ltr">CAREERS</span>'
           f'<h1>דרושים</h1><p>{len(jobs["positions"])} משרות פתוחות ב-B.Y Group, בהפקה, בסטודיו ובמחלקת הביתנים.</p></div></header>')
    body = top + f'<section class="wrap jobs-list" aria-label="משרות פתוחות">{"".join(cards)}</section>'
    listing = {'@type': 'ItemList', 'name': 'משרות פתוחות ב-B.Y Group', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': j['title'], 'url': canonical(path) + '#' + j['id']} for i, j in enumerate(jobs['positions'])]}
    shell(path, jobs['title'], jobs['desc'], body, [crumb_schema, listing], seo_title=jobs['seo_title'])



# ---------- English pages ----------
EN_PAGES = json.loads(Path('en-pages.json').read_text())


def en_of(he_path):
    pair = ALTERNATES.get(he_path) or {}
    return pair.get('en', '')


def en_label(address):
    for label, parent, children in EN_GROUPS:
        if parent == address:
            return label
        for t, u in children:
            if u == address:
                return t
    found = next((x for x in EN_PAGES['landing'] if x['path'] == address), None)
    if found:
        return found['title']
    return CATEGORIES.get(address, {}).get('name', address.strip('/').split('/')[-1].replace('-', ' ').title())


def en_cover(address):
    he = (ALTERNATES.get(address) or {}).get('he', '')
    return CATEGORY_COVER.get(he) or CATEGORY_COVER.get(address, '')


def en_projects(he_paths):
    out = []
    for he in he_paths:
        en = en_of(he)
        if en and en in PROJECT_DATA and en not in out:
            out.append(en)
    return out


def en_related(pairs):
    tiles = []
    for address in pairs:
        if address not in LOCAL:
            continue
        pic = en_cover(address)
        img = f'<img src="{href(pic)}" alt="" loading="lazy" decoding="async">' if pic else '<span class="rel-type" aria-hidden="true">B.Y GROUP</span>'
        tiles.append(f'<a class="rel-tile{"" if pic else " no-img"}" href="{href(address)}">{img}<span class="rel-copy"><strong>{e(en_label(address))}</strong><span class="rel-go">Explore <span aria-hidden="true">→</span></span></span></a>')
    if not tiles:
        return ''
    return (f'<section class="rel-band" aria-label="Related areas"><div class="wrap"><div class="rel-head"><div><span class="pband-en">EXPLORE MORE</span><h2>Related areas</h2></div></div>'
            f'<div class="rel-tiles count-{len(tiles)}">{"".join(tiles)}</div></div></section>')


def en_projects_band(title, paths):
    cards = [{'path': p, 'title': PROJECT_DATA[p]['title'], 'image': PROJECT_DATA[p].get('thumb') or PROJECT_DATA[p].get('image', '')} for p in paths]
    if not cards:
        return ''
    first = min(len(cards), 9)
    more = f'<details class="category-more"><summary class="button plain">{len(cards) - first} more projects</summary>{taxonomy_tiles(cards[first:])}</details>' if len(cards) > first else ''
    return (f'<section class="work-band" id="page-projects" aria-labelledby="work-t"><div class="wrap"><h2 id="work-t" class="work-title">{e(title)}</h2>'
            f'{taxonomy_tiles(cards[:first])}{more}</div></section>')


def write_english_pages():
    he_landing = {x['path']: x for x in FOOTER_PAGES['landing']}
    for page in EN_PAGES['landing']:
        path = page['path']
        crumb, crumb_schema = breadcrumbs([(page['title'], path)], 'en')
        cover = page['cover']
        top = portfolio_header(crumb, page['title'], page['lead'], image(cover, page['title'], False, 'banner'), en_contact_link('Plan your project', 'landing', 'button'), 'service-header')
        projects = en_projects_band(page['projects_title'], en_projects(he_landing.get(page['he'], {}).get('projects', [])))
        steps = ''
        if page.get('steps'):
            items = ''.join(f'<li><span class="lp-n">{i + 1:02d}</span><h3>{e(t)}</h3><p>{e(d)}</p></li>' for i, (t, d) in enumerate(page['steps']))
            steps = (f'<section class="lp-steps" id="page-process" aria-labelledby="steps-t"><div class="wrap"><span class="pband-en">OUR PROCESS</span>'
                     f'<h2 id="steps-t">{e(page["steps_title"])}</h2><ol>{items}</ol></div></section>')
        story = section('About the service', service_story(sanitize(page['body'], path), 'en'), anchor='page-details')
        faq_records = [{'question': q, 'answer': f'<p>{e(a)}</p>'} for q, a in page.get('faq', [])]
        faq_html = category_faq(faq_records, path, 'en')
        nav_items = [('Projects', '#page-projects', bool(projects)), ('Process', '#page-process', bool(steps)), ('About the service', '#page-details', True), ('Q&A', '#category-faq', bool(faq_html))]
        nav = page_bar([(n, a) for n, a, show in nav_items if show], 'en')
        service = {'@type': 'Service', '@id': canonical(path) + '#service', 'name': page['title'], 'serviceType': page['title'], 'description': page['desc'], 'url': canonical(path),
                   'provider': {'@id': BASE + '/#organization'}, 'areaServed': ORGANIZATION['areaServed'], 'image': cover if cover.startswith('http') else BASE + cover}
        shell(path, page['title'], page['desc'], top + nav + projects + steps + story + faq_html + en_related(page.get('related', [])),
              [crumb_schema, service, faq_schema(faq_records, path)], lang='en', seo_title=page['seo_title'], social_image=cover)

    for page in EN_PAGES['legal']:
        path = page['path']
        crumb, crumb_schema = breadcrumbs([(page['title'], path)], 'en')
        contact = ''
        if page.get('contact'):
            rows = ''.join(f'<div><dt>{e(k)}</dt><dd>' + (f'<a href="mailto:{v}">{e(v)}</a>' if '@' in v else (f'<a href="tel:+972{re.sub(r"[^0-9]", "", v)[1:]}">{e(v)}</a>' if re.fullmatch(r'[0-9-]+', v) else e(v))) + '</dd></div>' for k, v in page['contact']['rows'])
            contact = f'<aside class="legal-contact"><h2>{e(page["contact"]["title"])}</h2><dl>{rows}</dl></aside>'
        top = f'<header class="legal-hero"><div class="wrap">{crumb}<span class="pband-en">{e(page["eyebrow"])}</span><h1>{e(page["title"])}</h1><p>{e(page["desc"])}</p></div></header>'
        webpage = {'@type': 'WebPage', 'url': canonical(path), 'name': page['seo_title'], 'inLanguage': 'en', 'isPartOf': {'@id': BASE + '/#website'}, 'publisher': {'@id': BASE + '/#organization'}}
        shell(path, page['title'], page['desc'], top + f'<div class="wrap legal-body">{service_story(sanitize(page["body"], path), "en")}{contact}</div>', [crumb_schema, webpage], lang='en', seo_title=page['seo_title'])

    jobs = EN_PAGES['jobs']
    path = jobs['path']
    crumb, crumb_schema = breadcrumbs([(jobs['title'], path)], 'en')
    action = BASE + '/wp-admin/admin-ajax.php'
    cards = []
    for i, job in enumerate(jobs['positions']):
        about = ''.join(f'<p>{e(x)}</p>' for x in job['about'])
        duties = ('<div><h4>The role</h4><ul>' + ''.join(f'<li>{e(x)}</li>' for x in job['duties']) + '</ul></div>') if job['duties'] else ''
        reqs = ('<div><h4>Requirements</h4><ul>' + ''.join(f'<li>{e(x)}</li>' for x in job['reqs']) + '</ul></div>') if job['reqs'] else ''
        subject = quote('Application: ' + job['title'])
        uid = 'en-' + job['id']
        form = (f'<div class="job-apply"><div class="job-apply-head"><h4>Apply for this position</h4><p>Or send {e(job["apply"])} to <a href="mailto:{job["email"]}?subject={subject}">{e(job["email"])}</a></p></div>'
                f'<form class="lead-form2 job-form" method="post" enctype="multipart/form-data" action="{href(action)}" data-live-form data-placement="jobs"{" data-preview" if PREVIEW else ""}>'
                '<input type="hidden" name="action" value="elementor_pro_forms_send_form"><input type="hidden" name="post_id" value="2239"><input type="hidden" name="form_id" value="55a472d">'
                f'<input type="hidden" name="queried_id" value="{job["queried_id"]}"><input type="hidden" name="referer_title" value="{href(job["referer"] + " | B.Y Group Productions (EN)")}">'
                '<div class="lf-grid"><label class="lf"><input name="form_fields[name]" autocomplete="name" required placeholder=" "><span>Full name *</span></label>'
                '<label class="lf"><input name="form_fields[field_9fac52e]" type="tel" inputmode="tel" autocomplete="tel" required placeholder=" "><span>Phone *</span></label>'
                '<label class="lf wide"><input name="form_fields[email]" type="email" autocomplete="email" required placeholder=" "><span>Email *</span></label>'
                '<label class="lf wide"><textarea name="form_fields[message]" rows="3" placeholder=" "></textarea><span>Tell us a little about yourself</span></label>'
                f'<label class="cv-drop wide" for="cv-{uid}"><input id="cv-{uid}" name="form_fields[field_1603db5]" type="file" accept=".pdf,.doc,.docx" data-cv>'
                '<span class="cv-ic" aria-hidden="true">↑</span><span class="cv-txt"><strong data-cv-name>Attach your CV</strong><small>PDF or Word</small></span></label></div>'
                '<div class="lf-submit"><button class="button" type="submit">Send application <span aria-hidden="true">→</span></button></div><p role="status" class="lf-status" data-form-status></p></form></div>')
        cards.append(f'<details class="job" id="{job["id"]}"{" open" if i == 0 else ""}><summary><span class="job-n"></span><span class="job-t"><strong>{e(job["title"])}</strong><small>{e(job["team"])}</small></span><span class="job-x" aria-hidden="true"></span></summary>'
                     f'<div class="job-body"><h3>{e(job["headline"])}</h3>{about}<div class="job-cols">{duties}{reqs}</div>{form}</div></details>')
    top = f'<header class="legal-hero jobs-hero"><div class="wrap">{crumb}<span class="pband-en">CAREERS</span><h1>Careers at B.Y Group</h1><p>{len(jobs["positions"])} open positions in production, the content studio and the exhibitions department.</p></div></header>'
    listing = {'@type': 'ItemList', 'name': 'Open positions at B.Y Group', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': j['title'], 'url': canonical(path) + '#' + j['id']} for i, j in enumerate(jobs['positions'])]}
    shell(path, jobs['title'], jobs['desc'], top + f'<section class="wrap jobs-list" aria-label="Open positions">{"".join(cards)}</section>', [crumb_schema, listing], lang='en', seo_title=jobs['seo_title'])

    # About
    path = EN_ABOUT
    crumb, crumb_schema = breadcrumbs([('About us', path)], 'en')
    team = json.loads(Path('site-media.json').read_text())['team']
    leaders = [(team[0]['image'], 'Amir Blecher', 'CEO & Founder', ''), (team[1]['image'], 'Zohar Rabinovich', 'VP Content & Creative', '/אודות/zohar-rabinovich/'), (team[4]['image'], 'Gilad Zilberman', 'Head of Exhibitions & Commercial Spaces', '/אודות/gilad-zilberman/')]
    people = ''.join(f'<li><figure>{image(img, name)}<figcaption><strong>{e(name)}</strong><span>{e(role)}</span></figcaption></figure></li>' for img, name, role, _ in leaders)
    timeline = ''.join(f'<li><time datetime="{y}">{y}</time><h3>{e(t)}</h3><p>{e(d)}</p></li>' for y, t, d in [
        ('1998', 'The beginning', 'Amir Blecher founded B.Y Group as an event production company.'),
        ('2004', 'Creative & video', 'Zohar Rabinovich joined the company and the in-house studio was founded.'),
        ('2015', 'Booths & exhibitions', 'The exhibitions department was established, designing conceptual booths in Israel and abroad.')])
    top = (f'<header class="legal-hero"><img class="ct-bg" src="https://www.by-p.com/wp-content/uploads/2024/01/Tomer-Foltyn-2022_11_29-Mobileye-IPO-0825-scaled.jpg" alt="" decoding="async" fetchpriority="high">'
           f'<div class="wrap">{crumb}<span class="pband-en">ABOUT B.Y GROUP</span><h1>Get to know us better</h1><p>Event production, creative content and exhibition booths for companies and organizations, since 1998.</p></div></header>')
    story = ('<section class="ab-story" aria-labelledby="story-t"><div class="wrap ab-story-grid"><div class="ab-story-text"><span class="pband-en">OUR STORY</span><h2 id="story-t">The B.Y story</h2>'
             '<p class="ab-lead">B.Y Productions and Content was established in 1998 by the company\'s CEO, Amir Blecher, primarily as an events production company.</p>'
             '<p>In 2004, Zohar Rabinovich joined the company as VP of Content and Creative. The creation of the studio led to a significant change in the company\'s image and enabled us to provide comprehensive services to our clients through video and creative solutions for events. Over time, the studio and creative department became a standalone department, offering video services in their own right, such as promotional and product videos, commercials and more.</p>'
             '<p>The company continued to grow, and in 2015 the exhibitions and booths department was established, bringing a meaningful change for our clients in the pharmaceutical and high-tech industries by designing and building conceptual booths for exhibitions in Israel and abroad.</p>'
             f'</div><ol class="milestone-list ab-timeline">{timeline}</ol></div></section>')
    motto = ('<section class="ab-motto" aria-label="Our motto"><div class="wrap"><span class="pband-en">OUR MOTTO</span><blockquote>'
             '<p class="ab-motto-big">Our motto at B.Y is that no dream is impossible, no idea can\'t be cracked, no project is too big, and no challenge is beyond us.</p>'
             '<p>We embrace hard work, always face forward, evolve and adapt ourselves to the spirit of the times and to the wishes and vision of our clients. We approach every day with an open mind and a willingness to learn, and we know how to adapt and reinvent ourselves again and again.</p></blockquote></div></section>')
    leaders_html = f'<section class="team-band team-v2" aria-labelledby="team-t"><div class="wrap"><header class="team-head"><div><span class="pband-en" lang="en" dir="ltr">OUR TEAM</span><h2 id="team-t">Leadership</h2></div><p>The people who lead every B.Y production, from the first idea to the final day on site.</p></header><ul class="team-grid">{people}</ul></div></section>'
    shell(path, 'About us', 'B.Y Group (B.Y Productions and Content) was founded in 1998: event production, creative content and video, and exhibition booths for companies in Israel and abroad.',
          top + story + motto + leaders_html, [crumb_schema, {'@type': 'AboutPage', 'url': canonical(path), 'mainEntity': {'@id': BASE + '/#organization'}}], lang='en', seo_title='About us | B.Y Group Productions')

    # Contact
    path = EN_CONTACT
    crumb, crumb_schema = breadcrumbs([('Contact us', path)], 'en')
    maps_q = quote('HaMagshimim 20, Petah Tikva')
    body = (f'<section class="ct-hero"><img class="ct-bg" src="https://www.by-p.com/wp-content/uploads/2024/01/Tomer-Foltyn-2022_11_29-Mobileye-IPO-0825-scaled.jpg" alt="" fetchpriority="high" decoding="async">'
            f'<div class="wrap ct-grid"><div class="ct-info">{crumb}<span class="pband-en">CONTACT US</span><h1>We are here for you</h1>'
            '<p class="ct-deck">Tell us about the event, conference, booth or video you are planning.</p><ul class="ct-ways">'
            f'<li><a href="tel:{TEL}" class="mobile-phone" data-channel="phone" data-placement="contact_page"><span class="ct-ic" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.57a1 1 0 0 1-.25 1z"/></svg></span><span><small>Call us</small><strong>+972-3-9242682</strong></span></a></li>'
            '<li><a href="https://wa.me/972524545414" class="whatsapp" data-channel="whatsapp" data-placement="contact_page"><span class="ct-ic wa" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2z"/></svg></span><span><small>Message us</small><strong>WhatsApp</strong></span></a></li>'
            f'<li><a href="https://www.google.com/maps/search/?api=1&amp;query={maps_q}" rel="noopener" target="_blank"><span class="ct-ic" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M12 2a7 7 0 0 0-7 7c0 5.2 7 13 7 13s7-7.8 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z"/></svg></span><span><small>Visit us</small><strong>20 HaMagshimim St., Petah Tikva</strong></span></a></li></ul></div>'
            f'<div class="ct-card" id="contact-form"><span class="pband-en">START A PROJECT</span><h2>Let\'s talk about your project</h2><p class="lead-subtitle">Share a few details and we\'ll get back to you with a suggested format, timeline and team.</p>'
            f'{en_lead_fields("contact_page", True, 4)}<div class="lead2-done" hidden><span class="lead2-check" aria-hidden="true">✓</span><h3>Thank you!</h3><p>The B.Y team will be in touch shortly.</p></div></div></div></section>'
            '<section class="ct-steps"><div class="wrap"><span class="pband-en">WHAT HAPPENS NEXT</span><h2>What happens after you reach out</h2><ol>'
            '<li><span>01</span><h3>An intro call</h3><p>We learn about the goal, audience, date and budget, and what is already in place.</p></li>'
            '<li><span>02</span><h3>Concept & proposal</h3><p>We present a creative direction, a format and a detailed quote.</p></li>'
            '<li><span>03</span><h3>Full production</h3><p>A project manager accompanies you from planning to the very last moment on site.</p></li></ol></div></section>'
            f'<section class="ct-map" aria-label="Map"><iframe title="Map: B.Y Group, 20 HaMagshimim St., Petah Tikva" src="https://www.google.com/maps?q={maps_q}&amp;output=embed&amp;hl=en" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>'
            '<div class="wrap ct-map-in"><div class="ct-map-card"><h2>Our offices</h2><address>20 HaMagshimim St., Petah Tikva, Israel<br>P.O.B. 7631, 4934829</address>'
            f'<div class="actions"><a class="button" href="https://waze.com/ul?q={maps_q}&amp;navigate=yes" rel="noopener" target="_blank">Navigate with Waze</a><a class="hero-anchor" href="https://www.google.com/maps/search/?api=1&amp;query={maps_q}" rel="noopener" target="_blank">Google Maps</a></div></div></div></section>')
    shell(path, 'Contact us', 'Contact B.Y Group for a quote on an event, conference, exhibition booth or video production.', body,
          [crumb_schema, {'@type': 'ContactPage', 'url': canonical(path), 'name': 'Contact | B.Y Group', 'mainEntity': {'@id': BASE + '/#organization'}}], lang='en', seo_title='Contact Us | B.Y Group Productions')

    # Home
    path = EN_HOME
    stats = [('EXPERIENCE', '30', 'Years of experience', 'Producing for companies and organizations', 'count'),
             ('PROJECTS', 'Thousands', 'Projects produced', 'Events, conferences, booths and content', ''),
             ('DEPARTMENTS', '3', 'Departments', 'Event production, content and exhibitions', 'count'),
             ('WORLDWIDE', 'Global', 'Israel & abroad', 'Events, conferences and booths worldwide', '')]
    stat_html = ''.join(f'<li><span class="kpi-en">{en}</span><strong class="kpi-num"><span class="stat-num"' + (f' data-count="{a}"' if c else '') + f'>{e(a)}</span></strong><span class="kpi-title">{e(t)}</span><span class="kpi-sub">{e(sub)}</span></li>' for en, a, t, sub, c in stats)
    hero = (f'<section class="hero" aria-label="B.Y Productions and Creative"><div class="hero-media"><div class="hero-glow" aria-hidden="true"></div><div class="hero-video" data-video-background="v5xcp3cIclc" aria-hidden="true"></div></div>'
            '<div class="wrap hero-content"><h1>B.Y Productions <span>&amp; Creative</span></h1><p class="hero-tagline">A production company that is a true partner</p>'
            f'<div class="actions">{en_contact_link("Let\'s talk", "hero", "button")}<a class="hero-anchor" href="#productions">Explore our work</a></div></div><span class="scroll-cue" aria-hidden="true"></span></section>'
            f'<section class="stats kpi" aria-label="B.Y Group in numbers"><ul class="wrap">{stat_html}</ul></section>')
    def band(anchor, eyebrow, title, paras, parent, tone, cols):
        cards = ''.join(f'<a class="pc" href="{href(u)}"><span class="pc-media">' + (f'<img src="{href(en_cover(u))}" alt="{href(t)}" loading="lazy" decoding="async">' if en_cover(u) else '') + f'</span><span class="pc-body"><h3>{e(t)}</h3><span class="pc-arrow" aria-hidden="true">→</span></span></a>' for t, u in next(g[2] for g in EN_GROUPS if g[1] == parent))
        text = ''.join(f'<p>{e(x)}</p>' for x in paras)
        return (f'<section class="pband {tone}" id="{anchor}" aria-labelledby="{anchor}-t"><div class="wrap"><header class="pband-head"><div><span class="pband-en">{eyebrow}</span><h2 id="{anchor}-t">{e(title)}</h2></div>'
                f'<div class="pband-side">{text}{link("All " + title.lower(), parent, "textlink")}</div></header><div class="pgrid cols-{cols}">{cards}</div></div></section>')
    bands = (band('productions', 'PRODUCTIONS', 'Productions', ['Producing a corporate event requires precise planning, meticulous organization and the ability to coordinate many elements at once. When we receive a brief, we bring in our top creative minds to craft an experience like no other.', 'We reflect the company\'s values through thoughtful design and branding, make employees feel like stars for a day, and deliver a colorful, unforgettable experience.'], '/en/project_type/productions/', 'light', 3)
             + band('content', 'CONTENT', 'Video, content & creative', ['Our creative team tells your story in the most original and impactful way, across all types of projects.', 'Promotional videos, animation, recruitment films and event content: concept development, scripting, filming and in-house post-production, with the best crews in the industry.'], '/en/project_type/video-content-creative/', 'dark', 3)
             + band('exhibitions', 'EXHIBITIONS', 'Exhibitions & visitor centers', ['A custom exhibition booth is your opportunity to showcase your brand to a wide audience of potential clients.', 'Our creative team and logistics crew turn 3D sketches into fully customized LED booths, constructed booths or vibrant lightbox displays that bring your brand to life.'], '/en/project_type/exhibitions-visitors-centers/', 'light', 2))
    about = ('<section class="home-about"><div class="wrap"><div><span class="pband-en">Pleasure to meet you, we are B.Y Productions</span><h2>Every brand has<br>a story to tell</h2>'
             '<p>That is why each event we produce is different from the last, stands on its own and redefines our creativity and capabilities. We love taking on any challenge, turning dreams into reality and making the impossible possible.</p>'
             '<p>We offer a complete package of services tailored precisely to your needs. So be yourselves, come with an open mind, and leave the rest to us.</p>'
             f'{link("More about B.Y", EN_ABOUT, "textlink")}</div><figure class="hab-media">{image("https://www.by-p.com/wp-content/uploads/2025/09/תמונת-רקע-scaled.jpg", "B.Y Group – events and content production")}<figcaption class="hab-chip"><span>Since 1998</span><b>30 years of experience</b></figcaption></figure></div></section>')
    media = json.loads(Path('homepage-media.json').read_text())
    half = (len(media['logos']) + 1) // 2
    def logo_row(items, hidden=False):
        return ''.join(f'<li class="lg"{" aria-hidden=\"true\"" if hidden else ""}>{image(i["file"] or i["src"], "" if hidden else (i["alt"] or "Client logo"))}</li>' for i in items)
    marquee = ''.join(f'<div class="mq{" mq-rev" if i else ""}"><ul class="mq-track">{logo_row(r)}{logo_row(r, True)}</ul></div>' for i, r in enumerate([media['logos'][:half], media['logos'][half:]]))
    clients = f'<section class="clients-band" aria-labelledby="clients-t"><div class="wrap clients-head"><span class="pband-en">OUR CLIENTS</span><h2 id="clients-t">Among our clients</h2><p>Companies, brands and organizations that chose B.Y for productions, content and exhibitions.</p></div><div class="mq-wrap">{marquee}</div></section>'
    qa = [('What does B.Y Group do?', 'B.Y Group (B.Y Productions and Content) produces corporate events and conferences, designs and builds exhibition booths and commercial spaces, and creates video and creative content. The company was founded in 1998 and is based in Petah Tikva, Israel.'),
          ('What does producing a corporate event include?', 'Concept, venue, program, content, stage and technical production, branding, hospitality and on-site management – from the brief to the last moment of the event.'),
          ('How does designing an exhibition booth work?', 'We start with the exhibition, the floor plan and your goals, develop 3D renderings, then produce, transport and build the booth – in Israel and abroad – with our own logistics team.'),
          ('What does the content and video studio produce?', 'Corporate and product videos, AI videos, animation and 3D, commercials and clips, stage content and multimedia installations for events.'),
          ('Do you produce events abroad?', 'Yes. We produce company retreats, incentive trips, conferences and exhibition booths in Israel and abroad.')]
    faq_html = ''.join(f'<details class="faq-item"{" open" if i == 0 else ""}><summary>{e(q)}</summary><div><p>{e(a)}</p></div></details>' for i, (q, a) in enumerate(qa))
    facts = (f'<section class="section wrap home-faq" aria-labelledby="faq-t"><div class="faq-grid"><div class="faq-head"><span class="pband-en">FAQ</span><h2 id="faq-t">Questions & answers</h2>'
             f'<p>Didn\'t find an answer? {en_contact_link("Talk to us", "home_faq", "textlink")}</p></div><div class="faq-list">{faq_html}</div></div></section>')
    faq_data = {'@type': 'FAQPage', '@id': canonical(path) + '#faq', 'inLanguage': 'en', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in qa]}
    shell(path, 'Event Production and Creative Services', 'B.Y Group is an Israeli production company since 1998: corporate events and conferences, exhibition booths and commercial spaces, video and creative content, in Israel and abroad.',
          hero + bands + about + clients + facts, [faq_data], lang='en', seo_title='Event Production and Creative Services Company | B.Y Group Productions',
          preload='<link rel="preconnect" href="https://www.youtube.com"><link rel="preconnect" href="https://i.ytimg.com">')

def write_team_pages():
    for t in TEAM_PAGES:
        path = ABOUT + t['slug'] + '/'
        cr, sc = breadcrumbs([('אודות', ABOUT), (t['title'], path)])
        bio = ''.join(f'<p>{e(x)}</p>' for x in t['bio'])
        skills = ''.join(f'<li><span class="sk-n">{i+1:02d}</span><span>{e(x)}</span></li>' for i, x in enumerate(t['skills']))
        press = ''.join(f'<a class="tp-press" href="{href(m["url"])}"><span class="tp-press-img"><img src="{href(m["image"])}" alt="{href(m["alt"])}" loading="lazy" decoding="async"></span><span class="tp-press-src">{e(m["source"])}</span><h3>{e(m["title"])}</h3><span class="tp-press-go" aria-hidden="true">לכתבה ←</span></a>' for m in t['press'])
        top = (f'<header class="tp-hero"><img class="tp-hero-bg" src="{href(t["hero"])}" alt="" fetchpriority="high" decoding="async"><div class="wrap tp-hero-in">{cr}'
               f'<div class="tp-hero-grid"><div class="tp-portrait">{image(t["portrait"], t["name"], False) if t["portrait"].startswith("/") else f"""<img src="{href(t['portrait'])}" alt="{href(t['name'])}">"""}</div>'
               f'<div class="tp-id"><span class="pband-en" lang="en" dir="ltr">B.Y GROUP TEAM</span><h1>{e(t["name"])}</h1><p class="tp-role">{e(t["role"])}</p><p class="tp-lead">{e(t["lead"])}</p>'
               f'<div class="actions">{contact_link("דברו עם " + t["name"].split()[0], "team_page", "button")}<a class="hero-anchor" href="{ABOUT}#by-team">לכל הצוות</a></div></div></div></div></header>')
        body = (f'<section class="wrap tp-body"><div class="tp-bio"><h2>על {e(t["name"].split()[0])}</h2>{bio}</div>'
                f'<aside class="tp-skills"><h2>תחומי מומחיות</h2><ol>{skills}</ol></aside></section>')
        if press:
            body += f'<section class="tp-press-band"><div class="wrap"><h2>אזכורים בתקשורת</h2><div class="tp-press-grid">{press}</div></div></section>'
        person = {'@type': 'Person', '@id': canonical(path) + '#person', 'name': t['name'].replace("'", "׳") if False else t['name'], 'jobTitle': t['role'], 'description': t['lead'],
                  'image': t['portrait'] if t['portrait'].startswith('http') else BASE + t['portrait'], 'url': canonical(path),
                  'worksFor': {'@id': BASE + '/#organization'}, 'knowsAbout': t['skills']}
        if t['press']:
            person['subjectOf'] = [{'@type': 'NewsArticle', 'headline': m['title'], 'url': m['url'], 'publisher': {'@type': 'Organization', 'name': m['source']}} for m in t['press']]
        page = {'@type': 'ProfilePage', '@id': canonical(path) + '#webpage', 'url': canonical(path), 'name': t['seo_title'], 'inLanguage': 'he', 'mainEntity': {'@id': canonical(path) + '#person'}, 'isPartOf': {'@id': BASE + '/#website'}}
        shell(path, t['title'], t['desc'], top + body, [sc, person, page], seo_title=t['seo_title'], social_image=t['hero'])


def write_about_contact():
    cr,sc=breadcrumbs([('אודות',ABOUT)])
    history = [
        ('1998','ההתחלה','אמיר בלכר הקים את B.Y Group כחברת הפקות אירועים.'),
        ('2004','קריאייטיב ווידאו','זוהר רבינוביץ׳ הצטרף לחברה. הסטודיו שהוקם פיתח תוכן לאירועים והתרחב לסרטי תדמית, סרטוני מוצר ופרסומות.'),
        ('2015','ביתנים ותערוכות','מחלקת הביתנים החלה לתכנן ולהקים ביתנים קונספטואליים בארץ ובחו״ל, בין השאר לחברות פארמה והייטק.'),
    ]
    milestones=''.join(f'<li><time datetime="{year}">{year}</time><h3>{e(title)}</h3><p>{e(detail)}</p></li>' for year,title,detail in history)
    team_pages = {'זוהר רבינוביץ\'': '/אודות/zohar-rabinovich/', 'גלעד זילברמן': '/אודות/gilad-zilberman/'}
    def member(person):
        fig = f'<figure>{image(person["image"],person["name"])}<figcaption><strong>{e(person["name"])}</strong><span>{e(person["role"])}</span>' + ('<em class="team-more">לעמוד האישי ←</em>' if person['name'] in team_pages else '') + '</figcaption></figure>'
        page = team_pages.get(person['name'])
        return f'<li><a class="team-link" href="{href(site_url(page))}">{fig}</a></li>' if page else f'<li>{fig}</li>'
    team = ''.join(member(person) for person in SITE_MEDIA["team"])
    press = ''.join(f'<li><a class="press-row" href="{href(item["url"])}"><span class="press-num" aria-hidden="true">{i+1:02d}</span><span class="press-src">{e(item["source"])}</span><h3>{e(item["title"])}</h3><span class="press-go" aria-hidden="true">←</span></a></li>' for i,item in enumerate(SITE_MEDIA['press']))
    hero_bg='https://www.by-p.com/wp-content/uploads/2024/01/Tomer-Foltyn-2022_11_29-Mobileye-IPO-0825-scaled.jpg'
    top=f'''<header class="about-hero"><img class="about-hero-bg" src="{href(hero_bg)}" alt="אירוע ההנפקה של Mobileye בהפקת BY" fetchpriority="high" decoding="async"><div class="wrap about-hero-in">{cr}<span class="about-kicker" lang="en" dir="ltr">GET TO KNOW US BETTER</span><h1>נעים להכיר, אנחנו B.Y</h1><p class="deck">חברת הפקות, תוכן וביתנים. מאז 1998 אנחנו מלווים חברות וארגונים, מגיבוש הרעיון ועד לביצוע.</p><div class="actions"><a class="button" href="#by-team">הכירו את הצוות</a><a class="hero-anchor" href="#contact">דברו איתנו</a></div></div></header>'''
    story_text = (
        '<p class="ab-lead">חברת B.Y Group הפקות ותוכן הוקמה בשנת 1998 על ידי מנכ"ל החברה אמיר בלכר, ושימשה בעיקר כחברת הפקות אירועים.</p>'
        f'<p>בשנת 2004 הצטרף לחברה {link("זוהר רבינוביץ׳", "/אודות/zohar-rabinovich/")} סמנכ"ל התוכן והקריאייטיב. הקמת הסטודיו הובילה לשינוי תדמיתי של החברה ואפשרה לנו לתת מענה מקיף ללקוחותינו על ידי פתרונות וידאו וקריאייטיב לאירועים. לימים הפכה מחלקת הסטודיו והקריאייטיב למחלקה בפני עצמה המעניקה גם שירותי וידיאו בלבד כמו סרטי תדמית, סרטי מוצר, פרסומות ועוד.</p>'
        '<p>החברה המשיכה לצמוח ובשנת 2015 הוקמה מחלקת הביתנים והתערוכות שהובילה שינוי משמעותי ללקוחותינו חברות הפארמה וההייטק, ע"י מתן מענה ופתרונות באמצעות בניית ביתנים קונספטואליים לתערוכות בארץ ובחו"ל.</p>')
    story = (f'<section class="ab-story" aria-labelledby="story-t"><div class="wrap ab-story-grid"><div class="ab-story-text"><span class="pband-en" lang="en" dir="ltr">OUR STORY</span>'
             f'<h2 id="story-t">הסיפור של BY</h2>{story_text}</div><ol class="milestone-list ab-timeline">{milestones}</ol></div></section>'
             '<section class="ab-motto" aria-label="המוטו שלנו"><div class="wrap"><span class="pband-en" lang="en" dir="ltr">OUR MOTTO</span>'
             '<blockquote><p class="ab-motto-big">המוטו שלנו ב-B.Y Group הפקות הוא שאין חלום שאי אפשר להגשים, אין רעיון שאינו ניתן לפיצוח, אין פרויקט שגדול עלינו, ואין אתגר שאנחנו לא יכולים לעמוד בו.</p>'
             '<p>אנחנו לא מפחדים מעבודה קשה, אנחנו תמיד עם הפנים קדימה, מתפתחים ומתאימים את עצמנו לרוח התקופה ולרצון והחזון של הלקוחות שלנו. אנו באים תמיד בראש פתוח ועם רצון ללמוד, ויודעים להתאים ולהמציא את עצמנו בכל יום מחדש.</p></blockquote></div></section>')
    people=(f'<section class="team-band team-v2" id="by-team" aria-labelledby="team-t"><div class="wrap">'
            f'<header class="team-head"><div><span class="pband-en" lang="en" dir="ltr">OUR TEAM</span><h2 id="team-t">הצוות שלנו</h2></div>'
            f'<p>אנשי מקצוע בהפקה, קריאייטיב, עיצוב, וידאו ותפעול, שמלווים כל פרויקט מהרעיון הראשון ועד הביצוע בשטח.</p></header>'
            f'<ul class="team-grid">{team}</ul></div></section>')
    publications=f'<section class="press-band" aria-labelledby="press-t"><div class="wrap"><header class="press-head"><span class="pband-en" lang="en" dir="ltr">IN THE PRESS</span><h2 id="press-t">B.Y בתקשורת</h2></header><ol class="press-list">{press}</ol></div></section>'
    page={'@type':'AboutPage','url':canonical(ABOUT),'mainEntity':{'@id':BASE+'/#organization'}}
    shell(ABOUT,'אודות החברה','B.Y Group היא חברת הפקות, תוכן וביתנים שנוסדה ב-1998, עם צוותי קריאייטיב, וידאו והפקה.',top+story+people+publications+close(),[sc,page])
    cr,sc=breadcrumbs([('יצירת קשר',CONTACT)])
    rv=json.loads(Path('reviews.json').read_text())
    gmark='''<svg viewBox="0 0 48 48" width="22" height="22" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/><path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/><path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/><path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/></svg>'''
    maps_q=quote('המגשימים 20, פתח תקווה')
    body=(f'<section class="ct-hero"><img class="ct-bg" src="https://www.by-p.com/wp-content/uploads/2024/01/Tomer-Foltyn-2022_11_29-Mobileye-IPO-0825-scaled.jpg" alt="" fetchpriority="high" decoding="async">'
          f'<div class="wrap ct-grid"><div class="ct-info">{cr}<span class="pband-en" lang="en" dir="ltr">CONTACT US</span><h1>דברו איתנו</h1>'
          f'<p class="ct-deck">ספרו לנו על האירוע, הכנס, הביתן או הסרטון שאתם מתכננים.</p>'
          f'<ul class="ct-ways">'
          f'<li><a href="tel:{TEL}" class="mobile-phone" data-channel="phone" data-placement="contact_page"><span class="ct-ic" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.57a1 1 0 0 1-.25 1z"/></svg></span><span><small>חייגו אלינו</small><strong dir="ltr">{PHONE_LABEL}</strong></span></a></li>'
          f'<li><a href="https://wa.me/972524545414" class="whatsapp" data-channel="whatsapp" data-placement="contact_page"><span class="ct-ic wa" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.3 14.1c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.3-.7a11.4 11.4 0 0 1-4.4-3.9c-.3-.4-1.1-1.5-1.1-2.8s.7-2 .9-2.3c.3-.3.6-.3.8-.3h.6c.2 0 .4 0 .6.5l.9 2.1c.1.2.1.4 0 .6l-.4.6-.4.4c-.1.2-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.3 2.4 1.5.3.1.5.1.7-.1l1-1.2c.2-.3.4-.2.7-.1l2 1c.3.1.5.2.5.3.1.2.1.8-.1 1.4z"/></svg></span><span><small>כתבו לנו</small><strong>וואטסאפ</strong></span></a></li>'
          f'<li><a href="https://www.google.com/maps/search/?api=1&amp;query={maps_q}" rel="noopener" target="_blank"><span class="ct-ic" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M12 2a7 7 0 0 0-7 7c0 5.2 7 13 7 13s7-7.8 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z"/></svg></span><span><small>בקרו אותנו</small><strong>המגשימים 20, פתח תקווה</strong></span></a></li></ul>'
          f'<a class="ct-rating" href="{href(rv["url"])}" rel="noopener" target="_blank">{gmark}<span><strong>{rv["rating"]}</strong><span class="ct-stars" aria-hidden="true">★★★★★</span></span><small>{rv["count"]} ביקורות בגוגל</small></a></div>'
          f'<div class="ct-card" id="contact-form"><span class="pband-en" lang="en" dir="ltr">START A PROJECT</span><h2>בואו נדבר על הפרויקט</h2><p class="lead-subtitle">ממלאים כמה פרטים, ואנחנו חוזרים אליכם עם הצעה לפורמט, לוחות זמנים ולצוות.</p>'
          f'{contact_page_form()}'
          f'<div class="lead2-done" hidden><span class="lead2-check" aria-hidden="true">✓</span><h3>הפרטים התקבלו</h3><p>תודה! צוות B.Y יחזור אליכם בהקדם.</p></div></div></div></section>'
          f'<section class="ct-steps"><div class="wrap"><span class="pband-en" lang="en" dir="ltr">WHAT HAPPENS NEXT</span><h2>מה קורה אחרי שפונים</h2><ol>'
          f'<li><span>01</span><h3>שיחת היכרות</h3><p>מבינים את המטרה, הקהל, המועד והתקציב, ומה כבר סגור.</p></li>'
          f'<li><span>02</span><h3>קונספט והצעה</h3><p>מציגים כיוון קריאייטיבי, פורמט והצעת מחיר מפורטת.</p></li>'
          f'<li><span>03</span><h3>הפקה מלאה</h3><p>מנהל פרויקט מלווה אתכם מהתכנון ועד הרגע האחרון בשטח.</p></li></ol></div></section>'
          f'<section class="ct-map" aria-label="מפת הגעה"><iframe title="מפה: B.Y Group, המגשימים 20 פתח תקווה" src="https://www.google.com/maps?q={maps_q}&amp;output=embed&amp;hl=he" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>'
          f'<div class="wrap ct-map-in"><div class="ct-map-card"><h2>המשרדים שלנו</h2><address>המגשימים 20, פתח תקווה<br>ת.ד. 7631, מיקוד 4934829</address>'
          f'<div class="actions"><a class="button" href="https://waze.com/ul?q={maps_q}&amp;navigate=yes" rel="noopener" target="_blank">ניווט ב-Waze</a><a class="hero-anchor" href="https://www.google.com/maps/search/?api=1&amp;query={maps_q}" rel="noopener" target="_blank">Google Maps</a></div></div></div></section>')
    page={'@type':'ContactPage','url':canonical(CONTACT),'name':'יצירת קשר | B.Y Group','mainEntity':{'@id':BASE+'/#organization'},'about':{'@id':BASE+'/#organization'}}
    shell(CONTACT,'יצירת קשר','לקבלת הצעת מחיר להפקת אירוע, כנס, ביתן או סרטון, פנו לצוות B.Y Group.',body,[sc,page])


def taxonomy_tiles(projects, tag=None, searchable=False):
    parts=[]
    for project in projects:
        path = project['path']
        url = path if path in LOCAL else BASE+quote(path,safe='/')
        pic = project.get('image','') or PROJECT_DATA.get(path,{}).get('thumb','')
        pick = path.removeprefix('/projects/').strip('/')
        if pick in PROJECTS:
            pic = '/assets/'+pick+'.webp'
        picture = f'<span class="photo">{image(pic,"")}</span>' if pic else ''
        searchable_attr=' data-topic="project"' if searchable else ''
        go = 'View project →' if path.startswith('/en/') else 'לפרויקט ←'
        parts.append(f'<a class="tile" href="{href(url)}"{searchable_attr}>{picture}<div class="tile-copy"><h3><bdi>{e(pretty(project["title"]))}</bdi></h3><span class="tile-go" aria-hidden="true">{go}</span></div></a>')
    return '<div class="cards bloggrid taxonomy-cards">'+''.join(parts)+'</div>'


def write_taxonomies():
    service_urls = {service_path(k) for k in SERVICES}
    positions = {}
    for name,parent,children in GROUPS:
        positions[parent] = (parent,children)
        for _,slug in children:
            positions[slug] = (parent,children)

    for path, cat in CATEGORIES.items():
        if path in service_urls:
            continue
        slug, name, lang = cat['slug'], pretty(cat['name']),cat['lang']
        label = category_title(slug) if lang == 'he' else name
        original = cat['description']
        desc = pretty(cat['seo_description'] or plain(original)[:155].rsplit(' ',1)[0] or f'פרויקטים של B.Y Group בתחום {label}.')
        if original:
            intro = sanitize(original,path)
        else:
            intro = '<p>דוגמאות לביתן המבוסס על מערכת מודולרית, שאפשר להתאים לשטח, למיתוג ולצרכי התצוגה בכל תערוכה.</p>'
        parent, relatives=positions.get(slug,(slug,[]))
        rows=crumb_parent(path)   # first-level, except booth sub-categories (under their main category)
        crumb, schema = breadcrumbs([*rows,(label,path)])
        items=cat['projects']
        summary=plain(original).split('. ')[0].strip() if original else ''
        if len(summary)>180:
            summary=summary[:180].rsplit(' ',1)[0]+'.'
        elif summary and summary[-1] not in '.!?':
            summary+='.'
        picture=CATEGORY_COVER.get(path) or cat['og_image'] or next((x['image'] for x in items if x['image']),'')
        banner=image(picture,label,False,'banner') if picture else ''
        if lang=='he':
            contact=contact_link("לתכנון פרויקט","category","button")
            guide=f'<h2>מה כדאי להכין לפני שפונים?</h2><p>{e(CATEGORY_GUIDE[slug])}</p>' if slug in CATEGORY_GUIDE else ''
            project_title=projects_heading(path)
            related_links = [(category_title(parent),category_path(parent))] if parent!=slug else []
            related_links += [(related,category_path(key)) for related,key in relatives if key!=slug]
            if group_parent(path):
                related_links = other_departments(path)
            related = related_areas(related_links)
            end=close()
        else:
            contact=en_contact_link('Plan your project','category','button')
            guide, related, end = '', '', ''
            project_title='Selected projects'
        if lang=='he':
            crumb, schema = breadcrumbs([*rows,(label,path)])
        else:
            en_parent=next(((g_label,g_parent) for g_label,g_parent,g_children in EN_GROUPS if any(u==path for _,u in g_children)),None)
            crumb, schema = breadcrumbs([(en_label(path) if path in [u for g in EN_GROUPS for _,u in g[2]]+[g[1] for g in EN_GROUPS] else label,path)],'en')
        data,lead,original_body,faq=original_category(path)
        group_service={'/project_type/ביתנים-וחללים-מסחריים/':'spaces','/project_type/הפקות/':'events'}.get(path) if lang=='he' else None
        guides_html=''
        if group_service:
            if not faq:
                faq=[{'question':q,'answer':f'<p>{e(a)}</p>'} for q,a in SERVICES[group_service][5]]
            topic_key={'spaces':'spaces','events':'events'}[group_service]
            picks=[k for k in SERVICES[group_service][-1] if k in POSTS]
            picks+=[k for k,pp in POSTS.items() if pp['topic']==topic_key and k not in picks and pp['lang']=='he']
            if picks:
                guides_html=section('מדריכים לתכנון',guide_tiles(picks[:3]),link('לבלוג',BLOG,'textlink'),anchor='category-guides')
        top=portfolio_header(crumb,data.get('title') or label,summary,banner,contact,"service-header",summary_html=lead)
        projects=category_gallery(path,project_title,lang=lang)
        detail_text=original_body if data else intro+guide
        if path in SUBCAT_CARDS:
            detail_text=''
        details=section('על השירות' if lang=='he' else 'About the service',service_story(detail_text,lang),anchor='category-details') if detail_text else ''
        body=top+category_navigation(bool(projects),bool(guides_html),lang=lang,has_details=bool(details),has_faq=bool(faq))+(subcategory_strip(path) if lang=='he' and path not in SUBCATS_AFTER else '')+projects+(subcategory_strip(path) if lang=='he' and path in SUBCATS_AFTER else '')+details+category_faq(faq,path,lang)+guides_html
        service={'@type':'Service','@id':canonical(path)+'#service','name':name,'serviceType':label,'description':desc,'url':canonical(path),'provider':{'@id':BASE+'/#organization'},'areaServed':ORGANIZATION['areaServed']}
        shell(path,label,desc,body+related+end,[schema,service,faq_schema(faq,path)],lang=lang,seo_title=cat['seo_title'],index=(cat['live_index'] or lang=='en'),social_image=picture)


def write_english_blog():
    english = ''.join(f'<a class="articlelink" href="{href(p["path"])}">{e(p["title"])}</a>' for p in POSTS.values() if p['lang']=='en')
    crumb_schema={'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':BASE+'/en/'},{'@type':'ListItem','position':2,'name':'Blog','item':canonical(EN_BLOG)}]}
    shell(EN_BLOG,'Blog','Articles by B.Y Group about corporate events and employee experience.',f'<header class="inner wrap"><h1>B.Y Group blog</h1></header><div class="section wrap articles">{english}</div>',[crumb_schema],lang='en',index=False)


def write_project_redirects():
    for old,target in PROJECT_REDIRECTS.items():
        f=path_file(old)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f'''<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><meta name="robots" content="{PREVIEW_ROBOTS if PREVIEW else 'noindex,follow'}">
<meta http-equiv="refresh" content="0; url={href(target)}"><link rel="canonical" href="{canonical(target)}">
<title>ביתנים ותערוכות | B.Y Group</title></head><body><h1>ביתנים ותערוכות</h1>{link('מעבר לעמוד הקטגוריה',target)}</body></html>''')


def write_llms():
    """llms.txt: a plain map of the site for AI assistants and answer engines."""
    rows=['# B.Y Group (B.Y הפקות ותוכן)','',
          '> '+ORGANIZATION['description'],'',
          f'- Website: {BASE}/','- Phone: '+PHONE_LABEL+' ('+TEL+')','- Address: המגשימים 20, פתח תקווה, ישראל (ת.ד. 7631, 4934829)',
          '- Founded: 1998','- Areas served: Israel and abroad','- Languages: Hebrew, English','',
          '## Services']
    for key,(label,_,title,desc,intro,*rest) in SERVICES.items():
        rows.append(f'- [{title}]({canonical(service_path(key))}): {intro}')
    rows+=['','## Service categories']
    for label,slug,children in GROUPS:
        rows.append(f'- [{label}]({canonical(category_path(slug))})')
        rows+= [f'  - [{c}]({canonical(category_path(k))})' for c,k in children]
    rows+=['','## Selected projects']
    for k in FEATURED:
        name,tag,intro,*_=PROJECTS[k]
        rows.append(f'- [{name}]({canonical(project_path(k))}): {tag}. {intro}')
    rows+=['','## Guides']
    for k in GUIDES:
        if k in POSTS:
            post=POSTS[k]; rows.append(f'- [{post["title"]}]({canonical(post["path"])})')
    rows+=['','## Company',f'- [About B.Y Group]({canonical(ABOUT)})',f'- [Blog]({canonical(BLOG)})',f'- [Contact]({canonical(CONTACT)})','']
    (DIST/'llms.txt').write_text('\n'.join(rows))


def write_crawl_files():
    bots=['OAI-SearchBot','ChatGPT-User','GPTBot','ClaudeBot','Claude-SearchBot','Claude-User','PerplexityBot','Perplexity-User','Google-Extended','Applebot-Extended','Bingbot','CCBot']
    if PREVIEW:
        # Block every crawler, named search and AI bots included, and publish no llms.txt
        robots = 'User-agent: *\nDisallow: /\n\n' + ''.join(f'User-agent: {b}\nDisallow: /\n\n' for b in bots + ['Googlebot', 'Bytespider', 'Amazonbot', 'meta-externalagent', 'cohere-ai', 'Diffbot'])
        if (DIST/'llms.txt').exists():
            (DIST/'llms.txt').unlink()
    else:
        robots = 'User-agent: *\nAllow: /\n\n' + ''.join(f'User-agent: {b}\nAllow: /\n\n' for b in bots)
        write_llms()
    sitemap = DIST/'sitemap.xml'
    if not PREVIEW:
        robots += '\nSitemap: '+BASE+'/sitemap.xml\n'
        xml = etree.Element('urlset',nsmap={None:'http://www.sitemaps.org/schemas/sitemap/0.9'})
        for path in sorted(INDEXABLE):
            item = etree.SubElement(xml,'url')
            etree.SubElement(item,'loc').text = canonical(path)
            article = next((p for p in POSTS.values() if p['path']==path),None)
            if article:
                etree.SubElement(item,'lastmod').text = article['modified'][:10]
            elif path in PROJECT_DATA and PROJECT_DATA[path]['updated']:
                etree.SubElement(item,'lastmod').text = PROJECT_DATA[path]['updated']
        sitemap.write_bytes(etree.tostring(xml,encoding='UTF-8',xml_declaration=True,pretty_print=True))
    elif sitemap.exists():
        sitemap.unlink()
    (DIST/'robots.txt').write_text(robots)


write_home()
write_services()
write_projects()
write_project_redirects()
write_blog()
write_about_contact()
write_team_pages()
write_footer_pages()
write_english_pages()
write_taxonomies()
write_english_blog()
write_crawl_files()
(DIST/'404.html').write_text('<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta name="robots" content="noindex, nofollow"><title>העמוד לא נמצא | B.Y Group</title><link rel="stylesheet" href="/assets/site.css"><main class="wrap inner"><h1>העמוד לא נמצא</h1><p class="deck">אפשר להמשיך לעמוד הבית או לעיין בבלוג.</p><a href="/" class="button">לעמוד הבית</a> <a href="/category/בלוג/" class="button plain">לבלוג</a></main></html>')
print(f'{len(PAGES)} pages, including {len(POSTS)} posts.')
