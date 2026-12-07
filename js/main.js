// Minimal three.js setup: the key elements every scene needs.
import * as THREE from 'three';

// 1. Scene - container for all 3D objects.
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0b0e14);

// 2. Camera - defines the projection from 3D space to the screen.
const camera = new THREE.PerspectiveCamera(
  75,
  window.innerWidth / window.innerHeight,
  0.1,
  1000
);
camera.position.z = 3;

// 3. Renderer - draws the scene into the canvas with WebGL.
const canvas = document.getElementById('scene');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

// 4. Geometry + Material + Mesh - the visible object.
const geometry = new THREE.BoxGeometry(1, 1, 1);
const material = new THREE.MeshStandardMaterial({ color: 0x44aa88 });
const cube = new THREE.Mesh(geometry, material);
scene.add(cube);

// 5. Light - MeshStandardMaterial needs light to be visible.
const keyLight = new THREE.DirectionalLight(0xffffff, 2);
keyLight.position.set(2, 3, 4);
scene.add(keyLight);
scene.add(new THREE.AmbientLight(0xffffff, 0.4));

// 6. Animation loop - update state, then render every frame.
function animate() {
  requestAnimationFrame(animate);
  cube.rotation.x += 0.01;
  cube.rotation.y += 0.01;
  renderer.render(scene, camera);
}
animate();

// 7. Resize handling - keep camera and renderer in sync with the viewport.
window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});
