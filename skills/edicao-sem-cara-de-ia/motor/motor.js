// Motor de animação determinístico: tudo é função do tempo. seek(t) desenha o instante t.
const lim = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const saiExpo = x => x >= 1 ? 1 : 1 - Math.pow(2, -10 * lim(x));
const entraSai = x => { x = lim(x); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
const mix = (a, b, p) => a + (b - a) * p;
const el = (tag, cls, pai) => { const e = document.createElement(tag); e.className = cls || ''; pai && pai.appendChild(e); return e; };

const palco = document.getElementById('palco');
const atual = []; // funções de atualização
const sons = [];
let esperas = []; // imagens que precisam carregar antes da foto
window.DUR = 0;

// cena({ini, fim, tema:'escuro'|'claro', entra:'corte'|'iris'|'fade', centro:[x,y], monta(c){}})
export function cena(o) {
  const d = el('div', 'cena ' + (o.tema || 'escuro'), palco);
  const cam = el('div', 'camera', d), itens = [];
  const dur = o.entra === 'iris' ? .5 : .35, [cx, cy] = o.centro || [540, 800];
  if (o.entra === 'iris' && o.som !== false) sons.push({ t: o.ini, tipo: 'sopro' });
  const c = { cam, som: (t, tipo) => sons.push({ t, tipo }),
    // linhas: [{t, txt, forte, tam, y, tarja, traco, sai, apaga}]  y = centro da linha, em px de 1920
    texto(l) {
      const w = el('div', 'linha ' + (l.forte ? 'forte' : 'leve') + (l.tarja ? ' tarja' : ''), cam);
      w.style.top = l.y + 'px'; w.style.fontSize = (l.tam || (l.forte ? 128 : 84)) + 'px';
      const cx = el('span', 'caixa', w), fundo = l.tarja && el('i', 'fundo', cx);
      const letras = [];
      l.txt.split(' ').forEach((p, i, a) => { // agrupa por palavra para manter kerning legível
        const pw = el('span', 'palavra', cx);
        [...p].forEach(ch => { const m = el('span', 'masc', pw), s = el('span', 'letra', m); s.textContent = ch; letras.push(s); });
        if (i < a.length - 1) cx.append(' ');
      });
      let tr; if (l.traco) { tr = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); tr.setAttribute('class', 'traco');
        tr.setAttribute('viewBox', '0 0 100 8'); tr.setAttribute('preserveAspectRatio', 'none');
        tr.innerHTML = '<path d="M1 6 Q40 1 99 3"/>'; cx.append(tr); }
      if (l.som) sons.push({ t: l.t, tipo: l.som });
      const passo = Math.min(.028, .26 / letras.length), fimEntra = l.t + passo * letras.length + .3;
      itens.push(t => {
        const s = l.sai ? lim((t - l.sai) / .28) : 0;
        w.style.visibility = t >= l.t && s < 1 ? 'visible' : 'hidden';
        letras.forEach((e, i) => { const p = saiExpo((t - l.t - i * passo) / .42);
          e.style.transform = `translateY(${(1 - p) * 85}%)`; e.style.opacity = lim(p * 1.3);
          e.style.filter = p < .97 ? `blur(${(1 - p) * 9}px)` : 'none'; });
        w.style.opacity = (1 - s) * (l.apaga && t > l.apaga ? mix(1, .38, entraSai((t - l.apaga) / .35)) : 1);
        w.style.filter = s > 0 ? `blur(${s * 14}px)` : 'none';
        w.style.transform = `translate(-50%,-50%) translateY(${-s * 22}px)`;
        if (fundo) fundo.style.transform = `scaleX(${entraSai((t - (l.tarja === true ? l.t : l.tarja)) / .4)})`;
        if (l.tarja) w.classList.toggle('acesa', t > (l.tarja === true ? l.t : l.tarja) + .16);
        if (tr) tr.style.clipPath = `inset(-20px ${100 * (1 - entraSai((t - (l.traco === true ? fimEntra : l.traco)) / .5))}% -20px 0)`;
      });
    },
    // objeto(desenha): canvas 2D livre; desenha(ctx, t) chamado a cada quadro
    desenho(f) { const k = el('canvas', 'tela', cam); k.width = 1080; k.height = 1920; const g = k.getContext('2d');
      itens.push(t => { g.clearRect(0, 0, 1080, 1920); f(g, t); }); },
    // canvas3d(f): f(canvas) devolve uma função(t) que renderiza (ver tres.js)
    canvas3d(f) { const k = el('canvas', 'tela', cam); k.width = 1080; k.height = 1920; itens.push(f(k)); },
    // video({pasta, n, ini, de, zoom:[a,b], caixa:{x,y,w,h,r}}): quadros JPEG de analisar.py quadros
    video(v) { const m = el('div', 'video', cam), g = el('img', '', m), b = v.caixa; let ult = -1;
      if (!b) { d.classList.remove('claro'); d.classList.add('escuro', 'sobre-video'); }
      if (b) Object.assign(m.style, { left: b.x + 'px', top: b.y + 'px', width: b.w + 'px', height: b.h + 'px', borderRadius: (b.r ?? 40) + 'px' });
      itens.push(t => { const i = Math.round(lim((t - (v.ini ?? o.ini) + (v.de || 0)) * 30, 0, v.n - 1)) + 1, q = lim((t - o.ini) / (o.fim - o.ini)), z = v.zoom || [1, 1.04];
        g.style.transform = `scale(${mix(z[0], z[1], q)})`;
        if (i !== ult) { ult = i; g.src = `${v.pasta}/${String(i).padStart(5, '0')}.jpg`; esperas.push(g.decode().catch(() => { throw Error('quadro ausente: ' + g.src); })); } }); },
    cadaQuadro(f) { itens.push(f); } };
  o.monta(c);
  window.DUR = Math.max(window.DUR, o.fim);
  atual.push(t => {
    const on = t >= o.ini && t < o.fim + (o.sobra ?? .5); d.style.display = on ? 'block' : 'none'; if (!on) return;
    const p = entraSai((t - o.ini) / dur);
    d.style.clipPath = o.entra === 'iris' && p < 1 ? `circle(${p * 2100}px at ${cx}px ${cy}px)` : 'none';
    d.style.opacity = o.entra === 'fade' ? p : 1;
    const q = lim((t - o.ini) / (o.fim - o.ini)); // câmera nunca fica parada
    cam.style.transform = `perspective(2200px) rotateY(${mix(-5, 4, q)}deg) rotateX(${mix(2, -1, q)}deg) scale(${mix(1, 1.045, q)})`;
    itens.forEach(f => f(t));
  });
}
export const util = { lim, saiExpo, entraSai, mix };
window.pronto = document.fonts.load('800 100px Inter').then(() => document.fonts.load('400 100px Inter'));
window.seek = t => { esperas = []; atual.forEach(f => f(t)); return Promise.all(esperas).then(() => {}); };
window.sons = () => sons.slice().sort((a, b) => a.t - b.t);
if (location.hash === '#play') window.pronto.then(() => { const z = performance.now(); (function q() { window.seek((performance.now() - z) / 1000 % window.DUR); requestAnimationFrame(q); })(); });
