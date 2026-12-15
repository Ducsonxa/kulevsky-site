# -*- coding: utf-8 -*-
import os, re, json, html, datetime, hashlib, subprocess
from faq_extra import FAQ_EXTRA
from data import *
from articles import ARTICLES, UPDATED

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site')
TODAY = datetime.date.today().isoformat()
POLICY_DATE = '07.12.2026'
IMGV = '9'  # меняйте при замене картинок с тем же именем
E = html.escape

def asset_v(rel):
    p = os.path.join(OUT, rel.lstrip('/'))
    return hashlib.md5(open(p, 'rb').read()).hexdigest()[:8] if os.path.isfile(p) else '1'

CSS_V = asset_v('/assets/css/style.css')
JS_V = asset_v('/assets/js/main.js')
CALC_JS_V = asset_v('/assets/js/calc.js')
ARTICLE_PATHS = {f'/{a["slug"]}/' for a in ARTICLES}

def meta_title(base, suffix):
    return f'{base}{suffix}' if len(base) <= 55 else base

def breadcrumbs_ld(items):
    return {"@context":"https://schema.org","@type":"BreadcrumbList",
            "itemListElement":[{"@type":"ListItem","position":i+1,"name":n,"item":SITE+u} for i,(n,u) in enumerate(items)]}

ICON_PHONE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/></svg>'
ICON_TG = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M21.9 4.3 18.7 19.5c-.2 1-.9 1.3-1.8.8l-4.9-3.6-2.4 2.3c-.3.3-.5.5-1 .5l.3-5 9.1-8.2c.4-.4-.1-.6-.6-.2L6.2 13.2l-4.8-1.5c-1-.3-1-1 .2-1.5L20.6 3c.9-.3 1.6.2 1.3 1.3z"/></svg>'

NAV = [("/#services","Направления"),("/ob-advokate/","Об адвокате"),("/praktika/","Практика"),("/#media","В СМИ"),("/articles/","Статьи"),("/kalkulyator-razmera/","Калькулятор"),("/#contacts","Контакты")]

def nav_link(h, t, path):
    cur = (h == path) or (h == '/praktika/' and path.startswith('/praktika/')) or (h == '/articles/' and path in ARTICLE_PATHS)
    return f'<a href="{h}"{" aria-current=\"page\"" if cur else ""}>{t}</a>'

def head(title, desc, path, og_type="website", extra="", og_img=None, og_w=1200, og_h=630):
    url = SITE + path
    img = (SITE + og_img) if (og_img and og_img.startswith('/')) else (og_img or f'{SITE}/assets/img/og.jpg?v=3')
    return f'''<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{og_type}">
<meta property="og:locale" content="ru_RU">
<meta property="og:site_name" content="Адвокатский кабинет Кулевского К.Ю.">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta property="og:image:secure_url" content="{img}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="{og_w}">
<meta property="og:image:height" content="{og_h}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title)}">
<meta name="twitter:description" content="{E(desc)}">
<meta name="twitter:image" content="{img}">
<meta name="theme-color" content="#0f0f11">
<link rel="manifest" href="/site.webmanifest">
<link rel="preload" as="font" href="/assets/fonts/forum.woff" type="font/woff" crossorigin>
<link rel="icon" href="/favicon.ico?v=4" sizes="any">
<link rel="icon" type="image/svg+xml" href="/assets/img/favicon.svg?v=4">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/img/favicon-32x32.png?v=4">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png?v=4">
<link rel="stylesheet" href="/assets/css/style.css?v={CSS_V}">
{extra}
</head>
<body>
<a class="skip" href="#main">Перейти к содержанию</a>
<header class="header">
 <div class="wrap header__in">
  <a class="logo" href="/" aria-label="Адвокат Кулевский — на главную"><span class="logo__txt"><b>КУЛЕВСКИЙ<svg class="logo__sig" viewBox="0 0 200 16" preserveAspectRatio="none" aria-hidden="true"><path d="M4 12 C40 3 70 15 110 9 S170 4 196 6"/></svg></b><span>Адвокат · Санкт-Петербург</span></span></a>
  <nav class="nav" aria-label="Основное меню">{''.join(nav_link(h,t,path) for h,t in NAV)}</nav>
  <a class="header__phone" href="tel:{PHONE_RAW}">{PHONE}</a>
  <a class="btn btn--accent" href="/#contacts">Оставить заявку</a>
  <button class="burger" aria-label="Меню" aria-expanded="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 6h18M3 12h18M3 18h18"/></svg></button>
 </div>
</header>
<main id="main">
'''

def foot():
    y = datetime.date.today().year
    return f'''</main>
<footer class="footer">
 <div class="wrap">
  <div class="footer__in">
   <div>
    <p><b style="color:#fff;font-family:var(--serif);font-size:17px">Адвокатский кабинет Кулевского Константина Юрьевича</b></p>
    <p>Адвокат Кулевский Константин Юрьевич, реестровый номер {REG_NUM}, Адвокатская палата Ленинградской области. Сведения — в <a href="{REG_LAWYER}" target="_blank" rel="noopener">реестре адвокатов</a> и <a href="{REG_CAB}" target="_blank" rel="noopener">реестре адвокатских образований</a>.</p>
    <p>{ADDRESS} (по предварительной записи)</p>
   </div>
   <div><ul>
    {''.join(f'<li><a href="/{s["slug"]}/">{s["title"]}</a></li>' for s in SERVICES)}
    {''.join(f'<li><a href="/{s["slug"]}/">{s["title"]}</a></li>' for s in SITUATIONS)}
   </ul></div>
   <div><ul>
    <li><a href="tel:{PHONE_RAW}">{PHONE}</a></li>
    <li><a href="mailto:{EMAIL}">{EMAIL}</a></li>
    <li><a href="{TG}" target="_blank" rel="noopener">Telegram</a> · <a href="{VK}" target="_blank" rel="noopener">ВКонтакте</a> · <a href="{YT}" target="_blank" rel="noopener">YouTube</a></li>
   </ul></div>
  </div>
  <div class="footer__bottom">
   <span>© 2021–{y} Адвокатский кабинет Кулевского К.Ю. Информация на сайте не является публичной офертой.</span>
   <span><a href="/policy/">Политика обработки персональных данных</a> · <a href="/soglasie/">Согласие на обработку ПДн</a></span>
  </div>
 </div>
</footer>
<div class="mbar">
 <a class="mbar__call" href="tel:{PHONE_RAW}">{ICON_PHONE} Позвонить</a>
 <a class="mbar__tg" href="{TG}" target="_blank" rel="noopener">{ICON_TG} Telegram</a>
</div>
<div class="cookie" role="dialog" aria-label="Использование cookie">
 <p>Сайт использует cookie и Яндекс.Метрику — только с вашего согласия. <a href="/policy/">Подробнее</a></p>
 <button class="btn btn--accent" data-ok>Принять</button>
 <button class="btn btn--line" data-no>Отклонить</button>
</div>
<script src="/assets/js/main.js?v={JS_V}" defer></script>
</body>
</html>
'''

def pic(src, alt, cls="", lazy=True, w=None, h=None):
    wh = f' width="{w}" height="{h}"' if w else ''
    return f'<picture><source srcset="{src}.webp?v={IMGV}" type="image/webp"><img src="{src}.jpg?v={IMGV}" alt="{E(alt)}"{wh}{" loading=\"lazy\" decoding=\"async\"" if lazy else ""}{f" class=\"{cls}\"" if cls else ""}></picture>'

LABEL = {c[2]+c[3]: l for c,l in zip(CASES, CASE_LABELS)}
PHOTOS = ['c12','c17','c14','c13','c09','c18','c11','c10','c15','c19']
PHOTO = {c[2]+c[3]: c[1] for c in CASES}
TR = dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя','a b v g d e e zh z i y k l m n o p r s t u f kh ts ch sh shch - y - e yu ya'.split()))
def translit(t):
    t=''.join(TR.get(ch,ch) for ch in t.lower().replace('-',' ')).replace('-','')
    t=re.sub(r'[^a-z0-9]+','-',t).strip('-')
    return '-'.join(t.split('-')[:8])
COURTS = {'lnn.spb':'Ленинский районный суд Санкт-Петербурга','msk.spb':'Московский районный суд Санкт-Петербурга','nvs.spb':'Невский районный суд Санкт-Петербурга',
 'vos.spb':'Василеостровский районный суд Санкт-Петербурга','ksl.spb':'Красносельский районный суд Санкт-Петербурга','kln.spb':'Калининский районный суд Санкт-Петербурга',
 'primorsky.spb':'Приморский районный суд Санкт-Петербурга','sankt-peterburgsky.spb':'Санкт-Петербургский городской суд','oblsud.lo':'Ленинградский областной суд',
 'kad.arbitr':'Арбитражный суд города Санкт-Петербурга и Ленинградской области','jSCNddu8rDgv':'Гатчинский городской суд Ленинградской области','fontanka.ru':'1-й Западный окружной военный суд'}
def court_of(c):
    for u in [u for _,u in c[4]]:
        for k,v in COURTS.items():
            if k in u: return v
    return ''
CASE_SLUG = {}
for c in CASES:
    base = translit(c[2]); sl = base; n = 2
    if sl in CASE_SLUG.values() and court_of(c): sl = base+'-'+translit(court_of(c).split()[0])
    while sl in CASE_SLUG.values(): sl = f'{base}-{n}'; n += 1
    CASE_SLUG[c[2]+c[3]] = sl
CASE_PHOTOS={'Первое в России дело о продаже каршеринговых аккаунтов':('karshering-sud-2020','Адвокат Кулевский в Приморском районном суде Санкт-Петербурга в день рассмотрения дела, 27 августа 2020 года',480,803)}
def plural(n, one, few, many):
    n=abs(n)%100; n1=n%10
    if 10<n<20: return many
    if n1==1: return one
    if 2<=n1<=4: return few
    return many
def case_url(c): return f'/praktika/{CASE_SLUG[c[2]+c[3]]}/'
def case_html(c):
    cat,img,title,text,links = c
    label = LABEL[title+text]
    ls = ''.join(f'<a href="{E(u)}" target="_blank" rel="noopener nofollow">{E(t)} ↗</a>' for t,u in links)
    return f'''<article class="case" data-cat="{cat}">
 <a class="case__head" href="{case_url(c)}" tabindex="-1" aria-hidden="true">{pic("/assets/img/cases/"+PHOTO[title+text], "", w=720, h=400)}<span class="case__tag">{CAT[cat]}</span><b>{E(label)}</b></a>
 <div class="case__body"><h3><a href="{case_url(c)}">{E(title)}</a></h3><p>{E(text)}</p><div class="case__links"><a class="case__page" href="{case_url(c)}">О деле →</a>{ls}</div></div>
</article>'''

SIT_OPTIONS = ["Задержали меня или близкого","Пришли с обыском","Вызвали на допрос","Возбуждено дело, идёт следствие","Дело в суде или нужна апелляция","Гражданский или арбитражный спор","Другое"]
def form_html(idp="f1"):
    return f'''<form class="form js-form" action="/send.php" method="post" novalidate>
 <h3>Оставьте заявку</h3>
 <p class="sub">Адвокат перезвонит в ближайшее время. Не указывайте в заявке сведения, которые не готовы доверить онлайн-форме — подробности обсудим лично.</p>
 <fieldset class="steps-q" data-step="1"><legend>Что случилось?</legend><div class="chips">{''.join(f'<label class="chip"><input type="radio" name="situation" value="{E(v)}"><span>{E(v)}</span></label>' for v in SIT_OPTIONS)}</div></fieldset>
 <fieldset class="steps-q" data-step="2" hidden><legend class="js-q2"></legend><div class="chips js-q2-chips"></div></fieldset>
 <div class="form-urgent" hidden><b>Это срочно — лучше позвонить прямо сейчас.</b><a class="btn btn--accent" href="tel:{PHONE_RAW}">{ICON_PHONE} {PHONE}</a><span>Или оставьте номер ниже — перезвоню в приоритетном порядке.</span></div>
 <div class="field"><label for="{idp}-name">Как к вам обращаться</label><input id="{idp}-name" name="name" autocomplete="name" maxlength="80"></div>
 <div class="field"><label for="{idp}-phone">Телефон *</label><input id="{idp}-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" required placeholder="+7 (___) ___-__-__"></div>
 <div class="field"><label for="{idp}-msg">Коротко о ситуации</label><textarea id="{idp}-msg" name="message" maxlength="2000"></textarea></div>
 <input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
 <label class="check"><input type="checkbox" name="consent" value="1" required> <span>Даю <a href="/soglasie/" target="_blank">согласие на обработку персональных данных</a> в соответствии с <a href="/policy/" target="_blank">Политикой</a>.</span></label>
 <button class="btn btn--accent" type="submit">Отправить заявку</button>
 <div class="form__msg" role="status" aria-live="polite"></div>
</form>'''

def contacts_section():
    return f'''<section class="section section--dark" id="contacts">
 <div class="wrap contact">
  <div>
   <span class="eyebrow">Контакты</span>
   <h2>Свяжитесь удобным способом</h2>
   <ul class="contact__list">
    <li><small>Телефон</small><a href="tel:{PHONE_RAW}">{PHONE}</a></li>
    <li><small>Электронная почта</small><a href="mailto:{EMAIL}">{EMAIL}</a></li>
    <li><small>Адрес</small>{ADDRESS}</li>
    <li><small>Часы приёма</small>По предварительной записи</li>
    <li><small>Мессенджеры и соцсети</small><div class="socials"><a href="{TG}" target="_blank" rel="noopener">Telegram</a><a href="{VK}" target="_blank" rel="noopener">ВКонтакте</a><a href="{YT}" target="_blank" rel="noopener">YouTube</a></div></li>
   </ul>
   <div class="map-facade" data-title="Карта: ул. Коллонтай, 3">
    <p>Санкт-Петербург, ул. Коллонтай, д. 3</p>
    <button class="btn btn--ghost" type="button" data-src="https://yandex.ru/map-widget/v1/?text=%D0%A1%D0%B0%D0%BD%D0%BA%D1%82-%D0%9F%D0%B5%D1%82%D0%B5%D1%80%D0%B1%D1%83%D1%80%D0%B3%2C%20%D1%83%D0%BB%D0%B8%D1%86%D0%B0%20%D0%9A%D0%BE%D0%BB%D0%BB%D0%BE%D0%BD%D1%82%D0%B0%D0%B9%2C%203&amp;z=16">Показать карту</button>
    <a class="map-facade__link" href="https://yandex.ru/maps/?text=%D0%A1%D0%B0%D0%BD%D0%BA%D1%82-%D0%9F%D0%B5%D1%82%D0%B5%D1%80%D0%B1%D1%83%D1%80%D0%B3%2C%20%D1%83%D0%BB%D0%B8%D1%86%D0%B0%20%D0%9A%D0%BE%D0%BB%D0%BB%D0%BE%D0%BD%D1%82%D0%B0%D0%B9%2C%203" target="_blank" rel="noopener">Открыть в Яндекс Картах ↗</a>
   </div>
  </div>
  <div>{form_html()}</div>
 </div>
</section>'''

def prices_html(dark=False):
    return '<div class="prices">'+''.join(f'<div class="price"><span>{E(n)}</span><b>{E(v)}</b><p>{E(d)}</p></div>' for n,v,d in PRICES)+'</div><p class="note">Точная стоимость и порядок оплаты фиксируются в письменном соглашении об оказании юридической помощи. Информация на сайте не является публичной офертой.</p>'

def jsonld(obj):
    return '<script type="application/ld+json">'+json.dumps(obj,ensure_ascii=False)+'</script>'

ORG = {"@context":"https://schema.org","@type":"Attorney","name":"Адвокатский кабинет Кулевского Константина Юрьевича",
 "url":SITE,"image":SITE+"/assets/img/og.jpg?v=3","telephone":PHONE_RAW,"email":EMAIL,
 "address":{"@type":"PostalAddress","streetAddress":"ул. Коллонтай, д. 3","addressLocality":"Санкт-Петербург","addressCountry":"RU"},
 "areaServed":["Санкт-Петербург","Ленинградская область"],"priceRange":"от 5 000 ₽",
 "founder":{"@type":"Person","name":"Кулевский Константин Юрьевич","jobTitle":"Адвокат","identifier":"Реестровый номер "+REG_NUM},
 "sameAs":[TG,VK,YT]}


def svg(path): return f'<span class="ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{path}</svg></span>'
ICONS = {
 "zashchita-po-ugolovnym-delam": svg('<path d="M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6l8-3z"/><path d="M9 12l2 2 4-4"/>'),
 "advokat-po-228": svg('<path d="M10 3h4M11 3v5L5.5 18A2 2 0 0 0 7.3 21h9.4a2 2 0 0 0 1.8-3L13 8V3"/><path d="M7.5 14h9"/>'),
 "grazhdanskie-dela": svg('<path d="M3 21h18M5 21V10M19 21V10M9 21v-6h6v6M2 10l10-6 10 6"/>'),
 "arbitrazh": svg('<path d="M12 3v18M5 7h14M5 7l-3 7a4 4 0 0 0 6 0L5 7zM19 7l-3 7a4 4 0 0 0 6 0l-3-7M8 21h8"/>'),
}
STEP_ICONS = [svg('<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>'),
 svg('<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>'),
 svg('<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6M8 13h8M8 17h5"/>'),
 svg('<path d="M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6l8-3z"/>')]


def media_html():
    vids=''.join(f'<figure class="mvid"><video controls preload="none" playsinline poster="/assets/video/{v}.jpg?v={IMGV}" width="720" height="432"><source src="/assets/video/{v}.mp4?v={IMGV}" type="video/mp4"></video><figcaption><b>{E(src)}</b><span>{E(cap)}</span></figcaption></figure>' for v,src,cap in MEDIA_VIDEO)
    links=''.join(f'<li><a href="{E(u)}" target="_blank" rel="noopener nofollow"><span class="m-src">{E(o)}</span><span class="m-date">{E(d)}</span><span class="m-title">{E(tt)} ↗</span></a></li>' for o,d,tt,u in MEDIA_LINKS)
    return f'''<section class="section section--dark" id="media"><div class="wrap">
 <span class="eyebrow">Адвокат в СМИ</span>
 <h2>Комментарии и дела в прессе</h2>
 <p class="lead">Сюжеты телеканалов и публикации о делах, которые я вёл.</p>
 <div class="media-videos">{vids}</div>
 <ul class="media-list">{links}</ul>
 <p class="note" style="color:var(--muted-d)">Права на видеосюжеты принадлежат указанным телеканалам.</p>
</div></section>'''

def write(path, content):
    p = OUT + path + ('index.html' if path.endswith('/') else '')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p,'w',encoding='utf-8').write(content)

# ---------- статьи из старого сайта ----------
ARTS = [
 ("the_end_of_the_moratorium_and_the_harsh_reality_of_penalties","articles/moratorium","Гражданские споры"),
 ("free_transfer_of_drugs_equals_sale","articles/gift","Уголовное право"),
 ("evolution_of_punishments","articles/evolution","Уголовное право"),
 ("phone_as_evidence_of_sale_of_prohibited_substances","articles/phone","Уголовное право"),
]
PREVIEW = {s:i for s,i,_ in ARTS}

SVC_TITLES = {s["slug"]: s["title"] for s in SERVICES}
SVC_TITLES.update({x["slug"]: x["h1"] for x in SITUATIONS})

AUTHOR_LD = {"@type":"Person","name":"Кулевский Константин Юрьевич","jobTitle":"Адвокат",
  "identifier":"Реестровый номер "+REG_NUM,"url":SITE+"/ob-advokate/",
  "memberOf":{"@type":"Organization","name":"Адвокатская палата Ленинградской области"},
  "knowsAbout":["Уголовное право","Уголовный процесс","Дела о наркотиках, ст. 228 УК РФ","Гражданские споры"]}
def faq_block(slug):
    qa = FAQ_EXTRA.get(slug)
    if not qa: return '', None
    html_ = '<h2>Частые вопросы</h2><div class="faq" style="margin-top:10px">' + ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q,a in qa) + '</div>'
    ld_ = {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in qa]}
    return html_, ld_
def faq_from_html(body):
    """FAQPage из заголовков-вопросов статьи: <h2>…?</h2> и первый абзац после него."""
    import re as _re, html as _h
    out=[]
    for m in _re.finditer(r'<h2[^>]*>(.*?)</h2>\s*(<p[^>]*>.*?</p>)', body, _re.S):
        q=_re.sub('<[^>]+>','',m.group(1)).strip()
        if not q.endswith('?'): continue
        a=_h.unescape(_re.sub('<[^>]+>','',m.group(2))).strip()
        if len(a)>40: out.append({"@type":"Question","name":_h.unescape(q),"acceptedAnswer":{"@type":"Answer","text":a}})
    return {"@context":"https://schema.org","@type":"FAQPage","mainEntity":out} if len(out)>=2 else None
articles = []
_art_date = "-".join(reversed(UPDATED.split(".")))
for A in ARTICLES:
    slug, img, cat, h1, desc = A["slug"], A["img"], A["cat"], A["h1"], A["desc"]
    teaser = A["short"][:200].rsplit(' ',1)[0]+'…'
    articles.append(dict(slug=slug,title=A["title"],desc=desc,teaser=teaser,prev=img))
    ld = [{"@context":"https://schema.org","@type":"Article","headline":h1,"description":desc,
          "author":AUTHOR_LD,
          "publisher":{"@type":"Organization","name":"Адвокатский кабинет Кулевского К.Ю."},
          "datePublished":_art_date,"dateModified":_art_date,"mainEntityOfPage":f"{SITE}/{slug}/","image":f"{SITE}/assets/img/{img}.jpg","inLanguage":"ru"},
          breadcrumbs_ld([("Главная","/"),("Статьи","/articles/"),(h1,f"/{slug}/")])]
    _fh, _fq = faq_block(slug)
    _fq = _fq or faq_from_html(A["body"])
    if _fq: ld.append(_fq)
    rel_links = ''.join(f'<a href="/{s}/">{E(SVC_TITLES[s])} →</a>' for s in A["services"] if s in SVC_TITLES)
    write(f'/{slug}/', head(meta_title(A["title"], " — адвокат Кулевский К.Ю."), desc, f'/{slug}/', "article", jsonld(ld), og_img=f"/assets/img/{img}.jpg?v={IMGV}", og_w=1200, og_h=675) + f'''
<section class="page-head"><div class="wrap">
 <div class="crumbs"><a href="/">Главная</a> / <a href="/articles/">Статьи</a></div>
 <span class="eyebrow">{cat}</span>
 <h1 style="font-size:clamp(28px,4vw,46px);max-width:920px">{E(h1)}</h1>
 <p class="lead">Адвокат Кулевский Константин Юрьевич · обновлено {UPDATED}</p>
</div></section>
<section class="section"><div class="wrap content">
 <article class="prose">
  <figure>{pic("/assets/img/"+img, h1, lazy=False, w=1200, h=675)}</figure>
  <div class="tldr"><b>Коротко</b><p>{E(A["short"])}</p></div>
  {A["body"]}
  {_fh}
  <div class="author"><div><b>Автор — <a href="/ob-advokate/">Кулевский Константин Юрьевич</a></b><span>Адвокат, реестровый № {REG_NUM}, Адвокатская палата Ленинградской области. Адвокатский кабинет в Санкт-Петербурге, практика с 2015 года.</span></div><a class="btn btn--line" href="#contacts">Задать вопрос</a></div>
  <h2>По теме</h2><div class="sits">{rel_links}</div>
  <p class="disclaimer">Статья носит информационный характер и не является юридической консультацией. Номера судебных актов приведены для самостоятельной проверки. Оценка конкретной ситуации возможна только после изучения документов.</p>
 </article>
 <aside class="aside">
  <h3>Нужна помощь по похожему делу?</h3>
  <p>Консультация — от 5 000 ₽, выезд адвоката — от 25 000 ₽.</p>
  <a class="tel" href="tel:{PHONE_RAW}">{PHONE}</a>
  <a class="btn btn--accent" href="#contacts">Оставить заявку</a>
  <a class="btn btn--ghost" href="{TG}" target="_blank" rel="noopener">{ICON_TG} Написать в Telegram</a>
 </aside>
</div></section>
''' + contacts_section() + foot())

def posts_html(items):
    return ''.join(f'''<a class="post" href="/{a["slug"]}/">{pic("/assets/img/"+a["prev"], a["title"], w=1200, h=675)}<div class="post__body"><h3>{E(a["title"])}</h3><p>{E(a["teaser"])}</p></div></a>''' for a in items)

# ---------- страница статей ----------
write('/articles/', head('Статьи адвоката о судебной практике — Кулевский К.Ю.','Статьи адвоката Кулевского К.Ю. о судебной практике: дела о наркотиках, доказательства, неустойки и защита прав потребителей.','/articles/', extra=jsonld(breadcrumbs_ld([("Главная","/"),("Статьи","/articles/")]))) + f'''
<section class="page-head"><div class="wrap"><div class="crumbs"><a href="/">Главная</a> / Статьи</div><h1>Статьи</h1><p class="lead">Разбираю судебную практику и типичные ошибки простым языком.</p></div></section>
<section class="section"><div class="wrap"><div class="posts" style="margin-top:0">{posts_html(articles)}</div></div></section>
''' + contacts_section() + foot())

# ---------- страницы направлений ----------
for s in SERVICES:
    cs = [c for c in CASES if c[0] in s["cats"]]
    if s.get("only228"): cs = [c for c in cs if '228' in c[2]+c[3] or 'наркот' in (c[2]+c[3]).lower() or 'психотроп' in (c[2]+c[3]).lower()]
    cs = cs[:6]
    svc_ld = [{"@context":"https://schema.org","@type":"Service","name":s["title"],"provider":ORG,"areaServed":"Санкт-Петербург и Ленинградская область","description":s["desc"]},
              breadcrumbs_ld([("Главная","/"),("Направления","/#services"),(s["h1"],f'/{s["slug"]}/')])]
    if SERVICE_FAQ.get(s["slug"]):
        svc_ld.append({"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in SERVICE_FAQ[s["slug"]]]})
    rel = [a for a in articles if (s["slug"] in ("advokat-po-228","zashchita-po-ugolovnym-delam") and "moratorium" not in a["slug"]) or (s["slug"]=="grazhdanskie-dela" and "moratorium" in a["slug"])]
    write(f'/{s["slug"]}/', head(meta_title(s["h1"],' — Кулевский К.Ю.'), s["desc"], f'/{s["slug"]}/', extra=jsonld(svc_ld)) + f'''
<section class="page-head"><div class="wrap">
 <div class="crumbs"><a href="/">Главная</a> / <a href="/#services">Направления</a></div>
 <h1>{E(s["h1"])}</h1><p class="lead">{E(s["lead"])}</p>
 <div class="hero__cta" style="margin-top:28px"><a class="btn btn--accent" href="#contacts">Оставить заявку</a><a class="btn btn--ghost" href="tel:{PHONE_RAW}">{ICON_PHONE} {PHONE}</a></div>
</div></section>
<section class="section"><div class="wrap content">
 <div class="prose">{s["body"]}
  <h2>Стоимость</h2>{prices_html()}
  {'<div class="calc-promo"><div><b>Калькулятор размера по УК РФ</b><span>Наркотики, кража и мошенничество, взятки, налоги — какая часть статьи и санкция.</span></div><a class="btn btn--line" href="/kalkulyator-razmera/">Открыть калькулятор →</a></div>' if s['slug'] in ('advokat-po-228','zashchita-po-ugolovnym-delam') else ''}
  {('<h2>Частые вопросы</h2><div class="faq" style="margin-top:10px">'+''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q,a in SERVICE_FAQ.get(s["slug"],[]))+'</div>') if SERVICE_FAQ.get(s["slug"]) else ''}
  {('<h2>Если ситуация срочная</h2><div class="sits">'+''.join(f'<a href="/{x["slug"]}/">{E(x["h1"])} →</a>' for x in SITUATIONS)+'</div>') if s["slug"] in ("zashchita-po-ugolovnym-delam","advokat-po-228") else ''}
 </div>
 <aside class="aside">
  <h3>Обсудить ваше дело</h3>
  <p>Позвоните или напишите — адвокат уточнит обстоятельства и скажет, какие документы понадобятся.</p>
  <a class="tel" href="tel:{PHONE_RAW}">{PHONE}</a>
  <a class="btn btn--accent" href="#contacts">Оставить заявку</a>
  <a class="btn btn--ghost" href="{TG}" target="_blank" rel="noopener">{ICON_TG} Telegram</a>
 </aside>
</div></section>
{f"""<section class="section section--alt"><div class="wrap"><span class="eyebrow">Практика</span><h2>Результаты по похожим делам</h2><p class="lead">Ссылки ведут на опубликованные судебные акты. Результат по каждому делу зависит от его обстоятельств.</p><div class="cases" style="margin-top:36px">{''.join(case_html(c) for c in cs)}</div><div class="cases__more"><a class="btn btn--line" href="/#practice">Вся практика</a></div></div></section>""" if cs else ""}
{f"""<section class="section"><div class="wrap"><span class="eyebrow">Статьи</span><h2>Полезно прочитать</h2><div class="posts">{posts_html(rel)}</div></div></section>""" if rel else ""}
''' + contacts_section() + foot())

# ---------- страницы ситуаций ----------
PAM_MAP = {'zaderzhali-rodstvennika':'zaderzhanie','obysk':'obysk','vyzvali-na-dopros':'dopros'}
crim_cases = [c for c in CASES if c[0]=='crim']
for x in SITUATIONS:
    ld = [{"@context":"https://schema.org","@type":"Article","headline":x["h1"],"description":x["desc"],"author":AUTHOR_LD,"dateModified":"-".join(reversed(UPDATED.split("."))),"mainEntityOfPage":f"{SITE}/{x['slug']}/","inLanguage":"ru"},
          breadcrumbs_ld([("Главная","/"),("Уголовная защита","/zashchita-po-ugolovnym-delam/"),(x["h1"],f"/{x['slug']}/")])]
    _fh, _fq = faq_block(x["slug"])
    _fq = _fq or faq_from_html(x["body"])
    if _fq: ld.append(_fq)
    cs = [c for c in crim_cases if ('76.2' in c[3])] if x["slug"]=="sudebnyy-shtraf" else crim_cases[:3]
    write(f'/{x["slug"]}/', head(meta_title(x["h1"],' — адвокат в Санкт-Петербурге'), x["desc"], f'/{x["slug"]}/', "article", jsonld(ld)) + f'''
<section class="page-head"><div class="wrap">
 <div class="crumbs"><a href="/">Главная</a> / <a href="/zashchita-po-ugolovnym-delam/">Уголовная защита</a></div>
 <h1>{E(x["h1"])}</h1><p class="lead">{E(x["lead"])}</p>
 <div class="hero__cta" style="margin-top:28px"><a class="btn btn--accent" href="tel:{PHONE_RAW}">{ICON_PHONE} {PHONE}</a><a class="btn btn--ghost" href="{TG}" target="_blank" rel="noopener">{ICON_TG} Telegram</a></div>
</div></section>
<section class="section"><div class="wrap content">
 <div class="prose">{(lambda pf: f'<a class="pam" href="/assets/docs/pamyatka-{pf}.pdf" download>📄 Скачать памятку для печати (PDF, 1 страница) <span>— сохраните в телефоне или перешлите близким</span></a>' if pf else '')(PAM_MAP.get(x["slug"]))}{x["body"]}
  {_fh}
  <div class="calc-promo"><div><b>Калькулятор размера по УК РФ</b><span>Наркотики, кража и мошенничество, взятки, налоги — какая часть статьи и санкция.</span></div><a class="btn btn--line" href="/kalkulyator-razmera/">Открыть калькулятор →</a></div>
  <p class="disclaimer">Материал носит информационный характер и не заменяет консультацию по конкретной ситуации.</p>
  <h2>Другие ситуации</h2><div class="sits">{''.join(f'<a href="/{y["slug"]}/">{E(y["h1"])} →</a>' for y in SITUATIONS if y is not x)}</div>
 </div>
 <aside class="aside">
  <h3>Нужна помощь сейчас?</h3>
  <p>Выезд адвоката — от 25 000 ₽, консультация — от 5 000 ₽.</p>
  <a class="tel" href="tel:{PHONE_RAW}">{PHONE}</a>
  <a class="btn btn--accent" href="#contacts">Оставить заявку</a>
  <a class="btn btn--ghost" href="{TG}" target="_blank" rel="noopener">{ICON_TG} Telegram</a>
 </aside>
</div></section>
<section class="section section--alt"><div class="wrap"><span class="eyebrow">Практика</span><h2>Примеры дел</h2><div class="cases" style="margin-top:30px">{''.join(case_html(c) for c in cs)}</div><div class="cases__more"><a class="btn btn--line" href="/#practice">Вся практика</a></div></div></section>
''' + contacts_section() + foot())

STEPS_HTML = f''' <div class="steps">
  <div class="step">{STEP_ICONS[0]}<h3>Обращение</h3><p>Звонок, сообщение в Telegram или заявка на сайте. Коротко обсуждаем ситуацию и срочность.</p></div>
  <div class="step">{STEP_ICONS[1]}<h3>Консультация</h3><p>Изучаю документы и обстоятельства, оцениваю риски и возможные варианты.</p></div>
  <div class="step">{STEP_ICONS[2]}<h3>Соглашение</h3><p>Заключаем письменное соглашение: объём работы, стоимость и порядок оплаты.</p></div>
  <div class="step">{STEP_ICONS[3]}<h3>Работа по делу</h3><p>Веду дело лично и держу вас в курсе каждого процессуального шага.</p></div>
 </div>'''
# ---------- главная ----------
cards = ''.join(f'''<a class="card" href="/{s["slug"]}/">{ICONS.get(s["slug"],"")}<div class="card__num">{s["num"]}</div><h3>{E(s["title"])}</h3><p>{E(s["short"])}</p><ul>{''.join(f"<li>{E(b)}</li>" for b in s["bullets"])}</ul><span class="card__more">Подробнее →</span></a>''' for s in SERVICES)
faq_html = ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q,a in FAQ)
faq_ld = {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in FAQ]}
n_crim = sum(1 for c in CASES if c[0] in ('crim','udo'))
write('/', head('Адвокат в Санкт-Петербурге — Кулевский Константин Юрьевич',
 'Адвокат Кулевский К.Ю.: защита по уголовным делам, дела по ст. 228 УК РФ, гражданские и арбитражные споры в Санкт-Петербурге и Ленинградской области. Опыт более 10 лет.',
 '/', extra=jsonld(ORG)+jsonld(faq_ld)+'\n<link rel="preload" as="image" href="/assets/img/hero.webp?v=2" media="(min-width:821px)" type="image/webp">\n<link rel="preload" as="image" href="/assets/img/hero-m.webp?v=3" media="(max-width:820px)" type="image/webp">') + f'''
<section class="hero">
 <div class="wrap"><div class="hero__box">
  <span class="eyebrow">Адвокат · Санкт-Петербург и Ленинградская область</span>
  <h1>Кулевский<br>Константин Юрьевич</h1>
  <p>Защита по уголовным делам, гражданские и арбитражные споры. Адвокат с 2015 года, собственный адвокатский кабинет с 2021 года.</p>
  <div class="hero__cta">
   <a class="btn btn--accent" href="#contacts">Оставить заявку</a>
   <a class="btn btn--ghost" href="{TG}" target="_blank" rel="noopener">{ICON_TG} Написать в Telegram</a>
  </div>
  <a class="hero__phone" href="tel:{PHONE_RAW}">{PHONE}<small>Приём по предварительной записи · консультация от 5 000 ₽</small></a>
  <div class="chips">{''.join(f'<a href="/{x["slug"]}/">{E(x["title"])}</a>' for x in SITUATIONS)}</div>
 </div></div>
</section>
<section class="urgent"><div class="wrap urgent__in">
 <p><b>Задержали близкого человека или идёт обыск?</b> Звоните сразу — выезд адвоката от 25 000 ₽.</p>
 <a class="btn btn--accent" href="tel:{PHONE_RAW}">{ICON_PHONE} {PHONE}</a>
</div></section>
<section class="now"><div class="wrap">
 <span class="eyebrow">Что делать прямо сейчас</span>
 <div class="now__grid">
  <a class="now__card" href="/zaderzhali-rodstvennika/">{svg('<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 11h-6"/>')}<b>Задержали близкого</b><span>Первые 48 часов решают многое: что узнать и что не подписывать.</span><i>Что делать →</i></a>
  <a class="now__card" href="/obysk/">{svg('<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>')}<b>Пришли с обыском</b><span>Ваши права при обыске и что обязательно внести в протокол.</span><i>Что делать →</i></a>
  <a class="now__card" href="/vyzvali-na-dopros/">{svg('<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>')}<b>Вызвали на допрос</b><span>Даже «просто свидетелем» — как подготовиться и когда звать адвоката.</span><i>Что делать →</i></a>
 </div>
</div></section>
<section class="facts"><div class="wrap facts__in">
 <div class="fact"><b>10+ лет</b><span>юридической практики в Петербурге</span></div>
 <div class="fact"><b>С 2015</b><span>адвокат, реестровый № {REG_NUM} — <a href="{REG_LAWYER}" target="_blank" rel="noopener">проверить в реестре</a></span></div>
 <div class="fact"><b>{len(CASES)}+</b><span>опубликованных решений — лишь часть практики</span></div>
 <div class="fact"><b>3 сферы</b><span>уголовные, гражданские и арбитражные дела</span></div>
</div></section>

<section class="section" id="services"><div class="wrap">
 <span class="eyebrow">Направления</span>
 <h2>С чем я помогаю</h2>
 <p class="lead">Веду дела лично — от первой консультации до обжалования судебного решения.</p>
 <div class="cards">{cards}</div>
 <div class="calc-promo"><div><b>Калькулятор размера по УК РФ</b><span>Наркотики, кража и мошенничество, взятки, налоги — какая часть статьи и санкция.</span></div><a class="btn btn--line" href="/kalkulyator-razmera/">Открыть калькулятор →</a></div>
</div></section>

<section class="section section--dark" id="about"><div class="wrap about">
 <figure class="about__photo">{pic("/assets/img/about","Адвокат Кулевский Константин Юрьевич", lazy=True, w=800, h=1147)}<figcaption>Адвокат Кулевский Константин Юрьевич</figcaption></figure>
 <div class="about__text">
  <span class="eyebrow">Об адвокате</span>
  <h2>Ответственность перед теми, кто доверяет свою судьбу</h2>
  <p>Меня зовут Константин Юрьевич Кулевский. Я адвокат с более чем десятилетним опытом работы в Санкт-Петербурге. Окончил Северо-Западный филиал Российской правовой академии Минюста России. С 2015 года имею статус адвоката. Прошёл путь от работы в крупных коллегиях до создания в 2021 году собственного адвокатского кабинета — это позволило сосредоточиться на индивидуальном подходе к каждому делу.</p>
  <p>В уголовных делах, в том числе по ст. 228 УК РФ, я отстаиваю процессуальные права подзащитных и ищу баланс между буквой закона и человеческим фактором. Наказания без реального лишения свободы в ряде дел удалось добиться благодаря глубокому анализу обстоятельств и данных о личности. В гражданских и арбитражных спорах — взыскании долгов, защите прав потребителей — делаю акцент на системной подготовке и чистоте аргументации, что помогает отстоять решения и в вышестоящих инстанциях.</p>
  <p>Даже когда судебная практика неоднозначна, использую все процессуальные возможности: оспариваю процессуальные нарушения, работаю с доказательствами. Адвокатская деятельность — это не только знание закона, но и ответственность перед доверителем, поэтому в работе я сочетаю прагматизм с принципиальностью.</p>
  <ul class="creds">
   <li><b>Образование</b><span>Северо-Западный филиал Российской правовой академии Минюста России</span></li>
   <li><b>Статус</b><span>Адвокат с 2015 года, реестровый № {REG_NUM}, Адвокатская палата Ленинградской области, <a href="{REG_LAWYER}" target="_blank" rel="noopener">реестр адвокатов Ленинградской области</a></span></li>
   <li><b>Кабинет</b><span>Адвокатский кабинет с 2021 года, <a href="{REG_CAB}" target="_blank" rel="noopener">реестр адвокатских образований</a></span></li>
  </ul>
  <a class="btn btn--ghost" href="/ob-advokate/" style="margin-top:26px">Подробнее об адвокате →</a>
 </div>
</div></section>

<section class="section section--alt" id="practice"><div class="wrap">
 <span class="eyebrow">Судебная практика</span>
 <h2>Дела, которые можно проверить</h2>
 <p class="lead">Здесь собрана только часть практики — дела, по которым судебные акты или публикации в СМИ есть в открытом доступе. Под каждым делом — ссылка для проверки. Результат зависит от обстоятельств конкретного дела.</p>
 <div class="filters" role="group" aria-label="Фильтр практики">
  <button data-f="all" aria-pressed="true">Все дела</button>
  <button data-f="crim" aria-pressed="false">Уголовные</button>
  <button data-f="civ" aria-pressed="false">Гражданские</button>
  <button data-f="arb" aria-pressed="false">Арбитраж</button>
  <button data-f="udo" aria-pressed="false">УДО</button>
 </div>
 <div class="cases">{''.join(case_html(c) for c in CASES)}</div>
 <div class="cases__more"><button class="btn btn--line" type="button">Показать все дела</button></div>
 <p style="text-align:center;margin-top:14px"><a href="/praktika/">Вся практика на отдельной странице →</a></p>
</div></section>


{media_html()}

<section class="section"><div class="wrap">
 <span class="eyebrow">Как я работаю</span>
 <h2>Четыре шага от обращения до результата</h2>
 {STEPS_HTML}
</div></section>

<section class="section"><div class="wrap">
 <span class="eyebrow">Статьи</span>
 <h2>Разбираю практику простым языком</h2>
 <div class="posts">{posts_html(articles)}</div>
 <div class="cases__more"><a class="btn btn--line" href="/articles/">Все статьи</a></div>
</div></section>

<section class="section section--alt" id="prices"><div class="wrap">
 <span class="eyebrow">Стоимость</span>
 <h2>Сколько стоит помощь адвоката</h2>
 {prices_html()}
</div></section>

<section class="section"><div class="wrap">
 <span class="eyebrow">Вопросы</span>
 <h2>Частые вопросы</h2>
 <div class="faq">{faq_html}</div>
</div></section>
''' + contacts_section() + foot())

# ---------- страницы дел ----------
SVC_BY_CAT = {'crim':'zashchita-po-ugolovnym-delam','udo':'zashchita-po-ugolovnym-delam','civ':'grazhdanskie-dela','arb':'arbitrazh'}
def mech(c):
    cat,_,title,text,_ = c; t = title+' '+text; out=[]
    if 'ст. 64' in t: out.append(('Наказание ниже низшего предела (ст. 64 УК РФ)','Если суд признаёт исключительными смягчающие обстоятельства — отдельные или в совокупности, он вправе назначить наказание ниже низшего предела санкции, более мягкий вид наказания или не применять обязательное дополнительное наказание.'))
    if 'ст. 73' in t or 'Условн' in title or 'условн' in text.lower() and 'осужден' in text.lower() and cat=='crim':
        out.append(('Условное осуждение (ст. 73 УК РФ)','Суд может постановить считать наказание условным, если придёт к выводу, что исправление возможно без реального отбывания наказания. Осуждённый проходит испытательный срок и исполняет обязанности, возложенные судом. При лишении свободы это возможно, если назначено не более восьми лет.'))
    if '76.2' in t or 'судебн' in t.lower() and 'штраф' in t.lower() and 'прекрат' in t.lower():
        out.append(('Судебный штраф (ст. 76.2 УК РФ)','Лицо, впервые совершившее преступление небольшой или средней тяжести, может быть освобождено от уголовной ответственности с назначением судебного штрафа, если возместило ущерб или иным образом загладило причинённый вред. Дело прекращается, судимости не возникает. Подробнее — на странице <a href="/sudebnyy-shtraf/">о судебном штрафе</a>.'))
    elif 'штраф' in t.lower() and cat=='crim':
        out.append(('Штраф как наказание (ст. 46 УК РФ)','Штраф — самый мягкий вид основного наказания в Уголовном кодексе. Его размер — от 5 000 рублей; суд определяет его с учётом тяжести преступления и имущественного положения осуждённого.'))
    if 'особом порядке' in t:
        out.append(('Особый порядок (гл. 40 УПК РФ)','Если обвиняемый согласен с обвинением и дело рассматривается без исследования доказательств, наказание не может превышать двух третей максимального срока или размера самого строгого вида наказания по статье.'))
    if 'досудебн' in t.lower():
        out.append(('Досудебное соглашение о сотрудничестве (гл. 40.1 УПК РФ)','При выполнении условий соглашения срок или размер наказания не может превышать половины максимального срока или размера наиболее строгого вида наказания по статье (ч. 2 ст. 62 УК РФ).'))
    if cat=='udo':
        out.append(('Условно-досрочное освобождение (ст. 79 УК РФ)','Суд освобождает осуждённого условно-досрочно, если признает, что для исправления он не нуждается в полном отбывании наказания. Учитываются поведение за весь срок, отношение к труду и учёбе, меры по возмещению вреда и мнение администрации колонии.'))
    if cat in ('civ','arb'):
        out.append(('Расходы на представителя','Выигравшая сторона вправе взыскать с проигравшей расходы на представителя в разумных пределах (ст. 100 ГПК РФ, ст. 110 АПК РФ). Для этого нужны соглашение с адвокатом и документы об оплате.'))
    return out

case_pages = []
for c in CASES:
    cat,img,title,text,links = c
    url = case_url(c); court = court_of(c); label = LABEL[title+text]
    ck = title+'|'+court.split()[0] if court else title
    meta = CASE_META.get(ck) or CASE_META.get(title,'')
    det = CASE_DETAILS.get(ck) or CASE_DETAILS.get(title)
    h1 = title
    ttl = meta_title(title, f' — {court}' if court else ' — практика адвоката')
    desc = (text[:150].rsplit(' ',1)[0]+'…') if len(text)>155 else text
    svc = SVC_BY_CAT[cat]; svc_t = SVC_TITLES.get(svc,'')
    if cat=='crim' and ('228' in label): svc='advokat-po-228'; svc_t=SVC_TITLES[svc]
    same = [x for x in CASES if x[0]==cat and x is not c][:3]
    ls = ''.join(f'<li><a href="{E(u)}" target="_blank" rel="noopener nofollow">{E(t_)} ↗</a></li>' for t_,u in links)
    mm = ''.join(f'<h3>{E(h)}</h3><p>{b}</p>' for h,b in mech(c))
    case_img = f"/assets/img/cases/{PHOTO[title+text]}.jpg?v={IMGV}"
    ld = [{"@context":"https://schema.org","@type":"Article","headline":h1,"description":desc,"author":AUTHOR_LD,"publisher":{"@type":"Organization","name":"Адвокатский кабинет Кулевского К.Ю."},"mainEntityOfPage":SITE+url,"image":SITE+case_img,"inLanguage":"ru"},
          breadcrumbs_ld([("Главная","/"),("Практика","/praktika/"),(h1,url)])]
    case_pages.append(url)
    write(url, head(ttl, desc, url, "article", jsonld(ld), og_img=case_img, og_w=720, og_h=400) + f'''
<section class="page-head"><div class="wrap">
 <div class="crumbs"><a href="/">Главная</a> / <a href="/praktika/">Практика</a></div>
 <span class="eyebrow">{CAT[cat]} · {E(label)}</span>
 <h1 style="font-size:clamp(28px,4vw,46px);max-width:920px">{E(h1)}</h1>
 {f'<p class="lead">{E(court)}</p>' if court else ''}
</div></section>
<section class="section"><div class="wrap content">
 <article class="prose">
  <figure>{pic("/assets/img/cases/"+PHOTO[title+text], h1, lazy=False, w=720, h=400)}</figure>
  <h2>Суть дела и результат</h2>
  <p>{E(text)}</p>
  {('<p class="meta-line">'+E(meta)+'</p>') if meta else ''}
  {('<h2>Подробности</h2>'+''.join('<p>'+E(x)+'</p>' for x in det)) if det else ''}
  {(lambda ph: f'<figure class="case-photo">{pic("/assets/img/cases/"+ph[0], ph[1], w=ph[2], h=ph[3])}<figcaption>{E(ph[1])}</figcaption></figure>' if ph else '')(CASE_PHOTOS.get(title))}
  <h2>Документы для проверки</h2>
  <ul>{ls}</ul>
  {('<h2>Что важно знать</h2>'+mm) if mm else ''}
  <p class="disclaimer">Сведения о доверителе не раскрываются. Результат по каждому делу зависит от его обстоятельств и не означает, что такой же исход возможен в другом деле.</p>
  <h2>Похожие дела</h2><div class="sits">{''.join(f'<a href="{case_url(x)}">{E(x[2])} →</a>' for x in same)}<a href="/{svc}/">{E(svc_t)} — подробнее и стоимость →</a></div>
 </article>
 <aside class="aside">
  <h3>Похожая ситуация?</h3>
  <p>Консультация — от 5 000 ₽, выезд адвоката — от 25 000 ₽.</p>
  <a class="tel" href="tel:{PHONE_RAW}">{PHONE}</a>
  <a class="btn btn--accent" href="#contacts">Оставить заявку</a>
  <a class="btn btn--ghost" href="{TG}" target="_blank" rel="noopener">{ICON_TG} Telegram</a>
 </aside>
</div></section>
''' + contacts_section() + foot())

FILTERS = '''<div class="filters" role="group" aria-label="Фильтр практики">
  <button data-f="all" aria-pressed="true">Все дела</button>
  <button data-f="crim" aria-pressed="false">Уголовные</button>
  <button data-f="civ" aria-pressed="false">Гражданские</button>
  <button data-f="arb" aria-pressed="false">Арбитраж</button>
  <button data-f="udo" aria-pressed="false">УДО</button>
 </div>'''
write('/praktika/', head('Судебная практика адвоката Кулевского К.Ю. — дела с судебными актами',
 'Уголовные, гражданские и арбитражные дела адвоката Кулевского К.Ю. в Санкт-Петербурге и Ленинградской области: результат и ссылки на судебные акты для проверки.','/praktika/', extra=jsonld(breadcrumbs_ld([("Главная","/"),("Практика","/praktika/")]))) + f'''
<section class="page-head"><div class="wrap">
 <div class="crumbs"><a href="/">Главная</a> / Практика</div>
 <h1>Судебная практика</h1>
 <p class="lead">Часть дел, по которым судебные акты или публикации есть в открытом доступе. У каждого дела — ссылка для проверки. Результат зависит от обстоятельств конкретного дела.</p>
</div></section>
<section class="section section--alt"><div class="wrap">
 {FILTERS}
 <div class="cases" data-all="1">{''.join(case_html(c) for c in CASES)}</div>
</div></section>
''' + contacts_section() + foot())

# ---------- об адвокате ----------
GAL=[('femida-nevsky-2015','Фемида, Невский районный суд, 2015'),('femida-nevsky-2016','Фемида, Невский районный суд, 2016'),('femida-9aas','Фемида, Девятый арбитражный апелляционный суд'),('gorsud','Санкт-Петербургский городской суд'),('femida-oblsud','Фемида, Ленинградский областной суд, 2023'),('oblsud-zal','Ленинградский областной суд, 2024'),('oblsud','Ленинградский областной суд, 2023'),('nevsky-sud','Невский районный суд Санкт-Петербурга'),('udostoverenie','Удостоверение адвоката')]
GALLERY=''.join(f'<figure>{pic("/assets/img/gallery/"+n, c, w=600, h=600)}<figcaption>{E(c)}</figcaption></figure>' for n,c in GAL)
TOP = [c for c in CASES if any(k in c[2] for k in ('7 лет вместо','госизмен','каршеринг','условно-досрочн','Апелляция взыскала'))][:5]
person_ld = {"@context":"https://schema.org","@type":"ProfilePage","mainEntity":{"@type":"Person","name":"Кулевский Константин Юрьевич","jobTitle":"Адвокат","identifier":"Реестровый номер "+REG_NUM,
 "alumniOf":"Северо-Западный филиал Российской правовой академии Минюста России","memberOf":"Адвокатская палата Ленинградской области",
 "worksFor":{"@type":"LegalService","name":"Адвокатский кабинет Кулевского К.Ю.","url":SITE,"telephone":PHONE_RAW,"address":ADDRESS},
 "url":SITE+"/ob-advokate/","image":SITE+"/assets/img/about.jpg","sameAs":[TG,REG_LAWYER]}}
write('/ob-advokate/', head('Адвокат Кулевский Константин Юрьевич — об адвокате, опыт и статус',
 'Адвокат Кулевский Константин Юрьевич: в статусе адвоката с 2015 года, реестровый № 47/1915 (АП Ленинградской области), адвокатский кабинет в Санкт-Петербурге. Образование, практика, публикации в СМИ.',
 '/ob-advokate/', "profile", jsonld([person_ld, breadcrumbs_ld([("Главная","/"),("Об адвокате","/ob-advokate/")])])) + f'''
<section class="page-head"><div class="wrap">
 <div class="crumbs"><a href="/">Главная</a> / Об адвокате</div>
 <h1>Кулевский Константин Юрьевич</h1>
 <p class="lead">Адвокат с 2015 года · реестровый № {REG_NUM} · Адвокатская палата Ленинградской области</p>
</div></section>
<section class="section section--dark"><div class="wrap about">
 <figure class="about__photo">{pic("/assets/img/about","Адвокат Кулевский Константин Юрьевич", lazy=False, w=800, h=1147)}</figure>
 <div class="about__text">
  <span class="eyebrow">Обо мне</span>
  <h2>Ответственность перед теми, кто доверяет свою судьбу</h2>
  <p>Окончил Северо-Западный филиал Российской правовой академии Минюста России. С 2015 года имею статус адвоката. Работал в крупных коллегиях, в 2021 году учредил собственный адвокатский кабинет — это позволило вести каждое дело лично и сосредоточиться на индивидуальном подходе.</p>
  <p>Основное направление — защита по уголовным делам: дела о наркотиках (ст. 228, 228.1 УК РФ), мошенничество, компьютерные и экономические преступления, тяжкие и особо тяжкие обвинения, обжалование приговоров, условно-досрочное освобождение. Веду также гражданские и арбитражные споры: взыскание долгов, неустойки, защита прав потребителей.</p>
  <p>Даже когда практика неоднозначна, использую все процессуальные возможности: оспариваю нарушения, работаю с доказательствами, готовлю позицию к апелляции заранее. Адвокатская деятельность — это знание закона и ответственность перед доверителем, поэтому в работе сочетаю прагматизм с принципиальностью.</p>
  <ul class="creds">
   <li><b>Образование</b><span>Северо-Западный филиал Российской правовой академии Минюста России</span></li>
   <li><b>Статус</b><span>Адвокат с 2015 года, реестровый № {REG_NUM}, <a href="{REG_LAWYER}" target="_blank" rel="noopener">проверить в реестре адвокатов</a></span></li>
   <li><b>Кабинет</b><span>Адвокатский кабинет с 2021 года, <a href="{REG_CAB}" target="_blank" rel="noopener">реестр адвокатских образований</a></span></li>
   <li><b>Где работаю</b><span>Суды Санкт-Петербурга и Ленинградской области, следственные органы, апелляция и кассация</span></li>
  </ul>
  <figure class="about__event">{pic("/assets/img/advokat-100let","Адвокат Кулевский на выставке к 100-летию Ленинградско-Петербургской адвокатуры", w=600, h=724)}<figcaption>На выставке к 100-летию Ленинградско-Петербургской адвокатуры, 2023</figcaption></figure>
 </div>
</div></section>
<section class="section section--alt"><div class="wrap">
 <span class="eyebrow">Суды, в которых я работаю</span><h2>Моя коллекция Фемид</h2>
 <p class="lead">Много лет фотографирую статуи Фемиды и здания судов, в которых веду дела. Несколько снимков из этой коллекции.</p>
 <div class="gallery">{GALLERY}</div>
</div></section>
<section class="section"><div class="wrap">
 <span class="eyebrow">Направления</span><h2>С чем я помогаю</h2>
 <div class="cards" style="margin-top:30px">{cards}</div>
</div></section>
<section class="section section--alt"><div class="wrap">
 <span class="eyebrow">Практика</span><h2>Дела, которые можно проверить</h2>
 <div class="cases" data-all="1" style="margin-top:30px">{''.join(case_html(c) for c in TOP)}</div>
 <div class="cases__more"><a class="btn btn--line" href="/praktika/">Вся практика — {len(CASES)} {plural(len(CASES),"дело","дела","дел")}</a></div>
</div></section>
''' + media_html() + f'''
<section class="section"><div class="wrap">
 <span class="eyebrow">Как я работаю</span><h2>Четыре шага от обращения до результата</h2>
 {STEPS_HTML}
</div></section>
''' + contacts_section() + foot())

# ---------- политика и согласие ----------
def legal(path, title, body):
    write(path, head(title+' — адвокат Кулевский К.Ю.', title+' на сайте kulevsky.ru', path) + f'''
<section class="page-head"><div class="wrap"><div class="crumbs"><a href="/">Главная</a> / {E(title)}</div><h1 style="font-size:clamp(28px,3.6vw,42px)">{E(title)}</h1></div></section>
<section class="section"><div class="wrap"><div class="prose">{body}</div></div></section>''' + foot())

OPER = f'адвокат Кулевский Константин Юрьевич (реестровый номер {REG_NUM}), учредивший Адвокатский кабинет Кулевского Константина Юрьевича (Адвокатская палата Ленинградской области), адрес для корреспонденции: {ADDRESS}, e-mail: {EMAIL}'
OPER_DAT = f'адвокату Кулевскому Константину Юрьевичу (реестровый номер {REG_NUM}), учредившему Адвокатский кабинет Кулевского Константина Юрьевича (Адвокатская палата Ленинградской области), адрес для корреспонденции: {ADDRESS}, e-mail: {EMAIL}'
legal('/policy/','Политика обработки персональных данных', f'''
<p><i>Редакция от {POLICY_DATE}</i></p>
<h2>1. Общие положения</h2>
<p>1.1. Настоящая Политика определяет порядок обработки и меры по защите персональных данных посетителей сайта kulevsky.ru (далее — Сайт) и разработана в соответствии с Федеральным законом от 27.07.2006 № 152-ФЗ «О персональных данных».</p>
<p>1.2. Оператор персональных данных — {OPER} (далее — Оператор).</p>
<p>1.3. Политика является общедоступной и размещена на Сайте по адресу kulevsky.ru/policy/.</p>
<h2>2. Какие данные обрабатываются</h2>
<ul>
<li>имя (если указано), номер телефона, текст сообщения, которые пользователь вводит в форму заявки;</li>
<li>данные, которые пользователь сообщает при обращении по телефону, электронной почте или в мессенджерах;</li>
<li>технические данные: cookie, IP-адрес, сведения о браузере и устройстве, страницы посещения — только при согласии пользователя на использование сервиса Яндекс.Метрика.</li>
</ul>
<p>Оператор не запрашивает через Сайт специальные категории персональных данных и биометрические данные. Пользователю не следует сообщать в форме сведения, которые он не готов передать по открытому каналу связи.</p>
<h2>3. Цели обработки</h2>
<ul>
<li>связь с пользователем по его обращению, ответ на заявку, согласование консультации;</li>
<li>подготовка к заключению соглашения об оказании юридической помощи;</li>
<li>анализ посещаемости и улучшение работы Сайта (обезличенная статистика Яндекс.Метрики).</li>
</ul>
<h2>4. Правовые основания</h2>
<p>Согласие субъекта персональных данных (п. 1 ч. 1 ст. 6 Закона № 152-ФЗ), а также необходимость принятия мер по запросу субъекта до заключения договора (п. 5 ч. 1 ст. 6). Согласие на обработку данных из формы оформляется отдельно — <a href="/soglasie/">текст согласия</a>.</p>
<h2>5. Порядок и сроки обработки</h2>
<p>5.1. Действия с данными: сбор, запись, систематизация, накопление, хранение, уточнение, использование, удаление, уничтожение. Обработка ведётся с использованием средств автоматизации и без них.</p>
<p>5.2. Запись, систематизация, накопление, хранение, уточнение и извлечение персональных данных граждан Российской Федерации осуществляются с использованием баз данных, находящихся на территории Российской Федерации (ч. 5 ст. 18 Закона № 152-ФЗ).</p>
<p>5.3. Данные заявки хранятся до достижения цели обработки, но не более 1 года с момента обращения, если с пользователем не заключено соглашение, либо до отзыва согласия. После этого данные уничтожаются.</p>
<p>5.4. Оператор не передаёт персональные данные третьим лицам, за исключением случаев, предусмотренных законом, и не осуществляет их трансграничную передачу. Для работы Сайта используются услуги хостинг-провайдера на территории РФ; статистика посещений обрабатывается ООО «Яндекс» при согласии пользователя.</p>
<p>5.5. Сведения, сообщённые адвокату в связи с оказанием юридической помощи, составляют адвокатскую тайну и охраняются в соответствии со ст. 8 Федерального закона № 63-ФЗ «Об адвокатской деятельности и адвокатуре в Российской Федерации».</p>
<h2>6. Cookie и Яндекс.Метрика</h2>
<p>Сайт использует сервис веб-аналитики Яндекс.Метрика только после того, как пользователь нажал «Принять» в уведомлении о cookie. Пользователь может отказаться, нажав «Отклонить», а также удалить cookie и запретить их сохранение в настройках браузера.</p>
<h2>7. Права пользователя</h2>
<p>Пользователь вправе получить сведения об обработке своих данных, потребовать их уточнения, блокирования или уничтожения, отозвать согласие, обжаловать действия Оператора в Роскомнадзоре или суде. Запросы направляются на {EMAIL} или по адресу для корреспонденции. Оператор отвечает в срок, установленный Законом № 152-ФЗ (10 рабочих дней с возможностью продления).</p>
<h2>8. Меры защиты</h2>
<p>Оператор принимает правовые, организационные и технические меры для защиты данных: передача формы по защищённому протоколу HTTPS, ограничение доступа к данным, защита учётных записей хостинга и почты, удаление данных по истечении срока хранения.</p>
<h2>9. Заключительные положения</h2>
<p>Оператор вправе вносить изменения в Политику. Новая редакция действует с момента размещения на Сайте.</p>
''')
legal('/soglasie/','Согласие на обработку персональных данных', f'''
<p>Отправляя заявку на сайте kulevsky.ru, я свободно, своей волей и в своём интересе даю конкретное, предметное, информированное, сознательное и однозначное согласие оператору — {OPER_DAT} — на обработку моих персональных данных на следующих условиях.</p>
<p><b>Перечень данных:</b> имя (если указано), номер телефона, сведения, указанные мной в тексте сообщения.</p>
<p><b>Цели:</b> связь со мной по моему обращению, ответ на заявку, согласование консультации и подготовка к заключению соглашения об оказании юридической помощи.</p>
<p><b>Действия:</b> сбор, запись, систематизация, накопление, хранение, уточнение, использование, удаление, уничтожение — с использованием средств автоматизации и без них. Передача третьим лицам и трансграничная передача не осуществляются.</p>
<p><b>Срок:</b> согласие действует до достижения целей обработки, но не более 1 года, либо до его отзыва.</p>
<p><b>Отзыв:</b> я могу отозвать согласие, направив письмо на {EMAIL}. Отзыв не влияет на законность обработки, проведённой до него.</p>
<p>Я ознакомлен(а) с <a href="/policy/">Политикой обработки персональных данных</a>.</p>
''')

# ---------- 404 ----------
open(OUT+'/404.html','w',encoding='utf-8').write(head('Страница не найдена','Страница не найдена','/404.html').replace('<link rel="canonical" href="https://kulevsky.ru/404.html">','<meta name="robots" content="noindex">') + f'''
<section class="page-head" style="padding:120px 0"><div class="wrap"><span class="eyebrow">Ошибка 404</span><h1>Страница не найдена</h1><p class="lead">Возможно, она переехала. Перейдите на главную или позвоните: <a href="tel:{PHONE_RAW}" style="color:#fff">{PHONE}</a></p><div class="hero__cta" style="margin-top:28px"><a class="btn btn--accent" href="/">На главную</a></div></div></section>''' + foot())


# ---------- калькулятор размеров ----------
from calc import DRUGS, DRUG_SANCT, MONEY
CALC_URL = '/kalkulyator-razmera/'
_calc_data = json.dumps({"drugs":DRUGS,"ds":DRUG_SANCT,"money":MONEY}, ensure_ascii=False)
_calc_faq = [
 ("Как определяется размер наркотика — по чистому веществу или по смеси?",
  "По массе всей смеси, если наркотическое средство из списка I входит в её состав, независимо от его содержания (постановление Правительства РФ № 1002). Для марихуаны и масла каннабиса — масса после высушивания."),
 ("Что делать, если масса близка к порогу?",
  "Проверить экспертизу: как взвешивали, высушивали ли вещество, учтена ли упаковка, нет ли расхождения между справкой об исследовании и заключением эксперта. Разница в долю грамма меняет часть статьи."),
 ("Кто решает, значительный ли ущерб гражданину?",
  "Суд — с учётом имущественного положения потерпевшего (дохода, иждивенцев, значимости вещи), но не менее 5 000 рублей (примечание 2 к ст. 158 УК РФ)."),
 ("Как считается срок апелляции на приговор?",
  "15 суток со дня постановления приговора, а для осуждённого под стражей — со дня вручения ему копии приговора (ч. 1 ст. 389.4 УПК РФ). Если последний день выпадает на нерабочий день, срок переносится на следующий рабочий (ч. 2 ст. 128 УПК РФ)."),
 ("Можно ли восстановить пропущенный срок обжалования?",
  "Да, если причина пропуска уважительная: болезнь, позднее получение копии решения и т. п. Ходатайство о восстановлении подаётся в суд, вынесший решение (ст. 389.5 УПК РФ, ст. 112 ГПК РФ, ст. 117 АПК РФ)."),
 ("Можно ли избежать ответственности по налоговым статьям?",
  "Лицо, впервые совершившее преступление по ст. 198 или 199 УК РФ, освобождается от уголовной ответственности, если полностью возместит ущерб бюджету (ст. 76.1 УК РФ)."),
]
_calc_ld = [{"@context":"https://schema.org","@type":"WebApplication","name":"Калькулятор размера наркотиков и ущерба по УК РФ","url":SITE+CALC_URL,"applicationCategory":"UtilityApplication","operatingSystem":"Any","inLanguage":"ru","author":AUTHOR_LD,"offers":{"@type":"Offer","price":"0","priceCurrency":"RUB"}},
            {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in _calc_faq]},
            breadcrumbs_ld([("Главная","/"),("Уголовная защита","/zashchita-po-ugolovnym-delam/"),("Калькулятор размера и сроков по УК и УПК РФ",CALC_URL)])]
write(CALC_URL, head('Калькулятор размера и сроков: наркотики, ущерб, взятки, налоги, апелляция, давность, судимость', 'Какой размер по УК РФ (ст. 228, 158, 159, 198, 199, 290) и какая часть статьи; до какого числа подать апелляцию и кассацию, когда истекает давность и погашается судимость. Бесплатно.', CALC_URL, "website", jsonld(_calc_ld)) + f"""
<section class="page-head"><div class="wrap">
 <div class="crumbs"><a href="/">Главная</a> / <a href="/zashchita-po-ugolovnym-delam/">Уголовная защита</a></div>
 <h1>Калькулятор размера и сроков по УК и УПК РФ</h1>
 <p class="lead">Размер наркотиков и ущерба — какая часть статьи и санкция. Сроки — до какого числа подать апелляцию или кассацию, когда истекает давность и погашается судимость.</p>
</div></section>
<section class="section"><div class="wrap content">
 <div class="prose">
  <div class="calc" id="calc">
   <div class="calc__tabs" role="tablist">
    <button type="button" class="calc__tab is-on" data-tab="drug" role="tab" aria-selected="true">Наркотики</button>
    <button type="button" class="calc__tab" data-tab="money" role="tab" aria-selected="false">Деньги: ущерб, взятка, налоги</button>
    <button type="button" class="calc__tab" data-tab="term" role="tab" aria-selected="false">Сроки</button>
   </div>
   <div class="calc__pane" data-pane="drug">
    <label>Вещество<select id="c-drug"></select></label>
    <label>Масса, граммов<input id="c-mass" type="number" inputmode="decimal" min="0" step="any" placeholder="например, 1,2"></label>
   </div>
   <div class="calc__pane" data-pane="money" hidden>
    <label>Статья<select id="c-art"></select></label>
    <label>Сумма, рублей<input id="c-sum" type="number" inputmode="numeric" min="0" step="any" placeholder="например, 300000"></label>
   </div>
   <div class="calc__pane calc__pane--term" data-pane="term" hidden>
    <label>Что посчитать<select id="c-term">
     <option value="appeal_crim">Апелляция на приговор (уголовное дело)</option>
     <option value="appeal_civ">Апелляция на решение суда (гражданское дело)</option>
     <option value="appeal_arb">Апелляция в арбитражном суде</option>
     <option value="cass_crim">Кассация по уголовному делу</option>
     <option value="cass_civ">Кассация по гражданскому делу</option>
     <option value="limit">Срок давности привлечения к ответственности</option>
     <option value="record">Когда погасится судимость</option>
     <option value="detain">Сколько могут держать после задержания</option>
    </select></label>
    <label id="c-sub-wrap" hidden><span id="c-sub-label">Категория</span><select id="c-sub"></select></label>
    <label><span id="c-date-label">Дата</span><input id="c-date" type="date"></label>
    <label id="c-time-wrap" hidden>Время задержания<input id="c-time" type="time"></label>
   </div>
   <div class="calc__res" id="c-res" aria-live="polite"><p class="calc__hint">Введите значение — результат появится здесь.</p></div>
   <p class="calc__note">Пороги сверены {UPDATED}: постановление Правительства РФ от 01.10.2012 № 1002; примечания к ст. 158, 159, 198, 199, 290 УК РФ (в ред. Федерального закона от 06.04.2024 № 79-ФЗ). Сроки — по ст. 128, 389.4, 401.3 УПК РФ, ст. 321, 376.1 ГПК РФ, ст. 259 АПК РФ, ст. 78 и 86 УК РФ; учитываются выходные и основные праздники, но не переносы рабочих дней. Калькулятор не учитывает другие признаки (группа лиц, способ, места сбыта) и не заменяет консультацию.</p>
  </div>
  <h2>Как пользоваться результатом</h2>
  <p>Размер — один из главных признаков, от которого зависит часть статьи и срок. Но квалификацию определяют и другие обстоятельства: цель (хранение или сбыт), группа лиц, способ совершения, роль каждого участника. Поэтому результат калькулятора — ориентир для разговора с адвокатом, а не прогноз приговора.</p>
  <p>Если масса или сумма близки к порогу, особенно важно проверить экспертизу и расчёт: ошибка во взвешивании, учёт упаковки или неверная оценка имущества могут изменить часть статьи.</p>
  <h2>Частые вопросы</h2>
  <div class="faq" style="margin-top:10px">{''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q,a in _calc_faq)}</div>
  <p class="disclaimer">Калькулятор носит справочный характер. Пороговые значения могут меняться — проверяйте действующую редакцию закона. Оценка конкретного дела возможна только после изучения материалов.</p>
 </div>
 <aside class="aside">
  <h3>Нужна оценка вашего дела?</h3>
  <p>Консультация — от 5 000 ₽, выезд адвоката — от 25 000 ₽.</p>
  <a class="tel" href="tel:{PHONE_RAW}">{PHONE}</a>
  <a class="btn btn--accent" href="#contacts">Оставить заявку</a>
  <a class="btn btn--ghost" href="{TG}" target="_blank" rel="noopener">{ICON_TG} Telegram</a>
 </aside>
</div></section>
<script>window.CALC={_calc_data};</script>
<script src="/assets/js/calc.js?v={CALC_JS_V}" defer></script>
""" + contacts_section() + foot())

# ---------- sitemap, robots ----------
def git_date(rel):
    try:
        out = subprocess.check_output(['git', 'log', '-1', '--format=%cs', '--', rel], text=True, stderr=subprocess.DEVNULL).strip()
        if out: return out
    except Exception:
        pass
    return TODAY

D_ART, D_DATA, D_CALC, D_BUILD = git_date('build/articles.py'), git_date('build/data.py'), git_date('build/calc.py'), git_date('build/build.py')
urls_dates = (
    [('/', max(D_DATA, D_BUILD)), ('/articles/', D_ART), ('/praktika/', D_DATA), ('/ob-advokate/', D_DATA), (CALC_URL, D_CALC)]
    + [(u, D_DATA) for u in case_pages]
    + [(f'/{s["slug"]}/', D_DATA) for s in SERVICES]
    + [(f'/{x["slug"]}/', D_DATA) for x in SITUATIONS]
    + [(f'/{a["slug"]}/', D_ART) for a in articles]
    + [('/policy/', D_BUILD), ('/soglasie/', D_BUILD)]
)
open(OUT+'/sitemap.xml','w',encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f' <url><loc>{SITE}{u}</loc><lastmod>{lm}</lastmod></url>\n' for u,lm in urls_dates)+'</urlset>\n')
open(OUT+'/robots.txt','w').write(f'User-agent: *\nDisallow: /send.php\nDisallow: /config.php\n\nSitemap: {SITE}/sitemap.xml\n')
print('pages:',len(urls_dates)+1)
