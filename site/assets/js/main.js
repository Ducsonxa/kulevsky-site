(function(){
  var d=document;

  // Мобильное меню
  var h=d.querySelector('.header'), b=d.querySelector('.burger');
  if(b){
    var closeNav=function(){h.classList.remove('open');b.setAttribute('aria-expanded','false');};
    b.addEventListener('click',function(){var o=h.classList.toggle('open');b.setAttribute('aria-expanded',o);});
    h.querySelectorAll('.nav a').forEach(function(a){a.addEventListener('click',closeNav);});
    d.addEventListener('keydown',function(e){if(e.key==='Escape'&&h.classList.contains('open')){closeNav();b.focus();}});
    d.addEventListener('click',function(e){if(h.classList.contains('open')&&!h.contains(e.target))closeNav();});
  }

  // Фильтр практики
  var fb=d.querySelectorAll('.filters button'), cases=d.querySelectorAll('.case'), more=d.querySelector('.cases__more button'), LIMIT=9, expanded=!!d.querySelector('.cases[data-all]');
  function apply(cat){
    var n=0;
    cases.forEach(function(el){
      var ok=cat==='all'||el.dataset.cat===cat;
      if(ok){n++;}
      el.hidden=!ok||(!expanded&&cat==='all'&&n>LIMIT);
    });
    if(more){more.parentNode.style.display=(cat==='all'&&!expanded&&n>LIMIT)?'':'none';}
  }
  fb.forEach(function(btn){btn.addEventListener('click',function(){
    fb.forEach(function(x){x.setAttribute('aria-pressed','false');});
    btn.setAttribute('aria-pressed','true');apply(btn.dataset.f);
  });});
  if(more){more.addEventListener('click',function(){expanded=true;apply('all');});}
  if(cases.length){apply('all');}

  // Маска телефона (мягкая)
  d.querySelectorAll('input[type=tel]').forEach(function(i){
    i.addEventListener('input',function(){
      var v=i.value.replace(/\D/g,'');
      if(!v){i.value='';return;}
      if(v[0]==='8')v='7'+v.slice(1);
      if(v[0]!=='7')v='7'+v;
      v=v.slice(0,11);
      var r='+7';
      if(v.length>1)r+=' ('+v.slice(1,4);
      if(v.length>=4)r+=') '+v.slice(4,7);
      if(v.length>=7)r+='-'+v.slice(7,9);
      if(v.length>=9)r+='-'+v.slice(9,11);
      i.value=r;
    });
  });


  function ymp(o){if(window.ym){try{ym(96344937,'params',o);}catch(_){}}}
  window.ymp=ymp;
  // Пошаговая форма «Что случилось?»
  var Q2={
    'Задержали меня или близкого':['Когда задержали?',['Сейчас или сегодня','Вчера или раньше'],['Сейчас или сегодня']],
    'Пришли с обыском':['Обыск идёт сейчас?',['Да, прямо сейчас','Уже прошёл'],['Да, прямо сейчас']],
    'Вызвали на допрос':['В каком статусе вызывают?',['Свидетель','Подозреваемый или обвиняемый','Не знаю']],
    'Возбуждено дело, идёт следствие':['Есть ли сейчас защитник?',['Адвокат по назначению','Нет защитника','Есть, хочу сменить']],
    'Дело в суде или нужна апелляция':['На какой стадии?',['Суд ещё идёт','Приговор или решение уже вынесены']],
    'Гражданский или арбитражный спор':['Ваша роль в споре',['Хочу подать иск','Ко мне предъявили иск','Нужна апелляция']]
  };
  d.querySelectorAll('form.js-form').forEach(function(f){
    var s2=f.querySelector('[data-step="2"]'); if(!s2) return;
    var q2=s2.querySelector('.js-q2'), ch=s2.querySelector('.js-q2-chips'), urg=f.querySelector('.form-urgent');
    f.addEventListener('change',function(e){
      var t=e.target; if(!t||t.type!=='radio') return;
      if(t.name==='situation'){
        ymp({form:{situation:t.value}});
        var q=Q2[t.value]; ch.innerHTML=''; urg.hidden=true;
        if(!q){s2.hidden=true;return;}
        q2.textContent=q[0];
        q[1].forEach(function(v){var l=d.createElement('label');l.className='chip';l.innerHTML='<input type="radio" name="detail"><span></span>';l.firstChild.value=v;l.lastChild.textContent=v;ch.appendChild(l);});
        s2.hidden=false;
      }
      if(t.name==='detail'){
        var sit=(f.querySelector('input[name=situation]:checked')||{}).value, q=Q2[sit];
        urg.hidden=!(q&&q[2]&&q[2].indexOf(t.value)>=0);
      }
    });
    f.addEventListener('reset',function(){s2.hidden=true;urg.hidden=true;ch.innerHTML='';});
  });

  // Отправка формы
  d.querySelectorAll('form.js-form').forEach(function(f){
    f.addEventListener('submit',function(e){
      e.preventDefault();
      var m=f.querySelector('.form__msg'), btn=f.querySelector('button[type=submit]');
      m.className='form__msg';
      var tel=f.phone.value.replace(/\D/g,'');
      if(tel.length<11){m.textContent='Укажите номер телефона полностью.';m.classList.add('err');f.phone.focus();return;}
      if(!f.consent.checked){m.textContent='Нужно согласие на обработку персональных данных.';m.classList.add('err');f.consent.focus();return;}
      var sit=(f.querySelector('input[name=situation]:checked')||{}).value||'без выбора ситуации';
      btn.disabled=true;btn.textContent='Отправляем…';
      fetch(f.action,{method:'POST',body:new FormData(f),headers:{'Accept':'application/json'}})
        .then(function(r){return r.json().catch(function(){return {ok:r.ok};});})
        .then(function(j){
          if(j&&j.ok){f.reset();m.textContent='Заявка отправлена. Адвокат свяжется с вами в ближайшее время.';m.classList.add('ok');
            if(window.ym){try{ym(96344937,'reachGoal','lead');}catch(_){}}ymp({form:{sent:sit}});}
          else if(j&&j.err){m.textContent=j.err;m.classList.add('err');}
          else{throw 0;}
        })
        .catch(function(){m.innerHTML='Не удалось отправить. Позвоните: <a href="tel:+79818180114">+7 (981) 818-01-14</a>';m.classList.add('err');})
        .finally(function(){btn.disabled=false;btn.textContent='Отправить заявку';});
    });
  });

  // Карта по клику (фасад)
  d.querySelectorAll('.map-facade button[data-src]').forEach(function(btn){
    btn.addEventListener('click',function(){
      var box=btn.closest('.map-facade'); if(!box) return;
      var ifr=d.createElement('iframe');
      ifr.className='map';
      ifr.title=box.dataset.title||'Карта: ул. Коллонтай, 3';
      ifr.src=btn.dataset.src;
      box.replaceWith(ifr);
    });
  });

  // Свёрнутые описания дел
  d.querySelectorAll('.case__body p').forEach(function(p){
    p.classList.add('clamp');
    if(p.textContent.length>170){
      var b=d.createElement('button');b.type='button';b.className='more';b.textContent='Подробнее';
      b.addEventListener('click',function(){var o=p.classList.toggle('clamp');b.textContent=o?'Подробнее':'Свернуть';});
      p.after(b);
    }
  });

  // Появление блоков при прокрутке
  if('IntersectionObserver' in window){
    var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target);}});},{rootMargin:'0px 0px -8% 0px'});
    d.querySelectorAll('.card,.step,.post,.price,.fact,.faq details,.now__card').forEach(function(el){el.classList.add('reveal');io.observe(el);});
  }

  // Счётчики в блоке фактов
  var reduce=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(!reduce&&'IntersectionObserver' in window){
    var co=new IntersectionObserver(function(es){es.forEach(function(e){
      if(!e.isIntersecting)return; co.unobserve(e.target);
      var el=e.target, txt=el.textContent, m=txt.match(/\d+/); if(!m)return;
      var end=+m[0]; if(end>=1000||end<2)return;
      var t0=null, dur=1100;
      function step(t){if(!t0)t0=t; var k=Math.min(1,(t-t0)/dur); k=1-Math.pow(1-k,3);
        el.textContent=txt.replace(m[0],Math.round(end*k)); if(k<1)requestAnimationFrame(step);}
      requestAnimationFrame(step);
    });},{threshold:.6});
    d.querySelectorAll('.fact b').forEach(function(b){co.observe(b);});
  }

  // Cookie и Яндекс.Метрика — только после согласия
  var KEY='cookie_ok';
  function metrika(){
    if(window.ym)return;
    (function(m,e,t,r,i,k,a){m[i]=m[i]||function(){(m[i].a=m[i].a||[]).push(arguments)};m[i].l=1*new Date();
    k=e.createElement(t),a=e.getElementsByTagName(t)[0],k.async=1,k.src=r,a.parentNode.insertBefore(k,a)})
    (window,d,'script','https://mc.yandex.ru/metrika/tag.js','ym');
    ym(96344937,'init',{clickmap:true,trackLinks:true,accurateTrackBounce:true,webvisor:false});
  }
  var st=null; try{st=localStorage.getItem(KEY);}catch(_){}
  var bar=d.querySelector('.cookie');
  if(st==='1'){metrika();}
  else if(st!=='0'&&bar){bar.classList.add('show');}
  if(bar){
    bar.querySelector('[data-ok]').addEventListener('click',function(){try{localStorage.setItem(KEY,'1');}catch(_){} bar.classList.remove('show');metrika();});
    bar.querySelector('[data-no]').addEventListener('click',function(){try{localStorage.setItem(KEY,'0');}catch(_){} bar.classList.remove('show');});
  }
})();
