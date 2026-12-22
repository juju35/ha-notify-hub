// The panel's header: one scene per tab, on the kit it shares with the card (../scene/scene.js). Journal: the street
// and its mailbox. Routing: a sorting office. Rules: a checkpoint (the light of the priorities, the clock of the quiet
// hours). Sources: the house cut open. Statistics: a pile of letters per day, from the week's own numbers. My
// notifications: a reading corner. Settings: a workshop, the bell on the bench.
import { NHS_CSS, NHS_JOURNAL_FLOOR, NHS_W, NHS_X0, nhsFloor, nhsJournal, nhsKit, nhsSvg } from "../scene/scene.js";

var NHP_WALL = {
  stripe: [22, 80, (c) => `<rect width="11" height="80" fill="#fff" opacity="${c(0.28, 0.03)}"/>`],
  tile: [20, 14, (c) => `<path d="M0 .4H20M0 7.4H20M5 0V7M15 7V14" stroke="${c('#7d94ad', '#0b1424')}" stroke-width=".8" opacity="${c(0.22, 0.4)}"/>`],
  dot: [14, 14, (c) => `<g fill="#fff" opacity="${c(0.6, 0.07)}"><circle cx="3" cy="3" r="1.3"/><circle cx="10" cy="10" r="1.3"/></g>`],
  plank: [60, 16, (c) => `<path d="M0 .5H60M20 0V16" stroke="#5a3a1c" stroke-width=".9" opacity="${c(0.16, 0.4)}"/>`],
};
var nhpPattern = (k, w, h, inner) => {
  var id = k.id();
  k.add(`<defs><pattern id="${id}" width="${w}" height="${h}" patternUnits="userSpaceOnUse">${inner}</pattern></defs>`);
  return `url(#${id})`;
};
var nhpWall = (k, colors, kind) => {
  var [w, h, inner] = NHP_WALL[kind];
  k.backdrop(...colors);
  k.rect(NHS_X0, -140, NHS_W, 220, nhpPattern(k, w, h, inner(k.c)));
  k.rect(NHS_X0, 74, NHS_W, 6, k.c('#fff', '#46506a'), 0, 'opacity=".8"');
};
var nhpPlant = (k, x, scale, y = 80) => {
  var { c } = k;
  k.add(`<g transform="translate(${x} ${y}) scale(${scale})"><path d="M0-10Q-9-16-10-27Q-1-22 0-10M0-10Q9-15 11-25Q2-21 0-10M0-10Q-3-22 1-33Q5-22 0-10M0-10Q-10-10-14-17Q-5-18 0-10M0-10Q9-9 14-15Q6-17 0-10" fill="${c('#4aa564', '#2f7a4e')}"/><path d="M0-10Q-5-18-9-25M0-10Q5-17 10-24M0-10Q0-22 1-31" stroke="${c('#2f8048', '#235e3b')}" stroke-width=".8" fill="none"/><path d="M-7-11H7L5 0H-5Z" fill="${c('#d0744a', '#8a4a2c')}"/><rect x="-8" y="-13" width="16" height="3.2" rx="1" fill="${c('#e08a5e', '#9b5635')}"/></g>`);
};
var nhpBell = (k, x, y, scale, cls = '') =>
  k.add(`<g transform="translate(${x} ${y}) scale(${scale})"><g class="${cls}"><circle cy="-15" r="2.6" fill="#c98512"/><path d="M-11 4C-8 1-8.5-3-8.5-5a8.5 9 0 0 1 17 0C8.5-3 8 1 11 4Z" fill="${k.grad('#ffd766', '#f0a020', '#f0c04a', '#c07c14')}"/><path d="M-5-8a5 5 0 0 1 3-4" stroke="#fff" stroke-width="1.6" stroke-linecap="round" fill="none" opacity=".7"/><rect x="-12.5" y="3" width="25" height="3.2" rx="1.6" fill="#c98512"/><circle cy="8" r="2.7" fill="#a86a0c"/></g></g>`);
var nhpHandset = (k, x, y, h) => {
  var w = h * 0.52;
  var left = x - w / 2;
  k.rect(left, y - h, w, h, k.c('#22344b', '#0c1526'), 3.5);
  k.rect(left + 1.6, y - h + 1.6, w - 3.2, h - 3.2, k.grad('#eaf2ff', '#bcd5ff', '#28406b', '#1b2c4d'), 2.4);
  k.rect(left + 3.2, y - h + 6, w - 6.4, 5, '#fff', 1.4);
  k.circle(left + 5.4, y - h + 8.5, 1.2, '#3b82f6');
  k.rect(left + 3.2, y - h + 13, w - 6.4, 5, '#fff', 1.4, 'opacity=".75"');
  k.circle(left + 5.4, y - h + 15.5, 1.2, '#22a55b');
};

var nhpRouting = (k) => {
  var { c, rect, circle, line, letter, grad } = k;
  nhpWall(k, ['#e2ecfb', '#c6d9f4', '#1b2740', '#25365a'], 'tile');
  // The pigeonholes
  var colors = ['#3b82f6', '#f59e0b', '#22a55b', '#ef4444', '#8b5cf6'];
  rect(345, 8, 112, 40, c('#a8743f', '#6b4a2b'), 2);
  for (var i = 0; i < 10; i++) {
    var row = i > 4 ? 1 : 0;
    var x = 348 + (i % 5) * 21.4;
    rect(x, 11 + row * 18, 19, 15.5, c('#6f4a24', '#3d2915'), 1);
    if (((i % 5) + row * 2) % 3 !== 2) letter(x + 9, 20.8 + row * 18, 13, [-6, 4, 7][((i % 5) + row) % 3], colors[((i % 5) + row) % 5]);
  }
  // The belt
  rect(330, 62, 232, 8, c('#3d4b5e', '#2a3548'), 4);
  for (var r = 0; r < 12; r++) circle(338 + r * 19.6, 66, 2.6, c('#aeb9c7', '#75839a'));
  for (var leg of [360, 440, 530]) rect(leg, 70, 5, 10, c('#7b8794', '#4d5a70'));
  colors.slice(0, 4).forEach((color, n) => {
    letter([372, 424, 476, 524][n], 53.5, 22, 0, color, 'nhp-belt');
  });
  // The sorting machine
  rect(556, 18, 54, 62, grad('#4f8ff7', '#2563eb', '#2f5fb8', '#234a94'), 5);
  rect(556, 18, 54, 7, '#fff', 4, 'opacity=".25"');
  rect(564, 29, 38, 17, '#10213f', 2.5);
  line('M570 37.5h11l12-5m-12 5l12 5', '#7fd4ff', 2);
  circle(594, 32.5, 2.2, '#7fd4ff');
  circle(594, 42.5, 2.2, '#7fd4ff');
  rect(552, 49, 8, 15, '#10213f', 1.5);
  ['#ef4444', '#f59e0b', '#22c55e'].forEach((color, n) => {
    circle(571 + n * 8, 54, 2.4, color);
  });
  rect(566, 62, 34, 3, '#fff', 1.5, 'opacity=".35"');
  rect(566, 68, 24, 3, '#fff', 1.5, 'opacity=".35"');
  nhpBell(k, 583, 16, 0.62);
  // Its ways out: the phone, the speaker, the TV
  line('M610 28C636 28 640 24 664 24M610 40C650 40 676 46 716 46M610 52C660 58 700 70 758 58', c('#5b8fe0', '#6f97dc'), 2, 'stroke-dasharray="2 5"');
  var wood = c('#b98148', '#6b4a2b');
  rect(640, 66, 104, 4, wood, 1.5);
  rect(646, 70, 4, 10, wood);
  rect(734, 70, 4, 10, wood);
  nhpHandset(k, 674, 66, 40);
  rect(706, 40, 24, 26, grad('#f4f6f9', '#cdd5df', '#8b97aa', '#5b677c'), 8);
  k.oval(718, 42.5, 9, 2.6, '#22344b');
  k.oval(718, 42.5, 6, 1.5, '#4db6ff');
  line('M735 45q4 6 0 12M740 41q7 10 0 20', '#4db6ff', 1.8, 'class="nhs-blink"');
  rect(750, 24, 66, 40, '#1b2636', 3);
  rect(753, 27, 60, 34, grad('#5aa7f2', '#bfe0fb', '#1d3a66', '#2f5a94'), 1.5);
  rect(758, 31, 34, 11, '#fff', 2.5);
  circle(764, 36.5, 2.6, '#f59e0b');
  line('M770 35h17M770 38.5h11', '#8794a6');
  rect(778, 64, 10, 8, '#1b2636');
  rect(758, 72, 50, 8, wood, 1);
  letter(642, 25, 13, -8, '#3b82f6', 'nhs-fly');
  letter(690, 45, 12, 0, '#22a55b', 'nhs-fly nhs-fly2');
  letter(742, 58, 12, -8, '#f59e0b', 'nhs-fly nhs-fly3');
  nhpPlant(k, 850, 1);
  k.beacon(599, 18.5, 0.68);
  k.snooze(612, 20);
};

var nhpRules = (k) => {
  var { c, rect, circle, line, shape, letter, grad } = k;
  var open = k.tone === 'bad';
  var steel = c('#5d6b7e', '#8490a3');
  k.sky(['#c9b8f0', '#ffe3cf', '#1a1838', '#3f3566'], 400);
  k.cloud(500, 15, 0.6);
  k.cloud(880, 17, 0.8);
  k.land('M0 58L120 48L220 64L360 40L470 62L610 44L720 60L860 36L980 60L1100 58V80H0Z', c('#b9a7dd', '#2c2a55'));
  k.land('M0 71Q250 62 520 72T1100 71V80H0Z', grad('#a5c98a', '#7cb161', '#274a44', '#1b3632'));
  k.tree(345, 0.75);
  k.tree(900, 1.05);
  k.tree(928, 0.8);
  k.bush(880, 1);
  // The queue
  [[380, '#8b98a8'], [424, '#3b82f6'], [470, '#f59e0b']].forEach(([x, color]) => {
    letter(x, 61, 30, 0, color, '', color);
    for (var wheel of [x - 8, x + 8]) {
      circle(wheel, 76, 3.6, c('#2b3648', '#7b89a0'));
      circle(wheel, 76, 1.3, '#cbd5e1');
    }
  });
  // The light of the priorities: red on a critical one waiting
  rect(515, 56, 4, 24, steel);
  rect(507, 4, 20, 54, grad('#36455c', '#1f2b3f', '#36455c', '#1f2b3f'), 5);
  [['#ff4a3d', '#5b2523'], ['#ffb020', '#5c4418'], ['#4da3ff', '#1f3d63']].forEach(([on, off], i) => {
    var y = 14 + i * 17;
    var lit = i === (open ? 0 : 2);
    if (lit) k.glow(517, y, 17, on, 0.7);
    circle(517, y, 6, lit ? on : off);
    line(`M509 ${y - 6}q8-5 16 0`, '#10192a', 2);
  });
  // The booth, its guard and the clock of the quiet hours
  shape('M556 24L592 10L628 24V28H556Z', grad('#ff7a3a', '#f0521c', '#b8461c', '#93300f'));
  rect(561, 28, 62, 52, grad('#fff7ea', '#f0dfc4', '#59617d', '#434a66'));
  rect(566, 36, 24, 20, '#3c5670', 1.5);
  rect(568, 38, 20, 16, c('#cfeafb', '#ffd970'), 1);
  k.add('<g transform="translate(578 54) scale(.68)"><path d="M-9 0q0-10 9-10t9 10Z" fill="#2563eb"/><circle cy="-14" r="5.5" fill="#f0c09a"/><path d="M-5.9-13.5a5.9 5.9 0 0 1 11.8-1q-5 .3-7.4-1.7q-1.5 2.4-4.4 2.7Z" fill="#5b3a26"/></g>');
  rect(596, 52, 22, 28, c('#2563eb', '#274f9e'), 1.5);
  circle(600.5, 67, 1.3, '#ffe27a');
  circle(607, 40, 10, '#22344b');
  circle(607, 40, 8.4, '#fff');
  shape('M607 40L599.2 43.2A8.4 8.4 0 0 1 603 32.6Z', '#7c6bd6', 'opacity=".75"');
  line('M607 34.5V40L611 42', '#22344b', 1.6);
  // The barrier, up for a critical one
  rect(638, 50, 12, 30, steel, 2);
  k.group(`transform="rotate(${open ? -52 : 0} 644 56)"`, () => {
    rect(640, 52.5, 112, 7, '#fff', 3.5, 'stroke="#c8323c" stroke-width=".6"');
    shape([0, 1, 2, 3, 4].map((i) => `M${656 + i * 20} 52.5h9l-4 7h-9z`).join(''), '#e5383b');
  });
  circle(644, 56, 4, '#22344b');
  if (!open) rect(748, 58, 3, 22, steel);
  // The digest: letters in one box
  rect(784, 56, 58, 24, grad('#d9a066', '#b67c42', '#8a6238', '#634322'), 2);
  [['#3b82f6', -9], ['#8b98a8', 4], ['#22a55b', -3], ['#f59e0b', 9]].forEach(([color, turn], i) => {
    letter(796 + i * 11.5, 51, 21, turn, color);
  });
  rect(782, 58, 62, 22, grad('#e2ad74', '#bd8549', '#94693d', '#6a4826'), 2);
  line('M813 58v22', '#8a5a2b', 2, 'opacity=".5"');
  rect(803, 64, 20, 9, '#fff', 1.5);
  line('M806 67h14M806 70h9', '#8794a6', 1.3);
  k.beacon(573, 18.5, 0.68);
  k.snooze(632, 28);
};

var nhpSources = (k) => {
  var { c, rect, circle, line, shape, letter, grad } = k;
  var x0 = 394;
  var room = 104;
  var roof = grad('#ff7a3a', '#f0521c', '#b8461c', '#93300f');
  k.sky(['#bfe6e2', '#eefaf3', '#0f2630', '#20464e'], 352);
  k.cloud(870, 16, 0.8);
  k.cloud(960, 26, 0.6);
  k.hills(['#bfe3cf', '#93cdb0'], ['#8fd08a', '#62b06a']);
  for (var [tx, ts] of [[862, 1.05], [890, 0.8], [1010, 0.9]]) k.tree(tx, ts);
  k.bush(840, 1);
  k.bush(368, 1.1);
  rect(x0 + 330, -4, 16, 10, c('#a6a6a6', '#767c86'));
  shape(`M${x0 - 12} 15L${x0 + 20} 2H${x0 + 4 * room - 20}L${x0 + 4 * room + 12} 15Z`, roof);
  line(`M${x0 + 6} 8.5H${x0 + 4 * room - 6}`, '#5c1500', 1, 'opacity=".25"');
  rect(x0 - 4, 15, 4 * room + 8, 65, c('#48607f', '#2c3e56'));
  [['#d9f0fb', '#bfe2f5', '#22384f', '#1c2f44'], ['#fff1d6', '#fbe0b2', '#4a3f2c', '#3b3223'], ['#e6f4dd', '#cde6bf', '#2b4232', '#223528'], ['#efe4fb', '#dccbf4', '#372f52', '#2b2543']].forEach((colors, i) => {
    rect(x0 + i * room + 1.5, 18, room - 3, 62, grad(...colors), 1);
    rect(x0 + i * room + 1.5, 77, room - 3, 3, c('#b98a5c', '#5b4130'));
    if (k.night) k.glow(x0 + i * room + room / 2, 26, 44, '#ffe3a0', 0.3, 34);
  });
  // The laundry: washing machine and dryer
  var white = grad('#ffffff', '#dde4ec', '#b7c0cf', '#8b96a8');
  for (var [mx, led, glass] of [[404, '#0ea5e9', c('#bfe6ff', '#2b567d')], [446, '#f59e0b', c('#ffe3bd', '#6b4a2b')]]) {
    rect(mx, 43, 32, 34, white, 2.5);
    rect(mx, 43, 32, 7, c('#cfd8e2', '#77839a'), 2.5);
    circle(mx + 5, 46.5, 1.4, led);
    circle(mx + 16, 63, 10, '#5d6f86');
    circle(mx + 16, 63, 7.8, glass);
  }
  shape('M412.5 65q4-4 7.5 0t7.5-1a7.8 7.8 0 0 1-15 1z', '#38a7ee');
  shape('M457 65l3-5 3 2 3-2 3 5-3 3h-6z', '#e5533d');
  // The kitchen: the sink, its tap dripping, the fridge; the leak on the floor on an alert
  rect(506, 52, 54, 3.5, c('#8b98a8', '#5d6b80'), 1);
  rect(508, 55.5, 50, 21.5, c('#f59e4a', '#8a5523'), 1.5);
  line('M533 56V77M529 61v4M537 61v4', '#7a4310', 1.2, 'opacity=".6"');
  line('M534 52v-9q0-5 5-5t5 5v2', c('#76869a', '#b3bfcf'), 2.4);
  shape('M544 47q-2.4 3.5 0 3.8q2.4-.3 0-3.8Z', '#38a7ee');
  rect(570, 36, 20, 41, c('#5d7fa8', '#3a5478'), 2);
  line('M570 51h20M574 41v6M574 55v7', '#fff', 1.4, 'opacity=".7"');
  if (k.tone === 'bad') k.oval(532, 77.5, 20, 1.8, '#38a7ee', 'opacity=".8"');
  // The hall: the coat stand, the front door, the doorbell
  line('M612 77V44M612 48l-5 5M612 48l5 5', c('#8a5a2b', '#6b4a2b'), 2);
  shape('M607 53q5-3 10 0l2 14h-14Z', '#e5533d');
  rect(634, 33, 30, 44, c('#8a5a2b', '#5a3a1c'), 1);
  rect(636.5, 35.5, 25, 41.5, grad('#17c3a8', '#0ba58d', '#0f8c78', '#0a6a5b'));
  rect(643, 41, 12, 11, c('#ffe680', '#ffd970'), 1);
  circle(658, 59, 1.6, '#e6c25a');
  rect(672, 50, 7, 11, '#22344b', 2);
  circle(675.5, 57, 1.9, '#4db6ff');
  // The living room: the smoke detector, the sofa
  rect(746, 18, 22, 5, c('#fff', '#c9d1dd'), 2);
  circle(757, 22, 1.4, '#ef4444');
  rect(720, 56, 46, 13, c('#7c6bd6', '#5a4ba6'), 4);
  rect(716, 60, 8, 15, c('#6a59c4', '#4b3e90'), 3);
  rect(762, 60, 8, 15, c('#6a59c4', '#4b3e90'), 3);
  rect(722, 66, 42, 9, c('#8f80e2', '#695ab8'), 2.5);
  nhpPlant(k, 790, 0.95, 77);
  // What each room sends, in its source's colour
  [[424, 31, -6, '#0ea5e9'], [522, 31, 5, '#2563eb'], [648, 27, -4, '#f59e0b'], [730, 40, 6, '#ef4444']].forEach(([x, y, turn, color], i) => {
    letter(x, y, 20, turn, color, `nhs-fly nhs-fly${(i % 3) + 1}`, color);
  });
  k.beacon(580, 35, 0.62);
  k.snooze(776, 40);
};

// `stats`: the Statistics tab's data (notify_hub/stats): the last seven days' piles and curve, the priorities' ring.
var nhpStatistics = (k, stats) => {
  var { c, rect, circle, line, grad } = k;
  var wood = c('#8a5a2b', '#5a3a1c');
  var curve = c('#16a34a', '#4ade80');
  nhpWall(k, ['#fdf3dd', '#f7e2b6', '#2f2a22', '#3d3527'], 'dot');
  rect(372, 5, 306, 57, wood, 3);
  rect(376, 9, 298, 49, grad('#ffffff', '#f1f6fd', '#24344f', '#1c2a42'), 1.5);
  line('M380 20H670M380 32H670M380 44H670', c('#cfdceb', '#3a4d6e'), 0.9);
  var days = (stats?.per_day || []).slice(-7).map((d) => Number(d.count) || 0);
  var top = Math.max(1, ...days);
  days.forEach((count, i) => {
    for (var j = 0; j < Math.ceil((6 * count) / top); j++) {
      var x = 402 + i * 41 + (((i * 7 + j * 5) % 5) - 2) * 0.7;
      var y = 76 - j * 5.6;
      rect(x - 14, y - 1.6, 28, 5.6, c('#fff', '#e6ebf3'), 1.2, 'stroke="#3b82f6" stroke-width="1.3"');
      line(`M${(x - 6).toFixed(1)} ${(y + 1.2).toFixed(1)}h12`, '#3b82f6', 1.1, 'opacity=".55"');
    }
  });
  var points = days.map((count, i) => [402 + i * 41, Math.round(52 - (36 * count) / top)]);
  if (points.length) line(`M${points.map((p) => p.join(' ')).join('L')}`, curve, 2.2);
  for (var [px, py] of points) circle(px, py, 2.8, '#fff', `stroke="${curve}" stroke-width="1.8"`);
  // The ring of the priorities
  rect(698, 8, 60, 56, wood, 3);
  rect(701.5, 11.5, 53, 49, c('#ffffff', '#22314b'), 1.5);
  var parts = [['critical', '#ef4444'], ['alert', '#f59e0b'], ['info', '#3b82f6'], ['digest', '#94a3b8']].map(([key, color]) => [Number(stats?.priorities?.[key]) || 0, color]);
  var total = parts.reduce((sum, [n]) => sum + n, 0);
  circle(728, 36, 13, 'none', `stroke="${c('#dbe3ec', '#3a4a66')}" stroke-width="10"`);
  var from = 0;
  for (var [count, color] of parts) {
    if (!count) continue;
    var share = (100 * count) / total;
    circle(728, 36, 13, 'none', `stroke="${color}" stroke-width="10" pathLength="100" stroke-dasharray="${share.toFixed(2)} 100" stroke-dashoffset="${(-from).toFixed(2)}" transform="rotate(-90 728 36)"`);
    from += share;
  }
  // The magnifier, the calculator
  line('M664 60L676 73', '#8a5a2b', 5);
  circle(654, 49, 14, c('#e4f3ff', '#cfe6ff'), `opacity="${c(0.55, 0.22)}"`);
  circle(654, 49, 14, 'none', `stroke="${c('#34465e', '#a9b7cb')}" stroke-width="3.4"`);
  line('M646 44a10 10 0 0 1 7-5', '#fff', 2.2);
  rect(776, 50, 28, 30, c('#4b5b73', '#33415a'), 3);
  rect(779.5, 53.5, 21, 7, c('#cdeccb', '#8fd39a'), 1);
  for (var i = 0; i < 9; i++) rect(779.5 + (i % 3) * 7.6, 63.5 + Math.floor(i / 3) * 5, 5.6, 3.4, i % 3 === 2 ? '#f59e0b' : '#e6ebf3', 0.8);
  nhpPlant(k, 836, 1.15);
  k.beacon(790, 49, 0.8);
  k.snooze(766, 34);
};

var nhpReading = (k) => {
  var { c, rect, circle, line, shape, grad } = k;
  var brass = c('#6b5a48', '#9b8a76');
  var curtain = c('#e88f8a', '#8c4d58');
  nhpWall(k, ['#fbe6e4', '#f5cfcd', '#352a3a', '#42324a'], 'stripe');
  // The window
  var frame = c('#fff', '#9aa4b5');
  rect(349, 7, 68, 48, frame, 2);
  rect(352, 10, 62, 42, grad('#79c0f2', '#dff3fd', '#14233f', '#2f4a75'));
  if (k.night) {
    circle(396.6, 22.6, 4, '#f1ecd2');
    for (var [sx, sy] of [[361, 18], [374, 31], [383, 17.5], [406.5, 35]]) circle(sx, sy, 0.7, '#fff');
  } else {
    circle(398.5, 22.6, 4.5, '#ffc53a');
    k.cloud(372.5, 27.6, 0.42);
  }
  line('M383 10V52M352 31H414', frame, 1.8);
  rect(347, 54, 72, 3, c('#d5dce4', '#6d7788'), 1);
  rect(346, 4, 74, 2.4, c('#9a7650', '#6b5a48'), 1);
  shape('M348 6h12q0 34-7 56q-5 1-7 0q3-30 2-56ZM418 6h-12q0 34 7 56q5 1 7 0q-3-30-2-56Z', curtain);
  // Two pictures, the rug
  for (var [x, y, w, h, color] of [[444, 10, 24, 20, '#7cc4a0'], [474, 16, 18, 24, '#f3b45a']]) {
    rect(x, y, w, h, c('#8a5a2b', '#5a3a1c'), 1.5);
    rect(x + 2.5, y + 2.5, w - 5, h - 5, c('#fff', '#d6dbe4'));
    shape(`M${x + 3} ${y + h - 3}l${w * 0.3} ${-h * 0.4}l${w * 0.2} ${h * 0.2}l${w * 0.2} ${-h * 0.3}l${w * 0.15} ${h * 0.5}Z`, color);
  }
  k.oval(600, 81, 120, 3, c('#d9706b', '#7c4350'));
  // The lamp
  rect(531, 24, 2.6, 54, brass);
  k.oval(532, 79, 11, 2, brass);
  k.glow(532, 30, c(40, 60), '#ffd76a', c(0.5, 0.6), c(34, 46));
  shape('M520 26L525 9H539L544 26Z', grad('#ffe9a8', '#ffc94d', '#ffe9a8', '#ffc94d'));
  // The armchair and its reader
  var chair = grad('#4f8ff7', '#2f6de0', '#3a65b8', '#2a4d92');
  rect(588, 26, 46, 48, chair, 10);
  line('M592 74v6M640 74v6', '#6e4027', 3);
  circle(608, 30, 7.4, '#f0c09a');
  shape('M600 30a8 8 0 0 1 16-2q-6 .5-9-2q-2.5 3.5-7 4Z', '#5b3a26');
  circle(605, 31, 0.9, '#3a2a20');
  line('M603.5 34q1.5 1.2 3 .4', '#a8643f', 1);
  shape('M598 42q1-4 9-4t10 5l2 21h-20Z', '#f59e0b');
  line('M600 63H577q-4 0-4 4V77', '#33476b', 8);
  line('M573 78h-6', '#22344b', 4.5);
  line('M612 45q-4 10-14 9', '#d9840a', 5);
  circle(595, 53, 2.8, '#f0c09a');
  k.add('<g transform="rotate(-14 589 48)"><rect x="584.5" y="40" width="8.5" height="15" rx="1.6" fill="#22344b"/><rect x="585.8" y="41.5" width="3" height="12" rx=".8" fill="#9fd0ff"/></g>');
  rect(604, 58, 44, 16, c('#255bc4', '#223f7a'), 7);
  rect(626, 50, 20, 24, chair, 7);
  // What they chose to receive
  [[668, 6, '#2563eb', true], [684, 30, '#f59e0b', true], [668, 54, '#8b98a8', false]].forEach(([x, y, color, on], i) => {
    k.group(`class="nhs-fly nhs-fly${i + 1}"`, () => {
      rect(x, y, 72, 19, c('#fff', '#2c3a55'), 9.5, `stroke="${c('#e2c6c4', '#50617f')}"`);
      circle(x + 10, y + 9.5, 6, color);
      shape(`M${x + 7.3} ${y + 11.5}c1-1 .8-2.4.8-3a1.9 2 0 0 1 3.8 0c0 .6-.2 2 .8 3Z`, '#fff');
      rect(x + 20, y + 7.5, 24, 4, c('#c5cfdb', '#6f7f9a'), 2);
      rect(x + 50, y + 5, 16, 9, on ? '#22a55b' : c('#b8c1cc', '#5b6880'), 4.5);
      circle(x + (on ? 61.5 : 54.5), y + 9.5, 3.4, '#fff');
    });
  });
  circle(655, 40, 2, c('#fff', '#50617f'));
  circle(661, 34, 2.8, c('#fff', '#50617f'));
  // The side table, the mug, the cat
  var wood = c('#a8743f', '#6b4a2b');
  rect(486, 56, 32, 3.4, wood, 1.5);
  line('M502 59V78M494 79h16', wood, 2.6);
  shape('M493 47h10v6a3 3 0 0 1-3 3h-4a3 3 0 0 1-3-3Z', '#fff');
  line('M503 49q4 0 4 2.5t-4 2.5', '#fff', 1.6);
  line('M496 44q-2-3 0-5M500 44q-2-3 0-5', c('#c98f8b', '#c9b7c6'), 1.3);
  var fur = c('#4a4f5c', '#8a90a0');
  shape('M440 80q-6-16 6-20q1-8 0-11l5 3h5l5-3q1 8-1 12q8 6 5 19Z', fur);
  circle(450, 57, 1, '#ffd94a');
  circle(456, 57, 1, '#ffd94a');
  line('M464 78q12 2 11-9', fur, 3.4);
  nhpPlant(k, 776, 1.25);
  k.beacon(513, 55.5, 0.5);
  k.snooze(626, 22);
};

var nhpWorkshop = (k) => {
  var { c, rect, circle, line, shape, letter, grad } = k;
  var steel = c('#e3e8ee', '#b9c3d0');
  var stand = c('#5d6b7e', '#8490a3');
  nhpWall(k, ['#eadcc6', '#d9c3a0', '#2b2620', '#3a3227'], 'plank');
  // The tools on their board
  rect(352, 6, 170, 44, c('#2f8f83', '#1f5c55'), 2.5);
  rect(352, 6, 170, 44, nhpPattern(k, 7, 7, '<circle cx="3" cy="3" r=".9" opacity=".22"/>'), 2.5);
  line('M372 20V42', steel, 5);
  line('M366 12v5q0 4 6 4t6-4v-5', steel, 4);
  rect(393, 18, 4.5, 26, '#d9a066', 2);
  rect(385, 11, 21, 9, steel, 1.5);
  for (var [x, color, h] of [[418, '#ef4444', 18], [436, '#f59e0b', 13]]) {
    rect(x, 11, 8, 14, color, 2.5);
    rect(x + 2.8, 25, 2.6, h, steel);
  }
  line('M462 24L456 43M462 24L468 43', '#3b82f6', 4);
  line('M462 24L458 12M462 24L466 12', steel, 3.6);
  circle(496, 26, 13, 'none', `stroke="${steel}" stroke-width="4"`);
  rect(494, 10, 4, 4, steel);
  // The gears
  for (var [gx, gy, r, paint, cls] of [[706, 24, 14, c('#5b8fe0', '#4a73b8'), ''], [737, 37, 10.5, c('#f0a020', '#b87a18'), ' nhp-gear2'], [735, 11, 6.5, c('#8b98a8', '#69768a'), '']]) {
    var teeth = Array.from({ length: 8 }, (_, i) => `<rect x="${(-r * 0.17).toFixed(1)}" y="${(-r * 1.28).toFixed(1)}" width="${(r * 0.34).toFixed(1)}" height="${(r * 0.5).toFixed(1)}" rx="1" transform="rotate(${i * 45})"/>`).join('');
    k.add(`<g transform="translate(${gx} ${gy})"><g class="nhp-gear${cls}" fill="${paint}">${teeth}<circle r="${r}"/><circle r="${(r * 0.4).toFixed(1)}" fill="${c('#eadcc6', '#2b2620')}"/></g></g>`);
  }
  // The lamp over the bench
  line('M612 -140V8', '#4b5563', 2);
  k.glow(612, 24, 64, '#ffe08a', c(0.5, 0.75), 46);
  shape('M596 18q2-11 16-11t16 11Z', c('#3d4b5e', '#5d6b80'));
  k.oval(612, 18.5, 9, 2.4, '#fff2b8');
  var bench = grad('#c98f52', '#a26d36', '#7a5534', '#5a3d22');
  var dark = c('#8f5e2e', '#4b321c');
  rect(342, 60, 430, 6, bench, 1.5);
  for (var leg of [354, 560, 752]) rect(leg, 66, 8, 14, dark);
  for (var drawer of [376, 456]) {
    rect(drawer, 66, 70, 11, dark, 1);
    rect(drawer + 29, 70, 12, 2.4, '#e6c25a', 1);
  }
  // The toolbox, the sliders, the phone of the tests
  line('M388 44v-5h26v5', '#8c1c1c', 2.6);
  rect(374, 44, 54, 16, grad('#f05a4f', '#cf2f2a', '#a83a34', '#7f2420'), 2);
  rect(374, 49, 54, 2, '#7a1414', 0, 'opacity=".5"');
  rect(396, 47, 10, 6, '#e6c25a', 1);
  rect(446, 42, 66, 18, c('#33445c', '#1d2a40'), 3);
  [[0.7, '#4da3ff'], [0.35, '#ffb020'], [0.55, '#34d17a']].forEach(([at, tint], i) => {
    var y = 46.5 + i * 4.6;
    rect(451, y - 0.8, 56, 1.8, '#7c8ba1', 0.9);
    rect(451, y - 0.8, 56 * at, 1.8, tint, 0.9);
    circle(451 + 56 * at, y, 2.3, '#fff');
  });
  nhpHandset(k, 540, 60, 30);
  // The bell on its stand: it rings on an alert
  rect(590, 56, 44, 4, stand, 1);
  line('M594 56V26H612', stand, 3.4);
  nhpBell(k, 612, 44, 1.12, k.tone === 'bad' ? 'nhp-swing nhp-ring' : 'nhp-swing');
  line('M648 58L632 44', steel, 3.4);
  line('M648 58l7 .5', '#ef4444', 5);
  rect(676, 50, 30, 10, c('#d9a066', '#8a6238'), 1);
  letter(684, 48, 15, -10);
  letter(697, 48, 15, 8, '#f59e0b');
  rect(790, 48, 34, 32, grad('#d9a066', '#b67c42', '#8a6238', '#634322'), 1.5);
  line('M807 48V80M796 58h9', '#8a5a2b', 1.6, 'opacity=".6"');
  rect(796, 30, 24, 18, grad('#e2ad74', '#bd8549', '#94693d', '#6a4826'), 1.5);
  k.beacon(808, 29.5, 0.75);
  k.snooze(634, 30);
};

// Per tab: the scene, the x of its main item, its floor.
var NHP_SCENES = {
  journal: [nhsJournal, 590, NHS_JOURNAL_FLOOR],
  routing: [nhpRouting, 583, [['#9db4d1', '#33435f'], 'tile']],
  rules: [nhpRules, 575, [['#6f7884', '#363d49'], 'road']],
  sources: [nhpSources, 548, [['#8fbf7a', '#2b4a3c'], 'grass']],
  stats: [nhpStatistics, 640, [['#c79a6b', '#5b4130'], 'wood']],
  mine: [nhpReading, 612, [['#c08d62', '#54392b'], 'wood']],
  settings: [nhpWorkshop, 612, [['#a9825a', '#463524'], 'wood']],
};
export var nhpScene = (tab, night, tone, stats) => {
  var [draw, focus, floor] = NHP_SCENES[tab] || NHP_SCENES.journal;
  var k = nhsKit(tab, night, tone);
  if (tab === 'stats') draw(k, stats);
  else draw(k);
  return { scene: nhsSvg(k, focus), ground: nhsFloor(night, ...floor) };
};

// The scene fades behind the title. Its main item stays in sight: at its own place in a 1100 px header, right after the
// title on a phone (x = 250 at 390 px), in between at the other widths.
export var NHP_SCENE_CSS = `${NHS_CSS}
      .scene-box { position: absolute; inset: 0; --fade: linear-gradient(90deg, rgba(0,0,0,.12) calc(250px + var(--ph-l,0px)), #000 calc(340px + var(--ph-l,0px))); -webkit-mask-image: var(--fade); mask-image: var(--fade); }
      .scene { left: calc((250 - var(--fx)) / 710 * (1100px - 100%)); }
      @media (max-width: 600px) { .scene-box { --fade: linear-gradient(90deg, rgba(0,0,0,.12) calc(165px + var(--ph-l,0px)), #000 calc(225px + var(--ph-l,0px))); } }
      .nhp-belt { animation: nhp-belt 2.6s ease-in-out infinite; }
      .nhp-gear { animation: nhp-turn 14s linear infinite; } .nhp-gear2 { animation-direction: reverse; }
      .nhp-swing { animation: nhp-swing 5s ease-in-out infinite; } .nhp-ring { animation-duration: .8s; }
      @keyframes nhp-belt { 0%, 100% { transform: translateX(0); } 50% { transform: translateX(5px); } }
      @keyframes nhp-turn { to { transform: rotate(360deg); } }
      @keyframes nhp-swing { 0%, 50%, 100% { transform: rotate(0); } 25% { transform: rotate(6deg); } 75% { transform: rotate(-6deg); } }
`;
