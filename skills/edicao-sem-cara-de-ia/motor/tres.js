// Estúdio 3D em preto e branco: luzes de recorte, reflexo e material metálico.
import * as THREE from 'three';
export { THREE };
export function estudio(canvas, monta, { claro = false } = {}) {
  const r = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, preserveDrawingBuffer: true });
  r.setSize(1080, 1920, false); r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = claro ? 1.25 : 1.05;
  const s = new THREE.Scene(), cam = new THREE.PerspectiveCamera(28, 1080 / 1920, .1, 100); cam.position.set(0, 0, 14);
  // ambiente de estúdio: faixas de luz sobre fundo escuro, para o metal ter o que refletir
  const e = new THREE.Scene(), faixa = (x, y, z, w, h, i) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(i, i, i), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); e.add(m); };
  e.background = new THREE.Color(claro ? .2 : .05, claro ? .2 : .05, claro ? .2 : .05);
  faixa(-6, 2, 3, 1.6, 9, 9); faixa(6, 1, 1, .7, 9, 14); faixa(0, 7, 2, 7, 1.5, 6); faixa(3, -2, 7, 1, 5, 1.5);
  const pm = new THREE.PMREMGenerator(r); s.environment = pm.fromScene(e, .02).texture;
  const l = new THREE.DirectionalLight(0xffffff, 1.6); l.position.set(-4, 6, 6); s.add(l);
  const quadro = monta(s, cam, THREE);
  return t => { quadro(t); r.render(s, cam); };
}
export const metal = (c = .55, rug = .28) => new THREE.MeshStandardMaterial({ color: new THREE.Color(c, c, c), metalness: 1, roughness: rug });
