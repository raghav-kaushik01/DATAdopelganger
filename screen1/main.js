import * as THREE from 'three';

// ---- the canvas the grid will render into ----
const canvas = document.getElementById('bg');

// ---- renderer ----
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);

// ---- scene + fog ----
const scene = new THREE.Scene();
scene.fog = new THREE.Fog(0x0a0d16, 30, 80);

// ---- camera ----
const camera = new THREE.PerspectiveCamera(
  60,
  window.innerWidth / window.innerHeight,
  0.1,
  200
);
camera.position.set(0, 4, 14);
camera.lookAt(0, 0, 0);

// ---- lights ----
scene.add(new THREE.AmbientLight(0x6a7690, 1.2));
const dir = new THREE.DirectionalLight(0xfff0d8, 1.0);
dir.position.set(10, 18, 8);
scene.add(dir);

// ---- the grid ----
const grid = new THREE.GridHelper(120, 60, 0x2a3350, 0x182034);
scene.add(grid);

// ---- floating elemental cubes: fire, water, earth, air ----
const elements = [
  { color: 0xff6a2b, emissive: 0xb52a00, roughness: 0.6, opacity: 0.9 },   // fire
  { color: 0x2f9dff, emissive: 0x06356e, roughness: 0.15, opacity: 0.75 }, // water
  { color: 0x8a6a42, emissive: 0x1f2a10, roughness: 1.0, opacity: 1.0 },   // earth
  { color: 0xd9f4ff, emissive: 0x4a6a80, roughness: 0.3, opacity: 0.45 },  // air
].map((e) => new THREE.MeshStandardMaterial({ ...e, transparent: e.opacity < 1, flatShading: true }));
const box = new THREE.BoxGeometry(2, 2, 2);
const edges = new THREE.EdgesGeometry(box);
const edgeMat = new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.25 });
const group = new THREE.Group();
for (let i = 0; i < 12; i++) {
  const m = new THREE.Mesh(box, elements[i % 4]);
  m.add(new THREE.LineSegments(edges, edgeMat));
  m.position.set(
    (Math.random() - 0.5) * 40,
    Math.random() * 8 + 2,
    -Math.random() * 60
  );
  m.rotation.set(Math.random() * 3, Math.random() * 3, 0);
  group.add(m);
}
scene.add(group);

// ---- scroll mapping ----
function getScrollProgress() {
  const maxScroll =
    document.documentElement.scrollHeight - window.innerHeight;
  return maxScroll > 0 ? window.scrollY / maxScroll : 0;
}

function onScroll() {
  const progress = getScrollProgress();

  // camera dollies forward into the grid as you scroll
  camera.position.z = 14 - progress * 10;
  // slight vertical rise for a smoother feel
  camera.position.y = 4 + Math.sin(progress * Math.PI) * 2;
  // look ahead into the scene
  camera.lookAt(0, 1, -10 - progress * 10);

  // rotate the floating shapes slowly with scroll
  group.rotation.y = progress * 1.2;

  // brighten the grid a touch as you go deeper
  if (grid.material) {
    grid.material.opacity = 0.6 + progress * 0.4;
  }
}

window.addEventListener('scroll', onScroll, { passive: true });
onScroll(); // run once on load so the initial position is correct

// ---- render loop ----
function animate() {
  requestAnimationFrame(animate);
  group.children.forEach((m, i) => {
    m.rotation.x += 0.002;
    m.rotation.y += 0.003 + (i % 4) * 0.001;
  });
  renderer.render(scene, camera);
}
animate();

// ---- handle window resize ----
window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
  onScroll(); // recompute camera position after resize
});

// ---- fade-in reveal: show [data-reveal] elements when they enter the viewport ----
const io = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
      }
    });
  },
  { threshold: 0.25 }   // trigger when 25% of the element is visible
);

document.querySelectorAll('[data-reveal]').forEach((el) => io.observe(el));

// ---- form: collect all product launch inputs and go to the city ----
const launchBtn = document.getElementById('launch-btn');

function launch(page) {
  // every field must be filled and within its limits
  for (const id of ['startup', 'product', 'category', 'tagline', 'price', 'discount', 'segment', 'marketing', 'retention', 'subscription']) {
    const el = document.getElementById(id);
    el.required = true;
    el.setCustomValidity(el.value.trim() ? '' : 'Please fill in this field');
    if (!el.reportValidity()) return;
  }
  const data = {
    // identity / labels
    startup: document.getElementById('startup').value,
    product: document.getElementById('product').value,
    category: document.getElementById('category').value,
    tagline: document.getElementById('tagline').value,
    // simulation drivers
    price: parseFloat(document.getElementById('price').value) || 0,
    discount: parseFloat(document.getElementById('discount').value) || 0,
    segment: document.getElementById('segment').value,
    marketing: parseFloat(document.getElementById('marketing').value) || 1,
    retention: parseFloat(document.getElementById('retention').value) || 0,
    subscription: parseFloat(document.getElementById('subscription').value) || 0,
  };
  // save for the city page, then transition
  localStorage.setItem('launchData', JSON.stringify(data));
  console.log('Launching product:', data);
  window.location.href = page;
}
launchBtn.addEventListener('click', () => launch('city.html'));

console.log('3D grid rendered with scroll mapping + fade-in + form');