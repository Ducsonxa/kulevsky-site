/* Калькулятор размера по УК РФ — kulevsky.ru. Данные: window.CALC (build/calc.py). */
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
    var s = C.ds[k];
    var scale = '<ul class="calc__scale">' +
      '<li' + (k === 'sig' ? ' class="on"' : '') + '>значительный — свыше ' + fmt(d[1]) + ' г</li>' +
      '<li' + (k === 'large' ? ' class="on"' : '') + '>крупный — свыше ' + fmt(d[2]) + ' г</li>' +
      '<li' + (k === 'xl' ? ' class="on"' : '') + '>особо крупный — свыше ' + fmt(d[3]) + ' г</li></ul>';
    res.innerHTML = '<div class="calc__lvl calc__lvl--' + k + '">' + esc(s[0]) + '</div>' +
      '<p>' + esc(s[1]) + '</p>' + (d[4] ? '<p class="calc__small">Для этого вещества: ' + esc(d[4]) + '.</p>' : '') + scale;
  }

  function money() {
    var m = C.money[selA.value], v = num(sum.value);
    if (!(v >= 0) || sum.value === '') return hint();
    var step = m[1][0];
    m[1].forEach(function (st) {
      var t = st[0], how = st[1];
      if (!how) return;
      if ((how === 'ge' && v >= t) || (how === 'gt' && v > t)) step = st;
    });
    var scale = '<ul class="calc__scale">' + m[1].filter(function (st) { return st[1]; }).map(function (st) {
      return '<li' + (st === step ? ' class="on"' : '') + '>' + esc(st[2]) + ': ' + (st[1] === 'ge' ? 'от ' : 'свыше ') + fmt(st[0]) + ' ₽</li>';
    }).join('') + '</ul>';
    res.innerHTML = '<div class="calc__lvl">' + esc(step[2]) + '</div><p>' + esc(step[3]) + '</p>' + scale +
      '<p class="calc__small">' + esc(m[2]) + '</p>';
  }

  function run() { mode === 'drug' ? drug() : money(); }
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
