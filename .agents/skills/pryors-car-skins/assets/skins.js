// Vista das skins com desenhos, partilhada por todos os carros. Cada pasta traz carro.glb, as texturas do carro, skins.json e uma textura por skin.
import * as THREE from 'three';
import { GLTFLoader } from './lib/loaders/GLTFLoader.js';
import { OrbitControls } from './lib/controls/OrbitControls.js';

// O servidor local só aguenta poucas ligações em espera: pede dois ficheiros de cada vez e repete os que falharem
const fila = [];
let livres = 2, feitos = 0;
const pausa = ms => new Promise(r => setTimeout(r, ms));
async function buscar(pedir) {
  if (livres) livres--; else await new Promise(r => fila.push(r));
  try {
    for (let n = 0; ; n++) try { const x = await pedir(); window.aviso?.(`A carregar o carro: ${++feitos}`); return x } catch (e) { if (n === 4) throw e; await pausa(250 * 2 ** n) }
  } finally { fila.length ? fila.shift()() : livres++ }
}
const ler = f => buscar(() => fetch(f, { cache: 'no-store' }).then(r => { if (!r.ok) throw Error(`${f}: ${r.status}`); return r.json() }));
const dados = await ler('skins.json');
const skins = dados.skins;
let ativa = 1, modo = 'um', noite = false, portas = false;

document.title = `Skins do ${dados.carro}`;
document.body.innerHTML = `
<div id="cena"><div id="barra">
  <button id="portas">Abrir portas</button><button id="rodar" aria-pressed="false">Rodar sozinho</button></div></div>
<aside id="painel">
  <h1>${dados.carro}<small>Arrasta para rodar, roda do rato para aproximar</small></h1>
  <div class="troca" id="modo"><button value="um">Um</button><button value="dois">A par</button><button value="todas">Todas</button></div>
  <div class="troca" id="luz"><button value="dia">Dia</button><button value="noite">Noite</button></div>
  <div id="vistas"><button class="acao" data-vista="geral">Geral</button><button class="acao" data-vista="esquerda">Esquerda</button><button class="acao" data-vista="direita">Direita</button>
    <button class="acao" data-vista="capo">Capô</button><button class="acao" data-vista="tejadilho">Tejadilho</button><button class="acao" data-vista="frente">Frente</button><button class="acao" data-vista="tras">Traseira</button></div>
  <div id="ficha"></div>
  <img id="folha" alt="Textura desta skin">
</aside>
<nav id="cartoes"></nav>`;
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const cena = $('#cena');

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.autoUpdate = false; // só volta a calcular quando algo se mexe
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
cena.prepend(renderer.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(30, 1, .05, 400);
const orbita = new OrbitControls(camera, renderer.domElement);
Object.assign(orbita, { enableDamping: true, enablePan: false, minDistance: .6, maxDistance: 14, maxPolarAngle: 1.56, autoRotateSpeed: 1.6 });

// ---------- lugar: um largo com prédios à volta. É também o que se reflete na pintura
function sorte(n) { return () => (n = (n * 16807) % 2147483647) / 2147483647 }
function lugar(escuro) {
  const g = new THREE.Group(), r = sorte(41);
  const ceu = new THREE.Mesh(new THREE.SphereGeometry(180, 32, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false,
    uniforms: { a: { value: new THREE.Color(escuro ? '#04060c' : '#7fa3c4') }, b: { value: new THREE.Color(escuro ? '#1a1b26' : '#efece4') }, f: { value: escuro ? 1 : 1.35 } },
    vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: 'uniform vec3 a,b;uniform float f;varying vec3 d;void main(){float h=max(normalize(d).y,0.);gl_FragColor=vec4(mix(b,a,pow(h,.45))*f,1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' }));
  g.add(ceu);
  const tela = document.createElement('canvas');
  tela.width = tela.height = 512;
  const c = tela.getContext('2d');
  c.fillStyle = '#8b8a87'; c.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 26000; i++) { const v = 105 + r() * 70 | 0; c.fillStyle = `rgb(${v},${v},${v - 3})`; c.fillRect(r() * 512, r() * 512, 1.6, 1.6) }
  const chao = new THREE.CanvasTexture(tela);
  chao.colorSpace = THREE.SRGBColorSpace; chao.wrapS = chao.wrapT = THREE.RepeatWrapping; chao.repeat.set(60, 60); chao.anisotropy = 8;
  const piso = new THREE.Mesh(new THREE.CircleGeometry(90, 64).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ map: chao, color: escuro ? '#77777c' : '#c9c4bb', roughness: escuro ? .62 : .95 }));
  piso.receiveShadow = true;
  g.add(piso);
  const caixa = new THREE.BoxGeometry(1, 1, 1);
  const tons = ['#cfc8ba', '#b79a8c', '#d8d3c8', '#a9b1b2', '#c3b59c', '#b3b8ad'];
  const vidros = [], n = 28, uma = new THREE.Object3D();
  for (let i = 0; i < n; i++) { // prédios encostados uns aos outros
    const a = i / n * Math.PI * 2, d = 58 + r() * 3, w = 2 * Math.PI * d / n + .8, h = 9 + Math.floor(r() * 4) * 3;
    const predio = new THREE.Mesh(caixa, new THREE.MeshStandardMaterial({ color: tons[i * 5 % 6], roughness: 1 }));
    if (escuro) predio.material.color.multiplyScalar(.3);
    predio.scale.set(w, h, 7); predio.position.set(Math.cos(a) * d, h / 2, Math.sin(a) * d); predio.lookAt(0, h / 2, 0);
    g.add(predio);
    for (let y = 2; y < h - 1; y += 3) for (let x = -2; x <= 2; x++) {
      uma.scale.set(1.2, 1.8, .1); uma.quaternion.copy(predio.quaternion);
      uma.position.set(x * w * .19, y - h / 2 + .2, 3.55).applyQuaternion(uma.quaternion).add(predio.position); uma.updateMatrix();
      vidros.push([uma.matrix.clone(), new THREE.Color(escuro ? r() < .33 ? '#ffcf96' : '#0a0c10' : '#87908f')]);
    }
  }
  const janelas = new THREE.InstancedMesh(caixa, new THREE.MeshBasicMaterial(), vidros.length);
  vidros.forEach(([m, c], i) => { janelas.setMatrixAt(i, m); janelas.setColorAt(i, c) });
  janelas.frustumCulled = false;
  g.add(janelas);
  if (escuro) for (const [x, z, cor] of [[-7, -9, '#ffdcb4'], [9, -8, '#dfe8ff'], [8, 9, '#ffdcb4'], [-9, 8, '#dfe8ff']]) {
    const poste = new THREE.Mesh(new THREE.CylinderGeometry(.06, .09, 6.4), new THREE.MeshStandardMaterial({ color: '#15171a', roughness: .6 }));
    poste.position.set(x, 3.2, z);
    const luz = new THREE.Mesh(new THREE.BoxGeometry(1.5, .12, .6), new THREE.MeshBasicMaterial({ color: new THREE.Color(cor).multiplyScalar(14) }));
    luz.position.set(x * .93, 6.4, z * .93);
    g.add(poste, luz);
  }
  return g;
}
const lugares = [false, true].map(escuro => {
  const grupo = lugar(escuro), s = new THREE.Scene(), pm = new THREE.PMREMGenerator(renderer);
  const luzes = new THREE.Group();
  if (escuro) {
    [[-6.5, 6.3, -8.4], [8.4, 6.3, -7.4], [7.4, 6.3, 8.4], [-8.4, 6.3, 7.4]].forEach((p, i) => {
      const l = new THREE.SpotLight(i % 2 ? '#dfe8ff' : '#ffdcb4', 330, 40, .95, .8, 2);
      l.position.set(...p); l.castShadow = i < 2; l.shadow.mapSize.set(1024, 1024); l.shadow.bias = -.0004; l.shadow.normalBias = .02;
      luzes.add(l, l.target);
    });
  } else {
    const sol = new THREE.DirectionalLight('#fff0da', 4.6);
    sol.position.set(3, 9, 7); sol.castShadow = true; sol.shadow.mapSize.set(2048, 2048); sol.shadow.bias = -.0003; sol.shadow.normalBias = .02;
    Object.assign(sol.shadow.camera, { left: -4, right: 4, top: 4, bottom: -4, near: 1, far: 25 });
    luzes.add(sol);
  }
  const claro = new THREE.HemisphereLight(escuro ? '#39405a' : '#cfe0f0', escuro ? '#3a2c20' : '#8a857c', escuro ? 1 : 1.8);
  s.add(grupo, claro);
  if (escuro) s.add(luzes); else { const l = luzes.children[0].clone(); l.castShadow = false; s.add(l) }
  const ambiente = pm.fromScene(s, .012, .1, 300, { size: 512, position: new THREE.Vector3(0, .9, 0) }).texture;
  grupo.add(luzes, claro);
  claro.intensity *= .15;
  scene.add(grupo);
  return { grupo, ambiente };
});

// ---------- materiais: um só programa, com valores por zona, como o M_CarBody do jogo
const carregar = new THREE.TextureLoader();
const textura = (f, cor) => buscar(() => carregar.loadAsync(f)).then(t => Object.assign(t, { flipY: false, colorSpace: cor ? THREE.SRGBColorSpace : THREE.NoColorSpace, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: 8 }));
const [cor, mapa, extra, relevo, gltf, ...desenhos] = await Promise.all([textura('cor.png', true), textura('dados.png'), textura('extra.png'), textura('relevo.png'), buscar(() => new GLTFLoader().loadAsync('carro.glb')),
  ...skins.map(p => p.id === 'atual' ? null : Promise.all([textura(p.id + '.png', true), textura(p.id + '-acabamento.png')]))]);
const vazio = [new THREE.Texture(), new THREE.Texture()];
const ZONAS = ['corpo', 'segunda', 'terceira', 'friso', 'jantes', 'interior', 'resto'];
const valores = {};
function material(zona) {
  const u = valores[zona] = { uUsa: { value: 0 }, uCor: { value: new THREE.Color() }, uLado: { value: new THREE.Color() }, uMuda: { value: 0 }, uMetal: { value: 0 }, uRug: { value: .4 }, uVerniz: { value: 1 }, uVernizRug: { value: .06 },
    uGrao: { value: 0 }, uQueda: { value: 0 }, uTecido: { value: zona === 'interior' ? 1 : 0 }, uPintura: { value: zona === 'corpo' || zona === 'segunda' ? 1 : 0 }, uExtra: { value: extra }, uDes: { value: null }, uAca: { value: null }, uDesA: { value: null }, uAcaA: { value: null }, uUsaA: { value: 0 }, uPassa: { value: 1 }, uFolha: { value: ['corpo', 'segunda', 'terceira', 'jantes'].includes(zona) ? 1 : 0 } };
  const m = new THREE.MeshPhysicalMaterial({ map: cor, roughnessMap: mapa, metalnessMap: mapa, normalMap: relevo, roughness: 1, metalness: 1, clearcoat: 1, clearcoatRoughness: .06 });
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 uv1; varying vec2 vFolha;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvFolha=uv1;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec2 vFolha; uniform sampler2D uExtra,uDes,uAca,uDesA,uAcaA; uniform vec3 uCor; uniform float uUsa,uUsaA,uPassa,uMetal,uRug,uVerniz,uTecido,uPintura,uFolha;`)
      .replace('#include <map_fragment>', `#include <map_fragment>
      vec4 ex=texture2D(uExtra,vMapUv);
      float onde=mix(1.,texture2D(roughnessMap,vMapUv).r,uPintura), quanto=mix(uUsaA,uUsa,uPassa)*onde;
      vec3 nova=uCor*(.7+.3*ex.r); float rugosa=uRug, aco=uMetal;
      if(uFolha>.5){
        // a skin anterior desvanece-se na nova
        vec3 a=mix(diffuseColor.rgb,texture2D(uDesA,vFolha).rgb*(.7+.3*ex.r),uUsaA*onde), b=mix(diffuseColor.rgb,texture2D(uDes,vFolha).rgb*(.7+.3*ex.r),uUsa*onde);
        diffuseColor.rgb=mix(a,b,uPassa);
        // acabamento: vermelho é a rugosidade, verde é o aço
        vec2 ac=mix(texture2D(uAcaA,vFolha).rg,texture2D(uAca,vFolha).rg,uUsa>.5?uUsaA>.5?uPassa:1.:0.);
        rugosa=ac.r; aco=ac.g;
      }else{
        nova=mix(nova,uCor*min(dot(diffuseColor.rgb,vec3(.3,.5,.2))/.072,1.5),uTecido);
        diffuseColor.rgb=mix(diffuseColor.rgb,nova,quanto);
      }`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,rugosa,quanto*(1.-uTecido));')
      .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor=mix(metalnessFactor,aco,quanto*(1.-uTecido));')
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>
      material.clearcoat=mix(ex.g,uFolha>.5?(1.-smoothstep(.42,.72,rugosa))*(1.-aco):uVerniz,quanto*(1.-uTecido));
      material.clearcoatRoughness=.06;`);
  };
  m.customProgramCacheKey = () => 'pintura';
  return m;
}
const materiais = Object.fromEntries(ZONAS.map(z => [z, material(z)]));
materiais.vidro = new THREE.MeshPhysicalMaterial({ color: '#0b0f11', roughness: .04, metalness: 0, transparent: true, opacity: .38, depthWrite: false });
materiais.vidro_farol = new THREE.MeshPhysicalMaterial({ color: '#ffffff', roughness: .04, transparent: true, opacity: .1, depthWrite: false });
const farol = (z, c, forca) => { const m = materiais[z] = new THREE.MeshPhysicalMaterial({ map: cor, normalMap: relevo, roughness: .25, clearcoat: .6, emissive: c }); m.userData.forca = forca };
farol('luz_frente', '#ffeccc', 5); farol('luz_tras', '#ff0803', 1.6); farol('luz_travao', '#ff0803', .5);
const carro = gltf.scene;
carro.traverse(o => { if (o.isMesh) { o.material = materiais[o.material.name] ?? materiais.resto; o.castShadow = !o.material.transparent; o.receiveShadow = true } });
scene.add(carro);
const sombra = (() => { // sombra de contacto
  const t = document.createElement('canvas'); t.width = 256; t.height = 128;
  const c = t.getContext('2d'); c.filter = 'blur(12px)'; c.fillStyle = '#000'; c.fillRect(26, 26, 204, 76);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(5.3, 2.9).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(t), transparent: true, opacity: .75, depthWrite: false }));
  m.position.y = .006; return m;
})();
scene.add(sombra);

// ---------- aplicar uma skin: uma textura para a pintura e as jantes, e duas cores
function vestir(i, antes = i, passa = 1) {
  const p = skins[i], q = skins[antes], [d, a] = desenhos[i] ?? desenhos[antes] ?? vazio, [da, aa] = desenhos[antes] ?? [d, a];
  for (const z of ZONAS) {
    const u = valores[z];
    u.uUsa.value = p.id === 'atual' ? 0 : 1; u.uUsaA.value = q.id === 'atual' ? 0 : 1; u.uPassa.value = passa;
    u.uDes.value = d; u.uAca.value = a; u.uDesA.value = da; u.uAcaA.value = aa;
    u.uMetal.value = z === 'jantes' && p.jantesMetal ? 1 : 0; u.uVerniz.value = z === 'friso' ? .6 : 0; u.uRug.value = .4;
    if (z === 'resto') u.uUsa.value = u.uUsaA.value = 0;
  }
  for (const z of ['friso', 'interior']) valores[z].uCor.value.set(q[z]).lerp(new THREE.Color(p[z]), passa);
}
let anterior = ativa, passagem = 1;

// ---------- câmara
const VISTAS = { geral: [[4.9, 1.35, 4.3], [0, .62, 0]], esquerda: [[.02, 1.05, -5], [0, .7, 0]], direita: [[-.02, 1.05, 5], [0, .7, 0]], capo: [[4.3, 2.9, .01], [1.35, .8, 0]],
  tejadilho: [[-3.1, 5.2, .01], [-.5, 1.1, 0]], frente: [[4.7, 1.1, .01], [0, .7, 0]], tras: [[-4.6, 1.25, .01], [0, .72, 0]] };
let voo = null;
function ir(v) { const [p, t] = VISTAS[v].map(x => new THREE.Vector3(...x)); voo = { p, t, p0: camera.position.clone(), t0: orbita.target.clone(), q: 0 } }
camera.position.set(...VISTAS.geral[0]); orbita.target.set(...VISTAS.geral[1]);
let abertura = 0;
// "portas": "tesoura" em skins.json: a porta sobe em vez de abrir para fora
const eixo = dados.portas === 'tesoura' ? 'z' : 'y', lado = s => eixo === 'z' ? -1 : s;
const dobradicas = [['Front-1', -1], ['Front1', 1], ['Rear-1', -1], ['Rear1', 1], ['Door-1', -1], ['Door1', 1]].map(([n, s]) => [carro.getObjectByName(n), s]).filter(x => x[0]);
function abrir(v) { portas = v; $('#portas').textContent = v ? 'Fechar portas' : 'Abrir portas' }

// ---------- desenho
function luz(v) {
  noite = v;
  lugares.forEach((l, i) => { l.grupo.visible = i === +v });
  scene.environment = lugares[+v].ambiente;
  scene.environmentIntensity = v ? 1 : .8;
  renderer.toneMappingExposure = v ? 1.15 : .82;
  for (const z of ['luz_frente', 'luz_tras', 'luz_travao']) materiais[z].emissiveIntensity = v ? materiais[z].userData.forca : 0;
  renderer.shadowMap.needsUpdate = true;
  cartoes();
}
function janela(x, y, w, h, ...t) {
  renderer.setViewport(x, y, w, h); renderer.setScissor(x, y, w, h);
  camera.aspect = w / h;
  camera.fov = Math.min(75, 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(15)) * Math.max(1, 1.98 / camera.aspect)) * 180 / Math.PI);
  camera.updateProjectionMatrix();
  vestir(...t);
  renderer.render(scene, camera);
}
let W = 0, H = 0, etiquetas = '';
function etiquetar(lista) {
  const chave = JSON.stringify(lista);
  if (chave === etiquetas) return;
  etiquetas = chave;
  $$('.etiqueta').forEach(e => e.remove());
  for (const [t, x, y] of lista) { const e = document.createElement('div'); e.className = 'etiqueta'; e.textContent = t; e.style.left = x + 12 + 'px'; e.style.top = y + 12 + 'px'; cena.append(e) }
}
function desenhar() {
  const w = cena.clientWidth, h = cena.clientHeight - 56; // a barra fica por baixo do carro
  if (w !== W || h !== H) { W = w; H = h; renderer.setSize(w, h) }
  if (modo !== 'um') { renderer.setScissorTest(false); renderer.setClearColor('#161718'); renderer.clear() }
  renderer.setScissorTest(true);
  const agora = [ativa, anterior, passagem];
  if (modo === 'um') { janela(0, 0, w, h, ...agora); etiquetar([[skins[ativa].nome, 0, 0]]) }
  else if (modo === 'dois') {
    const m = Math.floor(w / 2) - 1;
    janela(0, 0, m, h, 0); janela(m + 2, 0, w - m - 2, h, ...agora);
    etiquetar([['Atual', 0, 0], [skins[ativa].nome, m + 2, 0]]);
  } else {
    const c = Math.floor((w - 4) / 3), l = Math.floor((h - 2) / 2), et = [];
    skins.forEach((p, i) => { const x = i % 3 * (c + 2), y = i < 3 ? 0 : l + 2; janela(x, h - y - l, c, l, i); et.push([p.nome, x, y]) });
    etiquetar(et);
  }
}
function cartoes() { // miniaturas tiradas do próprio modelo
  const p0 = camera.position.clone(), q0 = camera.quaternion.clone(), a0 = dobradicas.map(d => d[0].rotation[eixo]);
  dobradicas.forEach(d => { d[0].rotation[eixo] = 0 });
  camera.position.set(4.3, 1.3, 3.8); camera.lookAt(0, .62, 0);
  renderer.setScissorTest(true);
  const r = renderer.getPixelRatio();
  $$('#cartoes canvas').forEach((c, i) => {
    janela(0, 0, 320, 160, i);
    c.getContext('2d').drawImage(renderer.domElement, 0, renderer.domElement.height - 160 * r, 320 * r, 160 * r, 0, 0, c.width, c.height);
  });
  camera.position.copy(p0); camera.quaternion.copy(q0); dobradicas.forEach((d, i) => { d[0].rotation[eixo] = a0[i] });
}
let antes = performance.now();
function passo(agora) {
  const dt = Math.min(.12, (agora - antes) / 1000); antes = agora;
  passagem = Math.min(1, passagem + dt / .45);
  if (voo) {
    voo.q = Math.min(1, voo.q + dt / .8);
    const e = 1 - (1 - voo.q) ** 3;
    // roda à volta do carro em vez de o atravessar
    const a = new THREE.Spherical().setFromVector3(voo.p0.clone().sub(voo.t0)), b = new THREE.Spherical().setFromVector3(voo.p.clone().sub(voo.t));
    let d = b.theta - a.theta; d -= Math.round(d / (2 * Math.PI)) * 2 * Math.PI;
    orbita.target.lerpVectors(voo.t0, voo.t, e);
    camera.position.setFromSpherical(new THREE.Spherical(a.radius + (b.radius - a.radius) * e, a.phi + (b.phi - a.phi) * e, a.theta + d * e)).add(orbita.target);
    if (voo.q === 1) voo = null;
  }
  orbita.update(dt);
  if (Math.abs((portas ? 1 : 0) - abertura) > .001) renderer.shadowMap.needsUpdate = true;
  abertura += ((portas ? 1 : 0) - abertura) * (1 - Math.exp(-dt * 6));
  dobradicas.forEach(([o, s]) => { o.rotation[eixo] = lado(s) * abertura * 1.1 });
  desenhar();
}

// ---------- controlos
const marcar = (id, v) => $$(`#${id} button`).forEach(b => b.setAttribute('aria-pressed', b.value === v));
function painel() {
  const p = skins[ativa], d = desenhos[ativa];
  $$('#cartoes button').forEach((b, i) => b.setAttribute('aria-pressed', i === ativa));
  $('#ficha').innerHTML = `<b>${p.nome}</b>${p.nota}.${d ? `<br>Textura: ${d[0].image.width} × ${d[0].image.height}` : ''}`;
  $('#folha').hidden = !d;
  if (d) $('#folha').src = p.id + '.png';
}
$('#cartoes').innerHTML = skins.map(p => `<button><canvas width="480" height="240"></canvas><b>${p.nome}</b><span>${p.nota}</span></button>`).join('');
$$('#cartoes button').forEach((b, i) => b.onclick = () => { if (i === ativa) return; anterior = ativa; passagem = 0; ativa = i; painel() });
$$('#modo button').forEach(b => b.onclick = () => { modo = b.value; marcar('modo', modo) });
$$('#luz button').forEach(b => b.onclick = () => { luz(b.value === 'noite'); marcar('luz', b.value) });
$$('[data-vista]').forEach(b => b.onclick = () => ir(b.dataset.vista));
$('#portas').onclick = () => abrir(!portas);
$('#rodar').onclick = e => { orbita.autoRotate = !orbita.autoRotate; e.target.textContent = orbita.autoRotate ? 'Parar' : 'Rodar sozinho' };
renderer.domElement.addEventListener('pointerdown', () => { voo = null });
renderer.domElement.addEventListener('wheel', () => { voo = null }, { passive: true });
W = cena.clientWidth; H = cena.clientHeight - 56; renderer.setSize(W, H);
if (skins.length < 3) $$('#modo, #cartoes').forEach(e => e.dataset.poucas = '');
marcar('modo', modo); marcar('luz', 'dia'); luz(false); painel();
renderer.setAnimationLoop(passo);
window.pronto = true; window.aviso?.('');
window.medir = () => { const g = renderer.getContext(), p = new Uint8Array(4), t = performance.now(); for (let i = 0; i < 40; i++) desenhar(); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, p); return { ms: (performance.now() - t) / 40, triangulos: renderer.info.render.triangles, chamadas: renderer.info.render.calls } };
// Folha de contacto para rever: contacto(1) mostra as seis vistas de uma skin; contacto(1, ['capo']) só uma, em grande; contacto() fecha
window.contacto = (i, vistas = ['esquerda', 'direita', 'capo', 'tejadilho', 'frente', 'tras']) => {
  document.querySelector('#contacto')?.remove();
  if (i === undefined) return;
  const n = vistas.length, col = n > 4 ? 3 : n > 1 ? 2 : 1, lin = Math.ceil(n / col), w = Math.floor(innerWidth / col), h = Math.floor(innerHeight / lin);
  const c = document.createElement('canvas'); c.id = 'contacto'; c.width = w * col; c.height = h * lin; c.style.cssText = 'position:fixed;inset:0;z-index:9;width:100vw;height:100vh';
  const g = c.getContext('2d'), p0 = camera.position.clone(), q0 = camera.quaternion.clone(), r = renderer.getPixelRatio();
  renderer.setSize(w, h); renderer.setScissorTest(false);
  vistas.forEach((v, k) => {
    const [p, t] = Array.isArray(v) ? v : VISTAS[v];
    camera.position.set(...p); camera.lookAt(...t);
    janela(0, 0, w, h, i);
    g.drawImage(renderer.domElement, 0, 0, w * r, h * r, k % col * w, Math.floor(k / col) * h, w, h);
  });
  camera.position.copy(p0); camera.quaternion.copy(q0); W = 0;
  document.body.append(c);
};
