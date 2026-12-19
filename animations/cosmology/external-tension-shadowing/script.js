'use strict';
// ---------- модель ----------
const RA = 2;        // радиус тела A
const D0 = 8;        // опорное расстояние и точка смены знака для 1/r и 1/r³
const KAPPA = 0.11;  // ослабление на рисунке на единицу пути внутри тела
const MAG = 2;       // увеличение остатка в режиме «Результирующие»
const st = { mode:'two', rb:2, d:8, vec:'comp', field:'none', hog:'vol', lines:true };

// отношение силы поля к силе затенения (обе пропорциональны объёмам, отсчёт от центров)
function fieldRatio(d){
  if (st.field === 'r1') return d / D0;   // 1/r:  V/(D0·d)  против V/d²
  if (st.field === 'r2') return 0.5;      // 1/r²: половина затенения на любом расстоянии
  if (st.field === 'r3') return D0 / d;   // 1/r³: V·D0/d³  против V/d²
  return 0;
}
// силы в единицах F0 — силы между двумя телами A на расстоянии D0 без поля
function forces(){
  const nominal = Math.pow(st.rb / RA, 3) * D0 * D0 / (st.d * st.d);
  const shadow = st.hog === 'vol' ? nominal : 0;
  const field = nominal * fieldRatio(st.d);
  let net = shadow - field;
  if (Math.abs(net) < 1e-9) net = 0;
  return { nominal, shadow, field, net };
}
function minDist(){ return Math.round((RA + st.rb) * 10) / 10; }
function fmt(x){
  const a = Math.abs(x);
  if (a === 0) return '0';
  let s = a >= 100 ? a.toFixed(0) : a >= 10 ? a.toFixed(1) : a >= 1 ? a.toFixed(2) : String(Number(a.toPrecision(2)));
  return (x < 0 ? '−' : '') + s.replace('.', ',');
}
const LAW = { r1:'1/r', r2:'1/r²', r3:'1/r³' };

// ---------- рисование ----------
const cv = document.getElementById('cv');
const ctx = cv.getContext('2d');
let C = {};
function readColors(){
  const cs = getComputedStyle(document.documentElement);
  for (const k of ['panel','ink','mute','line','ext','react','a','b','full','weak','sum'])
    C[k] = cs.getPropertyValue('--' + k).trim();
}
function arrow(x1, y1, x2, y2, col, w, dash, head){
  const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy);
  if (len < 0.8) return;
  const ux = dx / len, uy = dy / len;
  const hs = head === false ? 0 : Math.min(len, 3.5 + w * 2.2);
  ctx.strokeStyle = col; ctx.fillStyle = col; ctx.lineWidth = w; ctx.lineCap = 'butt';
  ctx.setLineDash(dash || []);
  ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2 - ux * hs * 0.8, y2 - uy * hs * 0.8); ctx.stroke();
  ctx.setLineDash([]);
  if (hs > 0){
    const bx = x2 - ux * hs, by = y2 - uy * hs, px = -uy * hs * 0.5, py = ux * hs * 0.5;
    ctx.beginPath(); ctx.moveTo(x2, y2); ctx.lineTo(bx + px, by + py); ctx.lineTo(bx - px, by - py); ctx.closePath(); ctx.fill();
  }
}
function dot(x, y, col, r){ ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x, y, r || 2, 0, 6.2832); ctx.fill(); }
function text(s, x, y, col, align, base, font){
  ctx.fillStyle = col; ctx.textAlign = align || 'center'; ctx.textBaseline = base || 'middle';
  ctx.font = font || '12px "Golos Text",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif';
  ctx.fillText(s, x, y);
}
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

function layout(){
  const W = cv.clientWidth, H = cv.clientHeight;
  const narrow = W < 560, padX = narrow ? 58 : 86;
  const S = Math.max(60, Math.min(W / 2 - padX, H / 2 - 10));   // радиус внешнего контура, px
  const two = st.mode === 'two';
  const maxR = two ? Math.max(RA, st.rb) : RA;
  const half = two ? (st.d + RA + st.rb) / 2 : RA;
  const Rout = Math.max(9, S * maxR / Math.max(30, S - 112), S * half / Math.max(30, S - 92));
  const s = S / Rout;
  const cx = W / 2, cy = H / 2;
  const ax = two ? cx - half * s + RA * s : cx;
  const bodies = [{ id:'A', x:ax, y:cy, R:RA, r:RA * s, col:C.a, dir:0 }];
  if (two) bodies.push({ id:'B', x:ax + st.d * s, y:cy, R:st.rb, r:st.rb * s, col:C.b, dir:Math.PI });
  return { W, H, S, s, cx, cy, two, narrow, bodies, maxR, L0: clamp(1.3 * s, 20, 36), gap: 6 };
}

function drawContour(L){
  ctx.strokeStyle = C.ext; ctx.lineWidth = 1.2; ctx.setLineDash([6, 5]);
  ctx.beginPath(); ctx.arc(L.cx, L.cy, L.S, 0, 6.2832); ctx.stroke(); ctx.setLineDash([]);
  const n = 36;
  for (let i = 0; i < n; i++){
    const a = (i + 0.5) / n * 6.2832, c = Math.cos(a), sn = Math.sin(a);
    arrow(L.cx + c * (L.S - 2), L.cy + sn * (L.S - 2), L.cx + c * (L.S - 20), L.cy + sn * (L.S - 20), C.ext, 1.6);
  }
}

// конус из центра from, касательный к телу to, до внешнего контура
function drawCone(L, from, to, label){
  const alpha = Math.asin(Math.min(1, to.R / st.d));
  const base = from.dir, hits = [];
  for (const sg of [-1, 1]){
    const a = base + sg * alpha, ux = Math.cos(a), uy = Math.sin(a);
    const px = from.x - L.cx, py = from.y - L.cy, b = px * ux + py * uy;
    const t = -b + Math.sqrt(Math.max(0, b * b - (px * px + py * py - L.S * L.S)));
    hits.push({ x: from.x + ux * t, y: from.y + uy * t });
  }
  let a1 = Math.atan2(hits[0].y - L.cy, hits[0].x - L.cx), a2 = Math.atan2(hits[1].y - L.cy, hits[1].x - L.cx);
  if (a2 < a1) a2 += 6.2832;
  ctx.save();
  ctx.globalAlpha = 0.13; ctx.fillStyle = to.col;
  ctx.beginPath(); ctx.moveTo(from.x, from.y); ctx.lineTo(hits[0].x, hits[0].y); ctx.arc(L.cx, L.cy, L.S, a1, a2); ctx.closePath(); ctx.fill();
  ctx.globalAlpha = 0.6; ctx.strokeStyle = to.col; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(hits[0].x, hits[0].y); ctx.lineTo(from.x, from.y); ctx.lineTo(hits[1].x, hits[1].y); ctx.stroke();
  ctx.globalAlpha = 1; ctx.lineWidth = 4;
  ctx.beginPath(); ctx.arc(L.cx, L.cy, L.S, a1, a2); ctx.stroke();
  ctx.restore();
  const right = Math.cos(base) > 0, lx = L.cx + (right ? 1 : -1) * (L.S + 8);
  const lines = label.split('\n');
  lines.forEach((ln, i) => text(ln, lx, L.cy + (i - (lines.length - 1) / 2) * 15, to.col, right ? 'left' : 'right', 'middle',
    '600 13px "Golos Text",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif'));
}
function coneLabels(L){
  const oa = 1 - Math.sqrt(1 - Math.pow(RA / st.d, 2));                    // телесный угол A из центра B (в долях 2π)
  const ob = 1 - Math.sqrt(1 - Math.pow(Math.min(1, st.rb / st.d), 2));    // телесный угол B из центра A
  const q = ob / oa;
  if (Math.abs(q - 1) < 0.005) return '1';
  if (L.narrow) return '×' + fmt(q);
  return q > 1 ? 'в ' + fmt(q) + ' раза\nбольше' : 'в ' + fmt(1 / q) + ' раза\nменьше';
}

function drawBody(L, B){
  ctx.save(); ctx.globalAlpha = 0.14; ctx.fillStyle = B.col;
  ctx.beginPath(); ctx.arc(B.x, B.y, B.r, 0, 6.2832); ctx.fill(); ctx.restore();
  ctx.strokeStyle = B.col; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(B.x, B.y, B.r, 0, 6.2832); ctx.stroke();
  text(B.id, B.x, B.y - B.r - L.gap - L.L0 - 10, B.col, 'center', 'alphabetic', '700 14px "Golos Text",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif');
}

function drawHedgehog(L, B){
  ctx.save(); ctx.strokeStyle = C.react; ctx.lineCap = 'round';
  if (st.hog === 'vol'){
    ctx.globalAlpha = 0.55; ctx.lineWidth = 1;
    const step = clamp(B.r / 3.2, 8, 16), q = 3, k = Math.floor(B.r / step);
    ctx.beginPath();
    for (let i = -k; i <= k; i++) for (let j = -k; j <= k; j++){
      const x = i * step, y = j * step;
      if (Math.hypot(x, y) > B.r - 4) continue;
      for (let m = 0; m < 4; m++){
        const a = m * Math.PI / 4, c = Math.cos(a) * q, sn = Math.sin(a) * q;
        ctx.moveTo(B.x + x - c, B.y + y - sn); ctx.lineTo(B.x + x + c, B.y + y + sn);
      }
    }
    ctx.stroke();
  } else {
    const len = clamp(B.r * 0.45, 5, 14);
    ctx.lineWidth = 1.4; ctx.beginPath();
    for (let m = 0; m < 12; m++){
      const a = m * Math.PI / 6;
      ctx.moveTo(B.x, B.y); ctx.lineTo(B.x + Math.cos(a) * len, B.y + Math.sin(a) * len);
    }
    ctx.stroke(); dot(B.x, B.y, C.react, 2.2);
  }
  ctx.restore();
}

// встречные силовые линии на одной оси: одна давит слева, другая справа
function drawCounterLines(L, B, other){
  const hw = 0.5 * B.R, y = B.y - hw * L.s, w = Math.sqrt(B.R * B.R - hw * hw) * L.s;
  const E = clamp(2 * L.s, 14, 44); let extL = E, extR = E;
  if (other){
    const cut = hw < other.R ? Math.sqrt(other.R * other.R - hw * hw) : 0;
    const gapPx = (st.d - cut) * L.s - w;
    const inner = clamp(0.45 * gapPx, 3, E);
    if (other.x > B.x) extR = inner; else extL = inner;
  }
  const vol = st.hog === 'vol', wIn = 3.2, wOut = vol ? 1.3 : wIn, colOut = vol ? C.weak : C.full;
  const one = (dirX, yy, ry) => {
    const xin = B.x - dirX * w, xout = B.x + dirX * w;
    const x0 = xin - dirX * (dirX > 0 ? extL : extR), x1 = xout + dirX * (dirX > 0 ? extR : extL);
    arrow(x0, yy, xin, yy, C.full, wIn);
    const n = 8;
    for (let i = 0; i < n; i++){
      const t0 = i / n, t1 = (i + 1) / n;
      ctx.strokeStyle = C.full; ctx.lineWidth = wIn + (wOut - wIn) * (t0 + t1) / 2;
      ctx.beginPath(); ctx.moveTo(xin + (xout - xin) * t0, yy); ctx.lineTo(xin + (xout - xin) * t1, yy); ctx.stroke();
    }
    arrow(xout, yy, x1, yy, colOut, wOut);
    if (vol){
      const m = Math.max(2, Math.floor(2 * w / 18));
      for (let i = 0; i < m; i++){
        const xm = xin + (xout - xin) * (i + 0.5) / m;
        arrow(xm + dirX * 4, ry, xm - dirX * 4, ry, C.react, 1.2);
      }
    }
  };
  one(+1, y - 3, y - 8);
  one(-1, y + 3, y + 8);
}

// роза из 24 направлений на поверхности тела
function drawRose(L, B, other){
  const N = 24, L0 = L.L0, gap = L.gap;
  const off = Math.min(3.5, 6.2832 * (B.r + gap) / N * 0.3);
  const ratio = other ? fieldRatio(st.d) : 0;
  const alpha = other ? Math.asin(Math.min(1, other.R / st.d)) : 0;
  const d0 = new Array(N).fill(0);            // затенение соседом (как при внутреннем воздействии в каждой точке)
  if (other) for (let i = 0; i < N; i++){
    let psi = i / N * 6.2832 - B.dir; psi = Math.atan2(Math.sin(psi), Math.cos(psi));
    if (Math.abs(psi) < alpha - 1e-9){
      const chord = 2 * Math.sqrt(Math.max(0, other.R * other.R - Math.pow(st.d * Math.sin(psi), 2)));
      d0[i] = Math.min(0.88, KAPPA * chord);
    }
  }
  const vol = st.hog === 'vol';
  const P = (i, dist, side) => {
    const a = i / N * 6.2832, c = Math.cos(a), sn = Math.sin(a);
    return [B.x + c * (B.r + dist) - sn * side, B.y + sn * (B.r + dist) + c * side];
  };
  if (st.vec === 'comp'){
    for (let i = 0; i < N; i++){
      const dl = vol ? d0[i] : 0, len = L0 * (1 - dl), g = Math.min(1.8, d0[i] * ratio) * L0;
      let p = P(i, gap + len, off), q = P(i, gap, off);
      arrow(p[0], p[1], q[0], q[1], C.ext, 1.6);
      if (dl > 0){ const o = P(i, gap + L0, off); ctx.strokeStyle = C.ext; ctx.lineWidth = 1.3; ctx.setLineDash([3, 3]);
        ctx.beginPath(); ctx.moveTo(o[0], o[1]); ctx.lineTo(p[0], p[1]); ctx.stroke(); ctx.setLineDash([]); }
      p = P(i, gap, -off); q = P(i, gap + len, -off);
      arrow(p[0], p[1], q[0], q[1], C.react, 1.6);
      if (g > 0.8){ p = P(i, gap + g, 0); q = P(i, gap, 0); arrow(p[0], p[1], q[0], q[1], other.col, 2); }
    }
  } else {
    const kind = new Array(N).fill(null);
    for (let i = 0; i < N; i++){
      if (d0[i] <= 0) continue;
      const res = (vol ? d0[i] : 0) - d0[i] * ratio;
      if (res > 1e-6) kind[(i + N / 2) % N] = { len: Math.min(1.9, res * MAG) * L0, col: C.ext };   // избыток с дальней стороны
      else if (res < -1e-6) kind[i] = { len: Math.min(1.9, -res * MAG) * L0, col: other.col };      // поле соседа сильнее
    }
    for (let i = 0; i < N; i++){
      const k = kind[i];
      if (k && k.len >= 1.5){ const p = P(i, gap + k.len, 0), q = P(i, gap, 0); arrow(p[0], p[1], q[0], q[1], k.col, 2); }
      else { const p = P(i, gap, 0); dot(p[0], p[1], C.ext, 1.8); }
    }
  }
}

// поле одиночного тела: стрелки на нескольких расстояниях, убывающие по выбранному закону
function drawOwnField(L, B){
  const n = st.field === 'r1' ? 1 : st.field === 'r2' ? 2 : 3;
  const r1 = B.R + 2.1, Lf = 34;
  for (let k = 0; k < 3; k++){
    const rw = r1 + k * 1.65, len = Lf * Math.pow(r1 / rw, n), rp = rw * L.s, M = 16;
    for (let i = 0; i < M; i++){
      const a = (i + (k % 2) * 0.5) / M * 6.2832, c = Math.cos(a), sn = Math.sin(a);
      arrow(B.x + c * rp, B.y + sn * rp, B.x + c * (rp + len), B.y + sn * (rp + len), B.col, 2);
    }
  }
}

function drawSums(L, F){
  const yBase = L.cy + L.maxR * L.s + L.gap + L.L0 + 26;
  const len = F.net === 0 ? 0 : clamp(24 * Math.pow(Math.abs(F.net), 0.4), 7, 110);
  L.bodies.forEach((B, i) => {
    const y = yBase + i * 17, toOther = i === 0 ? 1 : -1, sg = F.net >= 0 ? toOther : -toOther;
    const f = '600 12px "Golos Text",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif';
    if (len === 0){ dot(B.x, y, C.sum, 3); text('Σ' + B.id + ' = 0', B.x + 8, y, C.sum, 'left', 'middle', f); return; }
    arrow(B.x, y, B.x + sg * len, y, C.sum, 2.6);
    dot(B.x, y, C.sum, 2.4);
    text('Σ' + B.id, B.x - sg * 7, y, C.sum, sg > 0 ? 'right' : 'left', 'middle', f);
  });
}

function draw(){
  readColors();
  const dpr = window.devicePixelRatio || 1, W = cv.clientWidth, H = cv.clientHeight;
  if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)){ cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, W, H);
  const L = layout(), F = forces(), [A, B] = L.bodies;
  drawContour(L);
  if (L.two){
    drawCone(L, B, A, '1');
    drawCone(L, A, B, coneLabels(L));
  }
  L.bodies.forEach(b => drawBody(L, b));
  L.bodies.forEach(b => drawHedgehog(L, b));
  if (st.lines){ drawCounterLines(L, A, B); if (B) drawCounterLines(L, B, A); }
  drawRose(L, A, B); if (B) drawRose(L, B, A);
  if (!L.two && st.field !== 'none') drawOwnField(L, A);
  if (L.two) drawSums(L, F);
  caption(F);
  legend(F);
}

// ---------- подпись и легенда ----------
function caption(F){
  const two = st.mode === 'two', vol = st.hog === 'vol', fld = st.field !== 'none';
  let a, b;
  if (!two){
    a = 'Одно тело: внешняя напряжённость давит одинаково со всех сторон, внутреннее воздействие отвечает такими же силами наружу. ';
    a += st.vec === 'comp' ? 'Показаны составляющие — внешняя сила и реакция равной длины.' : 'Показан только остаток: во всех направлениях всё уравновешено.';
    if (fld) a += ' Воздействие тела нарисовано его цветом и убывает как ' + LAW[st.field] + '; на само тело оно не действует.';
    b = '<b>Сумма всех векторов равна нулю.</b>';
  } else {
    a = vol
      ? 'Два тела: в телесном угле соседа внешняя линия приходит ослабленной, с дальней стороны — полной. Избыток с дальней стороны толкает тела друг к другу. '
      : 'Воздействие из центра: реакция есть лишь в одной точке, линии мимо центра не ослабляются, затенения нет и сила от него равна нулю. ';
    a += st.vec === 'comp' ? 'Показаны составляющие.' : 'Показан только остаток, увеличенный в ' + MAG + ' раза.';
    if (fld) a += ' Добавлено отталкивающее воздействие соседа по закону ' + LAW[st.field] + (vol ? '.' : ' — остаётся только оно.');
    const kind = F.net > 0 ? 'притяжение' : F.net < 0 ? 'отталкивание' : 'равновесие';
    b = '<b>Итоговая сила: ' + (F.net === 0 ? '0' : fmt(F.net) + ' F₀') + ' — ' + kind + '.</b> F₀ — сила между двумя телами A на расстоянии 8 без поля.';
  }
  const sc = '<span class="sc">Масштаб стрелок условный: ослабление на рисунке — ' + Math.round(KAPPA * 100) +
    ' % на единицу пути внутри тела' + (two ? '; длина белых стрелок Σ ∝ |F|<sup>0,4</sup>' : '') + '.</span>';
  document.getElementById('cap').innerHTML = a + '<br>' + b + ' ' + sc;
}
function legend(F){
  const two = st.mode === 'two', vol = st.hog === 'vol', fld = st.field !== 'none', comp = st.vec === 'comp';
  const show = {
    lgA: true, lgB: two, lgExt: true, lgReact: true,
    lgMiss: two && comp && vol,
    lgExc: two && !comp && vol && F.net > 0,
    lgDot: !comp,
    lgFA: fld, lgFB: fld && two,
    lgCA: two, lgCB: two,
    lgFull: st.lines, lgWeak: st.lines && vol,
    lgSum: two
  };
  for (const id in show) document.getElementById(id).hidden = !show[id];
}

// ---------- управление ----------
const rbEl = document.getElementById('rb'), dEl = document.getElementById('dist');
function sync(){
  st.rb = clamp(+st.rb, 0.5, 4);
  const mn = minDist();
  st.d = clamp(+st.d, mn, 16);
  document.querySelectorAll('.seg').forEach(g => g.querySelectorAll('button').forEach(bt =>
    bt.setAttribute('aria-pressed', String(st[g.dataset.key] === bt.dataset.v))));
  const two = st.mode === 'two';
  document.getElementById('rowRb').hidden = !two;
  document.getElementById('rowD').hidden = !two;
  rbEl.value = st.rb; dEl.min = mn; dEl.value = st.d;
  const rel = Math.abs(st.rb - RA) < 0.05 ? 'равно A' : st.rb < RA ? 'меньше A' : 'больше A';
  document.getElementById('rbOut').textContent = fmt(st.rb) + ' — ' + rel;
  document.getElementById('dOut').textContent = fmt(Math.round(st.d * 10) / 10) + (st.d <= mn + 1e-9 ? ' — касание' : '');
  const lb = document.getElementById('linesBtn');
  lb.textContent = st.lines ? 'Показаны' : 'Скрыты'; lb.setAttribute('aria-pressed', String(st.lines));
  draw();
}
document.querySelectorAll('.seg button').forEach(bt => bt.addEventListener('click', () => { st[bt.parentNode.dataset.key] = bt.dataset.v; sync(); }));
rbEl.addEventListener('input', () => { st.rb = +rbEl.value; sync(); });
dEl.addEventListener('input', () => { st.d = +dEl.value; sync(); });
document.getElementById('linesBtn').addEventListener('click', () => { st.lines = !st.lines; sync(); });
if (window.ResizeObserver) new ResizeObserver(draw).observe(cv); else addEventListener('resize', draw);

sync();
if (document.fonts && document.fonts.ready) document.fonts.ready.then(draw);   // шрифт сайта подгружается позже
