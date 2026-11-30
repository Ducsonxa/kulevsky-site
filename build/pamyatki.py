# Памятки для печати (A4, одна страница). Запуск: python3 build/pamyatki.py
# Нужен Google Chrome и playwright; результат — site/assets/docs/pamyatka-*.pdf
import os, html
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'site', 'assets', 'docs')
os.makedirs(OUT, exist_ok=True)
E = html.escape

PAM = {
 "zaderzhanie": {
  "title": "Если задержали вас или близкого",
  "lead": "Первые 48 часов — самые важные. Сохраните эту памятку в телефоне или распечатайте.",
  "blocks": [
   ("Права задержанного", [
     "Защитник — с момента фактического задержания (п. 3 ч. 3 ст. 49 УПК РФ). До первого допроса — свидание с адвокатом наедине.",
     "Не свидетельствовать против себя и близких (ст. 51 Конституции РФ). Подозреваемый вправе вообще отказаться от показаний.",
     "О задержании не позднее 12 часов сообщают близким — или дают позвонить самому (ст. 96 УПК РФ).",
     "Без решения суда — не более 48 часов (ст. 94 УПК РФ). Суд может продлить ещё на 72 часа.",
   ]),
   ("Что делать родственникам", [
     "Узнать, где находится задержанный: дежурная часть отдела полиции или 112.",
     "Сразу связаться с адвокатом: соглашение в пользу задержанного может заключить родственник.",
     "Собрать документы к суду по мере пресечения: паспорт, справки с работы и о здоровье, документы на детей и иждивенцев, характеристики; для домашнего ареста — документы на жильё и согласие собственника.",
   ]),
   ("Чего не делать", [
     "Не подписывать протоколы и «объяснения», не прочитав их и без адвоката.",
     "Не передавать деньги посредникам, обещающим «решить вопрос», — это может стать новым уголовным делом.",
     "Не сообщать пароли от телефона без консультации с адвокатом.",
   ]),
  ],
 },
 "obysk": {
  "title": "Если пришли с обыском",
  "lead": "Препятствовать обыску нельзя, но у вас есть права — и их соблюдение важно для всего дела.",
  "blocks": [
   ("Ваши права", [
     "Ознакомиться с решением суда или постановлением следователя об обыске. Обыск в жилище — по решению суда (п. 5 ч. 2 ст. 29 УПК РФ), в неотложных случаях — с последующей проверкой судом (ч. 5 ст. 165 УПК РФ).",
     "Пригласить адвоката: он вправе присутствовать при обыске (ч. 11 ст. 182 УПК РФ). Сразу позвоните и сообщите об этом следователю.",
     "Обыск — с понятыми или с видеозаписью (ст. 170 УПК РФ).",
     "Получить копию протокола (ч. 15 ст. 182 УПК РФ).",
     "Не давать объяснений против себя и близких (ст. 51 Конституции РФ).",
   ]),
   ("Во время обыска", [
     "Следите, откуда что изымают; всё изъятое должно быть перечислено с количеством и признаками.",
     "Прочитайте протокол целиком. Замечания (подброс, порядок изъятия, отказ в адвокате) — письменно в протокол до подписи.",
   ]),
   ("Чего не делать", [
     "Не препятствовать обыску и не прятать предметы.",
     "Не подписывать протокол, не прочитав его, и не сообщать пароли от телефонов без адвоката.",
     "Не обсуждать обстоятельства дела с сотрудниками «неофициально».",
   ]),
  ],
 },
 "dopros": {
  "title": "Если вызвали на допрос",
  "lead": "Даже если вызывают «просто как свидетеля» или «на беседу», к допросу стоит подготовиться.",
  "blocks": [
   ("Ваши права", [
     "Свидетель вправе прийти с адвокатом (п. 6 ч. 4 ст. 56 УПК РФ); подозреваемый и обвиняемый — с защитником.",
     "Не свидетельствовать против себя, супруга и близких родственников (ст. 51 Конституции РФ).",
     "Подозреваемый и обвиняемый вправе вообще отказаться от показаний.",
     "Прочитать протокол и внести в него замечания до подписи.",
   ]),
   ("Как подготовиться", [
     "Выясните статус: свидетель, подозреваемый или обвиняемый — он указан в повестке или его можно уточнить у следователя.",
     "Обсудите с адвокатом, о чём могут спросить, и какие документы взять.",
     "На допросе отвечайте только на заданный вопрос; если не помните — так и скажите.",
   ]),
   ("Если не можете прийти", [
     "Сообщите следователю заранее и укажите причину. При неявке без уважительной причины возможны привод (ст. 113 УПК РФ) и денежное взыскание.",
   ]),
  ],
 },
}

CSS = """
@font-face{font-family:Forum;src:url(file:///home/claude/kulevsky-site/site/assets/fonts/forum.woff) format("woff")}
@page{size:A4;margin:14mm 14mm 12mm}
*{box-sizing:border-box}
body{font-family:'Inter','Segoe UI',Arial,sans-serif;color:#141416;font-size:12.5pt;line-height:1.5;margin:0}
.top{display:flex;align-items:center;justify-content:space-between;border-bottom:2px solid #141416;padding-bottom:9px;margin-bottom:14px}
.logo{display:flex;align-items:center;gap:10px}
.mark{width:34px;height:34px;border:1.5px solid #141416;display:flex;align-items:center;justify-content:center;font:700 19px Georgia,serif;position:relative}
.mark:after{content:"";position:absolute;bottom:6px;left:9px;right:9px;height:2px;background:#a61620}
.name b{display:inline-flex;flex-direction:column;font:400 15pt/1 Forum,Georgia,serif;letter-spacing:.2em}
.name b svg{width:calc(100% - .2em);height:5px;margin:3px 0 3px}
.name span{display:block}
.name span{font-size:8.5pt;color:#666}
.tel{text-align:right}.tel b{display:block;font-size:15pt;color:#a61620}.tel span{font-size:8.5pt;color:#666}
h1{font:700 27pt/1.15 Georgia,serif;margin:4px 0 6px}
.lead{font-size:13pt;color:#444;margin:0 0 12px}
h2{font:700 15pt Georgia,serif;margin:18px 0 7px;color:#a61620}
ul{margin:0;padding-left:16px}li{margin:0 0 6px}
.call{margin-top:22px;border:2px solid #a61620;border-radius:6px;padding:10px 14px;display:flex;justify-content:space-between;align-items:center;gap:14px}
.call b{font-size:12pt}.call .num{font-size:17pt;font-weight:700;color:#a61620;white-space:nowrap}
.foot{margin-top:10px;font-size:7.8pt;color:#777;border-top:1px solid #ddd;padding-top:6px}
"""

def page(p):
    blocks = ''.join(f'<h2>{E(h)}</h2><ul>' + ''.join(f'<li>{E(x)}</li>' for x in items) + '</ul>' for h, items in p["blocks"])
    return f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<div class="top"><div class="logo"><div class="name"><b>КУЛЕВСКИЙ<svg viewBox="0 0 200 16" preserveAspectRatio="none"><path d="M4 12 C40 3 70 15 110 9 S170 4 196 6" fill="none" stroke="#a61620" stroke-width="1.6" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg></b><span>Адвокат · Санкт-Петербург и Ленинградская область</span></div></div>
<div class="tel"><b>+7 (981) 818-01-14</b><span>kulevsky.ru · t.me/kulevsky</span></div></div>
<h1>{E(p["title"])}</h1><p class="lead">{E(p["lead"])}</p>
{blocks}
<div class="call"><div><b>Нужен адвокат прямо сейчас?</b><br>Звоните или пишите в Telegram — выезд по Санкт-Петербургу и Ленинградской области.</div><div class="num">+7 (981) 818-01-14</div></div>
<div class="foot">Адвокат Кулевский Константин Юрьевич, реестровый № 47/1915, Адвокатская палата Ленинградской области. Памятка носит информационный характер и не заменяет консультацию по конкретной ситуации. Актуально на ноябрь 2026 г.</div>
</body></html>"""

if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        pg = b.new_page()
        for slug, p in PAM.items():
            pg.set_content(page(p), wait_until='load')
            pg.pdf(path=os.path.join(OUT, f'pamyatka-{slug}.pdf'), format='A4', print_background=True, prefer_css_page_size=True)
            print('ok', slug)
        b.close()
