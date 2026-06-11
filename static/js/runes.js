/* ============================================================
   RUNAS NORDICAS — camada visual dos encantamentos
   Elder Futhark mapeado por elemento; runa secundaria
   deterministica por nome de magia. Somente decoracao:
   nenhum valor de formulario, calculo ou efeito e alterado.
   ============================================================ */
(function () {
  'use strict';

  // Elemento -> runa primaria do Elder Futhark
  var ELEMENT_RUNES = {
    acido:     { glyph: 'ᛚ', name: 'Laguz' },
    eletrico:  { glyph: 'ᛉ', name: 'Algiz' },
    energia:   { glyph: 'ᛖ', name: 'Ehwaz' },
    fogo:      { glyph: 'ᚲ', name: 'Kenaz' },
    gelo:      { glyph: 'ᛁ', name: 'Isa' },
    necrotico: { glyph: 'ᛇ', name: 'Eihwaz' },
    normal:    { glyph: 'ᛟ', name: 'Othala' },
    psiquico:  { glyph: 'ᚨ', name: 'Ansuz' },
    radiante:  { glyph: 'ᛊ', name: 'Sowilo' },
    trovao:    { glyph: 'ᚦ', name: 'Thurisaz' },
    veneno:    { glyph: 'ᚾ', name: 'Naudiz' }
  };

  // Conjunto completo para runas secundarias (hash do nome da magia)
  var FUTHARK = [
    'ᚠ', 'ᚢ', 'ᚦ', 'ᚨ', 'ᚱ', 'ᚲ',
    'ᚷ', 'ᚹ', 'ᚺ', 'ᚾ', 'ᛁ', 'ᛃ',
    'ᛇ', 'ᛈ', 'ᛉ', 'ᛊ', 'ᛏ', 'ᛒ',
    'ᛖ', 'ᛗ', 'ᛚ', 'ᛜ', 'ᛞ', 'ᛟ'
  ];

  var EMPTY_GLYPH = 'ᛜ';

  function slugify(txt) {
    return String(txt || '')
      .normalize('NFD')
      .replace(/[̀-ͯ]/g, '')
      .trim()
      .toLowerCase();
  }

  function runeFor(element) {
    return ELEMENT_RUNES[slugify(element)] || null;
  }

  // Mesma magia -> sempre a mesma runa secundaria
  function hashRune(name) {
    var s = slugify(name);
    var h = 0;
    for (var i = 0; i < s.length; i++) {
      h = (h * 31 + s.charCodeAt(i)) >>> 0;
    }
    return FUTHARK[h % FUTHARK.length];
  }

  // Tags de elemento ganham cor e glifo do seu elemento
  function decorateElemTags(root) {
    var tags = (root || document).querySelectorAll('.elem-tag');
    Array.prototype.forEach.call(tags, function (tag) {
      if (tag.dataset.runeDone) return;
      var slug = slugify(tag.textContent);
      var rune = ELEMENT_RUNES[slug];
      if (!rune) return;
      tag.classList.add('elem-' + slug);
      var g = document.createElement('span');
      g.className = 'rune-glyph';
      g.textContent = rune.glyph + ' ';
      g.setAttribute('aria-hidden', 'true');
      tag.insertBefore(g, tag.firstChild);
      tag.dataset.runeDone = '1';
    });
  }

  // Deriva elemento e glifo de uma linha de encantamento,
  // ex.: "+1d6 de Gelo", "Ray of Frost (Gelo, Truque)",
  //      "+1 de acerto e dano", "Resistencia a Fogo"
  function parseLine(line) {
    var slug = slugify(line);
    var element = null;
    for (var key in ELEMENT_RUNES) {
      if (new RegExp('(^|[^a-z])' + key + '([^a-z]|$)').test(slug)) { element = key; break; }
    }
    if (/^\+\d+d\d+/.test(slug) || slug.indexOf('resistencia') === 0) {
      return { element: element };
    }
    if (/^\+\d+\s/.test(slug)) {
      return { element: element, glyph: 'ᛏ' };
    }
    var name = line.split('(')[0].trim();
    return { element: element, spell: name || line };
  }

  // Preenche um soquete a partir dos data-attributes:
  //   data-element="Gelo"  -> cor e runa do elemento
  //   data-spell="Ice Knife" -> runa deterministica da magia
  //   data-glyph="..." -> glifo explicito
  //   data-line="+1d6 de Gelo" -> parser de linha de encantamento
  //   vazio (sem atributos) -> orbita apagada
  function renderSocket(socket) {
    var element = socket.getAttribute('data-element');
    var spell = socket.getAttribute('data-spell');
    var glyphAttr = socket.getAttribute('data-glyph');
    var label = socket.getAttribute('data-label');
    var line = socket.getAttribute('data-line');

    if (line && !element && !spell && !glyphAttr) {
      var parsed = parseLine(line);
      element = parsed.element;
      spell = parsed.spell || null;
      glyphAttr = parsed.glyph || null;
      if (!label) label = line;
    }

    socket.classList.remove('filled', 'empty');
    Array.prototype.slice.call(socket.classList).forEach(function (c) {
      if (c.indexOf('elem-') === 0) socket.classList.remove(c);
    });

    var glyph;
    if (element && runeFor(element)) {
      socket.classList.add('elem-' + slugify(element));
      glyph = glyphAttr || (spell ? hashRune(spell) : runeFor(element).glyph);
    } else {
      glyph = glyphAttr || (spell ? hashRune(spell) : null);
    }

    var inner = socket.querySelector('.rune-glyph');
    if (!inner) {
      inner = document.createElement('span');
      inner.className = 'rune-glyph';
      inner.setAttribute('aria-hidden', 'true');
      socket.appendChild(inner);
    }

    if (glyph) {
      socket.classList.add('filled');
      inner.textContent = glyph;
    } else {
      socket.classList.add('empty');
      inner.textContent = EMPTY_GLYPH;
    }

    if (label) socket.title = label;
  }

  function renderSockets(root) {
    var sockets = (root || document).querySelectorAll('.rune-socket');
    Array.prototype.forEach.call(sockets, renderSocket);
  }

  function refresh(root) {
    decorateElemTags(root);
    renderSockets(root);
  }

  window.BonfireRunes = {
    runeFor: runeFor,
    hashRune: hashRune,
    slugify: slugify,
    renderSocket: renderSocket,
    renderSockets: renderSockets,
    decorateElemTags: decorateElemTags,
    refresh: refresh
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { refresh(); });
  } else {
    refresh();
  }
})();
