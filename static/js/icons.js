/* ============================================================
   BONFIRE ICONS — motor de icones SVG procedurais
   Gera um icone unico e deterministico para cada item a partir
   de {kind, family, element, rarity, enchanted, seed}.
   Sem assets externos. Somente apresentacao.
   ============================================================ */
(function () {
  'use strict';

  /* paleta por elemento (mesma do runes.js / CSS) */
  var ELEMENT_COLORS = {
    acido: '#9fd636', eletrico: '#6fd4ff', energia: '#c77dff',
    fogo: '#ff5700', gelo: '#a8e4ff', necrotico: '#8a6fb0',
    normal: '#c8c0b0', psiquico: '#e07fd4', radiante: '#ffda00',
    trovao: '#7fa8ff', veneno: '#7fbf4f'
  };

  var RARITY_COLORS = {
    'comum': '#b8b0a0', 'incomum': '#7fbf73', 'incomum menor': '#7fbf73',
    'raro': '#6fa8d4', 'muito raro': '#b98fd9', 'epico': '#b98fd9',
    'lendario': '#ff5700'
  };

  function slug(t) {
    return String(t || '').normalize('NFD').replace(/[̀-ͯ]/g, '').trim().toLowerCase();
  }

  function hash(s) {
    s = slug(s); var h = 5381;
    for (var i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0;
    return h;
  }

  function pick(arr, h, salt) { return arr[(h + (salt || 0)) % arr.length]; }

  function elemColor(el) { return ELEMENT_COLORS[slug(el)] || '#c8c0b0'; }
  function rarityColor(r) { return RARITY_COLORS[slug(r)] || '#b8b0a0'; }

  /* ---------- pecas reutilizaveis ---------- */
  var METALS = ['#aeb4bd', '#8d97a5', '#c8cdd4', '#9aa3ae'];
  var WOODS = ['#8a5a2b', '#6e4a26', '#a06a33', '#5d3d1f'];
  var GRIPS = ['#5d3d1f', '#3a2a1a', '#7a4a24', '#2e2113'];
  var GOLDS = ['#e0b252', '#ffda00', '#c9a14a'];

  /* Cada silhueta desenha dentro de viewBox 0 0 64 64 */
  var SHAPES = {

    sword: function (h, ec) {
      var metal = pick(METALS, h), grip = pick(GRIPS, h, 3), gold = pick(GOLDS, h, 5);
      var wide = 3 + (h % 3);                       /* largura da lamina */
      var guard = pick([
        '<rect x="22" y="40" width="20" height="4" rx="1" fill="' + gold + '"/>',
        '<path d="M22 44 L32 38 L42 44 L32 42 Z" fill="' + gold + '"/>',
        '<rect x="24" y="40" width="16" height="3" fill="' + gold + '"/><circle cx="22" cy="41.5" r="2.4" fill="' + gold + '"/><circle cx="42" cy="41.5" r="2.4" fill="' + gold + '"/>'
      ], h, 7);
      return '<path d="M32 4 L' + (32 + wide) + ' 12 L' + (32 + wide) + ' 40 L32 44 L' + (32 - wide) + ' 40 L' + (32 - wide) + ' 12 Z" fill="' + metal + '"/>' +
             '<path d="M32 4 L' + (32 + wide) + ' 12 L' + (32 + wide) + ' 40 L32 44 Z" fill="rgba(255,255,255,.22)"/>' +
             '<line x1="32" y1="8" x2="32" y2="41" stroke="' + ec + '" stroke-width="1" opacity=".55"/>' +
             guard +
             '<rect x="30" y="44" width="4" height="11" rx="1.5" fill="' + grip + '"/>' +
             '<circle cx="32" cy="58" r="3" fill="' + gold + '"/>';
    },

    greatsword: function (h, ec) {
      var metal = pick(METALS, h), grip = pick(GRIPS, h, 3), gold = pick(GOLDS, h, 5);
      return '<path d="M32 2 L38 12 L37 38 L32 43 L27 38 L26 12 Z" fill="' + metal + '"/>' +
             '<path d="M32 2 L38 12 L37 38 L32 43 Z" fill="rgba(255,255,255,.2)"/>' +
             '<line x1="32" y1="7" x2="32" y2="40" stroke="' + ec + '" stroke-width="1.4" opacity=".55"/>' +
             '<rect x="20" y="42" width="24" height="4.4" rx="2" fill="' + gold + '"/>' +
             '<rect x="29.5" y="46" width="5" height="12" rx="2" fill="' + grip + '"/>' +
             '<circle cx="32" cy="60" r="3.2" fill="' + gold + '"/>';
    },

    axe: function (h, ec) {
      var metal = pick(METALS, h), wood = pick(WOODS, h, 2);
      var dual = (h % 2 === 0);
      var blade = '<path d="M36 8 C48 10 52 20 50 30 C42 26 38 25 35 25 Z" fill="' + metal + '"/>' +
                  '<path d="M36 8 C48 10 52 20 50 30 L46 27 C46 18 42 12 36 9 Z" fill="rgba(255,255,255,.2)"/>';
      var blade2 = dual ? '<path d="M28 8 C16 10 12 20 14 30 C22 26 26 25 29 25 Z" fill="' + metal + '"/>' : '';
      return '<rect x="30.4" y="8" width="3.8" height="48" rx="1.8" fill="' + wood + '"/>' +
             blade + blade2 +
             '<circle cx="32" cy="14" r="2" fill="' + ec + '" opacity=".7"/>';
    },

    hammer: function (h, ec) {
      var metal = pick(METALS, h), wood = pick(WOODS, h, 2), gold = pick(GOLDS, h, 5);
      var head = pick([
        '<rect x="16" y="8" width="32" height="14" rx="3" fill="' + metal + '"/>',
        '<path d="M16 10 L48 8 L48 22 L16 20 Z" fill="' + metal + '"/>',
        '<rect x="18" y="8" width="28" height="14" rx="6" fill="' + metal + '"/>'
      ], h, 4);
      return '<rect x="30.2" y="18" width="3.6" height="40" rx="1.8" fill="' + wood + '"/>' +
             head +
             '<rect x="16" y="8" width="32" height="4" rx="2" fill="rgba(255,255,255,.18)"/>' +
             '<circle cx="32" cy="15" r="2.2" fill="' + ec + '" opacity=".8"/>' +
             '<circle cx="32" cy="57" r="2.6" fill="' + gold + '"/>';
    },

    polearm: function (h, ec) {
      var metal = pick(METALS, h), wood = pick(WOODS, h, 2);
      var tip = pick([
        '<path d="M32 2 L37 14 L32 20 L27 14 Z" fill="' + metal + '"/>',
        '<path d="M32 2 L36 12 L40 10 L36 18 L32 22 L28 18 L24 10 L28 12 Z" fill="' + metal + '"/>',
        '<path d="M32 2 L38 10 C40 16 36 20 32 20 L32 2 Z" fill="' + metal + '"/><path d="M32 2 L32 20 C28 20 26 14 27 9 Z" fill="' + metal + '" opacity=".85"/>'
      ], h, 6);
      return '<rect x="30.6" y="16" width="3" height="46" rx="1.5" fill="' + wood + '"/>' + tip +
             '<circle cx="32" cy="24" r="1.8" fill="' + ec + '" opacity=".8"/>';
    },

    bow: function (h, ec) {
      var wood = pick(WOODS, h), metal = pick(METALS, h, 2);
      return '<path d="M20 6 C44 16 44 48 20 58" fill="none" stroke="' + wood + '" stroke-width="3.6" stroke-linecap="round"/>' +
             '<line x1="20" y1="6" x2="20" y2="58" stroke="#d8d2c0" stroke-width="1.2"/>' +
             '<path d="M22 30 L46 31 L40 28 M46 31 L40 34" fill="none" stroke="' + metal + '" stroke-width="2"/>' +
             '<circle cx="46" cy="31" r="1.6" fill="' + ec + '"/>';
    },

    dagger: function (h, ec) {
      var metal = pick(METALS, h), grip = pick(GRIPS, h, 3), gold = pick(GOLDS, h, 5);
      return '<path d="M32 12 L36 20 L34 38 L32 41 L30 38 L28 20 Z" fill="' + metal + '"/>' +
             '<line x1="32" y1="15" x2="32" y2="38" stroke="' + ec + '" stroke-width=".8" opacity=".6"/>' +
             '<rect x="25" y="40" width="14" height="3" rx="1.4" fill="' + gold + '"/>' +
             '<rect x="30.4" y="43" width="3.2" height="9" rx="1.4" fill="' + grip + '"/>' +
             '<circle cx="32" cy="54" r="2.2" fill="' + gold + '"/>';
    },

    disc: function (h, ec) {
      var metal = pick(METALS, h), gold = pick(GOLDS, h, 5);
      return '<circle cx="32" cy="32" r="18" fill="none" stroke="' + metal + '" stroke-width="6"/>' +
             '<circle cx="32" cy="32" r="18" fill="none" stroke="rgba(255,255,255,.2)" stroke-width="2"/>' +
             '<circle cx="32" cy="32" r="5" fill="' + gold + '"/>' +
             '<circle cx="32" cy="32" r="23" fill="none" stroke="' + ec + '" stroke-width="1" opacity=".5" stroke-dasharray="4 6"/>';
    },

    whip: function (h, ec) {
      var grip = pick(GRIPS, h), wood = pick(WOODS, h, 2);
      return '<path d="M18 54 C10 40 26 38 34 30 C44 20 50 16 46 8" fill="none" stroke="' + wood + '" stroke-width="3.4" stroke-linecap="round"/>' +
             '<rect x="14" y="50" width="6" height="11" rx="2.6" transform="rotate(-30 17 55)" fill="' + grip + '"/>' +
             '<circle cx="46" cy="8" r="2.4" fill="' + ec + '"/>';
    },

    chain: function (h, ec) {
      var metal = pick(METALS, h), grip = pick(GRIPS, h, 3);
      var links = '';
      for (var i = 0; i < 5; i++) {
        links += '<circle cx="' + (20 + i * 6) + '" cy="' + (40 - i * 6) + '" r="3" fill="none" stroke="' + metal + '" stroke-width="2"/>';
      }
      return '<rect x="10" y="44" width="5" height="14" rx="2.2" transform="rotate(-20 12 51)" fill="' + grip + '"/>' + links +
             '<path d="M48 14 L54 18 L50 24 L44 20 Z" fill="' + metal + '"/>' +
             '<circle cx="49" cy="19" r="1.6" fill="' + ec + '"/>';
    },

    pickaxe: function (h, ec) {
      var metal = pick(METALS, h), wood = pick(WOODS, h, 2);
      return '<rect x="30.4" y="14" width="3.2" height="44" rx="1.6" fill="' + wood + '"/>' +
             '<path d="M12 18 C20 8 44 8 52 18 C44 14 38 13 32 13 C26 13 20 14 12 18 Z" fill="' + metal + '"/>' +
             '<circle cx="32" cy="16" r="2" fill="' + ec + '" opacity=".8"/>';
    },

    staff: function (h, ec) {
      var wood = pick(WOODS, h), gold = pick(GOLDS, h, 5);
      return '<rect x="30.6" y="14" width="3" height="46" rx="1.5" fill="' + wood + '"/>' +
             '<circle cx="32" cy="12" r="7" fill="none" stroke="' + gold + '" stroke-width="2.4"/>' +
             '<circle cx="32" cy="12" r="3.6" fill="' + ec + '" opacity=".9"/>' +
             '<circle cx="32" cy="12" r="3.6" fill="rgba(255,255,255,.35)"/>';
    },

    shield: function (h, ec) {
      var metal = pick(METALS, h), gold = pick(GOLDS, h, 5);
      var shape = pick([
        '<path d="M32 6 C40 10 48 10 50 12 C50 34 44 50 32 58 C20 50 14 34 14 12 C16 10 24 10 32 6 Z"',
        '<path d="M16 8 L48 8 L48 34 C48 46 40 54 32 58 C24 54 16 46 16 34 Z"',
        '<circle cx="32" cy="32" r="24"'
      ], h, 2);
      return shape + ' fill="' + metal + '"/>' +
             shape + ' fill="none" stroke="' + gold + '" stroke-width="2.4"/>' +
             '<path d="M32 14 L37 24 L32 34 L27 24 Z" fill="' + ec + '" opacity=".85"/>';
    },

    helmet: function (h, ec) {
      var metal = pick(METALS, h), gold = pick(GOLDS, h, 5);
      return '<path d="M16 34 C16 18 24 10 32 10 C40 10 48 18 48 34 L48 44 L42 44 L42 32 L36 32 L36 44 L28 44 L28 32 L22 32 L22 44 L16 44 Z" fill="' + metal + '"/>' +
             '<path d="M16 30 L48 30" stroke="rgba(0,0,0,.3)" stroke-width="2"/>' +
             '<path d="M30 4 L34 4 L33 12 L31 12 Z" fill="' + ec + '"/>' +
             '<path d="M16 34 C16 18 24 10 32 10 L32 14 C26 14 20 22 20 34 Z" fill="rgba(255,255,255,.16)"/>' +
             '<circle cx="32" cy="8" r="2.6" fill="' + gold + '"/>';
    },

    chestplate: function (h, ec) {
      var metal = pick(METALS, h), gold = pick(GOLDS, h, 5);
      return '<path d="M18 12 L26 8 C28 12 36 12 38 8 L46 12 L50 22 L44 26 L44 50 C36 56 28 56 20 50 L20 26 L14 22 Z" fill="' + metal + '"/>' +
             '<path d="M32 16 L32 52" stroke="rgba(0,0,0,.28)" stroke-width="2"/>' +
             '<path d="M22 30 L42 30 M22 38 L42 38" stroke="rgba(0,0,0,.2)" stroke-width="1.6"/>' +
             '<circle cx="32" cy="23" r="3" fill="' + ec + '" opacity=".9"/>' +
             '<circle cx="25" cy="14" r="1.8" fill="' + gold + '"/><circle cx="39" cy="14" r="1.8" fill="' + gold + '"/>';
    },

    boots: function (h, ec) {
      var leather = pick(WOODS, h), metal = pick(METALS, h, 2);
      return '<path d="M22 8 L34 8 L34 34 L46 42 C50 46 48 52 42 52 L22 52 Z" fill="' + leather + '"/>' +
             '<path d="M22 8 L28 8 L28 52 L22 52 Z" fill="rgba(255,255,255,.12)"/>' +
             '<rect x="20" y="50" width="30" height="5" rx="2.4" fill="' + metal + '"/>' +
             '<path d="M22 16 L34 16" stroke="' + ec + '" stroke-width="1.6" opacity=".7"/>';
    },

    glove: function (h, ec) {
      var leather = pick(WOODS, h), metal = pick(METALS, h, 2);
      return '<path d="M22 10 L26 8 L29 14 L32 7 L36 13 L39 8 L43 12 L42 34 L46 30 L50 34 L44 44 L24 44 Z" fill="' + leather + '"/>' +
             '<rect x="22" y="42" width="22" height="12" rx="4" fill="' + metal + '"/>' +
             '<circle cx="33" cy="48" r="2.4" fill="' + ec + '" opacity=".85"/>';
    },

    ring: function (h, ec) {
      var gold = pick(GOLDS, h);
      return '<circle cx="32" cy="36" r="14" fill="none" stroke="' + gold + '" stroke-width="5"/>' +
             '<circle cx="32" cy="36" r="14" fill="none" stroke="rgba(255,255,255,.25)" stroke-width="1.6"/>' +
             '<path d="M26 18 L32 8 L38 18 L32 24 Z" fill="' + ec + '"/>' +
             '<path d="M26 18 L32 8 L32 24 Z" fill="rgba(255,255,255,.3)"/>';
    },

    amulet: function (h, ec) {
      var gold = pick(GOLDS, h);
      return '<path d="M14 8 C22 20 42 20 50 8" fill="none" stroke="' + gold + '" stroke-width="2.6"/>' +
             '<line x1="32" y1="17" x2="32" y2="26" stroke="' + gold + '" stroke-width="2"/>' +
             '<path d="M32 26 L40 36 L32 52 L24 36 Z" fill="' + ec + '"/>' +
             '<path d="M32 26 L40 36 L32 40 Z" fill="rgba(255,255,255,.3)"/>';
    },

    potion: function (h, ec) {
      var glass = 'rgba(200,220,235,.35)';
      var body = pick([
        '<circle cx="32" cy="40" r="14"', '<path d="M22 28 L42 28 L46 52 L18 52 Z"',
        '<rect x="21" y="27" width="22" height="26" rx="9"'
      ], h, 2);
      return body + ' fill="' + glass + '" stroke="#9fb4c4" stroke-width="2"/>' +
             body + ' fill="' + ec + '" opacity=".55" transform="translate(0 6) scale(1)"/>' +
             '<rect x="28" y="14" width="8" height="14" fill="' + glass + '" stroke="#9fb4c4" stroke-width="2"/>' +
             '<rect x="26" y="10" width="12" height="5" rx="2" fill="#7a4a24"/>' +
             '<circle cx="27" cy="36" r="2.4" fill="rgba(255,255,255,.5)"/>';
    },

    scroll: function (h, ec) {
      return '<rect x="18" y="12" width="28" height="40" rx="3" fill="#e8dcc0"/>' +
             '<rect x="14" y="8" width="36" height="8" rx="4" fill="#c9b890"/>' +
             '<rect x="14" y="48" width="36" height="8" rx="4" fill="#c9b890"/>' +
             '<path d="M24 24 L40 24 M24 30 L40 30 M24 36 L36 36" stroke="' + ec + '" stroke-width="2" opacity=".8"/>' +
             '<circle cx="40" cy="40" r="3.4" fill="' + ec + '" opacity=".6"/>';
    },

    ore: function (h, ec) {
      var rock = pick(['#5a544c', '#4a443c', '#6a645c'], h);
      var pts = pick([
        '<path d="M16 44 L24 24 L40 18 L50 34 L42 50 L22 52 Z"',
        '<path d="M14 40 L26 20 L44 22 L50 40 L36 54 L20 50 Z"',
        '<path d="M18 46 L20 26 L36 16 L48 28 L46 48 L28 54 Z"'
      ], h, 1);
      return pts + ' fill="' + rock + '"/>' +
             pts + ' fill="none" stroke="rgba(255,255,255,.12)" stroke-width="2"/>' +
             '<path d="M28 32 L34 28 L38 34 L32 38 Z" fill="' + ec + '"/>' +
             '<circle cx="24" cy="42" r="2" fill="' + ec + '" opacity=".75"/>' +
             '<circle cx="40" cy="42" r="1.6" fill="' + ec + '" opacity=".6"/>';
    },

    ingot: function (h, ec) {
      var metal = pick(METALS, h);
      return '<path d="M14 38 L22 26 L50 26 L42 38 Z" fill="' + metal + '"/>' +
             '<path d="M14 38 L42 38 L42 46 L14 46 Z" fill="' + metal + '" opacity=".8"/>' +
             '<path d="M42 38 L50 26 L50 34 L42 46 Z" fill="' + metal + '" opacity=".6"/>' +
             '<path d="M22 26 L50 26 L46 31 L18 31 Z" fill="rgba(255,255,255,.25)"/>' +
             '<line x1="20" y1="42" x2="36" y2="42" stroke="' + ec + '" stroke-width="1.6" opacity=".6"/>';
    },

    wood: function (h, ec) {
      var bark = pick(WOODS, h), core = '#c9a06a';
      return '<rect x="14" y="22" width="36" height="14" rx="7" transform="rotate(-18 32 32)" fill="' + bark + '"/>' +
             '<ellipse cx="47" cy="20" rx="6.4" ry="7" transform="rotate(-18 47 20)" fill="' + core + '"/>' +
             '<ellipse cx="47" cy="20" rx="3" ry="3.4" transform="rotate(-18 47 20)" fill="' + bark + '" opacity=".55"/>' +
             '<rect x="12" y="34" width="34" height="13" rx="6.5" transform="rotate(-10 29 40)" fill="' + bark + '" opacity=".9"/>' +
             '<path d="M20 28 L34 24" stroke="' + ec + '" stroke-width="1.6" opacity=".55"/>';
    },

    herb: function (h, ec) {
      var stem = '#4a7a3a';
      var bloom = pick([
        '<circle cx="32" cy="18" r="6" fill="' + ec + '"/><circle cx="26" cy="22" r="4.4" fill="' + ec + '" opacity=".8"/><circle cx="38" cy="22" r="4.4" fill="' + ec + '" opacity=".8"/>',
        '<path d="M32 10 L36 20 L32 26 L28 20 Z" fill="' + ec + '"/><path d="M24 16 L30 22 L26 28 Z" fill="' + ec + '" opacity=".75"/><path d="M40 16 L34 22 L38 28 Z" fill="' + ec + '" opacity=".75"/>',
        '<ellipse cx="32" cy="16" rx="5" ry="8" fill="' + ec + '"/>'
      ], h, 3);
      return '<path d="M32 56 C30 42 30 34 32 24" fill="none" stroke="' + stem + '" stroke-width="2.6"/>' +
             '<path d="M32 44 C24 42 20 36 20 30 C28 32 31 36 32 40 Z" fill="#5d9a48"/>' +
             '<path d="M32 38 C40 36 44 30 44 24 C36 26 33 30 32 34 Z" fill="#6fae54"/>' +
             bloom;
    },

    hide: function (h, ec) {
      var fur = pick(['#8a5a2b', '#7a5a3a', '#9a6a3b'], h);
      return '<path d="M18 14 C24 8 40 8 46 14 L52 24 C50 30 50 38 52 46 C44 54 20 54 12 46 C14 38 14 30 12 24 Z" fill="' + fur + '"/>' +
             '<path d="M18 14 C24 8 40 8 46 14 L44 20 C36 16 28 16 20 20 Z" fill="rgba(255,255,255,.12)"/>' +
             '<path d="M22 28 L28 34 M36 26 L42 32 M28 42 L34 46" stroke="rgba(0,0,0,.25)" stroke-width="2"/>' +
             '<circle cx="32" cy="32" r="2.4" fill="' + ec + '" opacity=".7"/>';
    },

    gem: function (h, ec) {
      var cut = pick([
        '<path d="M32 8 L48 24 L32 56 L16 24 Z"', '<path d="M20 14 L44 14 L52 30 L32 54 L12 30 Z"',
        '<path d="M32 10 L46 20 L46 40 L32 54 L18 40 L18 20 Z"'
      ], h, 1);
      return cut + ' fill="' + ec + '"/>' +
             cut + ' fill="none" stroke="rgba(255,255,255,.4)" stroke-width="1.6"/>' +
             '<path d="M32 8 L48 24 L32 30 L16 24 Z" fill="rgba(255,255,255,.3)"/>' +
             '<path d="M32 30 L32 56" stroke="rgba(0,0,0,.2)" stroke-width="1.4"/>';
    },

    rune: function (h, ec, opts) {
      var glyph = (opts && opts.glyph) || 'ᚱ';
      return '<circle cx="32" cy="32" r="22" fill="#241812"/>' +
             '<circle cx="32" cy="32" r="22" fill="none" stroke="' + ec + '" stroke-width="2" opacity=".7"/>' +
             '<circle cx="32" cy="32" r="17" fill="none" stroke="rgba(245,232,204,.15)" stroke-width="1" stroke-dasharray="3 4"/>' +
             '<text x="32" y="41" text-anchor="middle" font-size="26" font-family="Segoe UI Historic, Segoe UI Symbol, serif" fill="' + ec + '">' + glyph + '</text>';
    },

    bomb: function (h, ec) {
      return '<circle cx="30" cy="38" r="16" fill="#3a3a40"/>' +
             '<circle cx="24" cy="32" r="4.4" fill="rgba(255,255,255,.18)"/>' +
             '<rect x="26" y="18" width="9" height="6" rx="2" fill="#5a5a62"/>' +
             '<path d="M34 18 C38 12 44 14 46 9" fill="none" stroke="#8a5a2b" stroke-width="2.4"/>' +
             '<path d="M46 9 L50 5 M46 9 L51 9 M46 9 L44 4" stroke="' + ec + '" stroke-width="2" stroke-linecap="round"/>';
    },

    arrow: function (h, ec) {
      var wood = pick(WOODS, h), metal = pick(METALS, h, 2);
      return '<line x1="14" y1="50" x2="46" y2="18" stroke="' + wood + '" stroke-width="2.6"/>' +
             '<path d="M46 18 L54 10 L52 20 L44 22 Z" fill="' + metal + '"/>' +
             '<path d="M14 50 L10 58 L18 54 Z" fill="' + ec + '"/>' +
             '<path d="M18 46 L12 48 M22 42 L16 44" stroke="' + ec + '" stroke-width="1.8"/>';
    }
  };

  /* ---------- classificacao de item -> silhueta ---------- */
  var FAMILY_RULES = [
    [/espada grande|montante/, 'greatsword'],
    [/espada|cimitarra|katana|rapieira|lamina|gladio|sabre/, 'sword'],
    [/machado/, 'axe'],
    [/martelo|malho|maca|kanabo|mangual|estrela da manha|clava|porrete/, 'hammer'],
    [/lanca|pique|glaive|alabarda|tridente|partasana/, 'polearm'],
    [/arco|besta/, 'bow'],
    [/adaga|punhal|faca/, 'dagger'],
    [/chakram|bumerangue|disco/, 'disc'],
    [/chicote/, 'whip'],
    [/kusarigama|nunchaku|corrente/, 'chain'],
    [/picareta/, 'pickaxe'],
    [/cajado|bastao|foco|varinha|orbe|cetro/, 'staff'],
    [/escudo|broquel/, 'shield'],
    [/elmo|capacete|tiara|capuz|chapeu/, 'helmet'],
    [/peitoral|armadura|couraca|gibao|tunica|veste|manto|robe/, 'chestplate'],
    [/bota|grevas|sapato/, 'boots'],
    [/luva|manopla|bracadeira/, 'glove'],
    [/anel/, 'ring'],
    [/amuleto|colar|pingente|talisma/, 'amulet'],
    [/pocao|frasco|elixir|tonico/, 'potion'],
    [/pergaminho/, 'scroll'],
    [/bomba|granada/, 'bomb'],
    [/flecha|virote|municao/, 'arrow']
  ];

  var MATERIAL_RULES = [
    [/lingote|liga|aco|ferro|cobre|prata|ouro|bronze|estanho|metal/, 'ingot'],
    [/cascalho|minerio|obsidiana|fulgurita|corrosita|pedra|rocha|carvao|cristal|ametista|quartzo|geodo|po de/, 'ore'],
    [/abeto|carvalho|bambu|cedro|freixo|salgueiro|teixo|pinheiro|betula|nogueira|graveto|acacia|bordo|cipreste|cerne|madeira|viga|tronco/, 'wood'],
    [/erva|alga|hera|flor|raiz|folha|cogumelo|musgo|semente|brote|lotus|cicuta/, 'herb'],
    [/couro|pele|presa|garra|osso|chifre|escama|pena|tendao|bolsa|glandula|sangue/, 'hide']
  ];

  function classify(spec) {
    var name = slug(spec.family || spec.name || '');
    var kind = slug(spec.kind || '');
    var i;
    if (kind === 'runa' || kind === 'rune') return 'rune';
    if (kind === 'material' || kind === 'materia-prima' || kind === 'raw') {
      for (i = 0; i < MATERIAL_RULES.length; i++) {
        if (MATERIAL_RULES[i][0].test(name)) return MATERIAL_RULES[i][1];
      }
      return 'gem';
    }
    for (i = 0; i < FAMILY_RULES.length; i++) {
      if (FAMILY_RULES[i][0].test(name)) return FAMILY_RULES[i][1];
    }
    if (kind === 'arma') return 'sword';
    if (kind === 'armadura') return 'chestplate';
    if (kind === 'escudo') return 'shield';
    if (kind === 'consumivel') return 'potion';
    if (kind === 'municao' || kind === 'flecha') return 'arrow';
    return 'gem';
  }

  /* ---------- overlay de encantamento (muda o icone) ---------- */
  function enchantOverlay(spec, ec) {
    var lines = (spec.enchant && spec.enchant.lines) || [];
    var glyph = 'ᚠ';
    if (window.BonfireRunes && lines.length) {
      var parsed = window.BonfireRunes.hashRune(lines[0]);
      glyph = parsed || glyph;
    }
    return '<ellipse cx="32" cy="52" rx="20" ry="6" fill="' + ec + '" opacity=".18"/>' +
           '<text x="50" y="18" text-anchor="middle" font-size="13" font-family="Segoe UI Historic, Segoe UI Symbol, serif" fill="' + ec + '" opacity=".95">' + glyph + '</text>' +
           '<circle cx="50" cy="14" r="8.4" fill="none" stroke="' + ec + '" stroke-width="1.2" opacity=".6"/>' +
           '<circle cx="14" cy="46" r="1.4" fill="' + ec + '" opacity=".8"/>' +
           '<circle cx="18" cy="52" r="1" fill="' + ec + '" opacity=".6"/>' +
           '<circle cx="12" cy="54" r=".8" fill="' + ec + '" opacity=".5"/>';
  }

  /* ---------- API ---------- */
  function makeIcon(spec) {
    spec = spec || {};
    var h = hash(spec.seed || spec.name || spec.family || 'item');
    var shapeKey = spec.shape || classify(spec);
    var draw = SHAPES[shapeKey] || SHAPES.gem;
    var ec = elemColor(spec.elements && spec.elements.length ? spec.elements[0] : spec.element);
    var rc = rarityColor(spec.rarity);
    var body = draw(h, ec, spec);
    var ench = (spec.enchanted || (spec.enchant && spec.enchant.lines && spec.enchant.lines.length)) ? enchantOverlay(spec, ec) : '';
    var glow = ench ? '<ellipse cx="32" cy="34" rx="24" ry="24" fill="' + ec + '" opacity=".10"/>' : '';
    return '<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="' +
           (spec.name || '').replace(/"/g, '&quot;') + '" data-rarity-color="' + rc + '">' +
           glow + body + ench + '</svg>';
  }

  function iconInto(el, spec) {
    el.innerHTML = makeIcon(spec);
  }

  window.BonfireIcons = {
    makeIcon: makeIcon,
    iconInto: iconInto,
    classify: classify,
    elemColor: elemColor,
    rarityColor: rarityColor,
    hash: hash
  };
})();
