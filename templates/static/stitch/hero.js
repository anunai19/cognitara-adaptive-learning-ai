/* Cognitara 3D Knowledge Core - local adaptation of Stitch Three.js hero.
   Uses local three.min.js (r125). No external network required. */
(function () {
  "use strict";
  function initHero(containerId) {
    var container = document.getElementById(containerId || "cognitara-3d-hero");
    if (!container || typeof THREE === "undefined") return;
    if (container.dataset.initialized === "1") return;
    container.dataset.initialized = "1";

    var width = container.clientWidth || 320;
    var height = container.clientHeight || 280;
    var scene = new THREE.Scene();
    var camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
    camera.position.z = 4.8;

    var renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.domElement.style.display = "block";
    renderer.domElement.style.width = "100%";
    renderer.domElement.style.height = "100%";
    container.appendChild(renderer.domElement);

    scene.add(new THREE.AmbientLight(0xffffff, 0.8));
    var cyanLight = new THREE.PointLight(0x06b6d4, 3.5, 50);
    cyanLight.position.set(4, 3, 4);
    scene.add(cyanLight);
    var purpleLight = new THREE.PointLight(0x8b5cf6, 3.5, 50);
    purpleLight.position.set(-4, -3, 3);
    scene.add(purpleLight);

    var brainGroup = new THREE.Group();
    scene.add(brainGroup);

    var coreGeo = new THREE.IcosahedronGeometry(1.35, 1);
    var coreMat = new THREE.MeshPhongMaterial({
      color: 0x0f172a, emissive: 0x312e81, specular: 0x06b6d4,
      shininess: 90, transparent: true, opacity: 0.85
    });
    var coreMesh = new THREE.Mesh(coreGeo, coreMat);
    brainGroup.add(coreMesh);

    var wireMat = new THREE.MeshBasicMaterial({ color: 0x38bdf8, wireframe: true, transparent: true, opacity: 0.45 });
    var wireMesh = new THREE.Mesh(coreGeo, wireMat);
    wireMesh.scale.set(1.02, 1.02, 1.02);
    brainGroup.add(wireMesh);

    var ring1 = new THREE.Mesh(new THREE.TorusGeometry(2.0, 0.02, 16, 100), new THREE.MeshBasicMaterial({ color: 0x06b6d4, transparent: true, opacity: 0.6 }));
    ring1.rotation.x = Math.PI / 3;
    brainGroup.add(ring1);
    var ring2 = new THREE.Mesh(new THREE.TorusGeometry(2.3, 0.015, 16, 100), new THREE.MeshBasicMaterial({ color: 0xa855f7, transparent: true, opacity: 0.5 }));
    ring2.rotation.y = Math.PI / 4;
    brainGroup.add(ring2);

    var particlesCount = 70;
    var pGeo = new THREE.BufferGeometry();
    var pPos = new Float32Array(particlesCount * 3);
    for (var i = 0; i < particlesCount * 3; i += 3) {
      var r = 1.4 + Math.random() * 1.5;
      var theta = Math.random() * Math.PI * 2;
      var phi = Math.acos((Math.random() * 2) - 1);
      pPos[i] = r * Math.sin(phi) * Math.cos(theta);
      pPos[i + 1] = r * Math.sin(phi) * Math.sin(theta);
      pPos[i + 2] = r * Math.cos(phi);
    }
    pGeo.setAttribute("position", new THREE.BufferAttribute(pPos, 3));
    var particles = new THREE.Points(pGeo, new THREE.PointsMaterial({ color: 0x67e8f9, size: 0.06, transparent: true, opacity: 0.8 }));
    brainGroup.add(particles);

    var mouseX = 0, mouseY = 0;
    window.addEventListener("pointermove", function (e) {
      mouseX = (e.clientX / window.innerWidth) * 2 - 1;
      mouseY = -(e.clientY / window.innerHeight) * 2 + 1;
    });

    var clock = new THREE.Clock();
    var disposed = false;
    function animate() {
      if (disposed) return;
      requestAnimationFrame(animate);
      var t = clock.getElapsedTime();
      coreMesh.rotation.y = t * 0.25; coreMesh.rotation.x = t * 0.15;
      wireMesh.rotation.y = t * 0.25; wireMesh.rotation.x = t * 0.15;
      ring1.rotation.z = t * 0.35; ring2.rotation.x = t * -0.25;
      particles.rotation.y = t * -0.15;
      brainGroup.rotation.y += (mouseX * 0.5 - brainGroup.rotation.y) * 0.05;
      brainGroup.rotation.x += (-mouseY * 0.3 - brainGroup.rotation.x) * 0.05;
      renderer.render(scene, camera);
    }
    animate();

    window.addEventListener("resize", function () {
      if (disposed) return;
      var w = container.clientWidth || window.innerWidth;
      var h = container.clientHeight || 280;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    });
  }

  function initAll() { initHero("cognitara-3d-hero"); initHero("cognitara-3d-hero-dash"); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initAll);
  else initAll();
  window.CognitaraHero = { init: initHero, initAll: initAll };
})();
