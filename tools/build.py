# -*- coding: utf-8 -*-
"""
서울더원마취통증의학과의원 홈페이지 일괄 갱신 스크립트

  python3 tools/build.py

입력
  tools/site-info.json   병원 기본 정보(주소·전화·진료시간·예약·블로그·원장)
  tools/conditions.json  질환별 페이지 내용 (원장 감수 시트 반영 대상)

출력 (매번 다시 만듦)
  - 모든 페이지 푸터, 병원 구조화 데이터(schema), js/site.js 연락처 설정값
  - conditions/*.html (질환별 페이지 + 목록 페이지, 메뉴에는 노출 안 됨)
  - sitemap.xml, llms.txt, llms-full.txt

진료시간·오시는 길 페이지 본문, 각 페이지 meta 설명의 시간/주소, 지도 표시 문구까지 모두
site-info.json 한 곳에서 생성됩니다. (HTML 안의 <!--@site:이름--> 표시 구간은 직접 고치지 마세요.)
"""
import html, json, os, re, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
E = html.escape
info = json.load(open('tools/site-info.json', encoding='utf-8'))
PAGES = json.load(open('tools/conditions.json', encoding='utf-8'))
BASE = info['domain']
NAME = info['name']
PHONE = info['phone']
H = info['hours']
A = info['address']
DOC = info['doctor']
# 주소·시간 파생 문구 (모든 곳에서 이 값만 사용)
A['line1'] = A['road']
A['place'] = f"{A['building']} {A['unit']}"
A['line2'] = f"{A['place']} ({A['dong']})"
A['full'] = f"{A['line1']} {A['line2']}"
A['street'] = A['line1'].split(A['locality'] + ' ', 1)[-1] + ' ' + A['line2']
A['floor'] = A['unit'].split()[0]
H['lunch'] = f"{H['lunch_start']} – {H['lunch_end']}"
H['closed'] = f"{H['closed_days']} 휴진"
H['note_mark'] = '※ ' + H['note']
CLOSE_HOUR = int(H['weekday_close'][:2])
_TOK = {'{OPEN}': H['weekday_open'], '{CLOSE}': H['weekday_close'], '{CLOSE12}': str(CLOSE_HOUR - 12 if CLOSE_HOUR > 12 else CLOSE_HOUR), '{PHONE}': PHONE}


def _fill(x):
    if isinstance(x, str):
        for k, v in _TOK.items():
            x = x.replace(k, v)
        return x
    if isinstance(x, list):
        return [_fill(i) for i in x]
    if isinstance(x, dict):
        return {k: _fill(v) for k, v in x.items()}
    return x


MT = _fill(json.load(open('tools/manual-therapy.json', encoding='utf-8')))


def ko_time(t):
    h, m = map(int, t.split(':'))
    return f"{'오전' if h < 12 else '오후'} {(h - 12 if h > 12 else h):02d}:{m:02d}"
TODAY = datetime.date.today().isoformat()
CARE = {1: 'treatment.html#care-01', 2: 'treatment.html#care-02', 3: 'treatment.html#care-03',
        4: 'treatment.html#care-04', 5: 'treatment.html#care-05', 6: 'manual-therapy'}
MAIN_PAGES = ['index.html', 'about.html', 'treatment.html', 'hours.html', 'location.html', 'fees.html']


OG_RE = re.compile(r'\n?<!--@og-->.*?<!--/@og-->', re.S)
IMG_OF = {f"conditions/{p['slug']}.html": p['img'] for p in PAGES}
IMG_OF['manual-therapy.html'] = MT['img']


def add_og(path, s):
    """링크 공유 미리보기(Open Graph) 태그를 canonical 바로 뒤에 넣음"""
    s = OG_RE.sub('', s)
    t = re.search(r'<title>(.*?)</title>', s, re.S)
    d = re.search(r'<meta name="description" content="([^"]*)"', s)
    c = re.search(r'<link rel="canonical" href="([^"]*)"[^>]*>', s)
    if not (t and c):
        return s
    tags = [('og:type', 'website'), ('og:site_name', NAME), ('og:locale', 'ko_KR'),
            ('og:title', html.unescape(t.group(1).strip())), ('og:description', html.unescape(d.group(1)) if d else ''),
            ('og:url', c.group(1)), ('og:image', BASE + '/' + IMG_OF.get(path, 'images/fac-entrance.jpg'))]
    block = '<!--@og-->' + ''.join(f'\n<meta property="{k}" content="{E(v)}">' for k, v in tags) + \
        '\n<meta name="twitter:card" content="summary_large_image">\n<!--/@og-->'
    return s.replace(c.group(0), c.group(0) + '\n' + block, 1)


def write(path, text):
    if path.endswith('.html'):
        text = add_og(path, text)
    old = open(path, encoding='utf-8').read() if os.path.exists(path) else None
    if old != text:
        open(path, 'w', encoding='utf-8').write(text)
        print('updated', path)


# ---------------------------------------------------------------- footer
BLOG_SVG = ('<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 3C6.9 3 3 6.4 3 10.7c0 2.7 1.7 5.1 4.3 6.5L6 21l3.7-2c.7.1 '
            '1.5.2 2.3.2 5.1 0 9-3.4 9-7.7S17.1 3 12 3z"></path></svg>')
FOOTER = (
    '<footer id="site-footer" class="site-footer"><div class="wrap foot-in">'
    '<div><div class="fname">서울<span style="color:var(--orange-l)">더원</span>마취통증의학과의원</div>'
    f'<p class="faddr">{E(A["line1"])}<br>{E(A["line2"])}<br>대표전화 <a href="tel:{PHONE}">{PHONE}</a></p></div>'
    f'<div><div class="fh">진료시간</div><div class="ft">평일 {H["weekday_open"]} – {H["weekday_close"]}<br>점심 {H["lunch"]}<br><b>{E(H["closed"])}</b></div>'
    f'<div class="ft-note">{E(H["note_mark"])}</div></div>'
    '<div class="foot-btns">'
    f'<a class="o" href="{info["booking"]}" target="_blank" rel="noopener">네이버 예약하기</a>'
    '<a class="g" href="location.html">오시는 길</a>'
    f'<a class="b" href="{info["blog"]}" target="_blank" rel="noopener">{BLOG_SVG}<span>블로그</span></a>'
    '</div></div>'
    f'<div class="foot-copy">Copyright© {NAME}. ALL RIGHT RESERVED</div></footer>')

# ---------------------------------------------------------------- clinic schema
clinic = {
    "@type": ["MedicalClinic", "MedicalBusiness"], "@id": BASE + "/#clinic", "name": NAME,
    "alternateName": info['alternateName'],
    "description": f"경기도 성남시 분당구 판교({A['dong']} {A['building']} {A['floor']})에 위치한 마취통증의학과 의원. 초음파·C-arm 유도 주사치료, 신경성형시술(PEN), 재생주사·수액치료, 체외충격파, 도수치료 등 비수술 통증 치료. 평일 {CLOSE_HOUR}시까지 야간진료.",
    "url": BASE + "/", "telephone": "+82-" + PHONE[1:], "taxID": info['taxID'], "medicalSpecialty": ["Anesthesia", "Musculoskeletal", "Physiotherapy", "Neurologic", "PrimaryCare"],
    "image": BASE + "/images/fac-entrance.jpg", "logo": BASE + "/images/logo.png",
    "address": {"@type": "PostalAddress", "streetAddress": A['street'], "addressLocality": A['locality'],
                "addressRegion": A['region'], "addressCountry": "KR"},
    "geo": {"@type": "GeoCoordinates", "latitude": info['geo']['lat'], "longitude": info['geo']['lng']},
    "hasMap": "https://map.naver.com/p/search/" + NAME,
    "areaServed": ["판교", "판교테크노밸리", "분당구", "성남시"],
    "openingHoursSpecification": [{"@type": "OpeningHoursSpecification",
                                   "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
                                   "opens": H['weekday_open'], "closes": H['weekday_close']}],
    "isAcceptingNewPatients": True,
    "availableService": [
        {"@type": "MedicalTherapy", "name": "관절치료 (SI 치료, 초음파 유도 주사치료)"},
        {"@type": "MedicalTherapy", "name": "척추치료 (CI 치료, C-arm 영상 유도 주사치료)"},
        {"@type": "MedicalProcedure", "name": "신경성형시술 (PEN, 경막외 신경성형술)"},
        {"@type": "MedicalTherapy", "name": "DNA(PDRN) 재생주사"},
        {"@type": "MedicalTherapy", "name": "수액치료 (IV Therapy)"},
        {"@type": "MedicalTherapy", "name": "체외충격파 (ESWT)"},
        {"@type": "MedicalTherapy", "name": "도수치료"}],
    "employee": {"@id": BASE + "/#doctor"},
    "potentialAction": {"@type": "ReserveAction", "target": info['booking']},
    "sameAs": info['sameAs']}
doctor = {
    "@type": "Person", "@id": BASE + "/#doctor", "name": DOC['name'], "jobTitle": DOC['title'],
    "description": "마취통증의학과 전문의, 대한통증학회 통증분과인증의. 서울대학교병원 마취통증의학과 전공의 및 통증센터 전임의 수료.",
    "hasOccupation": {"@type": "Occupation", "name": "마취통증의학과 전문의"},
    "knowsAbout": ["통증의학", "마취통증의학", "초음파 유도 주사치료", "C-arm 유도 주사치료", "경막외 신경성형술"],
    "image": BASE + "/images/doctor.jpg", "url": BASE + "/about#doctor", "worksFor": {"@id": BASE + "/#clinic"},
    "alumniOf": [{"@type": "CollegeOrUniversity", "name": "서울대학교 의과대학"},
                 {"@type": "CollegeOrUniversity", "name": "서울대학교 공과대학"}],
    "memberOf": [{"@type": "Organization", "name": n} for n in ["대한마취통증의학회", "대한통증학회", "대한통증연구학회", "대한척추통증학회"]]}
website = {"@type": "WebSite", "@id": BASE + "/#website", "url": BASE + "/", "name": NAME, "inLanguage": "ko-KR",
           "publisher": {"@id": BASE + "/#clinic"}}
SITE_SCHEMA = ('<script type="application/ld+json" id="site-schema">\n' +
               json.dumps({"@context": "https://schema.org", "@graph": [clinic, doctor, website]}, ensure_ascii=False, indent=2) +
               '\n</script>')
SITE_SCHEMA_RE = re.compile(r'<script type="application/ld\+json"[^>]*>(?:(?!</script>).)*?/#clinic".*?</script>', re.S)
FOOTER_RE = re.compile(r'<footer id="site-footer".*?</footer>', re.S)


def apply_common(s):
    s = FOOTER_RE.sub(lambda m: FOOTER, s, count=1)
    if SITE_SCHEMA_RE.search(s):
        s = SITE_SCHEMA_RE.sub(lambda m: SITE_SCHEMA, s, count=1)
    return s


# ---------------------------------------------------------------- managed regions (본문 속 시간/주소)
def hours_rows():
    return (f'<div class="hours-row"><span class="lb">{E(H["weekday_label"])}</span><div><div class="hr-val"><span class="tm">{ko_time(H["weekday_open"])} – {ko_time(H["weekday_close"])}</span><span class="tag">야간진료</span></div></div></div>\n'
            f'      <div class="hours-row"><span class="lb">점심시간</span><div><span class="tm">{ko_time(H["lunch_start"])} – {ko_time(H["lunch_end"])}</span><div class="nt">{E(H["note"])}</div></div></div>\n'
            f'      <div class="hours-row" style="border-bottom:0"><span class="lb">{E(H["closed_days"].replace("·", " · "))}</span><div><span class="tm">휴진</span></div></div>\n'
            f'      <div style="margin-top:22px;padding:18px 22px;background:var(--paper);border-radius:12px;font-size:13.5px;line-height:1.7;color:var(--gray)">{E(H["reception_note"])}</div>')


COPY_STYLE = ('display:block;width:100%;text-align:left;margin-top:6px;padding:14px 16px;background:var(--paper);border:1px solid var(--line);'
              'border-radius:10px;cursor:pointer;font-family:inherit;font-size:14px;font-weight:600;color:#243352;line-height:1.5;transition:border-color .2s,background .2s')
REGIONS = {
    'phone': PHONE,
    'hours-table': hours_rows(),
    'addr-copy': (f'<button class="copy-line" data-copy="{E(A["full"])}" style="{COPY_STYLE}">\n'
                  f'        {E(A["full"])}\n'
                  '        <span class="cp-state" style="display:block;margin-top:6px;font-size:12px;font-weight:700;color:var(--orange)">📋 클릭하여 주소 복사</span>\n'
                  '      </button>'),
    'building-chip': f'<button class="copy-chip" data-copy="{E(A["building"])}">{E(A["building"])} <span class="cp-ic">⧉</span></button>',
}
META = {
    'hours.html': f"판교 야간진료 통증의학과. 평일 {H['weekday_open']}~{H['weekday_close']} (점심 {H['lunch_start']}~{H['lunch_end']}, {H['note'].replace(' · ', '·')}) / {H['closed']}. {NAME} {PHONE}.",
    'location.html': f"판교 {NAME} 오시는 길: {A['full']}, 판교테크노밸리. 건물 주차장, 버스 정류장 안내. 전화 {PHONE}.",
}
REGION_RE = re.compile(r'(<!--@site:([\w-]+)-->)(.*?)(<!--/@site:\2-->)', re.S)


def apply_regions(f, s):
    s = REGION_RE.sub(lambda m: m.group(1) + REGIONS[m.group(2)] + m.group(4), s)
    s = re.sub(r'href="tel:[^"]*"', f'href="tel:{PHONE}"', s)
    s = re.sub(r"(var PLACE = ')[^']*(';)", lambda m: m.group(1) + A['place'] + m.group(2), s)
    s = re.sub(r"(var LAT = )[\d.]+(, LNG = )[\d.]+", lambda m: f"{m.group(1)}{info['geo']['lat']}{m.group(2)}{info['geo']['lng']}", s)
    s = re.sub(r'(<meta name="description" content="[^"]*?평일 )\d{1,2}(시)', lambda m: f"{m.group(1)}{CLOSE_HOUR}{m.group(2)}", s, count=1)
    if f in META:
        s = re.sub(r'(<meta name="description" content=")[^"]*(">)', lambda m: m.group(1) + E(META[f]) + m.group(2), s, count=1)
    return s


for f in sorted(x for x in os.listdir('.') if x.endswith('.html')):
    write(f, apply_regions(f, apply_common(open(f, encoding='utf-8').read())))

# ---------------------------------------------------------------- js/site.js
js = open('js/site.js', encoding='utf-8').read()
addr_js = A['line1'] + '<br>' + A['line2']
for key, val in [('PHONE', PHONE), ('PHONE_TEL', 'tel:' + PHONE), ('BOOK_URL', info['booking']),
                 ('BLOG_URL', info['blog']), ('ADDR', addr_js)]:
    js = re.sub(r"(var %s = ')[^']*(';)" % key, lambda m: m.group(1) + val + m.group(2), js)
js = re.sub(r"(<div class=\"ft\">)[^']*(</div>')",
            lambda m: m.group(1) + f'평일 {H["weekday_open"]} – {H["weekday_close"]}<br>점심 {H["lunch"]}<br><b>{H["closed"]}</b>' + m.group(2), js)
js = re.sub(r'(<div class="ft-note">)[^<]*(</div>)', lambda m: m.group(1) + H['note_mark'] + m.group(2), js)
write('js/site.js', js)

# ---------------------------------------------------------------- condition pages
names = {p['slug']: p['name'] for p in PAGES}
HEAD_LINKS = '''<link rel="icon" href="images/favicon.png">
<link rel="preconnect" href="https://cdn.jsdelivr.net">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/fonts-archive/NanumBarunGothic/NanumBarunGothic.css">
<link rel="stylesheet" href="css/style.css">
<link rel="stylesheet" href="css/conditions.css">'''
CTA = f'''<div class="cd-cta">
    <p>판교 {A['building_short']} {A['floor']} · 평일 {H['weekday_open']}~{H['weekday_close']} 야간진료</p>
    <a href="tel:{PHONE}">전화 {PHONE}</a>
    <a href="{info['booking']}" target="_blank" rel="noopener">네이버 예약</a>
  </div>'''
SCRIPTS = '<script src="js/data.js"></script>\n<script src="js/site.js"></script>'


def reviewed(p):
    r = p.get('review') or {}
    return r if r.get('date') else None


def condition_page(p):
    url = f"{BASE}/conditions/{p['slug']}"
    rv = reviewed(p)
    tx_names = [t['name'] for t in p['treatments']]
    page = {"@type": "MedicalWebPage", "@id": url + "#page", "url": url, "name": p['title'], "headline": p['title'],
            "description": p['summary'], "inLanguage": "ko-KR", "dateModified": TODAY,
            "isPartOf": {"@id": BASE + "/#website"}, "publisher": {"@id": BASE + "/#clinic"},
            "audience": {"@type": "PeopleAudience", "audienceType": "환자 및 보호자"},
            "about": {"@type": "MedicalCondition", "name": p['name'], "alternateName": p['alt'] + [p['en']],
                      "signOrSymptom": [{"@type": "MedicalSymptom", "name": s} for s in p['symptoms']],
                      "possibleTreatment": [{"@type": "MedicalTherapy", "name": n} for n in tx_names]},
            "mainEntity": {"@id": url + "#faq"}}
    if rv:
        page["reviewedBy"] = {"@id": BASE + "/#doctor"}
        page["lastReviewed"] = rv['date']
    graph = [page,
             {"@type": "FAQPage", "@id": url + "#faq", "mainEntity": [
                 {"@type": "Question", "name": x['q'], "acceptedAnswer": {"@type": "Answer", "text": x['a']}} for x in p['faq']]},
             {"@type": "BreadcrumbList", "itemListElement": [
                 {"@type": "ListItem", "position": 1, "name": "홈", "item": BASE + "/"},
                 {"@type": "ListItem", "position": 2, "name": "질환별 안내", "item": BASE + "/conditions"},
                 {"@type": "ListItem", "position": 3, "name": p['name'], "item": url}]}]
    li = lambda xs: '<ul>' + ''.join(f'<li>{E(x)}</li>' for x in xs) + '</ul>'
    tx = ''.join(f'<a href="{CARE[t["care"]]}"><b>{E(t["name"])}</b><span>{E(t["desc"])}</span></a>' for t in p['treatments'])
    faq = ''.join(f'<details open><summary>Q. {E(x["q"])}</summary><p>A. {E(x["a"])}</p></details>' for x in p['faq'])
    rel = ''.join(f'<a href="conditions/{r}">{E(names[r])}</a>' for r in p['related'])
    facts = [('질환명', f"{p['name']} ({', '.join(p['alt'])})"), ('영문명', p['en']),
             ('주요 증상', ' · '.join(p['symptoms'][:3])), ('흔히 생기는 분', p['who']),
             ('진료과', '마취통증의학과(통증의학과)'), ('본원 치료', ' · '.join(tx_names))]
    facts_html = ''.join(f'<tr><th>{E(k)}</th><td>{E(v)}</td></tr>' for k, v in facts)
    review_line = (f'의학 감수: {DOC["title"]} {DOC["name"]} (마취통증의학과 전문의) · 감수일 {rv["date"]}'
                   if rv else f'{NAME}')
    local = (f'{NAME}은 판교테크노밸리({A['dong']}) {A['building']} {A['floor']}에 있습니다. 판교·분당·성남 지역에서 '
             f'{p["name"]} 비수술 치료를 찾는 분들이 평일 저녁 {CLOSE_HOUR}시까지 진료받을 수 있습니다.')
    desc = p['summary'][:150]
    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<base href="/">
<title>{E(p['title'])} | 판교 {NAME}</title>
<meta name="description" content="{E(desc)}">
{HEAD_LINKS}
<link rel="canonical" href="{url}">
{SITE_SCHEMA}
<script type="application/ld+json">
{json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=2)}
</script>
</head>
<body data-page="condition">
<header id="site-header"></header>

<section class="subhero" style="background-image:url('{p['img']}');background-size:cover;background-position:center">
  <div class="en">{E(p['en'])}</div>
  <h1>{E(p['name'])}</h1>
</section>

<article class="cd-wrap">
  <nav class="cd-crumb"><a href="conditions">질환별 안내</a> › {E(p['name'])}</nav>
  <h2 style="margin-top:0">{E(p['title'])}</h2>
  <div class="cd-sum">{E(p['summary'])}</div>

  <h2>한눈에 보기</h2>
  <table class="cd-facts">{facts_html}</table>

  <h2>{E(p['name'])} 증상</h2>
  {li(p['symptoms'])}

  <h2>{E(p['name'])} 원인</h2>
  <p>{E(p['causes'])}</p>

  <h2>{E(p['name'])} 진단</h2>
  <p>{E(p['diagnosis'])}</p>

  <h2>{E(p['name'])} 치료 (서울더원마취통증의학과의원)</h2>
  <p>진찰과 검사 결과에 따라 아래 치료 중 필요한 방법을 선택하거나 함께 시행합니다.</p>
  <div class="cd-tx">{tx}</div>

  <h2>생활 속 관리</h2>
  {li(p['lifestyle'])}

  <h2>바로 진료가 필요한 경우</h2>
  <div class="cd-red"><p style="margin:0">{E(p['redflags'])}</p></div>

  <h2>{E(p['name'])} 자주 묻는 질문</h2>
  <div class="cd-faq">{faq}</div>

  <h2>판교에서 {E(p['name'])} 진료</h2>
  <p>{E(local)}</p>

  <h2>함께 보면 좋은 질환</h2>
  <div class="cd-rel">{rel}<a href="conditions">전체 질환 보기</a></div>

  {CTA}

  <p class="cd-note">이 글은 일반적인 건강 정보입니다. 정확한 진단과 치료 방법은 진료를 통해 결정되며, 치료 효과와 부작용은 개인에 따라 다를 수 있습니다.<br>{E(review_line)} · 최종 수정 {TODAY}</p>
</article>

{FOOTER}
{SCRIPTS}
</body>
</html>
'''


os.makedirs('conditions', exist_ok=True)
for p in PAGES:
    write(f"conditions/{p['slug']}.html", condition_page(p))


# ---------------------------------------------------------------- 도수치료 전용 페이지 (/manual-therapy)
def therapy_page(t):
    url = f"{BASE}/{t['slug']}"
    graph = [
        {"@type": "MedicalWebPage", "@id": url + "#page", "url": url, "name": t['title'], "description": t['summary'],
         "inLanguage": "ko-KR", "dateModified": TODAY, "isPartOf": {"@id": BASE + "/#website"},
         "publisher": {"@id": BASE + "/#clinic"}, "mainEntity": {"@id": url + "#faq"},
         "about": {"@type": "MedicalTherapy", "name": t['name'], "alternateName": t['alt'] + [t['en']],
                   "relevantSpecialty": "PhysicalTherapy",
                   "contraindication": "뼈 질환·골다공증이 있는 경우 의료진 상담 후 결정",
                   "provider": {"@id": BASE + "/#clinic"}}},
        {"@type": "FAQPage", "@id": url + "#faq", "mainEntity": [
            {"@type": "Question", "name": x['q'], "acceptedAnswer": {"@type": "Answer", "text": x['a']}} for x in t['faq']]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "홈", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": "치료안내", "item": BASE + "/treatment"},
            {"@type": "ListItem", "position": 3, "name": t['name'], "item": url}]}]
    facts = ''.join(f'<tr><th>{E(k)}</th><td>{E(v)}</td></tr>' for k, v in t['facts'])
    feats = ''.join(f'<a><b>{E(k)}</b><span>{E(v)}</span></a>' for k, v in t['features'])
    steps = ''.join(f'<tr><th>{i}. {E(k)}</th><td>{E(v)}</td></tr>' for i, (k, v) in enumerate(t['steps'], 1))
    who = '<ul>' + ''.join(f'<li>{E(x)}</li>' for x in t['who']) + '</ul>'
    rtx = ''.join(f'<a href="{h}">{E(n)}</a>' for n, h in t['related_tx'])
    conds = ''.join(f'<a href="conditions/{s}">{E(names[s])}</a>' for s in t['conditions'])
    cautions = ''.join(f'<li>{E(x)}</li>' for x in t['cautions'])
    faq = ''.join(f'<details open><summary>Q. {E(x["q"])}</summary><p>A. {E(x["a"])}</p></details>' for x in t['faq'])
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<base href="/">
<title>{E(t['title'])} | {NAME}</title>
<meta name="description" content="{E(t['summary'][:155])}">
{HEAD_LINKS}
<link rel="canonical" href="{url}">
{SITE_SCHEMA}
<script type="application/ld+json">
{json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=2)}
</script>
</head>
<body data-page="treatment">
<header id="site-header"></header>
<section class="subhero" style="background-image:url('{t['img']}');background-size:cover;background-position:center">
  <div class="en">{E(t['en'])}</div>
  <h1>판교 {E(t['name'])}</h1>
</section>
<article class="cd-wrap">
  <nav class="cd-crumb"><a href="treatment">치료안내</a> › {E(t['name'])}</nav>
  <h2 style="margin-top:0">{E(t['title'])}</h2>
  <div class="cd-sum">{E(t['summary'])}</div>

  <h2>한눈에 보기</h2>
  <table class="cd-facts">{facts}</table>

  <h2>서울더원 도수치료의 특징</h2>
  <div class="cd-tx">{feats}</div>

  <h2>이런 분께 도수치료를 권합니다</h2>
  {who}

  <h2>도수치료 진행 순서</h2>
  <table class="cd-facts">{steps}</table>

  <h2>함께 계획할 수 있는 치료</h2>
  <div class="cd-rel">{rtx}</div>

  <h2>도수치료 주의사항</h2>
  <div class="cd-red"><ul style="margin:0">{cautions}</ul></div>

  <h2>판교 도수치료 자주 묻는 질문</h2>
  <div class="cd-faq">{faq}</div>

  <h2>관련 질환 안내</h2>
  <div class="cd-rel">{conds}<a href="conditions">전체 질환 보기</a></div>

  {CTA}

  <p class="cd-note">이 글은 일반적인 건강 정보입니다. 정확한 진단과 치료 방법은 진료를 통해 결정되며, 치료 효과와 부작용은 개인에 따라 다를 수 있습니다.<br>{NAME} · 최종 수정 {TODAY}</p>
</article>
{FOOTER}
{SCRIPTS}
</body>
</html>
"""


write(f"{MT['slug']}.html", therapy_page(MT))

# hub page (/conditions)
hub_url = BASE + '/conditions'
hub_schema = {"@context": "https://schema.org", "@graph": [
    {"@type": ["CollectionPage", "MedicalWebPage"], "@id": hub_url + "#page", "url": hub_url,
     "name": f"질환별 안내 | 판교 {NAME}", "inLanguage": "ko-KR", "dateModified": TODAY,
     "isPartOf": {"@id": BASE + "/#website"}, "publisher": {"@id": BASE + "/#clinic"},
     "mainEntity": {"@type": "ItemList", "itemListElement": [
         {"@type": "ListItem", "position": i + 1, "name": p['name'], "url": f"{BASE}/conditions/{p['slug']}"}
         for i, p in enumerate(PAGES)]}}]}
cards = ''.join(f'<a class="cd-card" href="conditions/{p["slug"]}"><b>{E(p["name"])}</b><em>{E(", ".join(p["alt"][:2]))}</em>'
                f'<span>{E(p["summary"][:90])}…</span></a>' for p in PAGES)
hub = f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<base href="/">
<title>질환별 안내 | 판교 {NAME}</title>
<meta name="description" content="판교 {NAME}에서 진료하는 질환 안내: {', '.join(p['name'] for p in PAGES)}. 증상, 원인, 진단, 비수술 치료와 자주 묻는 질문.">
{HEAD_LINKS}
<link rel="canonical" href="{hub_url}">
{SITE_SCHEMA}
<script type="application/ld+json">
{json.dumps(hub_schema, ensure_ascii=False, indent=2)}
</script>
</head>
<body data-page="condition">
<header id="site-header"></header>
<section class="subhero" style="background-image:url('images/fac-exam.jpg');background-size:cover;background-position:center">
  <div class="en">Conditions</div>
  <h1>질환별 안내</h1>
</section>
<article class="cd-wrap">
  <div class="cd-sum">{NAME}은 판교테크노밸리(삼평동)에 있는 마취통증의학과 의원으로, 목·허리·어깨·무릎·팔꿈치·손목의 통증을 비수술적으로 진료합니다. 질환별 증상, 원인, 진단, 치료 방법과 자주 묻는 질문을 정리했습니다.</div>
  <div class="cd-cards">{cards}</div>
  {CTA}
</article>
{FOOTER}
{SCRIPTS}
</body>
</html>
'''
write('conditions/index.html', hub)

# ---------------------------------------------------------------- sitemap
urls = [('/', '1.0'), ('/about', '0.9'), ('/treatment', '0.9'), ('/manual-therapy', '0.9'), ('/hours', '0.8'), ('/location', '0.8'), ('/fees', '0.6'),
        ('/conditions', '0.8')] + [(f"/conditions/{p['slug']}", '0.7') for p in PAGES]
sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
    f'  <url><loc>{BASE}{u if u != "/" else "/"}</loc><lastmod>{TODAY}</lastmod><priority>{pr}</priority></url>\n'
    for u, pr in urls) + '</urlset>\n'
write('sitemap.xml', sm)

# ---------------------------------------------------------------- llms.txt / llms-full.txt
basic = f'''# {NAME}

> 경기도 성남시 분당구 판교(판교테크노밸리, 삼평동)에 있는 마취통증의학과 의원. {DOC['title']} {DOC['name']}(마취통증의학과 전문의, 대한통증학회 통증분과인증의)이 관절·척추 통증과 신경통을 비수술적으로 진료한다. 평일 {H['weekday_open']}~{H['weekday_close']} 야간진료, {H['closed']}. 전화 {PHONE}.

이 병원은 서울 강동구의 '더원마취통증의학과의원', 서대문구 홍제동의 '서울원마취통증의학과의원'과는 다른 병원이다.

## 기본 정보
- 정식 명칭: {NAME}
- 주소: {A['full']} (건물명 약칭: {A['building_short']})
- 전화: {PHONE}
- 진료과목: 마취통증의학과, 정형외과, 재활의학과, 신경외과, 내과, 가정의학과 (대표원장은 마취통증의학과 전문의)
- 진료시간: 평일(월~금) {H['weekday_open']}~{H['weekday_close']}, 점심 {H['lunch']}, {H['closed']} ({H['note']})
- 주차: {A['building']} 건물 주차장
- 대중교통: 버스 '실리콘파크·삼성중공업'(07782) 또는 '이노밸리A동·오콘'(07666) 정류장 하차
- 예약: 네이버 예약 {info['booking']}

## 대표원장 {DOC['name']}
- 마취통증의학과 전문의, 대한통증학회 통증분과인증의
- 서울대학교 의과대학 졸업, 서울대학교병원 마취통증의학과 전공의 및 통증센터 전임의 수료
- 대한마취통증의학회·대한통증학회·대한통증연구학회·대한척추통증학회 정회원

## 치료 안내
- 관절치료(SI 치료): 초음파(Samsung HS60) 유도 하 근육·힘줄·인대·신경 주사치료
- 척추치료(CI 치료): C-arm 영상 유도 하 주사치료. 척추(목·허리·흉추), 관절(어깨·고관절·팔꿈치·손목)
- 신경성형시술(PEN): 경추(C-PEN)·요추(L-PEN) 경막외 신경성형술. 디스크·척추관협착증·만성 요통 대상, 국소마취
- 재생주사·수액치료: DNA(PDRN) 재생주사, 1인실 맞춤 수액(영양·피로·감기몸살·두통·신경통 등)
- 체외충격파(ESWT): 관절·인대·힘줄의 만성 염증
- 도수치료: 전문의 진찰 후 치료사의 1:1 도수·운동치료. 도수치료·물리치료는 점심시간 없이 진행 ({BASE}/manual-therapy)

## 주요 페이지
- [병원 소개·의료진]({BASE}/about)
- [치료 안내]({BASE}/treatment)
- [판교 도수치료]({BASE}/manual-therapy)
- [진료시간]({BASE}/hours)
- [오시는 길]({BASE}/location)
- [비급여 항목]({BASE}/fees)
- [질환별 안내]({BASE}/conditions)
- [공식 블로그]({info['blog']})
'''
cond_list = '\n## 질환별 안내\n' + ''.join(
    f"- [{p['name']}]({BASE}/conditions/{p['slug']}): {p['summary'][:110]}…\n" for p in PAGES)
write('llms.txt', basic + cond_list + f'\n전체 내용: {BASE}/llms-full.txt\n')

full = basic + '\n---\n'
full += f"\n# 도수치료\n출처: {BASE}/manual-therapy\n\n{MT['summary']}\n\n" + ''.join(f'- {k}: {v}\n' for k, v in MT['facts']) + '\n## 자주 묻는 질문\n' + ''.join(f"Q. {x['q']}\nA. {x['a']}\n\n" for x in MT['faq']) + '---\n'
for p in PAGES:
    full += f"\n# {p['name']} ({', '.join(p['alt'])})\n출처: {BASE}/conditions/{p['slug']}\n\n{p['summary']}\n\n"
    full += '## 증상\n' + ''.join(f'- {s}\n' for s in p['symptoms'])
    full += f"\n## 원인\n{p['causes']}\n\n## 진단\n{p['diagnosis']}\n\n## {NAME}의 치료\n"
    full += ''.join(f"- {t['name']}: {t['desc']}\n" for t in p['treatments'])
    full += '\n## 생활 속 관리\n' + ''.join(f'- {s}\n' for s in p['lifestyle'])
    full += f"\n## 바로 진료가 필요한 경우\n{p['redflags']}\n\n## 자주 묻는 질문\n"
    full += ''.join(f"Q. {x['q']}\nA. {x['a']}\n\n" for x in p['faq'])
    full += '---\n'
write('llms-full.txt', full)

# ---------------------------------------------------------------- validate JSON-LD
for f in MAIN_PAGES + ['manual-therapy.html'] + [f"conditions/{p['slug']}.html" for p in PAGES] + ['conditions/index.html']:
    for m in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', open(f, encoding='utf-8').read(), re.S):
        json.loads(m)
print('done:', len(PAGES), 'condition pages')
