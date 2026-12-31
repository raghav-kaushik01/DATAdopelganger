/* =====================================================================
   DATAdopelganger — Screen 2: The Synthetic Bazaar
   Features ported EXACTLY from the reference (01a2c5b3…arena.site):
   • Big book in the center — tilted cover, gold spine, cream flaps,
     curved arc-curl page turning, warm book light, amber glow, bob,
     faces the camera. Click it to turn the pages.
   • Stores launch SIDEWAYS — 4 stage stalls on a ring around the book.
   • Synthetic population option — grey glittery ghost crowd
     (fresnel + vertical scan shimmer shader) with Real / Twins /
     Synthetic modes.
   • Sky shader, day/dusk/night palettes, lanterns, flags, dust,
     purchase floaters, OrbitControls auto-orbit, camera tweens.
   Results stay gated behind the Show Results pill (brain numbers).
   ===================================================================== */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

/* ------------------------------------------------------------------ *
 *  Small helpers (ported from the reference bundle)
 * ------------------------------------------------------------------ */
const SRGB = THREE.SRGBColorSpace;

// mulberry32 — seeded random
function ua(seed) {
  let t = seed >>> 0;
  return () => {
    t |= 0; t = (t + 1831565813) | 0;
    let n = Math.imul(t ^ (t >>> 15), 1 | t);
    n = (n + Math.imul(n ^ (n >>> 7), 61 | n)) ^ n;
    return ((n ^ (n >>> 14)) >>> 0) / 4294967296;
  };
}
const pick = (arr, rnd) => arr[Math.floor(rnd() * arr.length) % arr.length];

// canvas factory
function Zi(w, h) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return { c, ctx: c.getContext('2d') };
}
// canvas texture factory (sRGB)
function Ls(canvas) {
  const t = new THREE.CanvasTexture(canvas);
  t.colorSpace = SRGB;
  t.anisotropy = 8;
  return t;
}
// paper texture wrapper (mirrored for right-hand pages)
function rp(draw, flip) {
  const t = Ls(draw());
  if (flip) { t.repeat.set(-1, 1); t.offset.set(1, 0); }
  t.generateMipmaps = true;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  return t;
}
const hexA = (s, a) => {
  const n = parseInt(s.slice(1), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
};
// word wrap
function wrap(ctx, text, maxW) {
  const words = text.split(' '), out = [];
  let cur = '';
  for (const w of words) {
    const trial = cur ? cur + ' ' + w : w;
    if (ctx.measureText(trial).width > maxW && cur) { out.push(cur); cur = w; }
    else cur = trial;
  }
  if (cur) out.push(cur);
  return out;
}

/* ------------------------------------------------------------------ *
 *  Palette — day / dusk / night keyframes (exact from reference)
 * ------------------------------------------------------------------ */
const Zx = [
  { skyTop: '#6a78c9', skyMid: '#e7a6c4', skyHorizon: '#ffdcb8', fog: '#f0c7c4', fogDensity: .0105, sunColor: '#ffd0b0', sunIntensity: 1.5, sunAzimuth: -2.2, sunElevation: .42, hemiSky: '#ffe3ec', hemiGround: '#9d8fb8', hemiIntensity: .75, rimColor: '#a9b8ff', rimIntensity: .6, windowGlow: .15, lanternGlow: .45, exposure: .92, stars: 0, ground: '#f1dfd4' },
  { skyTop: '#3b3f93', skyMid: '#e8886a', skyHorizon: '#ffc572', fog: '#d99a86', fogDensity: .011, sunColor: '#ffb067', sunIntensity: 2, sunAzimuth: .9, sunElevation: .36, hemiSky: '#ffd9b8', hemiGround: '#7a5a9a', hemiIntensity: .7, rimColor: '#8aa2ff', rimIntensity: .55, windowGlow: .65, lanternGlow: .9, exposure: .92, stars: .08, ground: '#e4c4a8' },
  { skyTop: '#060922', skyMid: '#1d1a4a', skyHorizon: '#4a3a80', fog: '#1b1640', fogDensity: .016, sunColor: '#9db4ff', sunIntensity: .8, sunAzimuth: 2.4, sunElevation: .9, hemiSky: '#5f6fd0', hemiGround: '#241a4a', hemiIntensity: .55, rimColor: '#7e6bff', rimIntensity: .7, windowGlow: 1.6, lanternGlow: 2, exposure: 1.05, stars: 1, ground: '#8f86b0' },
];
const aM = ['skyTop', 'skyMid', 'skyHorizon', 'fog', 'sunColor', 'hemiSky', 'hemiGround', 'rimColor', 'ground'];
const sM = ['fogDensity', 'sunIntensity', 'sunAzimuth', 'sunElevation', 'hemiIntensity', 'rimIntensity', 'windowGlow', 'lanternGlow', 'exposure', 'stars'];
const Kx = new THREE.Color(), Qx = new THREE.Color();
function makePalette() {
  const p = {};
  for (const k of aM) p[k] = new THREE.Color();
  for (const k of sM) p[k] = 0;
  return p;
}
function mixPalette(tod, pal) {
  const n = Math.min(Math.max(tod, 0), 1.999999);
  const a = Math.floor(n), o = n - a, c = o * o * (3 - 2 * o);
  const u = Zx[a], f = Zx[a + 1];
  for (const k of aM) { Kx.set(u[k]); Qx.set(f[k]); pal[k].copy(Kx).lerp(Qx, c); }
  for (const k of sM) pal[k] = u[k] + (f[k] - u[k]) * c;
}

/* ------------------------------------------------------------------ *
 *  Sky dome — shader gradient + sun glow + stars (exact port)
 * ------------------------------------------------------------------ */
function makeSky(pal) {
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: {
      uTop: { value: new THREE.Color(pal.skyTop) },
      uMid: { value: new THREE.Color(pal.skyMid) },
      uHor: { value: new THREE.Color(pal.skyHorizon) },
      uSunColor: { value: new THREE.Color(pal.sunColor) },
      uSunDir: { value: new THREE.Vector3(0, .4, -1) },
      uStars: { value: 0 },
      uTime: { value: 0 },
    },
    vertexShader: `
      varying vec3 vDir;
      void main(){ vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
    `,
    fragmentShader: `
      uniform vec3 uTop; uniform vec3 uMid; uniform vec3 uHor; uniform vec3 uSunColor;
      uniform vec3 uSunDir; uniform float uStars; uniform float uTime;
      varying vec3 vDir;
      float hash(vec3 p){ p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
      void main(){
        vec3 d = normalize(vDir);
        float h = d.y;
        vec3 col = mix(uHor, uMid, smoothstep(0.0, 0.3, h));
        col = mix(col, uTop, smoothstep(0.22, 0.9, h));
        col = mix(col, uHor * 0.55, smoothstep(0.0, -0.25, h));
        float sd = max(dot(d, normalize(uSunDir)), 0.0);
        col += uSunColor * (pow(sd, 700.0) * 2.6 + pow(sd, 18.0) * 0.38 + pow(sd, 3.0) * 0.14);
        float st = hash(floor(d * 170.0)) * step(.997, hash(floor(d * 311.0)));
        col += st * uStars;
        gl_FragColor = vec4(col, 1.0);
      }
    `,
  });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(300, 48, 32), mat);
  dome.frustumCulled = false;
  return { dome, mat };
}

/* ------------------------------------------------------------------ *
 *  Ground, inlay rings, lanterns, flags, dust
 * ------------------------------------------------------------------ */
class World {
  constructor(scene, palette) {
    this.group = new THREE.Group();
    scene.add(this.group);
    this.palette = palette;
    this.lanterns = [];
    this.bulbMats = [];
    this.dust = null;
    this.dustVel = null;
    this.flagMats = [];
    this.build();
  }
  build() {
    // ground
    const gMat = new THREE.MeshStandardMaterial({ color: new THREE.Color(this.palette.ground), roughness: .95, metalness: 0 });
    const ground = new THREE.Mesh(new THREE.CircleGeometry(34, 72), gMat);
    ground.rotation.x = -Math.PI / 2;
    ground.receiveShadow = true;
    this.groundMat = gMat;
    this.group.add(ground);

    // inlay rings (concentric, subtle)
    const inlayMat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: .08, side: THREE.DoubleSide, depthWrite: false });
    this.inlayMat = inlayMat;
    for (const r of [6.2, 10.5, 15.2]) {
      const ring = new THREE.Mesh(new THREE.RingGeometry(r, r + .07, 96), inlayMat);
      ring.rotation.x = -Math.PI / 2;
      ring.position.y = .015;
      this.group.add(ring);
    }
    // glow disc under the book
    const disc = new THREE.Mesh(
      new THREE.CircleGeometry(2.8, 48),
      new THREE.MeshBasicMaterial({ color: 0xffd27a, transparent: true, opacity: .12, blending: THREE.AdditiveBlending, depthWrite: false })
    );
    disc.rotation.x = -Math.PI / 2;
    disc.position.y = .02;
    this.disc = disc;
    this.group.add(disc);

    // lanterns on poles around the ring
    const poleMat = new THREE.MeshStandardMaterial({ color: 0x3a2a1e, roughness: .8, metalness: .2 });
    const bulbBase = new THREE.MeshStandardMaterial({ color: 0xffcf8a, emissive: new THREE.Color(0xff9d3d), emissiveIntensity: 2.4, roughness: .5 });
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2 + .25;
      const r = 13.5;
      const g = new THREE.Group();
      g.position.set(Math.sin(a) * r, 0, Math.cos(a) * r);
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(.05, .06, 2.4, 8), poleMat);
      pole.position.y = 1.2; pole.castShadow = true;
      const bulbMat = bulbBase.clone();
      const bulb = new THREE.Mesh(new THREE.SphereGeometry(.13, 12, 10), bulbMat);
      bulb.position.y = 2.45;
      g.add(pole, bulb);
      this.group.add(g);
      this.lanterns.push({ g, bulb, mat: bulbMat, phase: i * 1.3 });
      this.bulbMats.push(bulbMat);
      if (i % 2 === 0) {
        const light = new THREE.PointLight(0xffb86b, 6, 10, 1.7);
        light.position.set(Math.sin(a) * r, 2.4, Math.cos(a) * r);
        this.group.add(light);
      }
    }

    // flags / pennants on poles
    const flagColors = ['#2dd4bf', '#fb923c', '#a3e635', '#a78bfa', '#f472b6', '#fbbf24'];
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2 + .6;
      const r = 17.5;
      const g = new THREE.Group();
      g.position.set(Math.sin(a) * r, 0, Math.cos(a) * r);
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(.04, .05, 3.2, 6), poleMat);
      pole.position.y = 1.6; pole.castShadow = true;
      const mat = new THREE.MeshStandardMaterial({ color: new THREE.Color(flagColors[i % 6]), roughness: .8, side: THREE.DoubleSide, emissive: new THREE.Color(flagColors[i % 6]), emissiveIntensity: .15 });
      const pennant = new THREE.Mesh(new THREE.PlaneGeometry(.9, .5), mat);
      pennant.position.set(.45, 2.9, 0);
      g.add(pole, pennant);
      this.group.add(g);
      this.flagMats.push({ mat, phase: i * .7 });
    }

    // drifting dust
    const N = 300;
    const pos = new Float32Array(N * 3);
    const vel = new Float32Array(N * 3);
    const rnd = ua(2024);
    for (let i = 0; i < N; i++) {
      const a = rnd() * Math.PI * 2, r = 3 + rnd() * 22;
      pos[i * 3] = Math.sin(a) * r;
      pos[i * 3 + 1] = .2 + rnd() * 8;
      pos[i * 3 + 2] = Math.cos(a) * r;
      vel[i * 3] = (rnd() - .5) * .15;
      vel[i * 3 + 1] = .15 + rnd() * .35;
      vel[i * 3 + 2] = (rnd() - .5) * .15;
    }
    const dg = new THREE.BufferGeometry();
    dg.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const dustTex = (() => {
      const { c, ctx } = Zi(64, 64);
      const grd = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
      grd.addColorStop(0, 'rgba(255,244,224,0.9)');
      grd.addColorStop(1, 'rgba(255,244,224,0)');
      ctx.fillStyle = grd;
      ctx.fillRect(0, 0, 64, 64);
      return Ls(c);
    })();
    this.dust = new THREE.Points(dg, new THREE.PointsMaterial({
      size: .18, map: dustTex, transparent: true, opacity: .5,
      depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true,
    }));
    this.dustVel = vel;
    this.group.add(this.dust);

    // ---- snow (falls at night — a quiet New Year's touch) ----
    const SN = 380;
    const spos = new Float32Array(SN * 3);
    const svel = new Float32Array(SN * 3);
    const srnd = ua(2025);
    for (let i = 0; i < SN; i++) {
      const a = srnd() * Math.PI * 2, r = srnd() * 24;
      spos[i * 3] = Math.sin(a) * r;
      spos[i * 3 + 1] = srnd() * 16;
      spos[i * 3 + 2] = Math.cos(a) * r;
      svel[i * 3] = (srnd() - .5) * .25;
      svel[i * 3 + 1] = -(.6 + srnd() * .9); // drift down
      svel[i * 3 + 2] = (srnd() - .5) * .25;
    }
    const snowTex = (() => {
      const { c, ctx } = Zi(64, 64);
      const g = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
      g.addColorStop(0, 'rgba(255,255,255,1)');
      g.addColorStop(.45, 'rgba(235,242,255,.7)');
      g.addColorStop(1, 'rgba(235,242,255,0)');
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, 64, 64);
      return Ls(c);
    })();
    this.snow = new THREE.Points(
      new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(spos, 3)),
      new THREE.PointsMaterial({
        size: .22, map: snowTex, color: 0xffffff, transparent: true, opacity: 0,
        depthWrite: false, sizeAttenuation: true,
      })
    );
    this.snowVel = svel;
    this.group.add(this.snow);
  }
  applyPalette(pal) {
    this.groundMat.color.copy(pal.ground);
    this.disc.material.opacity = .1 + pal.lanternGlow * .05;
  }
  update(t, dt, pal) {
    // lantern flicker scaled by night amount
    const night = Math.min(1, Math.max(0, (pal.exposure - .92) * 3)); // 0 day → 1 night
    for (const l of this.lanterns) {
      const tt = .5 + .5 * Math.sin(t * 1.6 + l.phase);
      l.mat.emissiveIntensity = (2.4 + pal.lanternGlow * 2) * (.8 + .2 * tt);
      l.bulb.position.y = 2.45 + Math.sin(t * 1.5 + l.phase) * .02;
    }
    for (const f of this.flagMats) {
      f.mat.emissiveIntensity = .12 + .08 * (.5 + .5 * Math.sin(t * 1.2 + f.phase));
    }
    // dust drift
    const pos = this.dust.geometry.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      let x = pos.getX(i) + this.dustVel[i * 3] * dt;
      let y = pos.getY(i) + this.dustVel[i * 3 + 1] * dt;
      let z = pos.getZ(i) + this.dustVel[i * 3 + 2] * dt;
      if (y > 9) {
        const a = Math.random() * Math.PI * 2, r = 3 + Math.random() * 22;
        x = Math.sin(a) * r; y = .2; z = Math.cos(a) * r;
      }
      pos.setXYZ(i, x, y, z);
    }
    pos.needsUpdate = true;
    this.disc.material.opacity = (.1 + pal.lanternGlow * .06) + Math.sin(t * 1.3) * .02;

    // snow — falls only at night (stars ramp 0 → 1), gentle New Year drift
    const snowAmt = Math.min(1, Math.max(0, (pal.stars - .08) * 1.2));
    this.snow.material.opacity = snowAmt * .9;
    this.snow.visible = snowAmt > .01;
    if (snowAmt > .01) {
      const sp = this.snow.geometry.attributes.position;
      const v = this.snowVel;
      for (let i = 0; i < sp.count; i++) {
        let x = sp.getX(i) + v[i * 3] * dt + Math.sin(t * .4 + i) * .01;
        let y = sp.getY(i) + v[i * 3 + 1] * dt * (.5 + snowAmt);
        let z = sp.getZ(i) + v[i * 3 + 2] * dt;
        if (y < -.5) {
          const a = Math.random() * Math.PI * 2, r = Math.random() * 24;
          x = Math.sin(a) * r; y = 15 + Math.random() * 3; z = Math.cos(a) * r;
        }
        sp.setXYZ(i, x, y, z);
      }
      sp.needsUpdate = true;
    }
  }
}

/* ------------------------------------------------------------------ *
 *  Sections — book content + stall definitions
 * ------------------------------------------------------------------ */
const ME = [
  {
    id: 'overview', kind: 'intro', label: 'Overview', kicker: 'Welcome',
    title: "Meet your customers' doppelgängers",
    tagline: "Test products, prices and strategies on a crowd that doesn't exist.",
    body: "Data Doppelgänger learns the statistics, relationships and behaviour of a real dataset, then generates a synthetic population that mimics it — so every experiment runs on artificial people and no real customer data is ever touched.",
    modules: [], folder: '', accent: '#fbbf24', stall: -1,
    facts: [{ k: 'Stages', v: '4' }, { k: 'Tests', v: '68' }, { k: 'Real PII', v: '0' }],
  },
  {
    id: 'stage-1', kind: 'stage', label: 'Stage 1', kicker: 'Stage 01', title: 'Data Intelligence Engine',
    tagline: 'First, understand the real market.',
    body: 'Stage 1 ingests a real CSV and learns everything about it — column types, data quality, statistics, distributions and the relationships between fields — then summarises it in plain language.',
    modules: [
      { name: 'Ingestion', file: 'engine/ingestion.py', desc: 'Loads the CSV; reports shape, columns and dtypes' },
      { name: 'Classification', file: 'engine/classification.py', desc: 'Identifier, numeric, categorical or boolean' },
      { name: 'Data quality', file: 'engine/quality.py', desc: 'Missing values, duplicates, outliers' },
      { name: 'Statistics', file: 'engine/statistics.py', desc: 'Mean, median, std, quartiles per column' },
      { name: 'Distributions', file: 'engine/distributions.py', desc: 'Fitted distribution types and parameters' },
      { name: 'Relationships', file: 'engine/relationships.py', desc: 'Correlations and dependencies' },
      { name: 'Insights', file: 'engine/insights.py', desc: 'Human-readable dataset summary' },
    ],
    command: 'cd stage-1\npython main.py', folder: 'stage-1', accent: '#2dd4bf', stall: 0,
    facts: [{ k: 'Modules', v: '7' }, { k: 'Input', v: 'students.csv' }, { k: 'Output', v: 'Insights' }],
  },
  {
    id: 'stage-2', kind: 'stage', label: 'Stage 2', kicker: 'Stage 02', title: 'Synthetic Population Engine',
    tagline: 'Then, grow a crowd of artificial people.',
    body: 'Using what Stage 1 learned, a Gaussian-copula approach reproduces the real population\'s distributions and dependencies, and can even generate specific subgroups on demand — like "age 20–30 AND city = Delhi".',
    modules: [
      { name: 'Schema', file: 'population/schema.py', desc: 'Column types and generation rules' },
      { name: 'Learner', file: 'population/learner.py', desc: 'Learns distributions + parameters' },
      { name: 'Dependencies', file: 'population/dependencies.py', desc: 'Gaussian-copula relationship learning' },
      { name: 'Generator', file: 'population/generator.py', desc: 'Creates the artificial records' },
      { name: 'Conditional', file: 'population/conditional.py', desc: 'Generates targeted sub-populations' },
      { name: 'Exporter', file: 'population/exporter.py', desc: 'Writes CSV or Parquet' },
    ],
    command: 'cd stage-2\npython scripts/run_pipeline.py', folder: 'stage-2', accent: '#fb923c', stall: 1,
    facts: [{ k: 'Records', v: '20,000' }, { k: 'Columns', v: '21' }, { k: 'Tests', v: '41' }],
  },
  {
    id: 'stage-3', kind: 'stage', label: 'Stage 3', kicker: 'Stage 03', title: 'Evaluation & Trust Engine',
    tagline: 'Weigh it — can we trust the twins?',
    body: 'The quality gate. Synthetic data is compared with the real data across fidelity, distributions, correlations, ML utility, privacy and fairness, and rolled into a single weighted trust score and report.',
    modules: [
      { name: 'Fidelity', file: 'evaluation/statistical_fidelity.py', desc: 'Mean / median / std / min / max per column' },
      { name: 'Distributions', file: 'evaluation/distribution_comparison.py', desc: 'KS statistic and TVD similarity' },
      { name: 'Correlations', file: 'evaluation/correlation_analysis.py', desc: 'Pearson similarity between column pairs' },
      { name: 'ML utility', file: 'evaluation/ml_utility.py', desc: 'Models on real vs synthetic data' },
      { name: 'Privacy risk', file: 'evaluation/privacy_risk.py', desc: 'Nearest-neighbour + duplicate detection' },
      { name: 'Fairness', file: 'evaluation/fairness.py', desc: 'Representation and outcome rates' },
      { name: 'Trust score', file: 'evaluation/trust_score.py', desc: 'Weighted overall trust score' },
      { name: 'Trust report', file: 'evaluation/trust_report.py', desc: 'Full human-readable report' },
    ],
    command: 'cd stage-3\npython test_stage3.py', folder: 'stage-3', accent: '#a3e635', stall: 2,
    facts: [{ k: 'Checks', v: '8' }, { k: 'Output', v: 'Trust score' }, { k: 'Report', v: 'trust_report.txt' }],
  },
  {
    id: 'stage-4', kind: 'stage', label: 'Stage 4', kicker: 'Stage 04', title: 'Business Simulation',
    tagline: 'Finally, open the shop and run the experiment.',
    body: 'Run segmentation, pricing and promotion tests, churn prediction with retention strategies, and Monte-Carlo what-if scenarios on the trusted synthetic population — summarised in one BI dashboard.',
    modules: [
      { name: 'Segmentation', file: 'business/segmentation.py', desc: 'K-Means / hierarchical / DBSCAN + labels' },
      { name: 'Pricing', file: 'business/pricing.py', desc: 'Price changes, discounts, loyalty, subscriptions' },
      { name: 'Churn', file: 'business/churn.py', desc: 'Prediction + retention strategies' },
      { name: 'Scenarios', file: 'business/scenarios.py', desc: 'Monte-Carlo what-ifs with uncertainty ranges' },
      { name: 'Dashboard', file: 'business/dashboard.py', desc: 'Revenue, churn, retention, scenarios' },
    ],
    command: 'cd stage-4\npython scripts/run_stage4.py', folder: 'stage-4', accent: '#a78bfa', stall: 3,
    facts: [{ k: 'Modules', v: '5' }, { k: 'Tests', v: '27' }, { k: 'Output', v: 'dashboard.json' }],
  },
  {
    id: 'run', kind: 'outro', label: 'Run it', kicker: 'Open the gates', title: 'Bring the bazaar to your machine',
    tagline: 'Python 3.10+, CPU only, any OS.',
    body: 'Clone the repository, create a virtual environment, install one requirements file for all four stages, and run any stage on its own — each is fully decoupled.',
    modules: [
      { name: 'Stage 1 → 2', file: 'generation pipeline', desc: 'Learn the data, then generate the crowd' },
      { name: 'Stage 3', file: 'quality gate', desc: 'Decide whether the twins are trustworthy' },
      { name: 'Stage 4', file: 'consumer', desc: 'Run business experiments on trusted data' },
    ],
    command: 'python -m venv venv\npip install -r requirements/requirements.txt\npython -m pytest stage-2/tests -v', folder: '', accent: '#f472b6', stall: -1,
    facts: [{ k: 'Python', v: '3.10+' }, { k: 'GPU', v: 'None' }, { k: 'License', v: 'As-is' }],
  },
];

// stall accents (sideways stores on the ring)
const STALL_DEFS = [
  { accent: '#2dd4bf', accent2: '#0f766e', kicker: 'Stage 01', title: 'Data Intelligence' },
  { accent: '#fb923c', accent2: '#c2410c', kicker: 'Stage 02', title: 'Synthetic Population' },
  { accent: '#a3e635', accent2: '#4d7c0f', kicker: 'Stage 03', title: 'Evaluation & Trust' },
  { accent: '#a78bfa', accent2: '#6d28d9', kicker: 'Stage 04', title: 'Business Simulation' },
];

/* ------------------------------------------------------------------ *
 *  Canvas texture helpers — signs, band, glow, floaters, paper pages
 * ------------------------------------------------------------------ */
const F_SERIF = '"Fraunces", Georgia, "Times New Roman", serif';
const F_MONO = '"JetBrains Mono", ui-monospace, Menlo, monospace';
const F_INTER = 'Inter, system-ui, "Segoe UI", sans-serif';
const INK = '#2b2140', MUTE = '#6d6280';

// ---- book page helpers (exact port of the reference) ----
const PAGE_W = 768, PAGE_H = 1024;

// paper background (Cm)
function paperBg(ctx, side) {
  const rnd = ua(1234);
  const g = ctx.createLinearGradient(0, 0, 0, PAGE_H);
  g.addColorStop(0, '#f8eedb'); g.addColorStop(1, '#efdfc3');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, PAGE_W, PAGE_H);
  for (let i = 0; i < 1400; i++) {
    ctx.strokeStyle = `rgba(120,90,60,${rnd() * .05})`;
    ctx.lineWidth = 1;
    const x = rnd() * PAGE_W, y = rnd() * PAGE_H;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + (rnd() - .5) * 24, y + (rnd() - .5) * 24);
    ctx.stroke();
  }
  const f = side === 'left' ? PAGE_W : 0;
  const d = ctx.createLinearGradient(f, 0, side === 'left' ? PAGE_W - 150 : 150, 0);
  d.addColorStop(0, 'rgba(70,40,30,0.34)');
  d.addColorStop(.35, 'rgba(70,40,30,0.10)');
  d.addColorStop(1, 'rgba(70,40,30,0)');
  ctx.fillStyle = d;
  ctx.fillRect(0, 0, PAGE_W, PAGE_H);
  const p = ctx.createLinearGradient(side === 'left' ? 0 : PAGE_W, 0, side === 'left' ? 40 : PAGE_W - 40, 0);
  p.addColorStop(0, 'rgba(120,80,40,0.16)');
  p.addColorStop(1, 'rgba(120,80,40,0)');
  ctx.fillStyle = p;
  ctx.fillRect(0, 0, PAGE_W, PAGE_H);
}
// page footer (Ns)
function pageFooter(ctx, n, side) {
  ctx.fillStyle = MUTE;
  ctx.font = `500 22px ${F_MONO}`;
  ctx.textAlign = 'center';
  ctx.fillText(`— ${String(n).padStart(2, '0')} —`, side === 'left' ? PAGE_W / 2 + 12 : PAGE_W / 2 - 12, PAGE_H - 52);
}
// round-rect helper (fr)
function rrect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
}
// alpha hex (Ds)
const alphaHex = (s, a) => {
  const n = parseInt(s.slice(1), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
};

// ---- PLATE illustration helpers ----
// plate header (zo): kicker + accent rule + subtitle
function plateHeader(ctx, sec, kicker, sub) {
  ctx.textAlign = 'left';
  ctx.fillStyle = MUTE;
  ctx.font = `500 22px ${F_MONO}`;
  ctx.fillText(kicker, 100, 110);
  ctx.fillStyle = sec.accent;
  ctx.fillRect(100, 128, 48, 6);
  ctx.fillStyle = INK;
  ctx.font = `italic 400 30px ${F_SERIF}`;
  ctx.fillText(sub, 100, 184);
}
// figure: solid or ghost shopper silhouette (Vx)
function plateFigure(ctx, x, y, scale, kind, color) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(scale, scale);
  const body = () => {
    ctx.beginPath();
    ctx.arc(0, -118, 26, 0, Math.PI * 2);
    ctx.moveTo(-40, 0);
    ctx.quadraticCurveTo(-46, -70, -22, -84);
    ctx.lineTo(22, -84);
    ctx.quadraticCurveTo(46, -70, 40, 0);
    ctx.closePath();
  };
  if (kind === 'solid') {
    ctx.fillStyle = color;
    body();
    ctx.fill();
  } else {
    ctx.setLineDash([7, 6]);
    ctx.strokeStyle = color;
    ctx.lineWidth = 4;
    ctx.fillStyle = alphaHex(color, .14);
    body();
    ctx.fill();
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.strokeStyle = alphaHex(color, .5);
    ctx.lineWidth = 2;
    for (let i = 0; i < 6; i++) {
      ctx.beginPath();
      ctx.moveTo(-34, -i * 20 + 2);
      ctx.lineTo(34, -i * 20 + 2);
      ctx.stroke();
    }
  }
  ctx.restore();
}

// PLATE 0 · THE IDEA — overview (P3)
function plateIdea(ctx, sec) {
  plateHeader(ctx, sec, 'PLATE 0 · THE IDEA', 'Every shopper has a twin.');
  plateFigure(ctx, 250, 470, 1.9, 'solid', INK);
  plateFigure(ctx, 520, 470, 1.9, 'ghost', '#14b8a6');
  ctx.fillStyle = MUTE;
  ctx.font = `500 20px ${F_MONO}`;
  ctx.textAlign = 'center';
  ctx.fillText('REAL', 250, 512);
  ctx.fillStyle = '#0f9d8f';
  ctx.fillText('SYNTHETIC', 520, 512);
  ctx.strokeStyle = sec.accent;
  ctx.lineWidth = 4;
  ctx.setLineDash([2, 10]);
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(318, 330);
  ctx.bezierCurveTo(360, 280, 420, 280, 462, 330);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = sec.accent;
  ctx.beginPath();
  ctx.moveTo(470, 336); ctx.lineTo(448, 336); ctx.lineTo(462, 314);
  ctx.closePath();
  ctx.fill();
  ctx.fillStyle = INK;
  ctx.font = `italic 400 24px ${F_SERIF}`;
  ctx.fillText('learn · generate', 390, 262);
  const steps = [
    { t: 'S1', d: 'Understand', c: ME[1].accent },
    { t: 'S2', d: 'Generate', c: ME[2].accent },
    { t: 'S3', d: 'Trust', c: ME[3].accent },
    { t: 'S4', d: 'Simulate', c: ME[4].accent },
  ];
  const sx = 650, sy = 150, sw = 120;
  ctx.strokeStyle = 'rgba(43,33,64,0.3)';
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(sw, sy); ctx.lineTo(sw + sw * 3, sy);
  ctx.stroke();
  steps.forEach((u, i) => {
    const d = sw + sw * i;
    ctx.fillStyle = u.c;
    ctx.beginPath();
    ctx.arc(d, sy, 38, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#f8eedb';
    ctx.lineWidth = 5;
    ctx.stroke();
    ctx.fillStyle = '#1d1530';
    ctx.font = `700 26px ${F_SERIF}`;
    ctx.textAlign = 'center';
    ctx.fillText(u.t, d, sy + 9);
    ctx.fillStyle = INK;
    ctx.font = `500 21px ${F_INTER}`;
    ctx.fillText(u.d, d, sy + 74);
  });
  ctx.fillStyle = MUTE;
  ctx.font = `italic 400 26px ${F_SERIF}`;
  ctx.textAlign = 'center';
  ctx.fillText('Four decoupled stages.', 384, 820);
  ctx.fillText('Zero real customers harmed.', 384, 858);
  pageFooter(ctx, 2, 'right');
}

// PLATE I · THE LEDGER — stage 1 (O3)
function plateLedger(ctx, sec) {
  plateHeader(ctx, sec, 'PLATE I · THE LEDGER', 'What does the data look like?');
  const rnd = ua(21);
  const a = 100, o = 640, c = 560, u = 340;
  ctx.strokeStyle = 'rgba(43,33,64,0.35)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(a, o); ctx.lineTo(a + c, o);
  ctx.moveTo(a, o); ctx.lineTo(a, o - u);
  ctx.stroke();
  const f = 14, d = [];
  for (let b = 0; b < f; b++) {
    const E = (b - 5.5) / 3.2;
    d.push(Math.exp(-E * E * .5) * (.85 + rnd() * .25));
  }
  const p = c / f;
  d.forEach((b, E) => {
    ctx.fillStyle = alphaHex(sec.accent, .8);
    rrect(ctx, a + E * p + 4, o - b * u * .92, p - 8, b * u * .92, [6, 6, 0, 0]);
    ctx.fill();
  });
  ctx.strokeStyle = INK;
  ctx.lineWidth = 3.5;
  ctx.beginPath();
  for (let b = 0; b <= 80; b++) {
    const E = b / 80;
    const M = (E * f - 5.5 - .5) / 3.2;
    const y = Math.exp(-M * M * .5);
    const D = a + E * c;
    const L = o - y * u * .92;
    b === 0 ? ctx.moveTo(D, L) : ctx.lineTo(D, L);
  }
  ctx.stroke();
  ctx.fillStyle = INK;
  ctx.font = `500 20px ${F_MONO}`;
  ctx.textAlign = 'left';
  ctx.fillText('age · fitted: normal(μ=21.4, σ=2.7)', a, o + 40);
  const types = [['identifier', '#94a3b8'], ['numeric', sec.accent], ['categorical', '#fb923c'], ['boolean', '#a78bfa']];
  let v = 100;
  const _ = 740;
  ctx.font = `500 20px ${F_MONO}`;
  types.forEach(([b, E]) => {
    const M = ctx.measureText(b).width + 40;
    ctx.fillStyle = alphaHex(E, .2);
    rrect(ctx, v, _, M, 40, 20);
    ctx.fill();
    ctx.strokeStyle = E;
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.fillStyle = INK;
    ctx.fillText(b, v + 20, _ + 27);
    v += M + 12;
  });
  [['missing', '0.4%'], ['duplicates', '0'], ['outliers', '12']].forEach(([b, E], M) => {
    const y = 100 + M * 190;
    ctx.fillStyle = INK;
    ctx.font = `600 44px ${F_SERIF}`;
    ctx.fillText(E, y, 856);
    ctx.fillStyle = MUTE;
    ctx.font = `500 18px ${F_MONO}`;
    ctx.fillText(b.toUpperCase(), y, 884);
  });
  pageFooter(ctx, 2, 'right');
}

// PLATE II · THE TWINS — stage 2 (z3)
function plateTwins(ctx, sec) {
  plateHeader(ctx, sec, 'PLATE II · THE TWINS', 'Same shape, different people.');
  const rnd = ua(33);
  const a = 100, o = 690, c = 560, u = 460;
  ctx.fillStyle = 'rgba(43,33,64,0.04)';
  rrect(ctx, a - 14, o - u - 10, c + 28, u + 36, 14);
  ctx.fill();
  ctx.strokeStyle = 'rgba(43,33,64,0.3)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(a, o); ctx.lineTo(a + c, o);
  ctx.moveTo(a, o); ctx.lineTo(a, o - u);
  ctx.stroke();
  const f = () => {
    let g = 0;
    for (let v = 0; v < 4; v++) g += rnd();
    return (g - 2) / .58;
  };
  const d = (g, v) => {
    const _ = [];
    for (let x = 0; x < v; x++) {
      const b = f(), E = .72 * b + .69 * f();
      _.push([b, E]);
    }
    return _;
  };
  const p = g => [a + c / 2 + g[0] * 105, o - u / 2 - g[1] * 85];
  ctx.setLineDash([8, 6]);
  ctx.strokeStyle = sec.accent;
  ctx.lineWidth = 3;
  rrect(ctx, a + 330, o - u + 70, 170, 150, 10);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = sec.accent;
  ctx.font = `500 17px ${F_MONO}`;
  ctx.textAlign = 'left';
  ctx.fillText('age 20–30 · Delhi', a + 334, o - u + 58);
  d(1, 150).forEach(g => {
    const [v, _] = p(g);
    ctx.fillStyle = INK;
    ctx.beginPath();
    ctx.arc(v, _, 5, 0, Math.PI * 2);
    ctx.fill();
  });
  d(2, 150).forEach(g => {
    const [v, _] = p(g);
    ctx.strokeStyle = '#0f9d8f';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.arc(v, _, 7, 0, Math.PI * 2);
    ctx.stroke();
  });
  ctx.font = `500 20px ${F_MONO}`;
  ctx.fillStyle = INK;
  ctx.beginPath();
  ctx.arc(110, 760, 6, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillText('real records', 130, 767);
  ctx.strokeStyle = '#0f9d8f';
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.arc(330, 760, 8, 0, Math.PI * 2);
  ctx.stroke();
  ctx.fillStyle = INK;
  ctx.fillText('synthetic twins', 350, 767);
  ctx.fillStyle = MUTE;
  ctx.font = `italic 400 26px ${F_SERIF}`;
  ctx.fillText('Gaussian copula keeps the correlations.', 100, 850);
  ctx.fillText('20,000 records · 21 columns.', 100, 888);
  pageFooter(ctx, 4, 'right');
}

// PLATE III · THE SCALES — stage 3 (I3)
function plateScales(ctx, sec) {
  plateHeader(ctx, sec, 'PLATE III · THE SCALES', 'How far can we trust them?');
  const n = 384, a = 470, o = 200;
  ctx.lineCap = 'round';
  ctx.lineWidth = 34;
  ctx.strokeStyle = 'rgba(43,33,64,0.12)';
  ctx.beginPath();
  ctx.arc(n, a, o, Math.PI, Math.PI * 2);
  ctx.stroke();
  const c = .91;
  const u = ctx.createLinearGradient(n - o, 0, n + o, 0);
  u.addColorStop(0, '#f59e0b');
  u.addColorStop(.5, '#a3e635');
  u.addColorStop(1, '#22c55e');
  ctx.strokeStyle = u;
  ctx.beginPath();
  ctx.arc(n, a, o, Math.PI, Math.PI + Math.PI * c);
  ctx.stroke();
  ctx.fillStyle = INK;
  ctx.textAlign = 'center';
  ctx.font = `700 120px ${F_SERIF}`;
  ctx.fillText('91', n, a - 16);
  ctx.fillStyle = MUTE;
  ctx.font = `500 22px ${F_MONO}`;
  ctx.fillText('TRUST SCORE', n, a + 28);
  [['fidelity', .94], ['distributions', .93], ['correlations', .92], ['ML utility', .89], ['privacy', .96], ['fairness', .88]].forEach(([d, p], g) => {
    const v = 560 + g * 54;
    ctx.textAlign = 'left';
    ctx.fillStyle = INK;
    ctx.font = `500 21px ${F_MONO}`;
    ctx.fillText(d, 100, v + 18);
    ctx.fillStyle = 'rgba(43,33,64,0.10)';
    rrect(ctx, 290, v, 300, 22, 11);
    ctx.fill();
    ctx.fillStyle = sec.accent;
    rrect(ctx, 290, v, 300 * p, 22, 11);
    ctx.fill();
    ctx.fillStyle = INK;
    ctx.textAlign = 'right';
    ctx.fillText(p.toFixed(2), 660, v + 18);
  });
  ctx.textAlign = 'center';
  ctx.fillStyle = MUTE;
  ctx.font = `italic 400 22px ${F_SERIF}`;
  ctx.fillText('illustrative values', 384, 920);
  pageFooter(ctx, 6, 'right');
}

// PLATE IV · THE COUNTER — stage 4 (B3)
function plateCounter(ctx, sec) {
  plateHeader(ctx, sec, 'PLATE IV · THE COUNTER', 'Who buys, who leaves, what if?');
  const rnd = ua(44);
  const a = [[250, 400], [470, 340], [350, 560], [560, 520]];
  const o = () => {
    let p = 0;
    for (let g = 0; g < 4; g++) p += rnd();
    return (p - 2) / .58;
  };
  a.forEach(([p, g], v) => {
    ctx.fillStyle = alphaHex(SEGMENTS[v].color, .8);
    for (let _ = 0; _ < 46; _++) {
      ctx.beginPath();
      ctx.arc(p + o() * 32, g + o() * 30, 6.5, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.fillStyle = INK;
    ctx.font = `600 18px ${F_INTER}`;
    ctx.textAlign = 'center';
    ctx.fillText(SEGMENTS[v].name, p, g - 62);
  });
  const c = 100, u = 880, f = 560, d = 150;
  ctx.fillStyle = alphaHex(sec.accent, .2);
  ctx.beginPath();
  for (let p = 0; p <= 30; p++) {
    const g = p / 30, v = c + g * f, x = u - 30 - g * 80 - Math.sin(g * 6) * 8 - 10 - g * 50;
    p === 0 ? ctx.moveTo(v, x) : ctx.lineTo(v, x);
  }
  for (let p = 30; p >= 0; p--) {
    const g = p / 30, v = c + g * f, _ = u - 30 - g * 80 - Math.sin(g * 6) * 8;
    ctx.lineTo(v, _ + 10 + g * 30);
  }
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = INK;
  ctx.lineWidth = 3.5;
  ctx.beginPath();
  for (let p = 0; p <= 30; p++) {
    const g = p / 30, v = c + g * f, _ = u - 30 - g * 80 - Math.sin(g * 6) * 8;
    p === 0 ? ctx.moveTo(v, _) : ctx.lineTo(v, _);
  }
  ctx.stroke();
  ctx.strokeStyle = 'rgba(43,33,64,0.3)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(c, u + 10); ctx.lineTo(c + f, u + 10);
  ctx.moveTo(c, u + 10); ctx.lineTo(c, u - d);
  ctx.stroke();
  ctx.fillStyle = MUTE;
  ctx.textAlign = 'left';
  ctx.font = `500 18px ${F_MONO}`;
  ctx.fillText('what-if · revenue with uncertainty band', c, u + 44);
  pageFooter(ctx, 8, 'right');
}

// PLATE V · THE GATES — run (F3)
function plateGates(ctx, sec) {
  plateHeader(ctx, sec, 'PLATE V · THE GATES', 'Light the lanterns.');
  const n = 90, a = 250, o = 590, c = 560;
  ctx.fillStyle = '#1d1530';
  rrect(ctx, n, a, o, c, 18);
  ctx.fill();
  ['#ff5f57', '#febc2e', '#28c840'].forEach((f, d) => {
    ctx.fillStyle = f;
    ctx.beginPath();
    ctx.arc(n + 30 + d * 26, a + 30, 8, 0, Math.PI * 2);
    ctx.fill();
  });
  ctx.textAlign = 'left';
  ctx.font = `400 21px ${F_MONO}`;
  const lines = [
    ['$ ', 'python -m venv venv'],
    ['$ ', 'pip install -r \\'],
    ['  ', 'requirements/requirements.txt'],
    ['$ ', 'cd stage-4'],
    ['$ ', 'python scripts/run_stage4.py'],
    ['', ''],
    ['✓ ', 'segmentation ........ ok'],
    ['✓ ', 'pricing ............. ok'],
    ['✓ ', 'churn & retention ... ok'],
    ['✓ ', 'scenarios ........... ok'],
    ['✓ ', 'dashboard.json saved'],
  ];
  lines.forEach(([f, d], p) => {
    const g = a + 90 + p * 38;
    ctx.fillStyle = f.startsWith('✓') ? '#a3e635' : '#f472b6';
    ctx.fillText(f, n + 28, g);
    ctx.fillStyle = f.startsWith('✓') ? '#d9f99d' : '#f5ecff';
    ctx.fillText(d, n + 28 + 34, g);
  });
  ctx.fillStyle = '#f472b6';
  ctx.fillRect(n + 28, a + 90 + 418 - 20, 12, 24);
  ctx.fillStyle = MUTE;
  ctx.textAlign = 'center';
  ctx.font = `italic 400 26px ${F_SERIF}`;
  ctx.fillText('Python 3.10+ · CPU only', 384, 890);
  pageFooter(ctx, 12, 'right');
}

// ---- left-hand page (Gx) ----
function drawLeftPage(s) {
  const { c, ctx } = Zi(PAGE_W, PAGE_H);
  paperBg(ctx, 'left');
  if (s >= ME.length) {
    ctx.textAlign = 'center';
    ctx.fillStyle = MUTE;
    ctx.font = `italic 400 40px ${F_SERIF}`;
    ctx.fillText('No real customer', PAGE_W / 2 - 14, 470);
    ctx.fillText('was ever opened.', PAGE_W / 2 - 14, 524);
    ctx.fillStyle = '#e2a13b';
    ctx.font = `400 44px ${F_SERIF}`;
    ctx.fillText('❦', PAGE_W / 2 - 14, 610);
    pageFooter(ctx, s + 1, 'left');
    return c;
  }
  const a = ME[s];
  const o = 70, w = PAGE_W - 110;
  ctx.fillStyle = a.accent;
  ctx.fillRect(o, 92, 64, 8);
  ctx.fillStyle = MUTE;
  ctx.font = `500 24px ${F_MONO}`;
  ctx.textAlign = 'left';
  ctx.fillText(a.kicker.toUpperCase(), o, 140);
  if (a.kind === 'stage') {
    ctx.fillStyle = alphaHex(a.accent, .22);
    ctx.font = `700 330px ${F_SERIF}`;
    ctx.textAlign = 'right';
    ctx.fillText(String(s).padStart(2, '0'), PAGE_W - 80, 400);
  } else {
    ctx.fillStyle = alphaHex(a.accent, .3);
    ctx.font = `400 300px ${F_SERIF}`;
    ctx.textAlign = 'right';
    ctx.fillText(s === 0 ? '☉' : '❦', PAGE_W - 86, 390);
  }
  ctx.textAlign = 'left';
  ctx.fillStyle = INK;
  ctx.font = `600 62px ${F_SERIF}`;
  let f = 480;
  for (const line of wrap(ctx, a.title, w - o)) { ctx.fillText(line, o, f); f += 70; }
  f += -4;
  ctx.fillStyle = a.accent;
  ctx.fillRect(o, f, w - o, 3);
  f += 52;
  ctx.fillStyle = MUTE;
  ctx.font = `italic 400 31px ${F_SERIF}`;
  for (const line of wrap(ctx, a.tagline, w - o)) { ctx.fillText(line, o, f); f += 42; }
  f += 18;
  ctx.font = `400 22px ${F_MONO}`;
  for (const m of a.modules.slice(0, 8)) {
    ctx.fillStyle = a.accent;
    ctx.beginPath();
    ctx.arc(o + 6, f - 7, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = INK;
    ctx.font = `500 23px ${F_INTER}`;
    ctx.fillText(m.name, o + 26, f);
    const gw = ctx.measureText(m.name).width;
    ctx.fillStyle = 'rgba(43,33,64,0.25)';
    ctx.fillRect(o + 36 + gw, f - 6, 20, 1.5);
    ctx.fillStyle = MUTE;
    ctx.font = `400 19px ${F_MONO}`;
    const file = m.file.length > 30 ? m.file.slice(0, 29) + '…' : m.file;
    ctx.fillText(file, o + 64 + gw, f);
    f += 40;
  }
  pageFooter(ctx, s * 2 + 1, 'left');
  return c;
}

// ---- right-hand page (H3) — PLATE illustrations ----
function drawRightPage(s) {
  const { c, ctx } = Zi(PAGE_W, PAGE_H);
  paperBg(ctx, 'right');
  const a = ME[s] || ME[0];
  switch (a.id) {
    case 'overview': plateIdea(ctx, a); break;
    case 'stage-1': plateLedger(ctx, a); break;
    case 'stage-2': plateTwins(ctx, a); break;
    case 'stage-3': plateScales(ctx, a); break;
    case 'stage-4': plateCounter(ctx, a); break;
    default: plateGates(ctx, a);
  }
  return c;
}

// back cover (G3)
function drawBackCover() {
  const { c, ctx } = Zi(PAGE_W, PAGE_H);
  paperBg(ctx, 'right');
  ctx.fillStyle = MUTE;
  ctx.textAlign = 'center';
  ctx.font = `italic 400 28px ${F_SERIF}`;
  ctx.fillText('fin.', 384, 520);
  return c;
}

// striped awning sign
function stripeTex(a, b, n = 8) {
  const { c, ctx } = Zi(256, 64);
  const w = 256 / n;
  for (let i = 0; i < n; i++) {
    ctx.fillStyle = i % 2 ? b : a;
    ctx.fillRect(i * w, 0, w + 1, 64);
  }
  const g = ctx.createLinearGradient(0, 0, 0, 64);
  g.addColorStop(0, 'rgba(255,255,255,0.10)');
  g.addColorStop(1, 'rgba(0,0,0,0.12)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 256, 64);
  const t = Ls(c);
  t.wrapS = THREE.RepeatWrapping;
  return t;
}

// roof band sign (kicker + title)
function bandTex(kicker, title, accent) {
  const { c, ctx } = Zi(768, 256);
  const g = ctx.createLinearGradient(0, 0, 768, 256);
  g.addColorStop(0, '#2a1f3d');
  g.addColorStop(1, '#171027');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 768, 256);
  ctx.strokeStyle = accent;
  ctx.lineWidth = 6;
  ctx.strokeRect(14, 14, 740, 228);
  ctx.globalAlpha = .35;
  ctx.lineWidth = 2;
  ctx.strokeRect(26, 26, 716, 204);
  ctx.globalAlpha = 1;
  ctx.textAlign = 'center';
  ctx.fillStyle = accent;
  ctx.font = `500 34px ${F_MONO}`;
  ctx.fillText(kicker.toUpperCase(), 384, 92);
  ctx.font = `700 74px ${F_SERIF}`;
  ctx.fillText(title, 384, 180);
  return Ls(c);
}

// radial glow texture
function radialTex(color) {
  const { c, ctx } = Zi(256, 256);
  const g = ctx.createRadialGradient(128, 128, 0, 128, 128, 128);
  g.addColorStop(0, color);
  g.addColorStop(.5, color);
  g.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 256, 256);
  return Ls(c);
}

// purchase floater texture
function floaterTex(text, color = '#ffe39a') {
  const { c, ctx } = Zi(256, 96);
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.font = `600 56px ${F_MONO}`;
  ctx.lineWidth = 8;
  ctx.strokeStyle = 'rgba(20,10,30,0.8)';
  ctx.strokeText(text, 128, 50);
  ctx.fillStyle = color;
  ctx.fillText(text, 128, 50);
  return Ls(c);
}

/* ------------------------------------------------------------------ *
 *  Stall factory — sideways stage stores (exact port of tC)
 * ------------------------------------------------------------------ */
const matWood = new THREE.MeshStandardMaterial({ color: '#8a6040', roughness: .85 });
const matDark = new THREE.MeshStandardMaterial({ color: '#4d3527', roughness: .9 });
const matCream = new THREE.MeshStandardMaterial({ color: '#f3e6cf', roughness: .9, side: THREE.DoubleSide });

function box(w, h, d, mat, x = 0, y = 0, z = 0) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.position.set(x, y, z);
  m.castShadow = true;
  m.receiveShadow = true;
  return m;
}
function cyl(r, h, mat, x = 0, y = 0, z = 0, seg = 14) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, h, seg), mat);
  m.position.set(x, y, z);
  m.castShadow = true;
  return m;
}

function makeStall(index, angle, radius, def) {
  const group = new THREE.Group();
  group.position.set(Math.sin(angle) * radius, 0, Math.cos(angle) * radius);
  group.rotation.y = angle + Math.PI; // face the center

  const accent = new THREE.Color(def.accent);
  const matAcc = new THREE.MeshStandardMaterial({ color: accent, roughness: .75 });
  const matAccDark = new THREE.MeshStandardMaterial({ color: accent.clone().multiplyScalar(.55), roughness: .8 });

  group.add(box(3.4, .95, .9, matWood, 0, .475, .5));          // base
  group.add(box(3.58, .06, 1.06, matAccDark, 0, .98, .5));    // counter
  group.add(box(3.3, .66, .03, matAcc, 0, .5, .97));          // back wall
  group.add(box(3.6, 2.7, .1, matDark, 0, 1.35, -1));         // tall rear structure
  for (const y of [1.55, 2.15]) group.add(box(3.3, .06, .4, matWood, 0, y, -.78)); // shelf struts

  // shelf products (colored boxes)
  const rnd = ua(100 + index * 17);
  const prodMats = [matAcc, matCream, matAccDark];
  for (const y of [1.58, 2.18]) {
    for (let r = 0; r < 7; r++) {
      const w = .14 + rnd() * .18;
      group.add(cyl(.07, w, prodMats[rnd() > .5 ? 0 : 2], -1.4 + r * .46 + rnd() * .1, y + .03 + w / 2, -.78, 10));
    }
  }
  // front posts
  for (const x of [-1.78, 1.78]) {
    group.add(cyl(.07, 2.6, matWood, x, 1.3, 1.05, 8));
    group.add(cyl(.07, 3.3, matWood, x, 1.65, -1, 8));
  }

  // striped awning (8-segment box, cream/accent)
  const awnTex = stripeTex(def.accent, '#fff3dc', 8);
  const awnMatA = new THREE.MeshStandardMaterial({ map: awnTex, roughness: .85, side: THREE.DoubleSide });
  const awnGeo = new THREE.BoxGeometry(4, .06, 2.58, 8, 1, 1);
  const awn = new THREE.Mesh(awnGeo, [matCream, matCream, awnMatA, awnMatA, matCream, matCream]);
  awn.position.set(0, 2.9, .15);
  awn.rotation.x = .2355;
  awn.castShadow = true;
  group.add(awn);

  // counter products on the front
  const prodGroup = new THREE.Group();
  prodGroup.position.set(0, 1.01, .5);
  const prodColors = ['#e8647c', '#6c8cf0', '#f4d35e', '#6fcf97', '#a78bfa'];
  for (let i = 0; i < 4; i++) {
    const p = box(.62 - i * .04, .12, .42,
      new THREE.MeshStandardMaterial({ color: prodColors[i % 5], roughness: .7 }),
      -1.2, .06 + i * .125, .05);
    p.rotation.y = (i - 1.5) * .14;
    prodGroup.add(p);
  }
  for (let i = 0; i < 2; i++) {
    prodGroup.add(cyl(.06, .55, matWood, -.45, .07 + i * .12, .1 + i * .05, 8));
  }
  group.add(prodGroup);

  // roof band sign
  const band = bandTex(def.kicker, def.title, def.accent);
  const bandMat = new THREE.MeshStandardMaterial({
    map: band, emissive: new THREE.Color(0xffffff), emissiveMap: band,
    emissiveIntensity: .4, roughness: .6,
  });
  const bandMesh = box(3.5, 1.17, .09, [matDark, matDark, matDark, matDark, bandMat, matDark], 0, 4.1, -1.12);
  bandMesh.rotation.x = .1;
  group.add(bandMesh);
  for (const x of [-1.4, 1.4]) group.add(cyl(.05, 1, matDark, x, 3.55, -1.15, 6));

  // lamp posts with glowing bulbs
  const bulbMat = new THREE.MeshStandardMaterial({ color: '#ffcf8a', emissive: new THREE.Color('#ff9d3d'), emissiveIntensity: 2.4, roughness: .5 });
  const bulbs = [];
  for (const x of [-1.55, 1.55]) {
    const bulb = new THREE.Mesh(new THREE.SphereGeometry(.13, 12, 10), bulbMat);
    bulb.scale.set(1, 1.25, 1);
    bulb.position.set(x, 2.3, 1.15);
    group.add(bulb);
    group.add(cyl(.01, .3, matDark, x, 2.52, 1.15, 4));
    bulbs.push(bulb);
  }
  const light = new THREE.PointLight('#ffb86b', 6, 10, 1.7);
  light.position.set(0, 2.2, 1.4);
  group.add(light);

  // ground glow disc
  const glow = new THREE.Mesh(
    new THREE.PlaneGeometry(6.4, 6.4),
    new THREE.MeshBasicMaterial({ map: radialTex(def.accent), transparent: true, opacity: .2, blending: THREE.AdditiveBlending, depthWrite: false })
  );
  glow.rotation.x = -Math.PI / 2;
  glow.position.set(0, .04, 2.4);
  group.add(glow);

  return {
    group,
    x: group.position.x, z: group.position.z, angle,
    accent,
    update(t, activeAmt, lanternGlow) {
      const tt = .5 + .5 * Math.sin(t * 1.6 + index);
      light.intensity = (3.8 + lanternGlow * 4.2) * (.75 + activeAmt * .9) * (.9 + .1 * tt);
      glow.material.opacity = .16 + activeAmt * (.5 + .12 * tt);
      bandMat.emissiveIntensity = .32 + activeAmt * .55 + lanternGlow * .35;
      bulbMat.emissiveIntensity = 1.2 + lanternGlow * 1.6;
      bulbs.forEach((b, i) => { b.position.y = 2.3 + Math.sin(t * 1.5 + i * 2 + index) * .02; });
    },
  };
}

/* ------------------------------------------------------------------ *
 *  The book — center piece (exact port of the reference book class)
 * ------------------------------------------------------------------ */
const BOOK_W = 2.2, BOOK_H = 3, BOOK_SEG = 28;
const ARC_KX = .0135, ARC_V = .5, ARC_K = .55, TURN_DUR = 1.15;
const easeInOutCubic = s => s < .5 ? 4 * s * s * s : 1 - Math.pow(-2 * s + 2, 3) / 2;

class Book {
  constructor() {
    this.root = new THREE.Group();
    this.tilt = new THREE.Group();
    this.root.add(this.tilt);
    this.pickables = [];
    this.current = 0;
    this.baseY = 2.35;
    this.leaves = [];
    this.textures = [];
    this.pageMats = [];

    // cover
    const coverMat = new THREE.MeshStandardMaterial({ color: '#3a2a63', roughness: .55, metalness: .1 });
    const cover = new THREE.Mesh(new THREE.BoxGeometry(BOOK_W * 2 + .26, BOOK_H + .2, .12), coverMat);
    cover.position.set(0, 0, -.215);
    cover.castShadow = true;
    this.tilt.add(cover);

    // gold spine
    this.spineMat = new THREE.MeshStandardMaterial({
      color: '#e2a13b', roughness: .3, metalness: .85,
      emissive: new THREE.Color('#fbbf24'), emissiveIntensity: .15,
    });
    const spine = new THREE.Mesh(new THREE.CylinderGeometry(.085, .085, BOOK_H + .2, 20), this.spineMat);
    spine.position.set(0, 0, -.14);
    this.tilt.add(spine);

    // cream cover flaps
    const flapMat = new THREE.MeshStandardMaterial({ color: '#eadcc0', roughness: .95 });
    for (const d of [-1, 1]) {
      const flap = new THREE.Mesh(new THREE.BoxGeometry(BOOK_W - .02, BOOK_H - .04, .14), flapMat);
      flap.position.set(d * (BOOK_W / 2 + .005), 0, -.076);
      this.tilt.add(flap);
    }

    // front cover pages (intro left, fin. right)
    const mkCoverPage = (draw, x) => {
      const tex = rp(draw, false);
      this.textures.push({ tex, draw });
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(BOOK_W, BOOK_H), this.pageMaterial(tex, THREE.FrontSide));
      mesh.position.set(x, 0, 0);
      mesh.userData.page = true;
      this.tilt.add(mesh);
      this.pickables.push(mesh);
    };
    mkCoverPage(() => drawLeftPage(0), -BOOK_W / 2);
    mkCoverPage(() => drawBackCover(), BOOK_W / 2);

    // leaves — one per section
    for (let d = 0; d < ME.length; d++) {
      const geo = new THREE.PlaneGeometry(BOOK_W, BOOK_H, BOOK_SEG, 1);
      const frontTex = rp(() => drawRightPage(d), false);
      const backTex = rp(() => drawLeftPage(d + 1), true);
      this.textures.push({ tex: frontTex, draw: () => drawRightPage(d) }, { tex: backTex, draw: () => drawLeftPage(d + 1) });
      const front = new THREE.Mesh(geo, this.pageMaterial(frontTex, THREE.FrontSide));
      const back = new THREE.Mesh(geo, this.pageMaterial(backTex, THREE.BackSide)); // shares geometry (reference behaviour)
      front.frustumCulled = back.frustumCulled = false;
      this.tilt.add(front, back);
      this.pickables.push(front, back);
      const leaf = { idx: d, geo, front, back, angle: 0, from: 0, to: 0, t0: 0, dur: TURN_DUR, active: false };
      this.leaves.push(leaf);
      this.applyLeaf(leaf);
    }

    // warm book light + amber glow
    this.light = new THREE.PointLight('#ffd9a8', 3, 6, 1.8);
    this.light.position.set(0, .6, 2.6);
    this.tilt.add(this.light);
    this.glow = new THREE.Mesh(
      new THREE.PlaneGeometry(BOOK_W * 2.9, BOOK_H * 1.35),
      new THREE.MeshBasicMaterial({ color: '#fbbf24', transparent: true, opacity: .1, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })
    );
    this.glow.position.set(0, 0, -.32);
    this.tilt.add(this.glow);

    this.tilt.rotation.x = -.78;
    this.root.position.y = this.baseY;
    this.root.scale.setScalar(.92);
  }
  pageMaterial(tex, side) {
    const m = new THREE.MeshStandardMaterial({
      map: tex, side, color: '#cfc8bd', roughness: .95, metalness: 0,
      emissive: new THREE.Color('#ffffff'), emissiveMap: tex, emissiveIntensity: .1,
    });
    this.pageMats.push(m);
    return m;
  }
  refreshTextures() {
    for (const { tex, draw } of this.textures) {
      tex.image = draw();
      tex.needsUpdate = true;
    }
  }
  // bend a leaf into an arc around the spine (exact port of applyLeaf)
  applyLeaf(leaf) {
    const pos = leaf.geo.attributes.position;
    const a = leaf.angle, o = Math.sin(a);
    const c = ME.length, u = a / Math.PI;
    const f = (1 - u) * (c - leaf.idx) * ARC_KX + u * (leaf.idx + 1) * ARC_KX;
    const d = BOOK_W / BOOK_SEG;
    for (let p = 0; p <= 1; p++) {
      const g = p === 0 ? 1 : 0;
      let v = 0, z = 0;
      for (let x = 0; x <= BOOK_SEG; x++) {
        if (x > 0) {
          const b = (x - .5) / BOOK_SEG;
          const E = a + o * (ARC_V * b + ARC_K * b * (g - .5));
          v += d * Math.cos(E);
          z += d * Math.sin(E);
        }
        pos.setXYZ(p * (BOOK_SEG + 1) + x, v, (g - .5) * BOOK_H, z + f);
      }
    }
    pos.needsUpdate = true;
    leaf.geo.computeVertexNormals();
    leaf.geo.computeBoundingSphere();
    leaf.geo.computeBoundingBox();
  }
  // turn to a section — pages flip one by one with staggered easing
  setSection(t, instant = false) {
    const prev = this.current;
    this.current = t;
    const order = t >= prev ? [...this.leaves] : [...this.leaves].reverse();
    let c = 0;
    for (const leaf of order) {
      const target = leaf.idx < t ? Math.PI : 0;
      if (instant) {
        leaf.angle = leaf.from = leaf.to = target;
        leaf.active = false;
        this.applyLeaf(leaf);
        continue;
      }
      if (target !== leaf.to) {
        leaf.from = leaf.angle;
        leaf.to = target;
        leaf.t0 = this.time + c * .13;
        leaf.dur = TURN_DUR + Math.min(c, 3) * .05;
        leaf.active = true;
        c++;
      }
    }
  }
  // click side: +1 right half, -1 left half (spine at x = 0 in tilt-local space)
  pick(raycaster) {
    const hits = raycaster.intersectObjects(this.pickables, false);
    if (!hits.length) return null;
    const local = this.tilt.worldToLocal(hits[0].point.clone());
    return local.x >= 0 ? 1 : -1;
  }
  setAccent(c) {
    this.glow.material.color.lerp(c, .08);
  }
  setNight(amt) {
    for (const m of this.pageMats) m.emissiveIntensity = .1 + amt * .2;
    this.light.intensity = 3 + amt * 3;
  }
  update(t, camAzimuth, damp) {
    this.time = t;
    for (const leaf of this.leaves) {
      if (!leaf.active) continue;
      const u = (t - leaf.t0) / leaf.dur;
      if (u < 0) continue;
      if (u >= 1) {
        leaf.angle = leaf.to;
        leaf.active = false;
      } else {
        leaf.angle = leaf.from + (leaf.to - leaf.from) * easeInOutCubic(u);
      }
      this.applyLeaf(leaf);
    }
    this.root.position.y = this.baseY + Math.sin(t * .9) * .08;
    // face the camera horizontally
    let diff = camAzimuth - this.root.rotation.y;
    diff = Math.atan2(Math.sin(diff), Math.cos(diff));
    this.root.rotation.y += diff * (1 - Math.exp(-damp * 2.2));
    this.tilt.rotation.x = -.78 + Math.sin(t * .6) * .018;
    this.tilt.rotation.z = Math.sin(t * .45) * .012;
    this.glow.material.opacity = .09 + Math.sin(t * 1.3) * .02;
  }
}

/* ------------------------------------------------------------------ *
 *  Crowd — shoppers + grey glittery ghost twins (port of Q3)
 * ------------------------------------------------------------------ */
const OUTFIT = ['#d9536e', '#e8914a', '#e0c24a', '#4fb88a', '#3d9fb5', '#5b7de0', '#8f73e0', '#e07aae', '#d9603f', '#2f8f80', '#b9b2cc', '#f0a06a'];
const SKIN = ['#f6d5b8', '#e7b48a', '#c58a5c', '#8f5d3d', '#5f3b26'];
const HAIR = ['#1b1420', '#2d1b14', '#4a2f1d', '#6e6e78', '#6b2d1f'];

// shimmer gradient map (RG DataTexture — irradiance gradient, reference values)
const shimmerMap = (() => {
  const t = new THREE.DataTexture(new Uint8Array([110, 175, 255, 0]), 2, 1, THREE.RGFormat);
  t.minFilter = THREE.LinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  return t;
})();

const bodyMat = new THREE.MeshStandardMaterial({ vertexColors: true, gradientMap: shimmerMap, transparent: true });
const footMat = new THREE.MeshStandardMaterial({ color: '#2a2026', gradientMap: shimmerMap, transparent: true });

// ghost shader (exact port of Kl)
const ghostMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, vertexColors: true,
  uniforms: {
    uTime: { value: 0 },
    uOpacity: { value: 0 },
    uColorA: { value: new THREE.Color('#22e3d2') },
    uColorB: { value: new THREE.Color('#b07cff') },
  },
  vertexShader: `
    varying vec3 vN; varying vec3 vV; varying vec3 vW; varying vec3 vCol;
    void main(){
      vec4 wp = modelMatrix * vec4(position, 1.0);
      vW = wp.xyz;
      vN = normalize(mat3(modelMatrix) * normal);
      vV = normalize(cameraPosition - wp.xyz);
      #ifdef USE_COLOR
        vCol = color;
      #else
        vCol = vec3(1.0);
      #endif
      gl_Position = projectionMatrix * viewMatrix * wp;
    }
  `,
  fragmentShader: `
    uniform float uTime; uniform float uOpacity; uniform vec3 uColorA; uniform vec3 uColorB;
    varying vec3 vN; varying vec3 vV; varying vec3 vW; varying vec3 vCol;
    void main(){
      float f = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), 2.2);
      float scan = 0.62 + 0.38 * sin(vW.y * 34.0 - uTime * 2.6);
      float grad = clamp((vW.y - 0.0) / 1.5, 0.0, 1.0);
      vec3 col = mix(uColorA, uColorB, grad) * 0.85 + vCol * 0.35;
      float a = (0.16 + f * 0.9) * scan * uOpacity;
      gl_FragColor = vec4(col * (0.9 + f * 1.4), a);
    }
  `,
});

// build a vertex-colored body geometry (capsule parts, merged)
function buildBodyGeometry(rnd) {
  const cOut1 = pick(OUTFIT, rnd), cOut2 = pick(OUTFIT, rnd);
  const cSkin = pick(SKIN, rnd), cHair = pick(HAIR, rnd);
  const parts = [];
  const add = (geo, color, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, sx = 1, sy = 1, sz = 1) => {
    geo.scale(sx, sy, sz);
    geo.rotateX(rx); geo.rotateY(ry); geo.rotateZ(rz);
    geo.translate(x, y, z);
    // vertex colors
    const n = geo.attributes.position.count;
    const col = new Float32Array(n * 3);
    const c = new THREE.Color(color);
    for (let i = 0; i < n; i++) { col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b; }
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
    parts.push(geo);
  };
  // legs (outfit 2)
  add(new THREE.CapsuleGeometry(.075, .2, 4, 8), cOut2, -.08, .14, .09);
  add(new THREE.CapsuleGeometry(.075, .2, 4, 8), cOut2, .08, .14, .09);
  // torso (outfit 1)
  add(new THREE.CapsuleGeometry(.16, .28, 6, 12), cOut1, 0, .5);
  // arms (outfit 1)
  add(new THREE.CapsuleGeometry(.05, .2, 4, 8), cOut1, -.19, .52, 0, 0, 0, .12);
  add(new THREE.CapsuleGeometry(.05, .2, 4, 8), cOut1, .19, .52, 0, 0, 0, -.12);
  // head (skin) + hair cap
  add(new THREE.CapsuleGeometry(.125, .05, 6, 12), cSkin, 0, .82);
  const hairGeo = new THREE.SphereGeometry(.132, 14, 10, 0, Math.PI * 2, 0, Math.PI * .62);
  add(hairGeo, cHair, 0, .835);
  return mergeGeometries(parts, false);
}

const bagGeo = (() => {
  const box = new THREE.BoxGeometry(.2, .24, .1);
  box.translate(0, -.12, 0);
  const handle = new THREE.TorusGeometry(.05, .008, 5, 10, Math.PI);
  return mergeGeometries([box, handle], false);
})();

const footGeo = new THREE.SphereGeometry(.075, 8, 6).scale(1, .6, 1.6);

// shimmering bag material factory (gradientMap = the shimmer)
function bagMat(color) {
  return new THREE.MeshStandardMaterial({ color, gradientMap: shimmerMap, side: THREE.DoubleSide, transparent: true });
}

const SEGMENTS = [
  { name: 'Standard Customers', color: '#a78bfa' },
  { name: 'Potential Churners', color: '#fb923c' },
  { name: 'Budget-Conscious', color: '#2dd4bf' },
  { name: 'High-Spenders', color: '#f472b6' },
];
const CITIES = ['Delhi', 'Mumbai', 'Pune', 'Bengaluru', 'Chennai', 'Jaipur', 'Kolkata', 'Hyderabad'];
const PRICES = [99, 149, 199, 249, 299, 349, 399, 499, 599, 799];
const LAUNCH_PRICE = (() => { try { const d = JSON.parse(localStorage.getItem('launchData')); return Math.round(d.price * (1 - d.discount / 100)); } catch { return 0; } })();
const SR = 4.7, GL = 9.2; // walk ring inner/outer

class Crowd {
  constructor(scene, stallInfos, nReal = 34, nStroll = 9) {
    this.group = new THREE.Group();
    scene.add(this.group);
    this.stalls = stallInfos;
    this.bagMats = stallInfos.map(s => bagMat(s.accent));
    this.bagMats.push(bagMat('#f6e7c8'));
    this.shoppers = [];
    this.selected = -1;
    this.rnd = ua(7);
    this.stats = { shoppers: 0, purchases: 0, revenue: 0, perStall: [0, 0, 0, 0] };
    this.realVis = 1; this.ghostVis = 0; this.ghostOff = 0;
    this.modeTarget = { real: 1, ghost: 0, off: 0 };
    this.activeStall = -1;
    this.priceTex = new Map();
    this.floaters = [];

    for (let i = 0; i < nReal + nStroll; i++) this.spawn(i, i >= nReal);

    // selection ring
    const ring = new THREE.Mesh(
      new THREE.RingGeometry(.4, .58, 48),
      new THREE.MeshBasicMaterial({ color: '#ffd27a', transparent: true, opacity: .95, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })
    );
    ring.rotation.x = -Math.PI / 2;
    ring.visible = false;
    ring.position.y = .03;
    this.ring = ring;
    this.group.add(ring);

    // floater sprites
    for (let i = 0; i < 14; i++) {
      const sp = new THREE.Sprite(new THREE.SpriteMaterial({ transparent: true, depthWrite: false, depthTest: false, fog: false }));
      sp.scale.set(1, .375, 1);
      sp.visible = false;
      sp.renderOrder = 20;
      this.group.add(sp);
      this.floaters.push({ sprite: sp, life: 0, x: 0, y: 0, z: 0 });
    }
    this.stats.shoppers = this.shoppers.length;
  }
  spawn(i, stroller) {
    const rnd = this.rnd;
    const fig = this.makeFigure(rnd);
    const f = Math.floor(rnd() * SEGMENTS.length);
    const baseWeight = [.08, .35, .22, .68][f];
    const info = {
      id: `P-${String(10231 + i * 37)}`,
      age: 18 + Math.floor(rnd() * 41),
      city: CITIES[Math.floor(rnd() * CITIES.length)],
      segment: SEGMENTS[f].name,
      segmentColor: SEGMENTS[f].color,
      spend: Math.round(900 + rnd() * 4200 + (f === 0 ? 2200 : 0)),
      churn: Math.min(.96, Math.max(.03, baseWeight + (rnd() - .5) * .18)),
      fidelity: .92 + rnd() * .07,
      purchases: 0, basket: 0,
    };
    const g = {
      fig, info, segIdx: f,
      x: 0, z: 0, vx: 0, vz: 0,
      heading: rnd() * Math.PI * 2,
      state: 'walk', timer: 0, tx: 0, tz: 0,
      stall: -1, speed: .85 + rnd() * .55, phase: rnd() * 10,
      purchases: 0, basket: 0,
      stroller,
      ringAngle: rnd() * Math.PI * 2,
      ringDir: rnd() > .5 ? 1 : -1,
      ringR: 13.4 + rnd() * 1.6,
      pop: 0, scale: 2.1 + rnd() * .45, walkT: 0,
    };
    if (stroller) {
      g.x = Math.sin(g.ringAngle) * g.ringR;
      g.z = Math.cos(g.ringAngle) * g.ringR;
      g.speed *= .8;
    } else {
      const a = rnd() * Math.PI * 2;
      const r = SR + .6 + rnd() * (GL - SR - 1.2);
      g.x = Math.sin(a) * r;
      g.z = Math.cos(a) * r;
      this.pickTarget(g);
    }
    fig.body.userData.idx = this.shoppers.length;
    fig.ghostBody.userData.idx = this.shoppers.length;
    this.group.add(fig.group);
    fig.group.position.set(g.x, 0, g.z);
    fig.ghost.position.set(g.x, 0, g.z);
    this.shoppers.push(g);
  }
  makeFigure(rnd) {
    const geo = buildBodyGeometry(rnd);
    const group = new THREE.Group();
    const body = new THREE.Mesh(geo, bodyMat);
    body.castShadow = true;
    body.userData.page = false;
    group.add(body);

    const footL = new THREE.Mesh(footGeo, footMat);
    footL.position.set(-.1, .04, .05);
    const footR = new THREE.Mesh(footGeo, footMat);
    footR.position.set(.1, .04, .05);
    group.add(footL, footR);

    const bag = new THREE.Mesh(bagGeo, this.bagMats[0]);
    bag.position.set(-.3, .46, .08);
    bag.visible = false;
    bag.castShadow = true;
    group.add(bag);

    const ghost = new THREE.Group();
    const ghostBody = new THREE.Mesh(geo, ghostMat);
    ghostBody.raycast = () => {};
    ghost.add(ghostBody);
    ghost.scale.setScalar(1);

    // NOTE: the ghost lives on the CROWD group (not the figure group) so its
    // visibility is independent of the real body — otherwise hiding the real
    // people in "synthetic" mode also hides the ghosts (modes invert / people vanish).
    this.group.add(ghost);
    return { group, body, footL, footR, bag, ghost, ghostBody };
  }
  pickTarget(g) {
    const rnd = this.rnd;
    const weights = this.stalls.map((d, p) => p === this.activeStall ? 3.2 : 1);
    const total = weights.reduce((a, b) => a + b, 0) + .9;
    let u = rnd() * total, idx = -1;
    for (let i = 0; i < weights.length; i++) {
      u -= weights[i];
      if (u <= 0) { idx = i; break; }
    }
    if (idx >= 0) {
      const d = this.stalls[idx];
      const lateral = (rnd() - .5) * 2.5;
      const r = 8.35 + rnd() * .35;
      g.tx = Math.sin(d.angle) * r + Math.cos(d.angle) * lateral;
      g.tz = Math.cos(d.angle) * r - Math.sin(d.angle) * lateral;
      g.stall = idx;
    } else {
      const a = rnd() * Math.PI * 2;
      const r = SR + .4 + rnd() * (GL - SR - 1.2);
      g.tx = Math.sin(a) * r;
      g.tz = Math.cos(a) * r;
      g.stall = -1;
    }
    g.state = 'walk';
    g.walkT = 14;
  }
  setMode(mode) {
    if (mode === 'real') this.modeTarget = { real: 1, ghost: 0, off: 0 };
    else if (mode === 'twins') this.modeTarget = { real: 1, ghost: 1, off: .7 };
    else this.modeTarget = { real: 0, ghost: 1, off: 0 };
  }
  setActiveStall(t) { this.activeStall = t; }
  select(idx) {
    if (this.selected >= 0) {
      const prev = this.shoppers[this.selected];
      if (prev.state === 'selected') { prev.state = 'walk'; prev.timer = 0; this.pickTarget(prev); }
    }
    this.selected = idx;
    if (idx >= 0) {
      const s = this.shoppers[idx];
      s.state = 'selected';
      s.vx = s.vz = 0;
      this.ring.visible = true;
    } else {
      this.ring.visible = false;
    }
  }
  info(i) {
    if (i < 0) return null;
    const s = this.shoppers[i];
    s.info.purchases = s.purchases;
    s.info.basket = s.basket;
    s.info.state = s.state === 'selected' ? 'waving at you' : s.state === 'browse' ? 'browsing' : s.state === 'idle' ? 'pausing' : 'walking';
    return s.info;
  }
  pick(raycaster) {
    const useGhost = this.realVis < .35;
    const targets = this.shoppers.map(s => (useGhost ? s.fig.ghostBody : s.fig.body));
    const hits = raycaster.intersectObjects(targets, false);
    return hits.length ? hits[0].object.userData.idx : -1;
  }
  buy(g) {
    const rnd = this.rnd;
    const price = LAUNCH_PRICE || PRICES[Math.floor(rnd() * PRICES.length)];
    const amt = g.stall >= 0 ? price : Math.round(price * .5);
    g.purchases++;
    g.basket += amt;
    g.pop = 1;
    this.stats.purchases++;
    this.stats.revenue += amt;
    if (g.stall >= 0) this.stats.perStall[g.stall]++;
    g.fig.bag.visible = true;
    g.fig.bag.material = this.bagMats[g.stall >= 0 ? g.stall : this.bagMats.length - 1];
    g.fig.bag.scale.setScalar(1 + Math.min(g.purchases, 4) * .12);
    this.spawnFloater(g.x, 1.9 * g.scale, g.z, amt);
  }
  priceTexture(amt) {
    let t = this.priceTex.get(amt);
    if (!t) { t = floaterTex(`+₹${amt}`); this.priceTex.set(amt, t); }
    return t;
  }
  spawnFloater(x, y, z, amt) {
    const f = this.floaters.find(f => f.life <= 0);
    if (!f) return;
    f.life = 1.9;
    f.x = x; f.y = y; f.z = z;
    f.sprite.material.map = this.priceTexture(amt);
    f.sprite.material.needsUpdate = true;
    f.sprite.visible = true;
  }
  update(t, dt, camPos) {
    const n = this.shoppers.length;
    const k = 1 - Math.exp(-dt * 2.4);
    this.realVis += (this.modeTarget.real - this.realVis) * k;
    this.ghostVis += (this.modeTarget.ghost - this.ghostVis) * k;
    this.ghostOff += (this.modeTarget.off - this.ghostOff) * k;

    bodyMat.opacity = this.realVis;
    footMat.opacity = this.realVis;
    for (const m of this.bagMats) m.opacity = this.realVis;
    const solid = this.realVis > .995;
    bodyMat.transparent = !solid;
    footMat.transparent = !solid;
    for (const m of this.bagMats) m.transparent = !solid;
    ghostMat.uniforms.uOpacity.value = this.ghostVis;
    ghostMat.uniforms.uTime.value = t;

    const showReal = this.realVis > .01;
    const showGhost = this.ghostVis > .01;

    for (let i = 0; i < n; i++) {
      const g = this.shoppers[i];
      if (g.state === 'selected') {
        g.vx = g.vz = 0;
        const dx = camPos.x - g.x, dz = camPos.z - g.z;
        let diff = Math.atan2(dx, dz) - g.heading;
        diff = Math.atan2(Math.sin(diff), Math.cos(diff));
        g.heading += diff * (1 - Math.exp(-dt * 5));
        continue;
      }
      if (g.stroller) this.updateStroller(g, dt);
      else this.updateInner(g, dt, t);
    }

    // soft collision avoidance
    for (let i = 0; i < n; i++) {
      const g = this.shoppers[i];
      for (let j = i + 1; j < n; j++) {
        const h = this.shoppers[j];
        const dx = g.x - h.x, dz = g.z - h.z;
        const d2 = dx * dx + dz * dz;
        if (d2 < .55 * .55 && d2 > 1e-5) {
          const d = Math.sqrt(d2);
          const push = (.55 - d) / d * 1.4;
          if (g.state !== 'selected' && !g.stroller) { g.x += dx * push * dt * 3; g.z += dz * push * dt * 3; }
          if (h.state !== 'selected' && !h.stroller) { h.x -= dx * push * dt * 3; h.z -= dz * push * dt * 3; }
        }
      }
    }

    // apply transforms
    for (let i = 0; i < n; i++) {
      const g = this.shoppers[i], v = g.fig;
      const speed = Math.hypot(g.vx, g.vz);
      const x = Math.min(1, speed / .7);
      const b = t * 7.5 * (.6 + speed * .5) + g.phase;
      const bob = Math.abs(Math.sin(b)) * .045 * x + Math.sin(t * 1.6 + g.phase) * .008;
      g.pop = Math.max(0, g.pop - dt * 2.2);
      const sc = 1 + Math.sin(g.pop * Math.PI) * .14;
      v.group.position.set(g.x, bob, g.z);
      v.group.rotation.y = g.heading;
      v.group.rotation.z = Math.sin(b) * .05 * x;

      const dx = camPos.x - g.x, dz = camPos.z - g.z;
      const dist = Math.hypot(dx, dz, camPos.y - 1.2);
      const zT = Math.min(1, Math.max(0, (dist - 1.8) / 2.4));
      const zx = zT * zT * (3 - 2 * zT);
      const baseS = g.scale * Math.max(.001, zx);
      v.group.scale.set(baseS / Math.sqrt(sc), baseS * sc, baseS / Math.sqrt(sc));

      v.footL.position.z = .05 + Math.sin(b) * .12 * x;
      v.footR.position.z = .05 - Math.sin(b) * .12 * x;
      v.footL.position.y = .04 + Math.max(0, Math.cos(b)) * .05 * x;
      v.footR.position.y = .04 + Math.max(0, -Math.cos(b)) * .05 * x;
      v.body.rotation.z = g.state === 'selected' ? Math.sin(t * 5) * .05 : 0;

      v.group.visible = showReal;
      v.ghost.visible = showGhost;
      if (showGhost) {
        const off = this.ghostOff;
        const ox = Math.cos(g.heading) * off;
        const oz = -Math.sin(g.heading) * off;
        // ghost lives on the crowd group (world space) — position directly
        v.ghost.position.set(g.x + ox, Math.sin(t * 2.1 + g.phase) * .05 + .05 + bob * .5, g.z + oz);
        v.ghost.rotation.y = g.heading + Math.sin(t * .8 + g.phase) * .35 * (off / .7);
        v.ghost.scale.setScalar(baseS * (1 + Math.sin(t * 1.4 + g.phase) * .012));
      }
    }

    // selection ring
    if (this.selected >= 0) {
      const p = this.shoppers[this.selected];
      this.ring.position.set(p.x, .04, p.z);
      const s = 1 + Math.sin(t * 4) * .08;
      this.ring.scale.set(s, 1, s);
    }

    // floaters
    for (const f of this.floaters) {
      if (f.life <= 0) continue;
      f.life -= dt;
      const prog = 1 - f.life / 1.9;
      f.sprite.position.set(f.x, f.y + prog * 1.1, f.z);
      f.sprite.material.opacity = Math.min(1, f.life * 1.6) * Math.min(1, prog * 8);
      if (f.life <= 0) f.sprite.visible = false;
    }
  }
  updateInner(g, dt, t) {
    if (g.state === 'walk') {
      const dx = g.tx - g.x, dz = g.tz - g.z;
      const dist = Math.hypot(dx, dz);
      g.walkT -= dt;
      if (dist < .3 || g.walkT <= 0) {
        g.vx *= .5; g.vz *= .5;
        if (g.stall >= 0) { g.state = 'browse'; g.timer = 2.4 + this.rnd() * 2.4; }
        else { g.state = 'idle'; g.timer = .6 + this.rnd() * 1.8; }
      } else {
        const sp = g.speed * Math.min(1, dist / .8 + .25);
        const p = Math.min(1, dt * 3.5);
        g.vx += (dx / dist * sp - g.vx) * p;
        g.vz += (dz / dist * sp - g.vz) * p;
        g.x += g.vx * dt;
        g.z += g.vz * dt;
        if (Math.hypot(g.vx, g.vz) > .15) {
          const target = Math.atan2(g.vx, g.vz);
          let diff = target - g.heading;
          diff = Math.atan2(Math.sin(diff), Math.cos(diff));
          g.heading += diff * (1 - Math.exp(-dt * 8));
        }
      }
    } else if (g.state === 'browse') {
      g.timer -= dt;
      g.vx *= .9; g.vz *= .9;
      // face the stall counter
      if (g.stall >= 0) {
        const d = this.stalls[g.stall];
        const faceTarget = Math.atan2(d.x - g.x, d.z - g.z);
        let diff = faceTarget - g.heading;
        diff = Math.atan2(Math.sin(diff), Math.cos(diff));
        g.heading += diff * (1 - Math.exp(-dt * 4));
      }
      if (g.timer <= 0) {
        this.buy(g);
        g.state = 'walk';
        this.pickTarget(g);
      }
    } else { // idle
      g.timer -= dt;
      g.vx *= .9; g.vz *= .9;
      g.x += g.vx * dt;
      g.z += g.vz * dt;
      if (g.timer <= 0) { g.state = 'walk'; this.pickTarget(g); }
    }
  }
  updateStroller(g, dt) {
    g.ringAngle += g.ringDir * g.speed * .12 * dt;
    g.x = Math.sin(g.ringAngle) * g.ringR;
    g.z = Math.cos(g.ringAngle) * g.ringR;
    g.heading = g.ringAngle + (g.ringDir > 0 ? Math.PI / 2 : -Math.PI / 2);
  }
}

/* ------------------------------------------------------------------ *
 *  Scene controller
 * ------------------------------------------------------------------ */
const STALL_ANGLES = [Math.PI / 4, 3 * Math.PI / 4, 5 * Math.PI / 4, 7 * Math.PI / 4];
const STALL_RADIUS = 10.5;

class Bazaar {
  constructor(container) {
    this.container = container;
    this.clock = new THREE.Clock();
    this.palette = makePalette();
    this.tod = 1;
    this.todTarget = 1;
    this.section = 0;
    this.autoOrbit = true;
    this.tween = null;
    this.cinematic = true;
    this.accentCur = new THREE.Color(ME[0].accent);
    this.accentTarget = new THREE.Color(ME[0].accent);
    this.ray = new THREE.Raycaster();
    this.ndc = new THREE.Vector2();
    this.tmpV = new THREE.Vector3();
    this.down = null;
    this.pointerInside = false;
    this.disposed = false;

    this.initRenderer(container);
    this.initScene();
    this.initWorld();
    this.initStalls();
    this.initCrowd();
    this.initBook();
    this.initProduct();
    this.initControls();
    this.initLights();
    this.initSky();
    this.applyPalette();
    this.bindEvents();
    this.startCinematic();
    this.frame = this.frame.bind(this);
    this.frame();
  }

  initRenderer(container) {
    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    container.appendChild(this.renderer.domElement);
    this.camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 1, 600);
  }
  initScene() {
    this.scene = new THREE.Scene();
    this.scene.fog = new THREE.FogExp2(new THREE.Color(this.palette.fog), this.palette.fogDensity);
  }
  initSky() {
    const { dome, mat } = makeSky(this.palette);
    this.sky = dome;
    this.skyMat = mat;
    this.scene.add(dome);
  }
  initLights() {
    this.hemi = new THREE.HemisphereLight(this.palette.hemiSky, this.palette.hemiGround, this.palette.hemiIntensity);
    this.sun = new THREE.DirectionalLight(this.palette.sunColor, this.palette.sunIntensity);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    const sc = this.sun.shadow.camera;
    sc.left = -21; sc.right = 21; sc.top = 21; sc.bottom = -21; sc.near = 1; sc.far = 120;
    this.sun.shadow.bias = -4e-4;
    this.sun.shadow.normalBias = .04;
    this.rim = new THREE.DirectionalLight(this.palette.rimColor, this.palette.rimIntensity);
    this.scene.add(this.hemi, this.sun, this.sun.target, this.rim);
  }
  initWorld() {
    this.world = new World(this.scene, this.palette);
  }
  initStalls() {
    this.stalls = [];
    STALL_DEFS.forEach((def, i) => {
      const s = makeStall(i, STALL_ANGLES[i], STALL_RADIUS, def);
      this.stalls.push(s);
      this.scene.add(s.group);
    });
  }
  initCrowd() {
    const infos = this.stalls.map(s => ({ x: s.x, z: s.z, angle: s.angle, accent: s.accent.getHexString() }));
    this.crowd = new Crowd(this.scene, infos, 42, 8);
    this.crowd.setActiveStall(3); // cinematic targets the Stage 04 shop
  }
  initBook() {
    this.book = new Book();
    this.scene.add(this.book.root);
    this.book.setSection(0, true);
  }
  initProduct() {
    // the launched product — glowing crate that descends onto the Stage 04 counter
    const g = new THREE.Group();
    const crateMat = new THREE.MeshStandardMaterial({ color: '#22e3d2', emissive: new THREE.Color('#22e3d2'), emissiveIntensity: .8, roughness: .3, metalness: .2 });
    const crate = new THREE.Mesh(new THREE.BoxGeometry(.55, .55, .55), crateMat);
    crate.castShadow = true;
    g.add(crate);
    // halo sprite
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: radialTex('#22e3d2'), transparent: true, opacity: .8, blending: THREE.AdditiveBlending, depthWrite: false }));
    halo.scale.set(3, 3, 1);
    g.add(halo);
    const light = new THREE.PointLight('#22e3d2', 8, 8, 2);
    g.add(light);
    // anchor above the Stage 04 stall counter (stall index 3, angle 7π/4)
    const a = STALL_ANGLES[3];
    const px = Math.sin(a) * STALL_RADIUS, pz = Math.cos(a) * STALL_RADIUS;
    // counter front faces the center — place crate just outside the stall, above the counter
    g.position.set(px + Math.sin(a) * 1.2, 6.5, pz + Math.cos(a) * 1.2);
    this.scene.add(g);
    this.product = { group: g, halo, light, landed: false, t0: 0 };
  }
  initControls() {
    const c = new OrbitControls(this.camera, this.renderer.domElement);
    c.enableDamping = true;
    c.dampingFactor = .06;
    c.enablePan = false;
    c.minDistance = 3.5;
    c.maxDistance = 26;
    c.minPolarAngle = .35;
    c.maxPolarAngle = 1.5;
    c.rotateSpeed = .55;
    c.zoomSpeed = .6;
    c.autoRotate = true;
    c.autoRotateSpeed = .22;
    c.addEventListener('start', () => { this.tween = null; });
    this.controls = c;
    this.renderer.domElement.style.cursor = 'grab';

    // camera start — close, low view over the bazaar so the crowd is prominent
    const az = .35, dist = 13, height = 7.5;
    this.camera.position.set(Math.sin(az) * dist, height, Math.cos(az) * dist);
    this.controls.target.set(0, 2.2, 0);
    this.controls.update();
  }
  bindEvents() {
    const dom = this.renderer.domElement;
    dom.addEventListener('pointerdown', e => {
      this.down = { x: e.clientX, y: e.clientY, t: performance.now() };
      this.pointerInside = true;
    });
    dom.addEventListener('pointerup', e => {
      if (!this.down) return;
      const moved = Math.hypot(e.clientX - this.down.x, e.clientY - this.down.y);
      const elapsed = performance.now() - this.down.t;
      this.down = null;
      if (moved < 5 && elapsed < 400) this.handleClick(e);
    });
    dom.addEventListener('pointerleave', () => { this.pointerInside = false; dom.style.cursor = 'grab'; });
    dom.addEventListener('pointermove', e => {
      this.pointerInside = true;
      const r = dom.getBoundingClientRect();
      this.ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    });
    window.addEventListener('resize', () => {
      this.camera.aspect = window.innerWidth / window.innerHeight;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(window.innerWidth, window.innerHeight);
    });
  }
  handleClick(e) {
    // set the ray from the click position
    const r = this.renderer.domElement.getBoundingClientRect();
    this.ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    this.ray.setFromCamera(this.ndc, this.camera);
    // 1. book
    const bookHit = this.book.pick(this.ray);
    if (bookHit !== null) {
      const next = Math.max(0, Math.min(ME.length - 1, this.section + bookHit));
      if (next !== this.section) this.goToSection(next);
      return;
    }
    // 2. crowd
    const idx = this.crowd.pick(this.ray);
    if (idx >= 0) {
      this.crowd.select(idx);
      this.showShopperInfo(idx, e);
      return;
    }
    // 3. stall
    const stallHit = this.ray.intersectObjects(this.stalls.map(s => s.group), true);
    if (stallHit.length) {
      // find which stall group was hit
      let hitStall = -1;
      for (let i = 0; i < this.stalls.length; i++) {
        if (this.isInside(stallHit[0].object, this.stalls[i].group)) {
          hitStall = i; break;
        }
      }
      if (hitStall >= 0) this.goToSection(hitStall + 1);
      else this.crowd.select(-1);
      return;
    }
    this.crowd.select(-1);
  }
  isInside(obj, group) {
    let p = obj;
    while (p) { if (p === group) return true; p = p.parent; }
    return false;
  }
  showShopperInfo(idx, e) {
    const info = this.crowd.info(idx);
    if (!info) return;
    const el = document.getElementById('shopperInfo');
    el.classList.remove('hidden');
    el.innerHTML = `
      <div class="si-id">${info.id}</div>
      <div class="si-name">${info.city} Customer</div>
      <div class="si-row"><span>Age</span><b>${info.age}</b></div>
      <div class="si-row"><span>Segment</span><b style="color:${info.segmentColor}">${info.segment}</b></div>
      <div class="si-row"><span>Total spend</span><b>₹${info.spend.toLocaleString('en-IN')}</b></div>
      <div class="si-row"><span>Churn probability</span><b>${(info.churn * 100).toFixed(1)}%</b></div>
      <div class="si-row"><span>Twin fidelity</span><b>${(info.fidelity * 100).toFixed(0)}%</b></div>
      <div class="si-row"><span>Status</span><b>${info.state}</b></div><div class="si-row"><span>Illustrative profile, not model output</span></div>`;
    this.infoAnchor = { x: e.clientX, y: e.clientY };
  }
  hideShopperInfo() {
    document.getElementById('shopperInfo').classList.add('hidden');
  }
  // camera view for a section (port of ny)
  viewFor(section) {
    const m = ME[section];
    if (m.kind === 'intro') return { az: .35, dist: 13.5, height: 5.2, ty: 2.1 };
    if (m.kind === 'outro') return { az: .35 + Math.PI, dist: 16.5, height: 8, ty: 1.9 };
    return { az: STALL_ANGLES[m.stall] + Math.PI + .32, dist: 10, height: 4.1, ty: 2.15 };
  }
  flyTo(view, dur = 2.1) {
    const cur = this.tmpV.copy(this.camera.position).sub(this.controls.target);
    const az0 = Math.atan2(cur.x, cur.z);
    const r0 = Math.hypot(cur.x, cur.z);
    this.tween = {
      t0: this.clock.elapsedTime, dur,
      az0, az1: az0 + shortestAngle(view.az - az0),
      r0, r1: Math.max(view.dist, 7 / this.camera.aspect),
      h0: this.camera.position.y, h1: view.height,
      y0: this.controls.target.y, y1: view.ty,
    };
  }
  goToSection(n) {
    this.section = n;
    this.book.setSection(n);
    this.crowd.setActiveStall(ME[n].stall);
    this.accentTarget.set(ME[n].accent);
    this.flyTo(this.viewFor(n));
  }
  setTimeOfDay(v) {
    this.todTarget = Math.max(0, Math.min(2, v));
  }
  setAutoOrbit(v) { this.autoOrbit = v; }
  setMode(m) { this.crowd.setMode(m); }

  startCinematic() {
    // 1) fly from the top view down to the Stage 04 shop
    setTimeout(() => { if (!this.disposed) this.flyTo(this.viewFor(4), 2.1); }, 600);
    // 2) the product crate descends onto the counter
    setTimeout(() => {
      if (this.disposed) return;
      this.product.t0 = this.clock.elapsedTime;
      this.product.landed = false;
    }, 2200);
    // 3) cinematic over
    setTimeout(() => {
      if (this.disposed) return;
      this.cinematic = false;
    }, 4300);
  }

  applyPalette() {
    mixPalette(this.tod, this.palette);
    const p = this.palette;
    this.scene.fog.color.copy(p.fog);
    this.scene.fog.density = p.fogDensity;
    this.hemi.color.copy(p.hemiSky);
    this.hemi.groundColor.copy(p.hemiGround);
    this.hemi.intensity = p.hemiIntensity;
    this.sun.color.copy(p.sunColor);
    this.sun.intensity = p.sunIntensity;
    const ce = Math.cos(p.sunElevation);
    this.sun.position.set(ce * Math.sin(p.sunAzimuth), Math.sin(p.sunElevation), ce * Math.cos(p.sunAzimuth)).multiplyScalar(55);
    this.rim.color.copy(p.rimColor);
    this.rim.intensity = p.rimIntensity;
    this.rim.position.set(-20, 12, -24);
    this.renderer.toneMappingExposure = p.exposure;

    const skyU = this.skyMat.uniforms;
    skyU.uTop.value.set(p.skyTop);
    skyU.uMid.value.set(p.skyMid);
    skyU.uHor.value.set(p.skyHorizon);
    skyU.uSunColor.value.set(p.sunColor);
    skyU.uSunDir.value.set(ce * Math.sin(p.sunAzimuth), Math.sin(p.sunElevation), ce * Math.cos(p.sunAzimuth)).normalize();
    skyU.uStars.value = p.stars;

    this.world.applyPalette(p);
    this.book.setNight(Math.min(1, Math.max(0, (p.stars - .08) * 1.2)));
    this.book.setAccent(this.accentCur);
  }

  frame() {
    if (this.disposed) return;
    requestAnimationFrame(this.frame);
    const dt = Math.min(this.clock.getDelta(), .05);
    const t = this.clock.elapsedTime;

    // time-of-day easing
    if (Math.abs(this.todTarget - this.tod) > 8e-4) {
      this.tod += (this.todTarget - this.tod) * (1 - Math.exp(-dt * 2.2));
      this.applyPalette();
    }

    // camera tween
    if (this.tween) {
      const d = this.tween;
      const p = Math.min(1, (t - d.t0) / d.dur);
      const e = easeInOutCubic(p);
      const az = d.az0 + (d.az1 - d.az0) * e;
      const r = d.r0 + (d.r1 - d.r0) * e + Math.sin(Math.PI * p) * 1.6;
      const h = d.h0 + (d.h1 - d.h0) * e + Math.sin(Math.PI * p) * .5;
      const ty = d.y0 + (d.y1 - d.y0) * e;
      this.controls.target.set(0, ty, 0);
      this.camera.position.set(Math.sin(az) * r, h, Math.cos(az) * r);
      if (p >= 1) this.tween = null;
    }

    this.controls.autoRotate = this.autoOrbit && !this.tween;
    this.controls.update();

    // accent easing
    this.accentCur.lerp(this.accentTarget, 1 - Math.exp(-dt * 2));
    this.book.setAccent(this.accentCur);

    // world + book + crowd
    this.world.update(t, dt, this.palette);
    this.sky.position.copy(this.camera.position);
    this.skyMat.uniforms.uTime.value = t;

    const az = Math.atan2(this.camera.position.x - this.book.root.position.x, this.camera.position.z - this.book.root.position.z);
    this.book.update(t, az, dt);

    this.crowd.update(t, dt, this.camera.position);
    this.stalls.forEach((s, i) => s.update(t, this.section === ME[i + 1] ? 1 : 0, this.palette.lanternGlow));

    // product descent
    if (this.product.t0 !== undefined && !this.product.landed) {
      const p = Math.min(1, (t - this.product.t0) / 1.6);
      const e = easeInOutCubic(p);
      const a = STALL_ANGLES[3];
      const px = Math.sin(a) * STALL_RADIUS + Math.sin(a) * 1.2;
      const pz = Math.cos(a) * STALL_RADIUS + Math.cos(a) * 1.2;
      this.product.group.position.set(px, 6.5 - e * 4.9, pz);
      this.product.halo.material.opacity = .8 - e * .3 + Math.sin(t * 3) * .08;
      if (p >= 1) {
        this.product.landed = true;
        this.product.group.position.y = 1.6;
      }
    } else if (this.product.landed) {
      this.product.group.position.y = 1.6 + Math.sin(t * 1.4) * .04;
      this.product.halo.material.opacity = .55 + Math.sin(t * 2) * .08;
    }

    // shopper info popup follows its shopper
    if (this.crowd.selected >= 0) {
      const sp = this.crowd.shoppers[this.crowd.selected];
      const v = new THREE.Vector3(sp.x, 2 * sp.scale, sp.z).project(this.camera);
      const el = document.getElementById('shopperInfo');
      if (v.z < 1) {
        el.style.left = ((v.x * .5 + .5) * window.innerWidth) + 'px';
        el.style.top = ((-v.y * .5 + .5) * window.innerHeight) + 'px';
      }
    }

    this.renderer.render(this.scene, this.camera);
  }
}

function shortestAngle(diff) {
  return Math.atan2(Math.sin(diff), Math.cos(diff));
}

/* ------------------------------------------------------------------ *
 *  Boot
 * ------------------------------------------------------------------ */
const bazaar = new Bazaar(document.getElementById('scene'));

// redraw book pages once the webfonts are ready (canvas text needs loaded fonts)
if (document.fonts && document.fonts.ready) {
  document.fonts.ready.then(() => bazaar.book.refreshTextures());
}
setTimeout(() => bazaar.book.refreshTextures(), 2000); // fallback

/* ---------------- HUD wiring ---------------- */
// Nav pill — one button per section; active follows the book
const navPill = document.getElementById('navPill');
ME.forEach((m, i) => {
  const b = document.createElement('button');
  b.textContent = m.label;
  b.dataset.idx = i;
  b.addEventListener('click', () => bazaar.goToSection(i));
  navPill.appendChild(b);
});
function syncNav(idx) {
  navPill.querySelectorAll('button').forEach(b => {
    b.classList.toggle('active', parseInt(b.dataset.idx, 10) === idx);
  });
}

// Population view
const popSeg = document.getElementById('popSeg');
popSeg.addEventListener('click', e => {
  const btn = e.target.closest('button');
  if (!btn) return;
  popSeg.querySelectorAll('button').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  bazaar.setMode(btn.dataset.mode);
});
popSeg.querySelector('button[data-mode="real"]').classList.add('active');

// Time of day
const todRange = document.getElementById('todRange');
const todBtns = { 0: 'todDawn', 1: 'todGold', 2: 'todNight' };
function syncTod(v) {
  todRange.value = v;
  bazaar.setTimeOfDay(v);
  Object.entries(todBtns).forEach(([val, id]) => {
    document.getElementById(id).classList.toggle('active', Math.abs(v - parseFloat(val)) < .01);
  });
}
todRange.addEventListener('input', e => syncTod(parseFloat(e.target.value)));
document.getElementById('todDawn').addEventListener('click', () => syncTod(0));
document.getElementById('todGold').addEventListener('click', () => syncTod(1));
document.getElementById('todNight').addEventListener('click', () => syncTod(2));
syncTod(1);

// Auto-orbit toggle
const orbitToggle = document.getElementById('orbitToggle');
orbitToggle.addEventListener('click', () => {
  const on = orbitToggle.getAttribute('aria-pressed') !== 'true';
  orbitToggle.setAttribute('aria-pressed', String(on));
  bazaar.setAutoOrbit(on);
});

// keep the nav pill in sync with the book's current section
const _origGo = bazaar.goToSection.bind(bazaar);
bazaar.goToSection = n => { _origGo(n); syncNav(n); };
syncNav(0);

// Back to cover
document.getElementById('backBtn').addEventListener('click', () => _origGo(0));

// clicking empty space deselects the shopper
window.addEventListener('keydown', e => {
  if (e.key === 'Escape') bazaar.crowd.select(-1);
});

import('./extras.js').then(m => m.default(bazaar, THREE, ME));