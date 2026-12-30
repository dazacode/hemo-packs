// The signs of the city: four sheets of invented shops, drawn by Chrome from the words below.
//
//   node tools/world/signs.mjs FONTS packs/city/houses/paint [sheet ...]        needs Chrome and cwebp
//
// Each sheet is two pictures: signs-N.webp as one sees it unlit, signs-N-glow.webp what it gives off. Where a sign lies is the same on every sheet (CELLS in city.py):
// 12 fascias of 1024 x 192, 6 tall ones of 192 x 896, 4 square boxes, 4 menus, 2 strips of cloth and 4 bills. 256 pixels are a metre.
// FONTS holds the files named in FACES, all from github.com/google/fonts (OFL); none of them is shipped, only the pictures.
// The shops do not exist. What the words mean stands beside them, so that somebody who does not read a script can check what hangs in the street.
import { launch } from '../../bench/chrome.mjs';
import { readFileSync, writeFileSync, mkdtempSync, rmSync, statSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const [fonts, out, ...only] = process.argv.slice(2);
const FACES = { sans: 'NotoSansTC', serif: 'NotoSerifTC', brush: 'LXGW', comic: 'Reggae', round: 'Mochiy', pot: 'PotTA', ink: 'Yuji', hangul: 'BlackHan', thai: 'Kanit', thai2: 'Chonburi', arab: 'Lalezar', hindi: 'Baloo', script: 'Pacifico', lob: 'Lobster', tall: 'Bebas', soft: 'Righteous', fat: 'Shrikhand', cond: 'Oswald' };

// look, colour of the ground, colour of the letters, second colour, face, words, small words, small face, meaning
const SHOPS = [
  [ ['box', '#f3efe2', '#b3121d', '#0d5c43', 'serif', '晚潮冰室', 'EVENING TIDE CAFE', 'cond', 'evening tide ice room'],
    ['neon', '#241013', '#ff3b30', '#35f0c8', 'brush', '三喜粥麵', 'CONGEE & NOODLES', 'soft', 'three joys, congee and noodles'],
    ['letters', '#22463a', '#f2c94c', '#f2c94c', 'serif', '山霧茶莊', 'MOUNTAIN MIST TEA', 'cond', 'mountain mist tea house'],
    ['box', '#ffd21f', '#c4141c', '#1b2a6b', 'sans', '明燈五金電器', 'HARDWARE · LIGHTING', 'cond', 'bright lamp hardware and electrics'],
    ['box', '#ffffff', '#0a7a3c', '#d01f2a', 'sans', '南風藥房', 'SOUTH WIND PHARMACY', 'cond', 'south wind pharmacy'],
    ['led', '#0b0b0d', '#ff5a1f', '#39ff7a', 'sans', '手機維修 即時取件', '', 'cond', 'phone repair, ready at once'],
    ['box', '#c21a24', '#ffe27a', '#ffffff', 'pot', 'ラーメン 一つ星', 'RAMEN', 'tall', 'ramen, one star'],
    ['letters', '#5a2a1c', '#e9dcc0', '#e9dcc0', 'ink', '白鷺洗衣', 'EGRET LAUNDRY', 'cond', 'egret laundry'],
    ['neon', '#10131f', '#ff4fa3', '#4fc3ff', 'script', 'Marea', 'BAR · KARAOKE', 'soft', 'tide'],
    ['box', '#1f63b8', '#ffffff', '#ffd83d', 'sans', '晝夜便利店', 'DAY & NIGHT STORE', 'cond', 'day and night convenience store'],
    ['box', '#f7f1d7', '#1d1d1f', '#c4141c', 'serif', '海石海味', 'SEA STONE DRIED SEAFOOD', 'cond', 'sea stone, dried seafood'],
    ['old', '#8f8a7d', '#3c2a22', '#7a1d1d', 'serif', '祥和印刷', 'PRINTING', 'cond', 'peace and harmony, printing'] ],
  [ ['neon', '#15100c', '#ffb22e', '#ff3b30', 'pot', '居酒屋 とまり木', 'IZAKAYA', 'soft', 'pub, the perch'],
    ['box', '#ffffff', '#e0157a', '#2a2a2e', 'hangul', '별빛 노래방', 'STARLIGHT KARAOKE', 'cond', 'starlight karaoke'],
    ['box', '#f6c21c', '#7a1410', '#7a1410', 'hangul', '바다 치킨 호프', 'CHICKEN & BEER', 'cond', 'sea, chicken and beer'],
    ['letters', '#1d1f23', '#f4f1ea', '#c79a4b', 'cond', 'ATELIER NORTE', '眼鏡 OPTICIAN', 'sans', 'north studio, glasses'],
    ['box', '#0f8a5f', '#ffffff', '#ffe04a', 'sans', '甜李生果', 'SWEET PLUM FRUIT', 'cond', 'sweet plum, fruit'],
    ['led', '#0a0a10', '#3fd0ff', '#ff4fd0', 'round', 'ゲーム LOOP ゲーム', '', 'cond', 'games loop games'],
    ['box', '#e9f4f7', '#0a5fa8', '#0a5fa8', 'sans', '微笑牙科診所', 'SMILE DENTAL CLINIC', 'cond', 'smile dental clinic'],
    ['neon', '#0f1413', '#47ff9a', '#ff5a3c', 'brush', '同心押', 'PAWN', 'soft', 'one heart, pawn shop'],
    ['old', '#a49a83', '#1e3a2c', '#1e3a2c', 'ink', '老林木器', 'OLD LAM WOODWORK', 'cond', 'old Lam woodwork'],
    ['box', '#d8232a', '#ffffff', '#ffe04a', 'comic', '薬 くすり あおば', 'DRUGS & COSMETICS', 'cond', 'medicine, green leaf'],
    ['letters', '#c9b48a', '#3a2616', '#3a2616', 'serif', '喫茶 よあけ', 'COFFEE DAWN', 'cond', 'coffee house, daybreak'],
    ['box', '#fff6cf', '#b01218', '#1c5a2a', 'thai', 'ก๋วยเตี๋ยว ลุงดี', "UNCLE DEE'S NOODLES", 'cond', 'noodles, uncle Dee'] ],
  [ ['box', '#e8451c', '#fff4d8', '#fff4d8', 'fat', 'Phở Sao Đêm', '越南河粉 VIETNAMESE', 'sans', 'night star pho'],
    ['neon', '#14101a', '#b46bff', '#4ff0ff', 'soft', 'HOTEL ORQUÍDEA', '蘭花賓館', 'sans', 'orchid hotel'],
    ['letters', '#123a4a', '#f2d9a0', '#f2d9a0', 'arab', 'مطعم الياسمين', 'JASMINE KITCHEN', 'cond', 'jasmine restaurant'],
    ['box', '#ffe9b0', '#a8201a', '#0b6b5a', 'hindi', 'चाय घर', 'TEA HOUSE', 'cond', 'tea house'],
    ['box', '#ffffff', '#c4141c', '#111111', 'sans', '跌打針灸', 'BONE SETTING · ACUPUNCTURE', 'cond', 'bone setting, acupuncture'],
    ['led', '#0b0a08', '#ffd23a', '#ff3b30', 'sans', '麻雀耍樂 十樓', '', 'cond', 'mahjong for fun, tenth floor'],
    ['box', '#262a33', '#7ef0ff', '#ff6ad5', 'soft', 'PIXEL & SOLDER', '電腦零件', 'sans', 'computer parts'],
    ['neon', '#101418', '#ff2e4a', '#ffd84a', 'brush', '海皇燒臘', 'ROAST MEATS', 'soft', 'sea king, roast meats'],
    ['old', '#6f8a86', '#f0e8d2', '#f0e8d2', 'cond', 'NIGHT CAT BOOKS', '夜貓書店', 'serif', 'night cat book shop'],
    ['box', '#113f8c', '#ffffff', '#ff5a3c', 'cond', 'АПТЕКА СЕВЕР', '北方藥房', 'sans', 'pharmacy north'],
    ['letters', '#7a1620', '#f6d77a', '#f6d77a', 'serif', '金線裁縫', 'GOLDEN THREAD TAILOR', 'cond', 'golden thread tailor'],
    ['box', '#f2f2ee', '#1a1a1a', '#e23a1f', 'pot', 'おにぎり 山ちゃん', 'RICE BALLS', 'tall', 'rice balls, Yama'] ],
  [ ['box', '#0c6b6b', '#ffffff', '#ffe04a', 'sans', '長空旅運', 'LONG SKY TRAVEL', 'cond', 'long sky travel'],
    ['neon', '#1a0f12', '#ff6a2e', '#ff3bbd', 'round', 'カラオケ こだま', 'KARAOKE', 'soft', 'karaoke, echo'],
    ['box', '#fbe3e8', '#c2185b', '#4a2035', 'serif', '小月花店', 'LITTLE MOON FLOWERS', 'cond', 'little moon flowers'],
    ['box', '#ffd84a', '#1b1b1b', '#c4141c', 'hangul', '달빛 분식', 'MOONLIGHT SNACKS', 'cond', 'moonlight snacks'],
    ['letters', '#2b2b2e', '#ffb45a', '#ffb45a', 'lob', 'Forno Lento', 'PIZZA AL TAGLIO', 'cond', 'slow oven, pizza by the slice'],
    ['led', '#08100b', '#5dff7a', '#ffd23a', 'sans', '電光電器 批發零售', '', 'cond', 'spark electrics, wholesale and retail'],
    ['box', '#a7131c', '#ffe9a8', '#ffe9a8', 'brush', '四川火鍋', 'SICHUAN HOT POT', 'cond', 'Sichuan hot pot'],
    ['old', '#b7a98c', '#20445e', '#20445e', 'ink', '順風鐘錶', 'WATCH REPAIR', 'cond', 'fair wind watches'],
    ['neon', '#0e1218', '#4fb8ff', '#fff0b0', 'soft', 'BLUE HERON', '酒吧 · LIVE MUSIC', 'sans', 'bar'],
    ['box', '#fafafa', '#e2521b', '#2b2b2b', 'cond', 'TALLER ROJAS', '電單車維修 MOTOS', 'sans', 'Rojas workshop, motorcycle repair'],
    ['letters', '#e7dfcf', '#6b1f1f', '#6b1f1f', 'thai2', 'นวดแผนไทย บัวขาว', 'WHITE LOTUS MASSAGE', 'cond', 'Thai massage, white lotus'],
    ['box', '#2c7a3f', '#fff7d0', '#ffe04a', 'serif', '永豐米行', 'RICE & GRAIN', 'cond', 'lasting plenty, rice shop'] ],
];
const TALL = [
  [ ['neon', '#1c0e10', '#ff3a2e', '#ffd23a', 'brush', '三喜粥麵', '', 'as above'], ['box', '#ffd21f', '#c4141c', '#c4141c', 'sans', '明燈五金', '', 'as above'], ['box', '#ffffff', '#0a7a3c', '#d01f2a', 'sans', '南風藥房', '藥', 'as above, medicine'],
    ['neon', '#0e1220', '#4fd0ff', '#ff4fa3', 'brush', '青年旅舍', '', 'youth hostel'], ['box', '#b3121d', '#fff0c0', '#fff0c0', 'serif', '晚潮冰室', '', 'as above'], ['old', '#7d8a80', '#2a211c', '#2a211c', 'serif', '祥和印刷', '', 'as above'] ],
  [ ['neon', '#120f0c', '#ffb22e', '#ff3b30', 'pot', '居酒屋', '酒', 'pub, drinks'], ['box', '#ffffff', '#e0157a', '#2a2a2e', 'hangul', '노래방', '3F', 'karaoke, third floor'], ['neon', '#0c1411', '#47ff9a', '#ff5a3c', 'brush', '同心押', '押', 'pawn shop'],
    ['box', '#e9f4f7', '#0a5fa8', '#0a5fa8', 'sans', '微笑牙科', '5樓', 'as above, fifth floor'], ['box', '#0f8a5f', '#ffffff', '#ffe04a', 'sans', '甜李生果', '', 'as above'], ['box', '#d8232a', '#ffffff', '#ffe04a', 'sans', 'くすり', '薬', 'medicine'] ],
  [ ['neon', '#14101a', '#b46bff', '#4ff0ff', 'brush', '蘭花賓館', '', 'orchid guest house'], ['box', '#ffffff', '#c4141c', '#111111', 'sans', '跌打針灸', '2樓', 'as above, second floor'], ['neon', '#101418', '#ff2e4a', '#ffd84a', 'brush', '海皇燒臘', '', 'as above'],
    ['box', '#7a1620', '#f6d77a', '#f6d77a', 'serif', '金線裁縫', '', 'as above'], ['led', '#0b0a08', '#ffd23a', '#ff3b30', 'sans', '麻雀耍樂', '', 'as above'], ['box', '#113f8c', '#ffffff', '#ffffff', 'tall', 'HOTEL', '', 'hotel'] ],
  [ ['neon', '#1a0f12', '#ff6a2e', '#ff3bbd', 'round', 'カラオケ', '', 'karaoke'], ['box', '#a7131c', '#ffe9a8', '#ffe9a8', 'brush', '四川火鍋', '', 'as above'], ['box', '#f4f0e4', '#20445e', '#20445e', 'serif', '順風鐘錶', '', 'as above'],
    ['neon', '#0e1218', '#4fb8ff', '#ffd84a', 'tall', 'PARKING', 'P', 'parking'], ['box', '#0c6b6b', '#ffffff', '#ffe04a', 'sans', '長空旅運', '', 'as above'], ['led', '#08100b', '#5dff7a', '#ffd23a', 'sans', '電光電器', '', 'as above'] ],
];
const BOXES = [
  [['#ffffff', '#0a8a3c', '藥', 'medicine'], ['#1f63b8', '#ffffff', '24', 'hours'], ['#d01f2a', '#ffe27a', '麵', 'noodles'], ['#f4c21c', '#1a1a1a', '修', 'repair']],
  [['#c21a24', '#ffffff', '酒', 'drinks'], ['#ffffff', '#0a5fa8', '齒', 'teeth'], ['#0f8a5f', '#ffffff', '果', 'fruit'], ['#1b1b1f', '#ffb22e', '押', 'pawn']],
  [['#b46bff', '#ffffff', '宿', 'rooms'], ['#ffffff', '#c4141c', '灸', 'acupuncture'], ['#123a4a', '#f2d9a0', '茶', 'tea'], ['#113f8c', '#ffffff', 'P', 'parking']],
  [['#ff6a2e', '#ffffff', '歌', 'songs'], ['#a7131c', '#ffe9a8', '辣', 'hot food'], ['#2c7a3f', '#fff7d0', '米', 'rice'], ['#ffffff', '#1b1b1b', '鐘', 'clocks']],
];
const MENUS = [
  ['餐牌', ['凍檸茶 18', '熱奶茶 20', '菠蘿油 15', '公仔麵 34', '炒蛋多士 26', '紅豆冰 28']], ['粥 麵 飯', ['皮蛋瘦肉粥 32', '雲吞麵 38', '牛腩麵 46', '魚蛋粉 36', '油菜 18', '豆漿 12']],
  ['お品書き', ['醤油ラーメン 800', '味噌ラーメン 850', '餃子 400', '唐揚げ 480', '白ご飯 150', '生ビール 500']], ['今日特價', ['蘋果 三個 20', '香蕉 一磅 8', '橙 四個 22', '西瓜 一個 48', '芒果 兩個 25', '荔枝 一磅 30']],
];
const BILLS = [ ['#e9c43a', '#1a1a1a', '出租', 'ROOM TO LET'], ['#e8e6df', '#b3121d', '搬運', 'MOVING · STORAGE'], ['#2a6f9e', '#ffffff', '補習', 'ENGLISH · MATHS'], ['#d95a2b', '#fff5e0', '夜市', 'NIGHT MARKET SAT'], ['#f1efe9', '#1b4f3a', '尋貓', 'LOST CAT'], ['#26262b', '#ff6ad5', '現場音樂', 'LIVE TONIGHT'], ['#f7e9c8', '#7a1410', '大減價', 'SALE 50%'], ['#ffffff', '#c4141c', '不准泊車', 'NO PARKING'],
  ['#c9d8c5', '#1f3b22', '回收舊電器', 'WE BUY OLD FANS'], ['#1d2d50', '#ffd84a', '電影節', 'FILM WEEK'], ['#f3d6d6', '#8e1c3a', '花展', 'FLOWER SHOW'], ['#eeeeea', '#222222', '小心地滑', 'WET FLOOR'], ['#ffdf5a', '#2a2a2a', '招聘', 'COOK WANTED'], ['#173f35', '#f0e3b8', '棋藝比賽', 'CHESS CUP'], ['#e6e2d8', '#0a5fa8', '通渠', 'DRAINS · DAY & NIGHT'], ['#b3121d', '#ffffff', '平安', 'PEACE'] ];
const CLOTH = [['#b3262a', '#efe9dc'], ['#1d6b4f', '#efe9dc'], ['#1f4f8a', '#e9edf0'], ['#c9791c', '#f3ead6'], ['#3a3a3e', '#8d8d92'], ['#7a2a55', '#efe0e6'], ['#1f7a86', '#eef2ee'], ['#8a1c1c', '#c9a24a']];

const esc = (s) => s.replace(/&/g, '&amp;');
// One sign in the light it is seen by: `lit` false is the thing itself, true is only what comes out of it.
function sign([look, ground, ink, second, face, words, small, smallFace], x, y, w, h, tall, lit, seed) {
  const box = 'left:' + x + 'px;top:' + y + 'px;width:' + w + 'px;height:' + h + 'px;', n = [...words].length, long = tall ? h : w, thick = tall ? w : h;
  const wide = /^[\x20-\u024f\u0400-\u04ff\u1e00-\u1eff]+$/.test(words) ? (face === 'soft' ? .66 : .52) : /[\u0600-\u06ff\u0900-\u097f\u0e00-\u0e7f]/.test(words) ? .5 : 1.04;
  const hasSmall = small && !tall, size = tall ? Math.min(thick * .8, (long - (small ? 190 : 60)) / n / 1.02) : Math.min(thick * (hasSmall ? .62 : .74), (long - 80) / (n * wide));
  const gap = tall ? 0 : Math.max(0, Math.min(size * .55, (long * .8 - n * wide * size) / n)) * (wide > .8 ? 1 : .15);
  const type = 'letter-spacing:' + gap + 'px;margin-right:-' + gap + 'px;font-family:' + face + ';font-weight:900;font-size:' + size + 'px;', flow = tall ? 'flex-direction:column;' : 'flex-direction:column;';
  const big = tall ? [...words].map((c) => '<b>' + c + '</b>').join('') : esc(words);
  const text = (css, css2) => '<div class="in" style="' + flow + '"><div class="' + (tall ? 'col' : 'row') + '" style="' + type + css + '">' + big + '</div>' + (small ? '<div style="font-family:' + (tall ? 'sans' : smallFace) + ';font-weight:800;letter-spacing:.08em;margin-top:' + (tall ? 14 : 2) + 'px;font-size:' + (tall ? thick * .52 : thick * .17) + 'px;' + css2 + '">' + esc(small) + '</div>' : '') + '</div>';
  const many = Math.max(1, Math.round(long / 230)), tubes = Array.from({ length: many }, (_, i) => 'radial-gradient(' + (tall ? '60% 26%' : '26% 70%') + ' at ' + (tall ? '50% ' + (i + .5) / many * 100 + '%' : (i + .5) / many * 100 + '% 50%') + ',rgba(255,255,255,1),rgba(255,255,255,0))').join(',');
  if (look === 'box') {
    const inside = '<div class="fill" style="background:' + ground + '"></div>' + text('color:' + ink, 'color:' + second) + '<div class="edge" style="inset:9px;border:3px solid ' + second + ';opacity:.55"></div>';
    if (!lit) return '<div class="s" style="' + box + '">' + inside + '<div class="fill grime" style="--k:' + seed * 37 % 700 + 'px"></div><div class="edge rim"></div></div>';
    return '<div class="s" style="' + box + '">' + inside + '<div class="fill" style="mix-blend-mode:multiply;background:' + tubes + ',#8c8c8c"></div><div class="fill" style="background:#000;opacity:.36"></div><div class="fill grime" style="opacity:.6;--k:' + seed * 37 % 700 + 'px"></div><div class="edge" style="inset:0;border:7px solid #000"></div></div>';
  }
  if (look === 'neon') {
    const line = (c, on) => on ? 'color:transparent;-webkit-text-stroke:3px ' + c + ';filter:drop-shadow(0 0 2px ' + c + ') drop-shadow(0 0 9px ' + c + ')' : 'color:transparent;-webkit-text-stroke:3px color-mix(in srgb,' + c + ' 35%,#d8d2c8)';
    const core = lit ? '<div style="position:absolute;inset:0;mix-blend-mode:screen;opacity:.75">' + text('color:transparent;-webkit-text-stroke:1.2px #fff', 'color:transparent;-webkit-text-stroke:.7px #fff') + '</div>' : '';
    const rib = tall ? 'repeating-linear-gradient(0deg,' : 'repeating-linear-gradient(90deg,';
    const back = '<div class="fill" style="background:' + rib + 'rgba(255,255,255,.07) 0 2px,rgba(0,0,0,.25) 2px 4px,transparent 4px 22px),' + ground + '"></div>';
    const halo = lit ? '<div class="fill" style="opacity:.5;filter:blur(20px)">' + text('color:' + ink, 'color:' + second) + '</div>' : '';
    const frame = '<div class="edge" style="inset:13px;border:4px solid ' + (lit ? second : 'color-mix(in srgb,' + second + ' 35%,#d8d2c8)') + ';border-radius:14px;' + (lit ? 'box-shadow:0 0 14px ' + second + ',inset 0 0 14px ' + second : '') + '"></div>';
    return '<div class="s" style="' + box + 'background:#000">' + (lit ? '' : back) + halo + text(line(ink, lit), line(second, lit).replace('3px', '1.6px')) + core + frame + (lit ? '' : '<div class="fill grime" style="--k:' + seed * 53 % 700 + 'px"></div><div class="edge rim"></div>') + '</div>';
  }
  if (look === 'led') {
    const dots = 'radial-gradient(circle at 3px 3px,#000 1.9px,transparent 2.6px)';
    const face2 = '<div class="fill" style="' + (lit ? '-webkit-mask-image:' + dots + ';-webkit-mask-size:6px 6px;' : '') + '"><div class="in"><div class="' + (tall ? 'col' : 'row') + '" style="' + type + 'background:linear-gradient(' + (tall ? 180 : 90) + 'deg,' + ink + ' 50%,' + second + ' 50%);-webkit-background-clip:text;color:transparent">' + big + '</div></div><div class="edge" style="inset:8px;border:6px dotted ' + second + '"></div></div>';
    return '<div class="s" style="' + box + 'background:' + (lit ? '#000' : ground) + '">' + (lit ? face2 : '<div class="fill" style="background:' + dots.replace('#000', '#2b2b30') + ';background-size:6px 6px"></div><div class="fill" style="opacity:.16">' + face2 + '</div><div class="edge rim"></div>') + '</div>';
  }
  // Painted boards: letters stand off the ground and throw a small shadow. They give no light.
  if (lit) return '<div class="s" style="' + box + 'background:#000"></div>';
  const paint = look === 'old' ? 'opacity:.82;' : 'text-shadow:3px 5px 5px rgba(0,0,0,.55),0 1px 0 rgba(255,255,255,.3);';
  return '<div class="s" style="' + box + '"><div class="fill" style="background:linear-gradient(180deg,rgba(255,255,255,.08),rgba(0,0,0,.18)),' + ground + '"></div>' + text(paint + 'color:' + ink, paint + 'color:' + second) + '<div class="fill grime" style="opacity:' + (look === 'old' ? 1 : .7) + ';--k:' + seed * 71 % 700 + 'px"></div>' + (look === 'old' ? '<div class="fill worn" style="--k:' + seed * 91 % 900 + 'px"></div>' : '') + '<div class="edge rim" style="opacity:.7"></div></div>';
}

function sheet(k, lit) {
  let h = '';
  SHOPS[k].forEach((s, i) => { h += sign(s, i % 2 * 1024, (i >> 1) * 192, 1024, 192, false, lit, i + k * 12 + 1); });
  TALL[k].forEach((s, i) => { h += sign([s[0], s[1], s[2], s[3], s[4], s[5], s[6], 'sans'], i * 192, 1152, 192, 896, true, lit, i + k * 6 + 60); });
  BOXES[k].forEach(([ground, ink, word], i) => { h += sign(['box', ground, ink, ink, 'sans', word, '', 'sans'], 1152 + i * 224, 1152, 224, 224, false, lit, i + 90); });
  for (let i = 0; i < 4; i++) {
    const [head, rows] = MENUS[(i + k) % 4], dark = (i + k) % 2, g = dark ? '#7a1016' : '#fbf6e6', c = dark ? '#ffe9b0' : '#2a1a14';
    h += '<div class="s" style="left:' + (1152 + i * 224) + 'px;top:1376px;width:224px;height:336px;background:' + g + '"><div class="in" style="justify-content:flex-start;padding-top:14px;color:' + c + ';font-family:sans;font-weight:800"><div style="font-size:38px;font-family:serif">' + head + '</div>' + rows.map((r) => '<div style="font-size:23px;line-height:1.72;width:188px;display:flex;justify-content:space-between"><span>' + r.replace(/ (\S+)$/, '</span><span style="color:' + (dark ? '#fff' : '#c4141c') + '">$1') + '</span></div>').join('') + '</div>' + (lit ? '<div class="fill" style="mix-blend-mode:multiply;background:radial-gradient(90% 60% at 50% 50%,#aaa,#555)"></div>' : '<div class="fill grime" style="opacity:.5"></div>') + '<div class="edge rim" style="' + (lit ? 'border-color:#000' : '') + '"></div></div>';
    const [a, b, w1, w2] = BILLS[(i + k * 4) % 16];
    h += '<div class="s" style="left:' + (1152 + i * 224) + 'px;top:1824px;width:224px;height:224px;background:' + (lit ? '#000' : a) + '">' + (lit ? '' : '<div class="in" style="color:' + b + ';font-weight:900"><div style="font-family:' + (i % 2 ? 'serif' : 'sans') + ';font-size:' + Math.min(92, 190 / [...w1].length) + 'px">' + w1 + '</div><div style="font-family:cond;font-size:27px;margin-top:8px">' + w2 + '</div><div style="font-family:cond;font-size:20px;margin-top:10px;opacity:.7">' + (i * 37 + k * 11 + 20) + '-' + (4100 + i * 317 + k * 53) + '</div></div><div class="fill grime"></div><div class="fill worn" style="--k:' + (i * 220 + k * 130) + 'px"></div>') + '</div>';
  }
  for (let i = 0; i < 2; i++) { const [a, b] = CLOTH[(i + k * 2) % 8]; h += '<div class="s" style="left:' + (1152 + i * 448) + 'px;top:1712px;width:448px;height:112px;background:' + (lit ? '#000' : 'repeating-linear-gradient(90deg,' + a + ' 0 28px,' + b + ' 28px 56px)') + '">' + (lit ? '' : '<div class="fill" style="background:linear-gradient(180deg,rgba(40,30,20,.35),transparent 40%,rgba(30,25,18,.4))"></div><div class="fill grime" style="opacity:.8"></div>') + '</div>'; }
  return h;
}

const noise = (id, fx, fy, matrix) => '<filter id="' + id + '" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="' + fx + ' ' + fy + '" numOctaves="4" seed="7"/><feColorMatrix values="' + matrix + '"/></filter>';
const svg = (f, w, h) => 'url("data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="' + w + '" height="' + h + '">' + f + '<rect width="100%" height="100%" filter="url(#n)"/></svg>') + '")';
const css = Object.entries(FACES).map(([k, f]) => '@font-face{font-family:' + k + ';src:url(data:font/ttf;base64,' + readFileSync(join(fonts, f + '.ttf')).toString('base64') + ');font-weight:100 900}').join('') + `
*{box-sizing:border-box}body{margin:0;background:#000;width:2048px;height:2048px;position:relative;overflow:hidden}
.s{position:absolute;overflow:hidden}.fill,.edge{position:absolute;inset:0}.in{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;line-height:1.02;white-space:nowrap}
.col{display:flex;flex-direction:column;align-items:center}.col b{display:block;line-height:1.04}
.rim{border:7px solid #6d6f72;box-shadow:inset 0 0 10px rgba(0,0,0,.5);border-color:#8d9094 #6b6d70 #4b4c4f #6b6d70}
.grime{background-image:linear-gradient(180deg,rgba(50,38,26,.28),transparent 30%,transparent 72%,rgba(45,34,22,.34)),${svg(noise('n', .035, .004, '0 0 0 0 .2  0 0 0 0 .15  0 0 0 0 .1  0 1.5 0 0 -.72'), 1024, 1024)};background-position:0 0,var(--k,0) 0}
.worn{background-image:${svg(noise('n', .045, .06, '0 0 0 0 .42  0 0 0 0 .39  0 0 0 0 .34  0 9 0 0 -5.3'), 1024, 1024)};background-position:var(--k,0) 0}`;

const chrome = await launch({ width: 2048, height: 2048 }), dir = mkdtempSync(join(tmpdir(), 'signs-'));
try {
  const p = await chrome.page('');
  await p.run((css) => { document.head.innerHTML = '<meta charset="utf-8"><style>' + css + '</style>'; }, css);
  for (const k of (only.length ? only.map(Number) : [1, 2, 3, 4])) for (const lit of [false, true]) {
    await p.run(async (html, faces) => { document.body.innerHTML = html; await Promise.all(faces.map((f) => document.fonts.load('900 40px ' + f, 'A藥か한'))); await document.fonts.ready; await new Promise((r) => setTimeout(r, 400)); }, sheet(k - 1, lit), Object.keys(FACES));
    const { data } = await p.on('Page.captureScreenshot', { format: 'png', clip: { x: 0, y: 0, width: 2048, height: 2048, scale: 1 } }), png = join(dir, 'a.png'), name = join(out, 'signs-' + k + (lit ? '-glow' : '') + '.webp');
    writeFileSync(png, Buffer.from(data, 'base64')); execFileSync('cwebp', ['-quiet', '-q', lit ? '74' : '78', '-m', '6', '-sharp_yuv', png, '-o', name]); console.log(name, Math.round(statSync(name).size / 1024) + ' KB');
  }
  if (p.errors.length) console.log(p.errors.slice(0, 4).join('\n'));
} finally { await chrome.close(); rmSync(dir, { recursive: true, force: true }); }
