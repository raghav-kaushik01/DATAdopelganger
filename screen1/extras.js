// Extra scenery + HUD on top of city.js
export default function extras(app, THREE, ME) {
  const scene = app.scene, $ = id => document.getElementById(id);
  const add = (geo, mat, x = 0, y = 0, z = 0, parent = scene) => {
    const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); parent.add(m); return m;
  };
  const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: .85, ...o });

  // buildings with lit windows
  const cv = document.createElement('canvas'); cv.width = 128; cv.height = 256;
  const c = cv.getContext('2d');
  c.fillStyle = '#4a3560'; c.fillRect(0, 0, 128, 256);
  for (let y = 16; y < 240; y += 32) for (let x = 12; x < 120; x += 28) {
    c.fillStyle = Math.random() < .75 ? '#ffd9a0' : '#2a1d3d'; c.fillRect(x, y, 13, 20);
  }
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
  const wall = std('#ffffff', { map: tex, emissiveMap: tex, emissive: '#ffffff', emissiveIntensity: .35 });
  for (let i = 0; i < 30; i++) {
    const a = i / 30 * Math.PI * 2, h = 8 + Math.random() * 6;
    add(new THREE.BoxGeometry(5.4, h, 2), wall, Math.sin(a) * 27, h / 2, Math.cos(a) * 27).rotation.y = a;
  }

  // string lights
  const pts = [];
  for (let i = 0; i < 12; i++) {
    const p = k => { const a = k / 12 * Math.PI * 2 + .25; return new THREE.Vector3(Math.sin(a) * 13.5, 2.5, Math.cos(a) * 13.5); };
    for (let j = 0; j < 14; j++) {
      const v = p(i).lerp(p(i + 1), j / 14); v.y += 1 - Math.sin(Math.PI * j / 14) * .8; pts.push(v);
    }
  }
  scene.add(new THREE.Points(new THREE.BufferGeometry().setFromPoints(pts),
    new THREE.PointsMaterial({ color: '#ffd27a', size: .17 })));

  // umbrellas
  const pole = std('#4d3527');
  ['#e85d8a', '#f2c94c', '#3fb8a8', '#8f73e0', '#e8914a', '#e85d8a'].forEach((col, i) => {
    const a = i / 6 * Math.PI * 2, x = Math.sin(a) * 11.8, z = Math.cos(a) * 11.8;
    add(new THREE.CylinderGeometry(.05, .05, 2.4), pole, x, 1.2, z);
    add(new THREE.ConeGeometry(1.2, .55, 10), std(col), x, 2.6, z);
  });

  // glowing platform + network arcs in the section colour
  const glow = std('#ffffff', { emissiveIntensity: .7 });
  add(new THREE.CylinderGeometry(3, 3.2, .22, 64), std('#d9cfe6'), 0, .11, 0);
  add(new THREE.TorusGeometry(2.6, .07, 8, 96), glow, 0, .26, 0).rotation.x = Math.PI / 2;
  const lineMat = new THREE.LineBasicMaterial({ transparent: true, opacity: .4, blending: THREE.AdditiveBlending });
  for (let i = 0; i < 14; i++) {
    const a = i / 14 * Math.PI * 2, r = 6 + Math.random() * 4;
    const curve = new THREE.QuadraticBezierCurve3(new THREE.Vector3(0, .4, 0),
      new THREE.Vector3(Math.sin(a) * r / 2, 4.5, Math.cos(a) * r / 2), new THREE.Vector3(Math.sin(a) * r, .2, Math.cos(a) * r));
    scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(curve.getPoints(32)), lineMat));
  }

  // story card, pager, live stats
  const text = [
    ['Meet your customers’ doppelgängers', 'Test products, prices and strategies on a crowd that doesn’t exist.', 'Data Doppelgänger learns the statistics and behaviour of a real dataset, then generates a synthetic population that mimics it, so no real customer data is touched.'],
    ['Data Intelligence Engine', 'First, understand the real market.', 'Stage 1 ingests a real CSV and learns column types, data quality, distributions and relationships, then summarises them in plain language.'],
    ['Synthetic Population Engine', 'Then, grow a crowd of artificial people.', 'A Gaussian-copula approach reproduces the real distributions and dependencies, and can generate specific subgroups on demand.'],
    ['Evaluation & Trust Engine', 'Weigh it: can we trust the twins?', 'Synthetic data is compared with the real data on fidelity, ML utility, privacy and fairness, then rolled into one trust score.'],
    ['Business Simulation', 'Finally, open the shop and run the experiment.', 'Segmentation, pricing tests, churn prediction and Monte-Carlo what-if scenarios on the trusted synthetic population.'],
    ['Bring the bazaar to your machine', 'Python 3.10+, CPU only, any OS.', 'Clone the repository, create a virtual environment, install the requirements and run any stage on its own.']
  ];
  const ui = (id, html = '') => { const e = document.createElement('div'); e.id = id; e.className = 'glass-soft'; e.innerHTML = html; document.body.appendChild(e); return e; };
  const card = ui('story'), pager = ui('pager'), stats = ui('stats');
  const go = n => app.goToSection(Math.max(0, Math.min(ME.length - 1, n)));
  const show = n => {
    const [h, s, p] = text[n];
    card.innerHTML = `<small>Page ${n + 1} / ${ME.length}</small><h2>${h}</h2><i>${s}</i><p>${p}</p><button data-go="${(n + 1) % ME.length}">${n === ME.length - 1 ? 'Back to cover' : 'Turn the page →'}</button>`;
    pager.innerHTML = `<button data-go="${n - 1}" aria-label="Previous">←</button>${ME.map((_, i) => `<span data-go="${i}" class="${i === n ? 'on' : ''}"></span>`).join('')}<button data-go="${n + 1}" aria-label="Next">→</button>`;
    document.documentElement.style.setProperty('--accent', ME[n].accent);
    glow.color.set(ME[n].accent); glow.emissive.set(ME[n].accent); lineMat.color.set(ME[n].accent);
  };
  [card, pager].forEach(el => el.onclick = e => e.target.dataset.go !== undefined && go(+e.target.dataset.go));
  const setSection = app.book.setSection.bind(app.book);
  app.book.setSection = (n, ...r) => { setSection(n, ...r); show(n); };
  addEventListener('keydown', e => {
    if (e.target.tagName === 'INPUT') return;
    if (e.key === 'ArrowRight') go(app.section + 1);
    if (e.key === 'ArrowLeft') go(app.section - 1);
  });
  setInterval(() => {
    const s = app.crowd.stats;
    stats.innerHTML = [['Synthetic customers', '5,000'], ['Purchases', s.purchases], ['Revenue', '₹' + s.revenue.toLocaleString('en-IN')], ['Avg basket', '₹' + Math.round(s.revenue / (s.purchases || 1))]]
      .map(([k, v]) => `<div>${k}<b>${v}</b></div>`).join('');
  }, 500);

  // higher camera, scene shifted right of the card
  const view = app.viewFor.bind(app);
  app.viewFor = n => { const v = view(n); return { ...v, dist: v.dist + 3, height: v.height + 4 }; };
  const offset = () => innerWidth > 820
    ? app.camera.setViewOffset(innerWidth, innerHeight, -innerWidth * .12, 0, innerWidth, innerHeight)
    : app.camera.clearViewOffset();
  addEventListener('resize', offset); offset();
  app.startCinematic = () => {}; app.cinematic = false;
  document.querySelector('#popSeg [data-mode="twins"]').click();
  const link = document.createElement('a'); link.href = 'results.html'; link.textContent = 'Show results'; link.className = 'results-link';
  document.body.appendChild(link);
  show(0); app.flyTo(app.viewFor(0));
  const r = $('todRange'); r.value = 1.8; r.dispatchEvent(new Event('input'));
}