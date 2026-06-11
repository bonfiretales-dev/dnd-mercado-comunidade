/* ============================================================
   BONFIRE RPG UI — inventario em grade, painel de item,
   vitrine de equipamento e drag and drop.
   Camada de apresentacao pura: le data-attributes renderizados
   pelo servidor e REPOSICIONA os forms originais (mesmos
   names/values/endpoints). Nenhuma logica de jogo aqui.
   ============================================================ */
(function () {
  'use strict';

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function slug(t) { return String(t || '').normalize('NFD').replace(/[̀-ͯ]/g, '').trim().toLowerCase(); }

  function charName() {
    var n = $('.char-name');
    return n ? slug(n.textContent).replace(/\s+/g, '-') : 'anon';
  }

  /* ---------- parse de uma linha legada -> ItemSpec ---------- */
  function parseRow(tr, idx) {
    var d = tr.dataset;
    var spec = {
      key: (d.kind || 'item') + ':' + (d.name || '') + ':' + (d.tier || '') + ':' + idx,
      name: d.name || '?',
      kind: d.kind || 'item',
      family: d.family || '',
      slot: d.slot || '',
      rarity: d.rarity || '',
      tier: d.tier || '',
      elements: (d.elements || '').split(',').filter(Boolean),
      qty: parseInt(d.qty || '1', 10),
      value: d.value || '',
      damage: d.damage || '',
      props: d.props || '',
      effect: d.effect || '',
      madeOf: [],
      enchant: null,
      row: tr
    };
    if (d.madeof) {
      spec.madeOf = d.madeof.split(';;').map(function (part) {
        var p = part.split('§');
        return { name: p[0], role: p[1], element: p[2], affinity: p[3], effect: p[4] };
      });
    }
    if (d.enchLines) {
      spec.enchant = {
        lines: d.enchLines.split(';;').filter(Boolean),
        flavor: d.enchFlavor || '',
        attunement: d.enchAttune === '1',
        level: d.enchLevel || '0',
        name: d.enchName || ''
      };
    }
    return spec;
  }

  function rarityClass(r) {
    var s = slug(r).replace(/\s+/g, '-');
    if (!s) return 'r-comum';
    if (s.indexOf('lendario') >= 0) return 'r-lendario';
    if (s.indexOf('muito-raro') >= 0 || s.indexOf('epico') >= 0) return 'r-muito-raro';
    if (s.indexOf('raro') >= 0) return 'r-raro';
    if (s.indexOf('incomum') >= 0) return 'r-incomum';
    return 'r-comum';
  }

  /* ---------- tooltip ---------- */
  var tooltip = null;
  function ensureTooltip() {
    if (!tooltip) {
      tooltip = el('div', 'rpg-tooltip');
      tooltip.appendChild(el('div', 'tt-name'));
      tooltip.appendChild(el('div', 'tt-sub'));
      document.body.appendChild(tooltip);
    }
    return tooltip;
  }
  function showTooltip(spec, x, y) {
    var t = ensureTooltip();
    $('.tt-name', t).textContent = spec.name;
    $('.tt-sub', t).textContent = [spec.rarity, spec.tier ? 'T' + spec.tier : '', spec.value ? spec.value + ' gold' : '']
      .filter(Boolean).join(' · ');
    t.style.left = Math.min(x + 14, window.innerWidth - 270) + 'px';
    t.style.top = Math.max(y - 10, 8) + 'px';
    t.classList.add('show');
  }
  function hideTooltip() { if (tooltip) tooltip.classList.remove('show'); }

  /* ---------- painel de item ---------- */
  var panel = null, backdrop = null, movedForms = [];

  function closePanel() {
    movedForms.forEach(function (mf) { mf.home.appendChild(mf.form); });
    movedForms = [];
    if (panel) panel.classList.remove('open');
    if (backdrop) backdrop.classList.remove('open');
    setTimeout(function () {
      if (backdrop) backdrop.style.display = 'none';
    }, 200);
  }

  function ensurePanel() {
    if (panel) return panel;
    backdrop = el('div', 'item-panel-backdrop');
    backdrop.style.display = 'none';
    backdrop.addEventListener('click', closePanel);
    panel = el('aside', 'item-panel');
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-label', 'Detalhes do item');
    document.body.appendChild(backdrop);
    document.body.appendChild(panel);
    document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') closePanel(); });
    return panel;
  }

  function openPanel(spec, opts) {
    opts = opts || {};
    var p = ensurePanel();
    p.innerHTML = '';

    var close = el('button', 'ip-close', '✕');
    close.type = 'button';
    close.addEventListener('click', closePanel);
    p.appendChild(close);

    var icon = el('div', 'ip-icon');
    if (window.BonfireIcons) icon.innerHTML = window.BonfireIcons.makeIcon(spec);
    p.appendChild(icon);

    p.appendChild(el('h3', 'ip-name', spec.name));
    var rar = el('div', 'ip-rarity ' + (spec.rarity ? 'rarity-' + slug(spec.rarity).replace(/\s+/g, '-') : ''), spec.rarity || 'Comum');
    p.appendChild(rar);

    function row(k, v) {
      if (!v) return;
      var r = el('div', 'ip-row');
      r.appendChild(el('span', 'k', k));
      var val = el('span', '', v);
      r.appendChild(val);
      p.appendChild(r);
    }
    row('Tier', spec.tier ? 'T' + spec.tier : '');
    row('Tipo', spec.kind === 'material' ? 'Materia-prima' : spec.kind);
    if (spec.slot) row('Slot', spec.slot);
    if (spec.damage) row('Dano / CA', spec.damage);
    row('Quantidade', spec.qty > 1 ? String(spec.qty) : '');
    row('Valor', spec.value ? spec.value + ' gold' : '');
    if (spec.elements.length) row('Elementos', spec.elements.join(', '));

    if (spec.props) {
      var pb = el('div', 'ip-block');
      pb.appendChild(el('h4', '', 'Propriedades'));
      pb.appendChild(el('div', 'muted', spec.props));
      p.appendChild(pb);
    }
    if (spec.effect) {
      var ef = el('div', 'ip-block');
      ef.appendChild(el('h4', '', 'Efeito'));
      ef.appendChild(el('div', 'muted', spec.effect));
      p.appendChild(ef);
    }
    if (spec.madeOf.length) {
      var mo = el('div', 'ip-block');
      mo.appendChild(el('h4', '', 'Composicao'));
      spec.madeOf.forEach(function (m) {
        var line = '• ' + m.name + ' (' + m.role + ')' + (m.element ? ' · ' + m.element : '');
        mo.appendChild(el('div', 'muted', line));
      });
      p.appendChild(mo);
    }
    if (spec.enchant) {
      var en = el('div', 'ip-block');
      en.appendChild(el('h4', '', 'Runas gravadas'));
      var socks = el('div', 'rune-sockets');
      spec.enchant.lines.forEach(function (ln) {
        var s = el('span', 'rune-socket');
        s.setAttribute('data-line', ln);
        s.setAttribute('data-label', ln);
        socks.appendChild(s);
      });
      en.appendChild(socks);
      spec.enchant.lines.forEach(function (ln) { en.appendChild(el('div', 'muted', '• ' + ln)); });
      if (spec.enchant.attunement) en.appendChild(el('div', 'muted', 'Requer atunamento'));
      if (spec.enchant.flavor) en.appendChild(el('div', 'ip-flavor', spec.enchant.flavor));
      p.appendChild(en);
      if (window.BonfireRunes) window.BonfireRunes.renderSockets(en);
    }

    var actions = el('div', 'ip-actions');
    /* forms originais sao MOVIDOS para o painel (mesmos forms, mesmos POSTs) */
    if (spec.row) {
      $all('form', spec.row).forEach(function (form) {
        movedForms.push({ form: form, home: form.parentElement });
        actions.appendChild(form);
      });
    }
    if (opts.extraActions) opts.extraActions.forEach(function (b) { actions.appendChild(b); });
    p.appendChild(actions);

    backdrop.style.display = '';
    void backdrop.offsetWidth; /* reflow forcado: transicao roda mesmo sem rAF */
    backdrop.classList.add('open');
    p.classList.add('open');
  }

  /* ---------- vitrine de equipamento ---------- */
  var DOLL_SLOTS = [
    { key: 'cabeca', label: 'Cabeca' }, { key: 'ombros', label: 'Ombros' }, { key: 'amuleto', label: 'Amuleto' },
    { key: 'armap', label: 'Arma 1' }, { key: 'peitoral', label: 'Peitoral' }, { key: 'armas', label: 'Arma 2' },
    { key: 'luvas', label: 'Luvas' }, { key: 'calcas', label: 'Calcas' }, { key: 'escudo', label: 'Escudo' },
    { key: 'anel1', label: 'Anel' }, { key: 'botas', label: 'Botas' }, { key: 'anel2', label: 'Anel' },
    { key: 'artefato', label: 'Artefato' }
  ];

  function dollSlotsFor(spec) {
    var k = slug(spec.kind), s = slug(spec.slot);
    if (k === 'arma' || k === 'municao' || k === 'flecha' || s === 'empunhadura') return ['armap', 'armas'];
    if (s === 'foco') return ['armas', 'armap'];
    if (k === 'escudo' || s === 'escudo') return ['escudo'];
    if (s === 'cabeca' || s === 'rosto') return ['cabeca'];
    if (s === 'peitoral') return ['peitoral'];
    if (s === 'maos') return ['luvas'];
    if (s === 'pes') return ['botas'];
    if (s === 'bracos' || s === 'costas' || s === 'ombros') return ['ombros'];
    if (s === 'cintura') return ['calcas'];
    if (s === 'dedo') return ['anel1', 'anel2'];
    if (s === 'pescoco') return ['amuleto'];
    if (s === 'orelhas' || s === 'artefato') return ['artefato'];
    if (k === 'armadura') return ['peitoral'];
    return [];
  }

  var equipState = {};
  function equipKeyName() { return 'bonfire-equip-' + charName(); }
  function loadEquip() {
    try { equipState = JSON.parse(localStorage.getItem(equipKeyName()) || '{}'); }
    catch (e) { equipState = {}; }
  }
  function saveEquip() {
    try { localStorage.setItem(equipKeyName(), JSON.stringify(equipState)); } catch (e) { /* cheio */ }
  }

  function specSignature(spec) {
    return [spec.name, spec.kind, spec.tier].join('|');
  }

  function buildDoll(allSpecs, host) {
    loadEquip();
    var wrap = el('div', 'equip-wrap');
    var head = el('div', 'equip-head');
    var h2 = el('h2', '', 'Equipamento');
    head.appendChild(h2);
    head.appendChild(el('span', 'eh-note', 'vitrine visual · arraste itens para os slots'));
    wrap.appendChild(head);

    var doll = el('div', 'equip-doll');
    var bySig = {};
    allSpecs.forEach(function (s) { bySig[specSignature(s)] = s; });

    DOLL_SLOTS.forEach(function (ds) {
      var slot = el('div', 'equip-slot');
      slot.style.gridArea = ds.key;
      slot.dataset.dollSlot = ds.key;
      slot.appendChild(el('span', 'es-label', ds.label));

      var sig = equipState[ds.key];
      var spec = sig && bySig[sig];
      if (spec) {
        renderEquipped(slot, spec);
      } else if (sig) {
        delete equipState[ds.key]; /* item nao existe mais no inventario */
      }

      slot.addEventListener('dragover', function (ev) {
        var sig2 = ev.dataTransfer && draggingSig;
        var spec2 = sig2 && bySig[sig2];
        if (spec2 && dollSlotsFor(spec2).indexOf(ds.key) >= 0) {
          ev.preventDefault();
          slot.classList.add('dragover');
        }
      });
      slot.addEventListener('dragleave', function () { slot.classList.remove('dragover'); });
      slot.addEventListener('drop', function (ev) {
        ev.preventDefault();
        slot.classList.remove('dragover');
        var spec2 = draggingSig && bySig[draggingSig];
        if (spec2 && dollSlotsFor(spec2).indexOf(ds.key) >= 0) equip(ds.key, spec2, slot);
      });
      slot.addEventListener('click', function () {
        if (equipState[ds.key]) {
          delete equipState[ds.key];
          saveEquip();
          slot.classList.remove('filled');
          $all('svg', slot).forEach(function (s) { s.remove(); });
          slot.title = '';
        }
      });
      doll.appendChild(slot);
    });
    saveEquip();
    wrap.appendChild(doll);
    host.appendChild(wrap);

    function renderEquipped(slot, spec) {
      $all('svg', slot).forEach(function (s) { s.remove(); });
      if (window.BonfireIcons) slot.insertAdjacentHTML('beforeend', window.BonfireIcons.makeIcon(spec));
      slot.classList.add('filled');
      slot.title = spec.name + ' (clique para remover)';
    }
    function equip(slotKey, spec, slotEl) {
      equipState[slotKey] = specSignature(spec);
      saveEquip();
      renderEquipped(slotEl, spec);
      slotEl.classList.remove('flash');
      void slotEl.offsetWidth;
      slotEl.classList.add('flash');
    }
    wrap.equipFromPanel = function (spec) {
      var candidates = dollSlotsFor(spec);
      if (!candidates.length) return false;
      var key = candidates.find(function (k) { return !equipState[k]; }) || candidates[0];
      var slotEl = $('[data-doll-slot="' + key + '"]', doll);
      equip(key, spec, slotEl);
      return true;
    };
    return wrap;
  }

  /* ---------- grade de inventario ---------- */
  var draggingSig = null;

  function orderKeyName() { return 'bonfire-invorder-' + charName(); }
  function loadOrder() {
    try { return JSON.parse(localStorage.getItem(orderKeyName()) || '[]'); } catch (e) { return []; }
  }
  function saveOrder(grid) {
    var sigs = $all('.inv-slot', grid).map(function (s) { return s.dataset.sig; });
    try { localStorage.setItem(orderKeyName(), JSON.stringify(sigs)); } catch (e) { /* cheio */ }
  }

  function buildGrid(specs, sectionEl, dollWrap) {
    var grid = el('div', 'inv-grid');

    /* aplica ordem salva */
    var order = loadOrder();
    specs.sort(function (a, b) {
      var ia = order.indexOf(specSignature(a)), ib = order.indexOf(specSignature(b));
      if (ia < 0 && ib < 0) return 0;
      if (ia < 0) return 1;
      if (ib < 0) return -1;
      return ia - ib;
    });

    specs.forEach(function (spec) {
      var slot = el('div', 'inv-slot ' + rarityClass(spec.rarity));
      slot.tabIndex = 0;
      slot.dataset.sig = specSignature(spec);
      if (spec.enchant) slot.classList.add('enchanted');
      if (window.BonfireIcons) slot.innerHTML = window.BonfireIcons.makeIcon(spec);
      if (spec.qty > 1) slot.appendChild(el('span', 'inv-qty', 'x' + spec.qty));
      if (spec.tier) slot.appendChild(el('span', 'inv-tier', 'T' + spec.tier));

      slot.addEventListener('mouseenter', function (ev) { showTooltip(spec, ev.clientX, ev.clientY); });
      slot.addEventListener('mousemove', function (ev) { showTooltip(spec, ev.clientX, ev.clientY); });
      slot.addEventListener('mouseleave', hideTooltip);

      function open() {
        hideTooltip();
        var extras = [];
        if (dollWrap && dollSlotsFor(spec).length) {
          var eq = el('button', 'btn', 'Equipar na vitrine');
          eq.type = 'button';
          eq.addEventListener('click', function () {
            if (dollWrap.equipFromPanel(spec)) closePanel();
          });
          extras.push(eq);
        }
        var enchLink = spec.row && $('a[href*="encantar"]', spec.row);
        if (enchLink) {
          var go = el('a', 'btn', 'Encantar');
          go.href = enchLink.href;
          extras.push(go);
        }
        openPanel(spec, { extraActions: extras });
      }
      slot.addEventListener('click', open);
      slot.addEventListener('keydown', function (ev) { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); open(); } });

      /* drag: equipar na vitrine ou reordenar */
      slot.draggable = true;
      slot.addEventListener('dragstart', function (ev) {
        draggingSig = specSignature(spec);
        slot.classList.add('dragging');
        if (ev.dataTransfer) { ev.dataTransfer.setData('text/plain', draggingSig); ev.dataTransfer.effectAllowed = 'move'; }
      });
      slot.addEventListener('dragend', function () {
        draggingSig = null;
        slot.classList.remove('dragging');
        $all('.equip-slot.dragover').forEach(function (s) { s.classList.remove('dragover'); });
      });
      slot.addEventListener('dragover', function (ev) {
        if (draggingSig && draggingSig !== slot.dataset.sig) ev.preventDefault();
      });
      slot.addEventListener('drop', function (ev) {
        ev.preventDefault();
        var src = $('.inv-slot[data-sig="' + (draggingSig || '').replace(/"/g, '') + '"]', grid);
        if (src && src !== slot) {
          var after = Array.prototype.indexOf.call(grid.children, src) < Array.prototype.indexOf.call(grid.children, slot);
          grid.insertBefore(src, after ? slot.nextSibling : slot);
          saveOrder(grid);
        }
      });

      grid.appendChild(slot);
    });
    sectionEl.appendChild(grid);
  }

  /* ---------- montagem da pagina de inventario ---------- */
  function mountInventory() {
    var sections = $all('.inv-legacy');
    if (!sections.length) return;

    var allSpecs = [];
    var parsed = sections.map(function (section) {
      var rows = $all('tr.inv-data', section);
      var specs = rows.map(parseRow);
      allSpecs = allSpecs.concat(specs);
      return { section: section, specs: specs };
    });

    /* vitrine de equipamento antes da primeira secao */
    var equippables = allSpecs.filter(function (s) { return dollSlotsFor(s).length; });
    var dollWrap = null;
    var dollHost = $('.equip-host');
    if (dollHost) {
      dollWrap = buildDoll(allSpecs, dollHost);
      if (!equippables.length) dollWrap.style.opacity = '.85';
    }

    parsed.forEach(function (entry) {
      if (!entry.specs.length) return;
      buildGrid(entry.specs, entry.section.parentElement === null ? entry.section : entry.section, dollWrap);
      /* na verdade: grid vai antes da tabela e a tabela some */
      var grid = entry.section.querySelector('.inv-grid');
      if (grid) entry.section.insertBefore(grid, entry.section.firstChild);
      var table = entry.section.querySelector('table');
      if (table) table.classList.add('rpg-hidden');
      entry.section.classList.add('rpg-hidden-table');
    });
  }

  /* tabela legada some via classe na section */
  var style = document.createElement('style');
  style.textContent = '.rpg-hidden-table table{display:none}.rpg-hidden{display:none}';
  document.head.appendChild(style);

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mountInventory);
  } else {
    mountInventory();
  }

  window.BonfireRpgUI = {
    openPanel: openPanel,
    closePanel: closePanel,
    parseRow: parseRow,
    rarityClass: rarityClass
  };
})();
