/* L'Ordiguer Estudi — interacció i moviment editorial discret. */
(function () {
  'use strict';
  var root = document.documentElement;
  if (/[?&]pendents\b/.test(location.search)) {
    root.classList.add('is-local');
  }

  var T = root.lang === 'es'
    ? { copy: 'Copiar', copied: 'Copiado', selected: 'Seleccionado', sending: 'Enviando…',
        sent: 'Mensaje enviado. Gracias, te responderemos pronto.',
        failed: 'No se ha podido enviar. Escríbenos directamente a ' }
    : { copy: 'Copia', copied: 'Copiat', selected: 'Seleccionat', sending: 'Enviant…',
        sent: 'Missatge enviat. Gràcies, et respondrem aviat.',
        failed: 'No s’ha pogut enviar. Escriu-nos directament a ' };

  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function $(sel, ctx) { return (ctx || document).querySelector(sel); }
  function $$(sel, ctx) { return Array.prototype.slice.call((ctx || document).querySelectorAll(sel)); }
  root.classList.remove('js-anim');

  /* ---------- Gra subtil de paper ---------- */
  try {
    var c = document.createElement('canvas');
    c.width = c.height = 140;
    var ctx = c.getContext('2d');
    var img = ctx.createImageData(140, 140);
    for (var i = 0; i < img.data.length; i += 4) {
      var v = (Math.random() * 255) | 0;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = v;
      img.data[i + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    root.style.setProperty('--grain', 'url(' + c.toDataURL() + ')');
  } catch (e) {}

  /* ---------- Botons per copiar el correu ---------- */
  $$('[data-copy]').forEach(function (btn) {
    var box = btn.parentElement;
    var addr = box && box.querySelector('[data-email]');
    if (!addr) return;
    btn.addEventListener('click', function () {
      var text = addr.textContent.trim();
      function selectText() {
        var range = document.createRange();
        range.selectNodeContents(addr);
        var sel = window.getSelection();
        sel.removeAllRanges();
        sel.addRange(range);
        btn.textContent = T.selected;
      }
      function done() {
        btn.textContent = T.copied;
        setTimeout(function () { btn.textContent = T.copy; }, 2200);
      }
      try {
        navigator.clipboard.writeText(text).then(done, selectText);
      } catch (e) { selectText(); }
    });
  });

  /* ---------- Menú mòbil ---------- */
  var menu = $('#menu-mobil');
  var openBtn = $('#obre-menu');
  var closeBtn = $('#tanca-menu');
  if (menu && openBtn && closeBtn) {
    var setMenu = function (open) {
      menu.hidden = !open;
      openBtn.setAttribute('aria-expanded', String(open));
      document.body.style.overflow = open ? 'hidden' : '';
      if (window.__lenis) { open ? window.__lenis.stop() : window.__lenis.start(); }
      (open ? closeBtn : openBtn).focus();
    };
    openBtn.addEventListener('click', function () { setMenu(true); });
    closeBtn.addEventListener('click', function () { setMenu(false); });
    menu.addEventListener('keydown', function (e) { if (e.key === 'Escape') setMenu(false); });
    $$('a', menu).forEach(function (a) { a.addEventListener('click', function () { setMenu(false); }); });
  }

  /* ---------- Capçalera i barra de lectura ---------- */
  var header = $('#capcalera');
  var bar = $('#progres');
  var lastY = window.scrollY;
  function onScroll() {
    var y = window.scrollY;
    var max = document.documentElement.scrollHeight - window.innerHeight;
    if (bar) bar.style.transform = 'scaleX(' + (max > 0 ? Math.min(1, y / max) : 0) + ')';
    if (header) {
      if (y > lastY + 6 && y > 260) header.classList.add('is-hidden');
      else if (y < lastY - 6 || y < 260) header.classList.remove('is-hidden');
    }
    lastY = y;
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
  if (header) header.addEventListener('focusin', function () { header.classList.remove('is-hidden'); });

  /* ---------- Botó fix de WhatsApp al mòbil ---------- */
  var waFix = $('.wa-fix');
  var siteFooter = $('.site-footer');
  if (waFix && siteFooter && 'IntersectionObserver' in window) {
    new IntersectionObserver(function (entries) {
      waFix.classList.toggle('is-away', entries[0].isIntersecting);
    }).observe(siteFooter);
  }

  /* ---------- Formulari de contacte (FormSubmit) ---------- */
  var form = $('#formulari-contacte');
  if (form) {
    var status = $('#estat-formulari');
    var submit = $('button[type="submit"]', form);
    var endpoint = form.getAttribute('data-endpoint');
    var setStatus = function (text, kind) {
      status.textContent = text;
      status.className = 'form__status' + (kind ? ' is-' + kind : '');
    };
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!form.reportValidity()) return;
      var fd = new FormData(form);
      if (fd.get('_honey')) return;
      var data = {};
      fd.forEach(function (value, key) {
        if (key === 'serveis') return;
        data[key] = value;
      });
      if (form.querySelector('[name="serveis"]')) data.serveis = fd.getAll('serveis').join(', ') || 'No indicat';
      data._subject = fd.get('_subject') || 'Nou missatge des de lordiguer.cat';
      data._template = 'table';
      submit.disabled = true;
      setStatus(T.sending);
      fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify(data)
      })
        .then(function (r) { return r.json(); })
        .then(function (res) {
          if (String(res.success) === 'true') {
            form.reset();
            setStatus(T.sent, 'ok');
          } else {
            throw new Error(res.message || 'error');
          }
        })
        .catch(function () {
          setStatus(T.failed + form.getAttribute('data-email') + '.', 'err');
        })
        .then(function () { submit.disabled = false; });
    });
  }

  /* ---------- Configurador ---------- */
  var cfg = $('#configurador');
  if (cfg) {
    var steps = $$('.config__step', cfg);
    var total = steps.length;
    var current = 0;
    var cfgStatus = $('#cfg-estat');
    var btnBack = $('[data-back]', cfg);
    var btnNext = $('[data-next]', cfg);
    var btnSend = $('[data-submit]', cfg);
    var stepN = $('[data-step-n]', cfg);
    var plan = $('.summary__plan', cfg);
    var planList = $('#cfg-pla');
    var motion = !reduce && !!window.gsap;
    cfg.classList.add('is-js');

    var say = function (text, kind) {
      cfgStatus.textContent = text || '';
      cfgStatus.className = 'form__status' + (kind ? ' is-' + kind : '');
    };
    var checked = function (name) {
      return $$('input[name="' + name + '"]:checked', cfg).map(function (i) { return i.value; });
    };
    var keys = function (name) {
      return $$('input[name="' + name + '"]:checked', cfg).map(function (i) { return i.getAttribute('data-key'); });
    };

    var syncGroups = function () {
      var chosen = keys('Serveis');
      $$('[data-for]', cfg).forEach(function (g) {
        if (chosen.indexOf(g.getAttribute('data-for')) === -1) g.setAttribute('data-group-hidden', '');
        else g.removeAttribute('data-group-hidden');
      });
    };

    $$('input[name="Serveis"]', cfg).forEach(function (input) {
      input.addEventListener('change', function () {
        if (!input.checked) return;
        var unsure = input.getAttribute('data-key') === 'no-ho-se';
        $$('input[name="Serveis"]', cfg).forEach(function (other) {
          if (other === input) return;
          if (unsure || other.getAttribute('data-key') === 'no-ho-se') other.checked = false;
        });
      });
    });

    var PLAN = {
      fotografia: 'Una sessió de fotografia amb llum natural, en horitzontal i en vertical.',
      video: 'Una jornada de rodatge per fer una peça per a la web i diverses de curtes per a les xarxes.',
      'xarxes-socials': 'Un calendari mensual amb contingut propi i textos en català.',
      'disseny-web': 'Una web a mida, ràpida i preparada per a les cerques de la zona',
      'no-ho-se': 'Una conversa per entendre el projecte i decidir per on començar.'
    };
    var FOR = {
      'turisme-rural': 'Pensat per a un allotjament: com es viu una estada, no només com són les habitacions.',
      productors: 'Pensat per a un productor: l’origen, el procés i les mans que hi ha darrere.',
      cooperatives: 'Pensat per a una cooperativa: la feina compartida i les persones que la fan possible.',
      restaurants: 'Pensat per a un restaurant: la cuina, la sala i el producte de temporada.',
      'comerc-proximitat': 'Pensat per a un comerç: el taulell, el producte i qui t’atén.'
    };
    var setSum = function (key, value) {
      var dd = $('[data-sum="' + key + '"] dd', cfg);
      if (!dd) return;
      var text = value || '—';
      if (dd.textContent === text) return;
      dd.textContent = text;
      dd.classList.toggle('is-empty', !value);
    };
    var update = function () {
      syncGroups();
      setSum('Sector', checked('Sector')[0]);
      setSum('Serveis', checked('Serveis').join(', '));
      setSum('Objectiu', checked('Objectiu').join(', '));
      var comarca = $('#cfg-comarca').value;
      var poble = $('#cfg-poble').value.trim();
      setSum('Comarca', [poble, comarca].filter(Boolean).join(', '));
      setSum('Quan', checked('Quan')[0]);
      setSum('Pressupost', checked('Pressupost')[0]);

      var services = keys('Serveis');
      var items = services.map(function (k) {
        var line = PLAN[k] || '';
        if (k === 'disseny-web') {
          var fn = checked('Web: funcions');
          if (fn.indexOf('Reserves') > -1) line += ', amb reserva directa';
          if (fn.indexOf('Botiga en línia') > -1) line += ', amb botiga en línia';
          line += '.';
        }
        return line;
      });
      var sector = keys('Sector')[0];
      if (items.length && FOR[sector]) items.push(FOR[sector]);
      planList.innerHTML = '';
      items.forEach(function (text) {
        var li = document.createElement('li');
        li.textContent = text;
        planList.appendChild(li);
      });
      plan.hidden = !items.length;
    };
    cfg.addEventListener('change', update);
    cfg.addEventListener('input', function (e) { if (e.target.id === 'cfg-poble') update(); });

    try {
      var params = new URLSearchParams(window.location.search);
      var pick = function (name, key) {
        var el = $('input[name="' + name + '"][data-key="' + key + '"]', cfg);
        if (el) el.checked = true;
      };
      if (params.get('sector')) pick('Sector', params.get('sector'));
      (params.get('servei') || '').split(',').forEach(function (k) { if (k) pick('Serveis', k.trim()); });
      if (params.get('campanya') === 'nadal') {
        $('#cfg-campanya').value = 'Nadal';
        var eb = $('.page-hero .eyebrow');
        if (eb) eb.textContent = 'Configurador · Campanya de Nadal';
      }
      if (params.get('comarca')) {
        var opt = $('#cfg-comarca option[data-slug="' + params.get('comarca') + '"]');
        if (opt) opt.selected = true;
      }
    } catch (e) {}

    var show = function (index, focus) {
      var from = steps[current];
      var to = steps[index];
      current = index;
      steps.forEach(function (s, i) { s.classList.toggle('is-current', i === index); });
      stepN.textContent = String(index + 1);
      cfg.style.setProperty('--p', String((index + 1) / total));
      btnBack.disabled = index === 0;
      btnNext.hidden = index === total - 1;
      btnSend.hidden = index !== total - 1;
      say('');
      if (motion && from !== to) {
        gsap.fromTo(to, { y: 14, opacity: 0 }, { y: 0, opacity: 1, duration: 0.45, ease: 'power2.out', clearProps: 'transform,opacity' });
      }
      if (focus) {
        var legend = $('.config__q', to);
        legend.setAttribute('tabindex', '-1');
        legend.focus({ preventScroll: true });
        var top = cfg.getBoundingClientRect().top + window.scrollY - 90;
        if (window.scrollY > top) window.scrollTo(0, top);
      }
    };

    var stepOk = function (index) {
      var step = steps[index];
      var n = step.getAttribute('data-step');
      if (n === '1' && !checked('Sector').length) { say('Tria el tipus de negoci per continuar.', 'err'); return false; }
      if (n === '2' && !checked('Serveis').length) { say('Tria almenys una opció.', 'err'); return false; }
      if (n === '4' && !$('#cfg-comarca').value) { say('Digue’ns la comarca per continuar.', 'err'); $('#cfg-comarca').focus(); return false; }
      var invalid = $$('input, select, textarea', step).filter(function (el) { return !el.checkValidity(); })[0];
      if (invalid) { invalid.reportValidity(); return false; }
      return true;
    };

    btnNext.addEventListener('click', function () { if (stepOk(current)) show(current + 1, true); });
    btnBack.addEventListener('click', function () { if (current > 0) show(current - 1, true); });
    cfg.addEventListener('keydown', function (e) {
      var tag = e.target.tagName;
      if (e.key === 'Enter' && tag !== 'TEXTAREA' && tag !== 'BUTTON' && tag !== 'A' && current < total - 1) {
        e.preventDefault();
        btnNext.click();
      }
    });

    cfg.addEventListener('submit', function (e) {
      e.preventDefault();
      if (current < total - 1) { btnNext.click(); return; }
      if (!stepOk(current)) return;
      var off = $$('[data-group-hidden] input', cfg);
      off.forEach(function (i) { i.disabled = true; });
      var fd = new FormData(cfg);
      off.forEach(function (i) { i.disabled = false; });
      if (fd.get('_honey')) return;
      var data = {};
      fd.forEach(function (value, key) {
        if (key.charAt(0) === '_' || !String(value).trim()) return;
        data[key] = data[key] ? data[key] + ', ' + value : value;
      });
      data._subject = (data.Campanya ? 'Campanya de ' + data.Campanya + ' · ' : 'Nou projecte des del configurador · ') + (data.Sector || 'lordiguer.cat');
      data._template = 'table';
      data._replyto = data.email;
      btnSend.disabled = true;
      say('Enviant…');
      fetch(cfg.getAttribute('data-endpoint'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify(data)
      })
        .then(function (r) { return r.json(); })
        .then(function (res) {
          if (String(res.success) !== 'true') throw new Error(res.message || 'error');
          var done = $('#cfg-fet');
          $$('.config__top, .config__step, .config__nav', cfg).forEach(function (el) { el.hidden = true; });
          done.hidden = false;
          done.focus({ preventScroll: true });
        })
        .catch(function () {
          say('No s’ha pogut enviar. Escriu-nos directament a ' + cfg.getAttribute('data-email') + '.', 'err');
        })
        .then(function () { btnSend.disabled = false; });
    });

    update();
    show(0, false);
  }

  /* ---------- Filtres de Guies (/diari/) i de l'Arxiu Fotogràfic (/portfolio/) ---------- */
  function bindFilterGroup(containerSel, itemSel) {
    var rootBox = $(containerSel);
    if (!rootBox) return;
    var btns = $$('.filter[data-filter]', rootBox);
    var items = $$(itemSel, rootBox);
    var emptyMsg = $('.filters__empty', rootBox);
    if (!btns.length || !items.length) return;
    btns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        var key = btn.getAttribute('data-filter');
        btns.forEach(function (b) { b.setAttribute('aria-pressed', String(b === btn)); });
        var shown = 0;
        items.forEach(function (item) {
          var tags = (item.getAttribute('data-tags') || '').split(/\s+/);
          var on = key === '*' || tags.indexOf(key) > -1;
          item.classList.toggle('is-hidden', !on);
          if (on) shown++;
        });
        if (emptyMsg) emptyMsg.hidden = shown > 0;
        if (window.ScrollTrigger) ScrollTrigger.refresh();
      });
    });
  }
  bindFilterGroup('.diari', '.guide-index > li');
  bindFilterGroup('[data-archive]', '.archive-card');

  /* ---------- Animacions suaus i variades ---------- */
  if (reduce || !window.gsap || !window.ScrollTrigger) return;
  gsap.registerPlugin(ScrollTrigger);

  $$('.frame, .plate').forEach(function (fig) {
    if (fig.closest('.hero-studio, .hero-editorial')) return;
    var fill = $('.fill', fig);
    gsap.from(fig, {
      y: 20, opacity: 0, duration: 0.85, ease: 'power2.out', clearProps: 'transform,opacity',
      scrollTrigger: { trigger: fig, start: 'top 90%', once: true }
    });
    if (fill) {
      gsap.from(fill, {
        scale: 1.035, duration: 1.2, ease: 'power2.out', clearProps: 'transform',
        scrollTrigger: { trigger: fig, start: 'top 90%', once: true }
      });
    }
  });

  $$('[data-reveal]').forEach(function (el) {
    gsap.from(el, {
      y: 16, opacity: 0, duration: 0.75, ease: 'power2.out', clearProps: 'transform,opacity',
      scrollTrigger: { trigger: el, start: 'top 92%', once: true }
    });
  });

  $$('.process-list__icon .icon, .step-card__icon .icon').forEach(function (svg) {
    var lines = $$('path, circle, rect', svg).filter(function (el) { return !el.classList.contains('acc') && !el.classList.contains('dot'); });
    var marks = $$('.acc, .dot', svg);
    lines.forEach(function (el) {
      var len = el.getTotalLength ? Math.ceil(el.getTotalLength()) + 1 : 0;
      if (len) { el.style.strokeDasharray = len; el.style.strokeDashoffset = len; }
    });
    gsap.timeline({ scrollTrigger: { trigger: svg, start: 'top 92%', once: true } })
      .to(lines, { strokeDashoffset: 0, duration: 0.9, ease: 'power2.inOut', stagger: 0.05 })
      .from(marks, { scale: 0, transformOrigin: '50% 50%', duration: 0.45, ease: 'back.out(1.8)', stagger: 0.04 }, '-=0.35');
  });

  window.addEventListener('load', function () { ScrollTrigger.refresh(); });
})();
