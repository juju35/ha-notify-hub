// The illustrated headers' drawing kit and the Journal scene (the street, the mailbox), shared by the panel and the
// card: both entry files list this module, so each bundle carries it. Only `var` at the top level: Home Assistant loads
// both scripts in one page, and declaring the same `var` twice is allowed.
// A scene is drawn on 1100 x 80 (its floor apart, 10 px under it); its background goes on past both sides, so a wider
// header shows no edge. `night`: the dark theme. `tone`: ok, bad (a critical one to acknowledge: a beacon), idle
// (quiet hours: "z z z").
export var NHS_X0 = -1700;
export var NHS_W = 4600;

export var nhsKit = (prefix, night, tone) => {
  var out = [];
  var ids = 0;
  var id = () => `nhs-${prefix}${++ids}`;
  var n1 = (v) => Math.round(v * 10) / 10;
  var c = (day, dark) => (night ? dark : day);
  var add = (s) => void out.push(s);
  var rect = (x, y, w, h, fill, r = 0, extra = '') => add(`<rect x="${n1(x)}" y="${n1(y)}" width="${n1(w)}" height="${n1(h)}" rx="${r}" fill="${fill}" ${extra}/>`);
  var circle = (x, y, r, fill, extra = '') => add(`<circle cx="${n1(x)}" cy="${n1(y)}" r="${r}" fill="${fill}" ${extra}/>`);
  var oval = (x, y, rx, ry, fill, extra = '') => add(`<ellipse cx="${n1(x)}" cy="${n1(y)}" rx="${rx}" ry="${ry}" fill="${fill}" ${extra}/>`);
  var shape = (d, fill, extra = '') => add(`<path d="${d}" fill="${fill}" ${extra}/>`);
  var line = (d, color, w = 1.5, extra = '') => add(`<path d="${d}" fill="none" stroke="${color}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" ${extra}/>`);
  var group = (attrs, draw) => {
    add(`<g ${attrs}>`);
    draw();
    add('</g>');
  };
  // A vertical gradient: [day top, day bottom, night top, night bottom]
  var grad = (d1, d2, n1_, n2_) => {
    var g = id();
    add(`<defs><linearGradient id="${g}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${c(d1, n1_)}"/><stop offset="1" stop-color="${c(d2, n2_)}"/></linearGradient></defs>`);
    return `url(#${g})`;
  };
  var glow = (x, y, rx, color, opacity, ry = rx) => {
    var g = id();
    add(`<defs><radialGradient id="${g}"><stop offset="0" stop-color="${color}" stop-opacity="${opacity}"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></radialGradient></defs>`);
    oval(x, y, rx, ry, `url(#${g})`);
  };
  // The background: its top colour goes on above the scene (tall header, a phone's status bar)
  var backdrop = (...colors) => {
    rect(NHS_X0, -140, NHS_W, 141, c(colors[0], colors[2]));
    rect(NHS_X0, 0, NHS_W, 80, grad(...colors));
  };
  var sky = (colors, x) => {
    backdrop(...colors);
    if (!night) {
      glow(x, 17, 26, '#ffdf70', 0.75);
      circle(x, 17, 8, '#ffc53a');
      circle(x - 1.5, 15.5, 5, '#ffe07a', 'opacity=".7"');
      return;
    }
    add(`<g fill="#fff" opacity=".75">${Array.from({ length: 90 }, (_, i) => `<circle cx="${NHS_X0 + ((i * 397) % NHS_W)}" cy="${3 + ((i * 31) % 38)}" r="${0.5 + (i % 3) * 0.2}"/>`).join('')}</g>`);
    glow(x, 17, 22, '#dfe8ff', 0.4);
    circle(x, 17, 7, '#f1ecd2');
    circle(x - 2, 15.5, 1.6, '#d6cfae');
    circle(x + 2.4, 19, 1.9, '#d6cfae');
  };
  var cloud = (x, y, k) =>
    add(`<path transform="translate(${x} ${y}) scale(${k})" fill="${grad('#ffffff', '#d3e4f4', '#5a6f92', '#36486a')}" d="M-25 3a5 5 0 0 1 4-7a9 9 0 0 1 9-7a12 12 0 0 1 22-3a9 9 0 0 1 14 8a5 5 0 0 1 5 9a3 3 0 0 1-3 4H-20a5 5 0 0 1-5-4z"/>`);
  // A strip of land 1100 wide, repeated past both sides (its two ends are at the same height)
  var land = (d, fill) => {
    for (var dx of [-2200, -1100, 0, 1100, 2200]) shape(d, fill, dx ? `transform="translate(${dx} 0)"` : '');
  };
  var hills = (far, near) => {
    land('M0 60Q150 44 320 58T640 50T900 58T1100 60V80H0Z', grad(far[0], far[1], '#24485a', '#1d3b46'));
    land('M0 71Q200 63 420 71T800 66T1100 71V80H0Z', grad(near[0], near[1], '#23503f', '#183a2d'));
  };
  var tree = (x, k) => {
    var trunk = c('#6e4027', '#4a3020');
    var leaves = grad('#a8cf3f', '#6fae28', '#3c6b45', '#234a35');
    add(`<g transform="translate(${x} 80) scale(${k})"><ellipse rx="13" ry="2" fill="#0b2239" opacity=".2"/><path d="M-1.8 0L-1.2-17H1.2L1.8 0Z" fill="${trunk}"/><g fill="${leaves}"><circle cx="-8" cy="-22" r="8"/><circle cx="8" cy="-21" r="8.5"/><circle cx="-4" cy="-31" r="9"/><circle cx="6" cy="-32" r="8"/><circle cy="-24" r="9"/></g><path d="M0-14V-28M0-20L-5-25M0-22L5-27" stroke="${trunk}" stroke-width="1.3" stroke-linecap="round"/></g>`);
  };
  var bush = (x, k) =>
    add(`<g transform="translate(${x} 80) scale(${k})" fill="${grad('#8cc63a', '#5a9e24', '#35633f', '#204632')}"><circle cx="-6" cy="-3.5" r="4.5"/><circle cy="-6" r="5.5"/><circle cx="6.5" cy="-4" r="5"/><rect x="-10.5" y="-4" width="22" height="4" rx="2"/></g>`);
  // A letter, `w` wide, centred on x, y
  var letter = (x, y, w, turn = 0, color = '#3b82f6', cls = '', seal = false) => {
    var h = w * 0.68;
    var s = n1(w * 0.075);
    add(`<g transform="translate(${n1(x)} ${n1(y)}) rotate(${turn})"><g class="${cls}"><rect x="${n1(-w / 2)}" y="${n1(-h / 2)}" width="${w}" height="${n1(h)}" rx="${n1(w * 0.09)}" fill="${c('#ffffff', '#e6ebf3')}" stroke="${color}" stroke-width="${s}"/><path d="M${n1(-w / 2)} ${n1(-h * 0.36)}L0 ${n1(h * 0.12)}L${n1(w / 2)} ${n1(-h * 0.36)}" fill="none" stroke="${color}" stroke-width="${s}" stroke-linejoin="round"/>${seal ? `<circle cy="${n1(h * 0.12)}" r="${n1(w * 0.13)}" fill="${seal}"/>` : ''}</g></g>`);
  };
  // A critical one waits: a beacon standing on x, y
  var beacon = (x, y, k) => {
    if (tone !== 'bad') return;
    group('class="nhs-blink"', () => glow(x, y - 6 * k, 30 * k, '#ff3b30', 0.55));
    add(`<g transform="translate(${x} ${y}) scale(${k})"><path d="M-7-2V-8a7 7 0 0 1 14 0V-2Z" fill="#ff5a4f"/><path d="M-3.5-3V-8a3.5 3.5 0 0 1 3-3.5" stroke="#fff" stroke-width="1.6" fill="none" stroke-linecap="round" opacity=".8"/><rect x="-9.5" y="-3" width="19" height="4" rx="1.5" fill="#a51d18"/><path d="M-12-13l-4-3M12-13l4-3M0-18v-4.5" stroke="#ef4444" stroke-width="2" stroke-linecap="round"/></g>`);
  };
  // Quiet hours
  var snooze = (x, y) => {
    if (tone !== 'idle') return;
    [[0, 0, 5], [8, -8, 6.5], [18, -18, 8.5]].forEach(([dx, dy, z], i) => {
    line(`M${x + dx} ${y + dy}h${z}l${-z} ${z}h${z}`, c('#4c5fa8', '#c9d6ff'), 1.8, `class="nhs-z nhs-z${i}"`);
  });
  };
  return { out, id, c, add, rect, circle, oval, shape, line, group, grad, glow, backdrop, sky, cloud, land, hills, tree, bush, letter, beacon, snooze, tone, night };
};

export var nhsHouse = (k, x, scale) => {
  var { c } = k;
  var id = k.id();
  k.add(`<defs><linearGradient id="${id}w" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${c('#3f6790', '#2a4666')}"/><stop offset="1" stop-color="${c('#48607f', '#2c3e56')}"/></linearGradient><linearGradient id="${id}v" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${c('#375a80', '#233b58')}"/><stop offset="1" stop-color="${c('#405874', '#26374d')}"/></linearGradient><linearGradient id="${id}r" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${c('#ff6a2a', '#b8461c')}"/><stop offset="1" stop-color="${c('#f6461a', '#93300f')}"/></linearGradient><linearGradient id="${id}p" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${c('#1f63dc', '#1a3f88')}"/><stop offset="1" stop-color="${c('#1450bd', '#12306c')}"/></linearGradient><linearGradient id="${id}c" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="${c('#8f8f8f', '#666c76')}"/><stop offset="1" stop-color="${c('#b9b9b9', '#858b95')}"/></linearGradient><linearGradient id="${id}g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff0a0"/><stop offset="1" stop-color="#ffd94a"/></linearGradient><linearGradient id="${id}d" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${c('#17d0b4', '#0f9c86')}"/><stop offset="1" stop-color="${c('#0bb79c', '#0a7f6d')}"/></linearGradient></defs><g transform="translate(${(x - 414 * scale).toFixed(1)} ${(80 - 690 * scale).toFixed(1)}) scale(${scale})"><ellipse cx="863" cy="692" rx="470" ry="16" fill="#0b2239" opacity=".22"/><path d="M445 350L638 190L820 350V690H445Z" fill="url(#${id}w)"/><path d="M820 345H1285V690H820Z" fill="url(#${id}v)"/><path d="M820 345H1285V378H820Z" fill="#0c1f38" opacity=".3"/><path d="M445 420h375M445 480h375M445 560h375M445 620h375M820 420h465M820 560h465M820 620h465" stroke="#0c1f38" stroke-width="3" opacity=".13"/><path d="M676 82H772V190H730L676 160Z" fill="url(#${id}c)"/><rect x="661" y="45" width="126" height="38" rx="7" fill="${c('#a6a6a6', '#767c86')}"/><path d="M638 160H1085L1312 345V356H832Z" fill="url(#${id}r)"/><path d="M700 212h440M765 270h447M812 322h465" stroke="#5c1500" stroke-width="3" opacity=".14"/><path d="M830 342H1312V357H830Z" fill="${c('#dd3a10', '#7a270b')}"/><path d="M414 345L638 163L834 340V357H820L638 197L446 357H414Z" fill="url(#${id}r)"/><path d="M416 344L638 164L832 341" stroke="${c('#ff9a4a', '#d0662f')}" stroke-width="6" fill="none"/><path d="M756 197h62l60.0 103h-62Z" fill="url(#${id}p)" stroke="${c('#cfe0ff', '#5b7fc0')}" stroke-width="5"/><path d="M820 197h62l60.0 103h-62Z" fill="url(#${id}p)" stroke="${c('#cfe0ff', '#5b7fc0')}" stroke-width="5"/><path d="M948 197h62l60.0 103h-62Z" fill="url(#${id}p)" stroke="${c('#cfe0ff', '#5b7fc0')}" stroke-width="5"/><path d="M1012 197h62l60.0 103h-62Z" fill="url(#${id}p)" stroke="${c('#cfe0ff', '#5b7fc0')}" stroke-width="5"/><path d="M786 249H913M978 249H1105" stroke="${c('#cfe0ff', '#5b7fc0')}" stroke-width="4"/><circle cx="638" cy="286" r="25" fill="#ffe27a" stroke="#5a7796" stroke-width="5"/><rect x="531" y="412" width="210" height="138" rx="4" fill="${c('#a5680f', '#7a4b0b')}"/><rect x="543" y="423" width="85" height="118" fill="url(#${id}g)"/><rect x="644" y="423" width="85" height="118" fill="url(#${id}g)"/><path d="M543 482H729" stroke="${c('#a5680f', '#7a4b0b')}" stroke-width="5"/><path d="M555 536L616 440M656 536L719 440" stroke="#fff" stroke-width="9" opacity="0.4"/><rect x="1057" y="412" width="178" height="138" rx="4" fill="${c('#a5680f', '#7a4b0b')}"/><rect x="1069" y="423" width="69" height="118" fill="url(#${id}g)"/><rect x="1154" y="423" width="69" height="118" fill="url(#${id}g)"/><path d="M1069 482H1223" stroke="${c('#a5680f', '#7a4b0b')}" stroke-width="5"/><path d="M1081 536L1126 440M1166 536L1213 440" stroke="#fff" stroke-width="9" opacity="0.4"/><path d="M880 414H1010V668H880Z" fill="#1b3350"/><rect x="882" y="420" width="112" height="250" fill="url(#${id}d)"/><rect x="917" y="465" width="42" height="44" fill="#ffe680"/><circle cx="894" cy="556" r="8" fill="#e6c25a"/><rect x="855" y="669" width="177" height="21" rx="3" fill="#8593a3"/></g>`);
  if (!k.night) return;
  for (var w of [222, 732]) k.glow(x + w * scale, 80 - 210 * scale, 21, '#ffd45a', 0.35);
};

// The mailbox on its post, a letter sticking out; its flag goes up on an alert to acknowledge.
export var nhsMailbox = (k, x, scale) => {
  var { c, grad } = k;
  var up = k.tone === 'bad';
  var flag = up ? -70 : -47;
  k.group(`transform="translate(${x} 80) scale(${scale})"`, () => {
    k.oval(0, 0, 15, 2, '#0b2239', 'opacity=".2"');
    k.rect(-3, -32, 6, 32, grad('#b98148', '#8f5e2e', '#7a5534', '#573a20'));
    k.line('M-3-24L-13-32M3-24L13-32', c('#8f5e2e', '#573a20'), 2.4);
    k.shape('M-24-32V-46a14 14 0 0 1 14-14H12a14 14 0 0 1 14 14V-32Z', grad('#5b9bff', '#2f74ea', '#3d70cc', '#274f9e'));
    var door = grad('#2f6cf0', '#1d50c8', '#2c58ad', '#1d3f80');
    k.shape('M-24-32V-46a14 14 0 0 1 28 0V-32Z', door);
    k.line('M-10-60H12', '#fff', 1.6, 'opacity=".5"');
    k.line('M-19-49a10 10 0 0 1 9-7', '#fff', 1.8, 'opacity=".55"');
    k.letter(-10, -46, 17, -8);
    k.shape('M-19-41H-1V-34H-19Z', door);
    k.rect(-17, -43, 14, 3, '#14294d', 1.5);
    k.rect(-14, -38, 8, 4, '#fff', 1, 'opacity=".85"');
    k.rect(17, flag, 2.6, -37 - flag, c('#64748b', '#94a3b8'));
    k.rect(19.6, flag, 12, 8, up ? '#ef4444' : c('#94a3b8', '#64748b'), 1);
  });
};

// Journal: the letters fly down the street into the mailbox. `beaconAt`: where the beacon stands (the house's roof, or
// beside the mailbox on the card, which has no room for the house).
export var nhsJournal = (k, beaconAt = [719, 20, 0.68]) => {
  var { c } = k;
  k.sky(['#9fd2f7', '#e3f3fd', '#101d38', '#2b4570'], 392);
  for (var [cx, cy, cs] of [[470, 18, 0.75], [690, 14, 0.6], [905, 20, 0.8]]) k.cloud(cx, cy, cs);
  k.hills(['#c4e4b8', '#9fd08f'], ['#9ad07a', '#6fb552']);
  for (var [tx, ts] of [[352, 0.8], [780, 1.15], [806, 0.85], [1010, 1], [1040, 0.8]]) k.tree(tx, ts);
  nhsHouse(k, 655, 0.105);
  k.bush(640, 1.1);
  k.bush(758, 1);
  var fence = c('#ffffff', '#8b98ae');
  k.rect(828, 62, 170, 2.5, fence);
  k.rect(828, 71, 170, 2.5, fence);
  k.shape(Array.from({ length: 15 }, (_, i) => `M${830 + i * 12} 80V59l2.5-3l2.5 3V80Z`).join(''), fence);
  k.line('M405 60Q450 12 500 30T556 32', c('#4f86d8', '#8fb2ee'), 1.8, 'stroke-dasharray="3 6"');
  k.letter(424, 44, 24, -12, '#3b82f6', 'nhs-fly');
  k.letter(466, 25, 24, -4, '#3b82f6', 'nhs-fly nhs-fly2', '#f59e0b');
  k.letter(512, 31, 24, 8, '#3b82f6', 'nhs-fly nhs-fly3');
  nhsMailbox(k, 584, 1.08);
  k.letter(556, 76, 16, -6);
  k.letter(548, 72.5, 16, 9);
  k.beacon(...beaconAt);
  k.snooze(618, 34);
};

// The floor under a scene, 10 px high whatever the header's height: [day, night] and the lines on it.
export var nhsFloor = (night, colors, kind) => {
  var every = (step, draw) => Array.from({ length: Math.ceil(NHS_W / step) }, (_, i) => draw(i * step)).join('');
  var lines = {
    path: () => `<path d="${every(26, (x) => `M${x} 1v9`)}" stroke="#5c6672" stroke-width=".9" opacity=".35"/>`,
    tile: () => `<path d="${every(30, (x) => `M${x} 0l-8 10`)}" stroke="#fff" opacity=".35"/>`,
    road: () => `<path d="M0 5.5H${NHS_W}" stroke="#fff" stroke-width="1.6" stroke-dasharray="14 11" opacity=".85"/>`,
    wood: () => `<path d="M0 5.5H${NHS_W}${every(62, (x) => `M${x + 34} 1v4.5M${x + 8} 5.5v4.5`)}" stroke="#3b2410" stroke-width=".8" opacity=".3"/>`,
    grass: () => `<path d="${every(17, (x) => `M${x} 4l2-3l2 3`)}" fill="none" stroke="${night ? '#41705a' : '#5f9a4c'}" stroke-width="1.1"/>`,
  };
  return `<svg width="${NHS_W}" height="10" aria-hidden="true"><path d="M0 0H${NHS_W}V10H0Z" fill="${night ? colors[1] : colors[0]}"/><path d="M0 .6H${NHS_W}" stroke="#fff" stroke-width="1.2" opacity=".3"/>${lines[kind]()}</svg>`;
};
export var NHS_JOURNAL_FLOOR = [['#b9c1cb', '#475063'], 'path'];

// `focus`: the x of the scene's main item, the one a narrow header keeps in sight.
export var nhsSvg = (k, focus) => `<svg class="scene" style="--fx:${focus}" width="1100" height="80" viewBox="0 0 1100 80" aria-hidden="true">${k.out.join('')}</svg>`;

export var NHS_CSS = `
      .scene { position: absolute; bottom: 10px; overflow: visible; }
      .ground { position: absolute; left: 0; right: 0; bottom: 0; height: 10px; overflow: hidden; } .ground svg { display: block; }
      .nhs-fly { animation: nhs-fly 5s ease-in-out infinite; } .nhs-fly2 { animation-delay: -1.7s; } .nhs-fly3 { animation-delay: -3.3s; }
      .nhs-blink { animation: nhs-blink 1.4s ease-in-out infinite; }
      .nhs-z { animation: nhs-blink 3s ease-in-out infinite; } .nhs-z1 { animation-delay: -2s; } .nhs-z2 { animation-delay: -1s; }
      @keyframes nhs-fly { 0%, 100% { transform: translate(0, 0); } 50% { transform: translate(3px, -3px); } }
      @keyframes nhs-blink { 0%, 100% { opacity: 1; } 50% { opacity: .45; } }
      @media (prefers-reduced-motion: reduce) { .scene * { animation: none !important; } }
`;
