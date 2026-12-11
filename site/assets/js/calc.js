/* Калькулятор размера по УК РФ — kulevsky.ru. Данные: window.CALC (build/calc.py). */
var __sent={};function calcTrack(k,v){var key=k+'|'+v;if(__sent[key])return;__sent[key]=1;var o={calc:{}};o.calc[k]=v;if(window.ymp)window.ymp(o);else if(window.ym){try{ym(96344937,'params',o);}catch(_){}}}
(function () {
  var C = window.CALC; if (!C) return;
  var $ = function (id) { return document.getElementById(id); };
  var res = $('c-res'), selD = $('c-drug'), selA = $('c-art'), mass = $('c-mass'), sum = $('c-sum');
  var mode = 'drug';
  var num = function (v) { return parseFloat(String(v).replace(/\s/g, '').replace(',', '.')); };
  var fmt = function (n) { return n.toLocaleString('ru-RU', { maximumFractionDigits: 4 }); };
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };

  C.drugs.forEach(function (d, i) { var o = document.createElement('option'); o.value = i; o.textContent = d[0]; selD.appendChild(o); });
  C.money.forEach(function (m, i) { var o = document.createElement('option'); o.value = i; o.textContent = m[0]; selA.appendChild(o); });

  function hint() { res.innerHTML = '<p class="calc__hint">Введите значение — результат появится здесь.</p>'; }

  function drug() {
    var d = C.drugs[selD.value], g = num(mass.value);
    if (!(g > 0)) return hint();
    var k = g > d[3] ? 'xl' : g > d[2] ? 'large' : g > d[1] ? 'sig' : 'none';
    var s = C.ds[k]; calcTrack('наркотики', d[0]);
    var scale = '<ul class="calc__scale">' +
      '<li' + (k === 'sig' ? ' class="on"' : '') + '>значительный — свыше ' + fmt(d[1]) + ' г</li>' +
      '<li' + (k === 'large' ? ' class="on"' : '') + '>крупный — свыше ' + fmt(d[2]) + ' г</li>' +
      '<li' + (k === 'xl' ? ' class="on"' : '') + '>особо крупный — свыше ' + fmt(d[3]) + ' г</li></ul>';
    res.innerHTML = '<div class="calc__lvl calc__lvl--' + k + '">' + esc(s[0]) + '</div>' +
      '<p>' + esc(s[1]) + '</p>' + (d[4] ? '<p class="calc__small">Для этого вещества: ' + esc(d[4]) + '.</p>' : '') + scale +
      ((k === 'large' || k === 'xl') ? '<div class="calc__cta"><a href="#contacts">Обсудить экспертизу и защиту →</a></div>' : '');
  }

  function money() {
    var m = C.money[selA.value], v = num(sum.value);
    if (!(v >= 0) || sum.value === '') return hint();
    var step = m[1][0]; calcTrack('деньги', m[0]);
    m[1].forEach(function (st) {
      var t = st[0], how = st[1];
      if (!how) return;
      if ((how === 'ge' && v >= t) || (how === 'gt' && v > t)) step = st;
    });
    var scale = '<ul class="calc__scale">' + m[1].filter(function (st) { return st[1]; }).map(function (st) {
      return '<li' + (st === step ? ' class="on"' : '') + '>' + esc(st[2]) + ': ' + (st[1] === 'ge' ? 'от ' : 'свыше ') + fmt(st[0]) + ' ₽</li>';
    }).join('') + '</ul>';
    res.innerHTML = '<div class="calc__lvl">' + esc(step[2]) + '</div><p>' + esc(step[3]) + '</p>' + scale +
      '<p class="calc__small">' + esc(m[2]) + '</p>' +
      (step !== m[1][0] ? '<div class="calc__cta"><a href="#contacts">Оценить риски с адвокатом →</a></div>' : '');
  }

  function run() { if (mode === 'term') return; mode === 'drug' ? drug() : money(); }
  [selD, mass].forEach(function (e) { e.addEventListener('input', run); e.addEventListener('change', run); });
  [selA, sum].forEach(function (e) { e.addEventListener('input', run); e.addEventListener('change', run); });

  Array.prototype.forEach.call(document.querySelectorAll('.calc__tab'), function (b) {
    b.addEventListener('click', function () {
      mode = b.getAttribute('data-tab');
      Array.prototype.forEach.call(document.querySelectorAll('.calc__tab'), function (x) {
        var on = x === b; x.classList.toggle('is-on', on); x.setAttribute('aria-selected', on ? 'true' : 'false');
      });
      Array.prototype.forEach.call(document.querySelectorAll('.calc__pane'), function (p) { p.hidden = p.getAttribute('data-pane') !== mode; });
      run();
    });
  });
})();

/* Вкладка «Сроки» */
(function () {
  var sel = document.getElementById('c-term'); if (!sel) return;
  var sub = document.getElementById('c-sub'), subW = document.getElementById('c-sub-wrap'), subL = document.getElementById('c-sub-label');
  var date = document.getElementById('c-date'), dateL = document.getElementById('c-date-label');
  var time = document.getElementById('c-time'), timeW = document.getElementById('c-time-wrap');
  var res = document.getElementById('c-res');
  var HOL = ['01-01','01-02','01-03','01-04','01-05','01-06','01-07','01-08','02-23','03-08','05-01','05-09','06-12','11-04'];
  var pad = function (n) { return (n < 10 ? '0' : '') + n; };
  var fmt = function (d) { return pad(d.getDate()) + '.' + pad(d.getMonth() + 1) + '.' + d.getFullYear(); };
  var WD = ['воскресенье','понедельник','вторник','среда','четверг','пятница','суббота'];
  var off = function (d) { return d.getDay() === 0 || d.getDay() === 6 || HOL.indexOf(pad(d.getMonth() + 1) + '-' + pad(d.getDate())) >= 0; };
  var toWork = function (d) { var moved = false; while (off(d)) { d.setDate(d.getDate() + 1); moved = true; } return moved; };
  var addDays = function (d, n) { var x = new Date(d); x.setDate(x.getDate() + n); return x; };
  var addMonths = function (d, n) { var x = new Date(d.getFullYear(), d.getMonth() + n, 1); var last = new Date(x.getFullYear(), x.getMonth() + 1, 0).getDate(); x.setDate(Math.min(d.getDate(), last)); return x; };
  var addYears = function (d, n) { return addMonths(d, 12 * n); };
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };

  var T = {
    appeal_crim: { label: 'Дата постановления приговора (или вручения копии — если под стражей)', calc: function (d) { return deadline(addDays(d, 15), 'Апелляционную жалобу нужно подать не позднее', 'Срок — 15 суток (ч. 1 ст. 389.4 УПК РФ). Жалоба подаётся через суд, вынесший приговор.'); } },
    appeal_civ: { label: 'Дата изготовления решения в окончательной (мотивированной) форме', calc: function (d) { return deadline(addMonths(d, 1), 'Апелляционную жалобу нужно подать не позднее', 'Срок — один месяц со дня принятия решения в окончательной форме (ч. 2 ст. 321 ГПК РФ). Подаётся через суд, принявший решение.'); } },
    appeal_arb: { label: 'Дата изготовления решения в полном объёме', calc: function (d) { return deadline(addMonths(d, 1), 'Апелляционную жалобу нужно подать не позднее', 'Срок — один месяц после принятия решения (ч. 1 ст. 259 АПК РФ). Подаётся через арбитражный суд, принявший решение.'); } },
    cass_crim: { label: 'Дата вступления приговора в законную силу', calc: function (d) { return deadline(addMonths(d, 6), 'Кассационную жалобу («сплошная» кассация) нужно подать не позднее', 'Срок — 6 месяцев со дня вступления приговора в законную силу (ч. 4 ст. 401.3 УПК РФ). Пропущенный срок может быть восстановлен при уважительной причине.'); } },
    cass_civ: { label: 'Дата вступления решения в законную силу (апелляционного определения)', calc: function (d) { return deadline(addMonths(d, 3), 'Кассационную жалобу нужно подать не позднее', 'Срок — 3 месяца со дня вступления обжалуемого акта в законную силу (ч. 1 ст. 376.1 ГПК РФ).'); } },
    limit: { label: 'Дата совершения преступления', sub: ['Тяжесть преступления', [['2', 'Небольшой тяжести — 2 года'], ['6', 'Средней тяжести — 6 лет'], ['10', 'Тяжкое — 10 лет'], ['15', 'Особо тяжкое — 15 лет']]],
      calc: function (d, s) { var e = addYears(d, +s); var past = e <= new Date();
        return '<div class="calc__lvl">Срок давности истекает ' + fmt(e) + '</div><p>' + (past ? 'Срок давности уже истёк: дело подлежит прекращению по п. 3 ч. 1 ст. 24 УПК РФ — но только с согласия обвиняемого.' : 'После этой даты лицо освобождается от уголовной ответственности (ст. 78 УК РФ).') + '</p><p class="calc__small">Течение давности приостанавливается, если лицо уклоняется от следствия или суда (ч. 3 ст. 78 УК РФ). Для ряда особо тяжких преступлений (например, терроризм, преступления против мира) давность не применяется.</p>'; } },
    record: { label: 'Дата освобождения / окончания испытательного срока / отбытия наказания', sub: ['Наказание', [['0', 'Условное осуждение — по окончании испытательного срока'], ['1', 'Наказание мягче лишения свободы (штраф, работы и т. п.) — через 1 год'], ['3', 'Лишение свободы за преступление небольшой или средней тяжести — через 3 года'], ['8', 'Лишение свободы за тяжкое — через 8 лет'], ['10', 'Лишение свободы за особо тяжкое — через 10 лет']]],
      calc: function (d, s) { var e = addYears(d, +s);
        return '<div class="calc__lvl">Судимость погашается ' + fmt(e) + '</div><p>' + (+s ? 'Срок считается со дня отбытия основного и дополнительного наказания (ч. 3 ст. 86 УК РФ).' : 'При условном осуждении судимость погашается по истечении испытательного срока (п. «а» ч. 3 ст. 86 УК РФ) — укажите дату его окончания.') + '</p><p class="calc__small">Досрочно снять судимость может суд по ходатайству при безупречном поведении (ч. 5 ст. 86 УК РФ). Погашенная судимость аннулирует все правовые последствия, но в справке МВД сведения о ней отражаются.</p>'; } },
    detain: { label: 'Дата задержания', time: true,
      calc: function (d) { var a = new Date(d.getTime() + 48 * 3600e3), b = new Date(d.getTime() + 120 * 3600e3);
        var f = function (x) { return fmt(x) + ' в ' + pad(x.getHours()) + ':' + pad(x.getMinutes()); };
        return '<div class="calc__lvl">До ' + f(a) + '</div><p>Без решения суда задержанный может находиться не более 48 часов с момента фактического задержания (ст. 94 УПК РФ). До этого времени суд должен избрать меру пресечения — иначе человека освобождают.</p><p class="calc__small">Суд может продлить задержание ещё на 72 часа (п. 3 ч. 7 ст. 108 УПК РФ) — тогда крайний срок ' + f(b) + '. Адвокат вправе участвовать с момента фактического задержания.</p>'; } }
  };

  function deadline(d, title, note) {
    var orig = new Date(d), moved = toWork(d);
    var left = Math.ceil((d - new Date(new Date().toDateString())) / 864e5);
    var st = left < 0 ? '<p><b>Срок уже истёк.</b> Его можно восстановить, если пропуск был по уважительной причине.</p>' : left <= 3 ? '<p><b>Осталось ' + left + ' дн.</b> — откладывать нельзя.</p>' : '<p>Осталось ' + left + ' дн.</p>';
    return '<div class="calc__lvl">' + esc(title) + ' ' + fmt(d) + ' (' + WD[d.getDay()] + ')</div>' + st +
      (moved ? '<p class="calc__small">Последний день срока (' + fmt(orig) + ') — нерабочий, поэтому срок переносится на следующий рабочий день.</p>' : '') +
      '<p class="calc__small">' + esc(note) + '</p>' +
      (left <= 3 ? '<div class="calc__cta"><a href="#contacts">Срок поджимает — обсудить подачу жалобы →</a></div>' : '');
  }

  function setup() {
    var t = T[sel.value];
    dateL.textContent = t.label;
    timeW.hidden = !t.time;
    if (t.sub) { subW.hidden = false; subL.textContent = t.sub[0]; sub.innerHTML = t.sub[1].map(function (o) { return '<option value="' + o[0] + '">' + esc(o[1]) + '</option>'; }).join(''); }
    else { subW.hidden = true; sub.innerHTML = ''; }
    run();
  }
  function run() {
    var pane = document.querySelector('[data-pane="term"]'); if (pane.hidden) return;
    var t = T[sel.value];
    if (!date.value) { res.innerHTML = '<p class="calc__hint">Укажите дату — результат появится здесь.</p>'; return; }
    var p = date.value.split('-'); var d = new Date(+p[0], +p[1] - 1, +p[2]);
    if (t.time && time.value) { var h = time.value.split(':'); d.setHours(+h[0], +h[1]); }
    res.innerHTML = t.calc(d, sub.value); calcTrack('сроки', sel.options[sel.selectedIndex].text);
  }
  sel.addEventListener('change', setup);
  [sub, date, time].forEach(function (e) { e.addEventListener('change', run); e.addEventListener('input', run); });
  Array.prototype.forEach.call(document.querySelectorAll('.calc__tab'), function (b) { b.addEventListener('click', function () { if (b.getAttribute('data-tab') === 'term') setTimeout(run, 0); }); });
  setup();
})();
