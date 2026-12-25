/**
 * Probe AI — Ultimate 3D Intelligence City Engine (Three.js + WebGL/Offline Fallback)
 * Features exponential delta-time smoothing, procedural studio reflections,
 * glowing architectural skyline, volumetric core beam, energy cascades, and 5 interactive platforms.
 */

const THREE_CDN = "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";

export const PLATFORMS = [
  {
    id: "candidates",
    title: "Candidate Intelligence",
    subtitle: "Profiles & Skill Extraction",
    bullets: ["Extract Information", "Analyze Skills", "Build Profile"],
    pos: [0, 3.1, -4.7],
    color: 0x00c99a,
  },
  {
    id: "evidence",
    title: "Evidence Verification",
    subtitle: "Repo & Git Forensics",
    bullets: ["Analyze Repositories", "Check Git History", "Validate Claims"],
    pos: [-5.4, 1.45, -1.6],
    color: 0x00afa8,
  },
  {
    id: "workspace",
    title: "AI Interview Agent",
    subtitle: "Live Copilot & Transcript",
    bullets: ["Generate Questions", "Assist Interview", "Analyze Answers"],
    pos: [5.4, 1.55, -1.5],
    color: 0x00e5c3,
  },
  {
    id: "report",
    title: "Evaluation Engine",
    subtitle: "Scoring & Citations",
    bullets: ["Score Responses", "Find Insights", "Generate Report"],
    pos: [-4.45, 0.78, 3.15],
    color: 0x00c99a,
  },
  {
    id: "compare",
    title: "Candidate Database",
    subtitle: "History & Ranking",
    bullets: ["Store Records", "Track History", "Compare Candidates"],
    pos: [4.45, 0.78, 3.15],
    color: 0x00afa8,
  },
];

export class ProbeCity3D {
  constructor(container, { onHover, onSelect, onHudUpdate, onFallback } = {}) {
    this.container = container;
    this.onHover = onHover || (() => {});
    this.onSelect = onSelect || (() => {});
    this.onHudUpdate = onHudUpdate || (() => {});
    this.onFallback = onFallback || (() => {});

    this.quality = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "reduced" : "high";
    this.paused = false;
    this.hoveredId = null;
    this.pointer = { x: 0, y: 0, ndcX: 0, ndcY: 0 };
    this.rafId = null;
    this.THREE = null;
    this.ready = false;
    this.disposed = false;
    this.elapsed = 0;
  }

  async init() {
    if (this.quality === "reduced" || !this._hasWebGL()) {
      this.onFallback("reduced-or-no-webgl");
      return false;
    }
    try {
      this.THREE = await import(THREE_CDN);
    } catch (_err) {
      this.onFallback("offline-fallback");
      return false;
    }
    if (this.disposed) return false;
    this._setupScene();
    this._buildEnvironment();
    this._buildCentralCore();
    this._buildPlatforms();
    this._buildBridgesAndFlows();
    this._bindEvents();
    this.ready = true;
    this._animate();
    return true;
  }

  _hasWebGL() {
    try {
      const c = document.createElement("canvas");
      return !!(window.WebGLRenderingContext && (c.getContext("webgl2") || c.getContext("webgl")));
    } catch (_e) {
      return false;
    }
  }

  _buildProceduralEnv() {
    const THREE = this.THREE;
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    const envScene = new THREE.Scene();
    envScene.background = new THREE.Color(0xdcf0f5);
    const topLight = new THREE.Mesh(
      new THREE.SphereGeometry(12, 16, 12),
      new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.BackSide })
    );
    const glowPanel = new THREE.Mesh(
      new THREE.PlaneGeometry(14, 14),
      new THREE.MeshBasicMaterial({ color: 0x62ffd9 })
    );
    glowPanel.position.set(0, 8, 0);
    glowPanel.rotation.x = Math.PI / 2;
    envScene.add(topLight, glowPanel);
    this.scene.environment = pmrem.fromScene(envScene, 0.04).texture;
    pmrem.dispose();
  }

  _setupScene() {
    const THREE = this.THREE;
    const w = this.container.clientWidth || window.innerWidth;
    const h = this.container.clientHeight || window.innerHeight;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0xeaf4f7);
    this.scene.fog = new THREE.FogExp2(0xeaf4f7, 0.021);

    this.camera = new THREE.PerspectiveCamera(41, w / h, 0.1, 160);
    this.cameraBase = new THREE.Vector3(0, 6.1, 14.9);
    this.camera.position.copy(this.cameraBase);
    this.cameraTarget = new THREE.Vector3(0, 1.35, -0.4);
    this.camera.lookAt(this.cameraTarget);

    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
    this.renderer.setSize(w, h);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, this.quality === "high" ? 2 : 1.25));
    this.renderer.shadowMap.enabled = this.quality === "high";
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.12;

    this.container.innerHTML = "";
    this.container.appendChild(this.renderer.domElement);

    this._buildProceduralEnv();

    const hemi = new THREE.HemisphereLight(0xffffff, 0xb2dae4, 1.2);
    this.scene.add(hemi);

    const sun = new THREE.DirectionalLight(0xffffff, 1.55);
    sun.position.set(11, 19, 13);
    if (this.quality === "high") {
      sun.castShadow = true;
      sun.shadow.mapSize.set(1024, 1024);
      sun.shadow.camera.near = 2;
      sun.shadow.camera.far = 45;
      const d = 15;
      sun.shadow.camera.left = -d;
      sun.shadow.camera.right = d;
      sun.shadow.camera.top = d;
      sun.shadow.camera.bottom = -d;
    }
    this.scene.add(sun);

    this.coreLight = new THREE.PointLight(0x00c99a, 4.2, 20, 1.5);
    this.coreLight.position.set(0, 2.8, 0);
    this.scene.add(this.coreLight);

    const cyanRim = new THREE.PointLight(0x00afa8, 2.6, 24, 1.4);
    cyanRim.position.set(-7, 4.5, -5);
    this.scene.add(cyanRim);

    this.raycaster = new THREE.Raycaster();
    this.clock = new THREE.Clock();
  }

  _buildEnvironment() {
    const THREE = this.THREE;

    // Reflective architectural floor with subtle water/glass sheen
    const floor = new THREE.Mesh(
      new THREE.CircleGeometry(46, 72),
      new THREE.MeshStandardMaterial({ color: 0xd8eef4, metalness: 0.52, roughness: 0.18 })
    );
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -0.5;
    floor.receiveShadow = true;
    this.scene.add(floor);

    // Concentric glowing floor rings
    const ringMat = new THREE.MeshBasicMaterial({ color: 0x00c99a, transparent: true, opacity: 0.28 });
    [3.8, 6.8, 10.2].forEach((r) => {
      const ring = new THREE.Mesh(new THREE.RingGeometry(r - 0.03, r + 0.03, 72), ringMat);
      ring.rotation.x = -Math.PI / 2;
      ring.position.y = -0.47;
      this.scene.add(ring);
    });

    const grid = new THREE.PolarGridHelper(24, 18, 8, 72, 0x00afa8, 0xb5dce6);
    grid.position.y = -0.48;
    grid.material.opacity = 0.28;
    grid.material.transparent = true;
    this.scene.add(grid);

    // Instanced futuristic city skyline + glowing cyan accent strips
    const towerCount = 80;
    const towerGeo = new THREE.BoxGeometry(1, 1, 1);
    const towerMat = new THREE.MeshStandardMaterial({
      color: 0xd2e8ef,
      metalness: 0.35,
      roughness: 0.28,
      transparent: true,
      opacity: 0.9,
    });
    const stripMat = new THREE.MeshBasicMaterial({ color: 0x00e5c3, transparent: true, opacity: 0.55 });
    const towers = new THREE.InstancedMesh(towerGeo, towerMat, towerCount);
    const strips = new THREE.InstancedMesh(new THREE.BoxGeometry(1.02, 0.08, 1.02), stripMat, towerCount);
    const dummy = new THREE.Object3D();

    for (let i = 0; i < towerCount; i++) {
      const angle = (i / towerCount) * Math.PI * 1.4 - Math.PI * 1.2;
      const radius = 14.5 + (i % 5) * 3.5;
      const h = 3.8 + ((i * 17) % 12);
      const w = 0.85 + (i % 3) * 0.55;
      const x = Math.cos(angle) * radius;
      const z = Math.sin(angle) * radius - 3.6;

      dummy.position.set(x, h / 2 - 0.5, z);
      dummy.scale.set(w, h, w);
      dummy.updateMatrix();
      towers.setMatrixAt(i, dummy.matrix);

      dummy.position.set(x, h - 0.75, z);
      dummy.scale.set(w, 1, w);
      dummy.updateMatrix();
      strips.setMatrixAt(i, dummy.matrix);
    }
    this.scene.add(towers, strips);

    // Stylized low-poly emerald trees on terraces
    const trunkMat = new THREE.MeshStandardMaterial({ color: 0x355c66, roughness: 0.8 });
    const leafMat = new THREE.MeshStandardMaterial({ color: 0x10a882, roughness: 0.5 });
    const treeSpots = [
      [-7.4, 0.2, 1.9], [-6.7, 0.2, 2.7], [7.4, 0.2, 1.8],
      [6.6, 0.2, 2.7], [-2.6, 0.2, -5.9], [2.6, 0.2, -5.9],
    ];
    for (const [tx, ty, tz] of treeSpots) {
      const g = new THREE.Group();
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.08, 0.42, 6), trunkMat);
      trunk.position.y = 0.21;
      const crown = new THREE.Mesh(new THREE.ConeGeometry(0.3, 0.7, 7), leafMat);
      crown.position.y = 0.68;
      g.add(trunk, crown);
      g.position.set(tx, ty - 0.45, tz);
      this.scene.add(g);
    }
  }

  _buildCentralCore() {
    const THREE = this.THREE;
    this.coreGroup = new THREE.Group();
    this.scene.add(this.coreGroup);

    const baseMat = new THREE.MeshStandardMaterial({ color: 0x102f36, metalness: 0.78, roughness: 0.18 });
    const trimMat = new THREE.MeshStandardMaterial({
      color: 0x00c99a,
      emissive: 0x00c99a,
      emissiveIntensity: 1.5,
      metalness: 0.3,
      roughness: 0.18,
    });

    const tier1 = new THREE.Mesh(new THREE.CylinderGeometry(2.8, 3.25, 0.46, 56), baseMat);
    tier1.position.y = -0.25;
    tier1.receiveShadow = true;
    const tier2 = new THREE.Mesh(new THREE.CylinderGeometry(2.1, 2.4, 0.42, 56), baseMat);
    tier2.position.y = 0.18;

    const glowRing1 = new THREE.Mesh(new THREE.TorusGeometry(2.44, 0.04, 12, 72), trimMat);
    glowRing1.rotation.x = Math.PI / 2;
    const glowRing2 = new THREE.Mesh(new THREE.TorusGeometry(1.94, 0.045, 12, 72), trimMat);
    glowRing2.rotation.x = Math.PI / 2;
    glowRing2.position.y = 0.42;

    // Soft vertical volumetric light beam
    const beamMat = new THREE.MeshBasicMaterial({
      color: 0x00ffc4,
      transparent: true,
      opacity: 0.09,
      side: THREE.DoubleSide,
      depthWrite: false,
    });
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(1.45, 1.9, 6.2, 32, 1, true), beamMat);
    beam.position.y = 3.2;

    this.coreGroup.add(tier1, tier2, glowRing1, glowRing2, beam);

    // Crystalline glass shell
    this.crystalGroup = new THREE.Group();
    this.crystalGroup.position.y = 2.4;
    this.coreGroup.add(this.crystalGroup);

    const glassMat = new THREE.MeshPhysicalMaterial({
      color: 0xc2fff2,
      metalness: 0.06,
      roughness: 0.06,
      transmission: 0.78,
      transparent: true,
      opacity: 0.8,
      ior: 1.48,
      thickness: 1.0,
    });
    this.crystalGroup.add(new THREE.Mesh(new THREE.IcosahedronGeometry(1.46, 0), glassMat));

    const wireMat = new THREE.MeshBasicMaterial({ color: 0x00ffc4, wireframe: true, transparent: true, opacity: 0.55 });
    this.crystalGroup.add(new THREE.Mesh(new THREE.IcosahedronGeometry(1.5, 0), wireMat));

    // Geometric Probe AI "P" emblem
    const emblemShape = new THREE.Shape();
    emblemShape.moveTo(-0.36, -0.58);
    emblemShape.lineTo(-0.36, 0.58);
    emblemShape.lineTo(0.26, 0.58);
    emblemShape.lineTo(0.52, 0.32);
    emblemShape.lineTo(0.52, -0.02);
    emblemShape.lineTo(0.26, -0.22);
    emblemShape.lineTo(-0.1, -0.22);
    emblemShape.lineTo(-0.1, -0.58);
    emblemShape.closePath();

    const hole = new THREE.Path();
    hole.moveTo(-0.1, 0.34);
    hole.lineTo(0.18, 0.34);
    hole.lineTo(0.26, 0.24);
    hole.lineTo(0.26, 0.06);
    hole.lineTo(-0.1, 0.06);
    hole.closePath();
    emblemShape.holes.push(hole);

    const emblemGeo = new THREE.ExtrudeGeometry(emblemShape, {
      depth: 0.24,
      bevelEnabled: true,
      bevelThickness: 0.04,
      bevelSize: 0.04,
    });
    emblemGeo.center();
    const emblemMat = new THREE.MeshStandardMaterial({
      color: 0x00f5ba,
      emissive: 0x00c99a,
      emissiveIntensity: 1.35,
      metalness: 0.45,
      roughness: 0.14,
    });
    this.emblem = new THREE.Mesh(emblemGeo, emblemMat);
    this.crystalGroup.add(this.emblem);

    const orbitMat = new THREE.MeshBasicMaterial({ color: 0x00e5c3, transparent: true, opacity: 0.58 });
    this.orbit1 = new THREE.Mesh(new THREE.TorusGeometry(2.1, 0.022, 10, 72), orbitMat);
    this.orbit1.rotation.set(Math.PI / 3, 0.3, 0);
    this.orbit2 = new THREE.Mesh(new THREE.TorusGeometry(2.42, 0.018, 10, 72), orbitMat);
    this.orbit2.rotation.set(-Math.PI / 3.4, -0.4, 0);
    this.crystalGroup.add(this.orbit1, this.orbit2);
  }

  _buildPlatforms() {
    const THREE = this.THREE;
    this.platformMeshes = new Map();
    this.platformPickables = [];

    const padMat = new THREE.MeshStandardMaterial({ color: 0x102f36, metalness: 0.72, roughness: 0.22 });
    const glassMat = new THREE.MeshStandardMaterial({ color: 0xeaf9fc, metalness: 0.25, roughness: 0.12, transparent: true, opacity: 0.9 });

    PLATFORMS.forEach((p, idx) => {
      const group = new THREE.Group();
      group.position.set(p.pos[0], p.pos[1], p.pos[2]);
      group.userData = { platformId: p.id, baseY: p.pos[1], currentHover: 0, phase: idx * 1.25 };

      const base = new THREE.Mesh(new THREE.CylinderGeometry(1.58, 1.82, 0.32, 40), padMat);
      base.castShadow = true;
      base.receiveShadow = true;
      const topPlate = new THREE.Mesh(new THREE.CylinderGeometry(1.44, 1.44, 0.06, 40), glassMat);
      topPlate.position.y = 0.18;

      const rimMat = new THREE.MeshStandardMaterial({
        color: p.color,
        emissive: p.color,
        emissiveIntensity: 1.15,
        roughness: 0.18,
      });
      const rim = new THREE.Mesh(new THREE.TorusGeometry(1.59, 0.036, 10, 56), rimMat);
      rim.rotation.x = Math.PI / 2;
      rim.position.y = 0.15;

      const hit = new THREE.Mesh(
        new THREE.CylinderGeometry(1.85, 1.85, 2.3, 16),
        new THREE.MeshBasicMaterial({ visible: false })
      );
      hit.position.y = 0.9;
      hit.userData = { platformId: p.id };
      this.platformPickables.push(hit);

      group.add(base, topPlate, rim, hit);

      const accentMat = new THREE.MeshStandardMaterial({
        color: 0x00e5c3,
        emissive: 0x00c99a,
        emissiveIntensity: 0.9,
        metalness: 0.35,
        roughness: 0.18,
      });

      if (p.id === "candidates") {
        const frame = new THREE.Mesh(new THREE.BoxGeometry(1.32, 0.92, 0.08), glassMat);
        frame.position.set(0, 0.95, 0);
        for (let b = 0; b < 3; b++) {
          const bar = new THREE.Mesh(new THREE.BoxGeometry(0.75 - b * 0.15, 0.09, 0.12), accentMat);
          bar.position.set(-0.15, 1.12 - b * 0.2, 0.06);
          group.add(bar);
        }
        group.add(frame);
      } else if (p.id === "evidence") {
        const slab = new THREE.Mesh(new THREE.BoxGeometry(1.25, 0.85, 0.08), padMat);
        slab.position.set(-0.15, 0.9, 0);
        const crystal = new THREE.Mesh(new THREE.OctahedronGeometry(0.36, 0), accentMat);
        crystal.position.set(0.55, 0.85, 0.3);
        group.add(slab, crystal);
      } else if (p.id === "workspace") {
        const head = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.64, 0.66), glassMat);
        head.position.set(0, 0.92, 0);
        const visor = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.22, 0.08), padMat);
        visor.position.set(0, 0.94, 0.32);
        const eyeL = new THREE.Mesh(new THREE.SphereGeometry(0.065, 12, 12), accentMat);
        eyeL.position.set(-0.15, 0.94, 0.37);
        const eyeR = eyeL.clone();
        eyeR.position.x = 0.15;
        const antenna = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.28, 8), padMat);
        antenna.position.set(0, 1.38, 0);
        const tip = new THREE.Mesh(new THREE.SphereGeometry(0.06, 10, 10), accentMat);
        tip.position.set(0, 1.54, 0);
        group.add(head, visor, eyeL, eyeR, antenna, tip);
        this.waveBars = [];
        for (let w = 0; w < 5; w++) {
          const wb = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.3, 0.08), accentMat);
          wb.position.set(-0.36 + w * 0.18, 0.42, 0.65);
          group.add(wb);
          this.waveBars.push(wb);
        }
      } else if (p.id === "report") {
        for (let c = 0; c < 4; c++) {
          const h = 0.28 + c * 0.18;
          const col = new THREE.Mesh(new THREE.BoxGeometry(0.18, h, 0.18), accentMat);
          col.position.set(-0.5 + c * 0.26, 0.2 + h / 2, 0.25);
          group.add(col);
        }
        const gauge = new THREE.Mesh(new THREE.TorusGeometry(0.36, 0.06, 10, 32, Math.PI * 1.65), accentMat);
        gauge.position.set(0.45, 0.85, -0.1);
        group.add(gauge);
      } else if (p.id === "compare") {
        for (let d = 0; d < 3; d++) {
          const disc = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.55, 0.16, 24), d === 2 ? accentMat : padMat);
          disc.position.set(0, 0.42 + d * 0.26, 0);
          group.add(disc);
        }
      }

      this.scene.add(group);
      this.platformMeshes.set(p.id, { group, rimMat, data: p });
    });
  }

  _buildBridgesAndFlows() {
    const THREE = this.THREE;
    this.flows = [];
    const origin = new THREE.Vector3(0, 0.45, 0);

    PLATFORMS.forEach((p) => {
      const target = new THREE.Vector3(p.pos[0], p.pos[1] + 0.1, p.pos[2]);
      const mid = origin.clone().lerp(target, 0.5);
      mid.y += 0.45;
      const curve = new THREE.QuadraticBezierCurve3(origin, mid, target);

      const tubeGeo = new THREE.TubeGeometry(curve, 32, 0.048, 8, false);
      const tubeMat = new THREE.MeshBasicMaterial({ color: 0x00c99a, transparent: true, opacity: 0.42 });
      const bridge = new THREE.Mesh(tubeGeo, tubeMat);
      this.scene.add(bridge);

      const packets = [];
      for (let i = 0; i < 4; i++) {
        const packet = new THREE.Mesh(
          new THREE.SphereGeometry(0.085, 10, 10),
          new THREE.MeshBasicMaterial({ color: 0x6bffdf })
        );
        this.scene.add(packet);
        packets.push({ mesh: packet, offset: i / 4 });
      }
      this.flows.push({ id: p.id, curve, tubeMat, packets });
    });
  }

  _bindEvents() {
    this._onResize = () => {
      if (!this.renderer || !this.camera) return;
      const w = this.container.clientWidth || window.innerWidth;
      const h = this.container.clientHeight || window.innerHeight;
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(w, h);
    };
    this._onMove = (e) => {
      const rect = this.container.getBoundingClientRect();
      const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      const ny = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      this.pointer = { x: nx, y: ny, ndcX: nx, ndcY: ny };
    };
    this._onClick = () => {
      if (this.hoveredId) this.onSelect(this.hoveredId);
    };
    window.addEventListener("resize", this._onResize);
    this.container.addEventListener("pointermove", this._onMove);
    this.container.addEventListener("click", this._onClick);
  }

  highlightPlatform(id) {
    this.hoveredId = id;
    this.onHover(id);
  }

  setPaused(paused) {
    this.paused = paused;
    if (!paused && this.ready && !this.rafId) {
      this.clock.getDelta();
      this._animate();
    }
  }

  _animate() {
    if (this.disposed || this.paused) {
      this.rafId = null;
      return;
    }
    this.rafId = requestAnimationFrame(() => this._animate());

    const dt = Math.min(this.clock.getDelta(), 0.05);
    this.elapsed += dt;
    const t = this.elapsed;
    const smooth = 1 - Math.exp(-5.5 * dt);

    // Buttery damped camera parallax
    const targetCamX = this.pointer.x * 1.25;
    const targetCamY = this.cameraBase.y + this.pointer.y * 0.48;
    this.camera.position.x += (targetCamX - this.camera.position.x) * smooth;
    this.camera.position.y += (targetCamY - this.camera.position.y) * smooth;
    this.camera.lookAt(this.cameraTarget);

    if (this.crystalGroup) {
      this.crystalGroup.position.y = 2.4 + Math.sin(t * 1.15) * 0.12;
      this.crystalGroup.rotation.y = t * 0.24;
      this.emblem.rotation.y = -t * 0.14;
      this.orbit1.rotation.z = t * 0.52;
      this.orbit2.rotation.z = -t * 0.4;
      this.coreLight.intensity = 3.9 + Math.sin(t * 2.0) * 0.45;
    }

    if (this.raycaster && this.platformPickables.length) {
      this.raycaster.setFromCamera({ x: this.pointer.ndcX, y: this.pointer.ndcY }, this.camera);
      const hits = this.raycaster.intersectObjects(this.platformPickables, false);
      const hitId = hits.length ? hits[0].object.userData.platformId : null;
      if (hitId !== this.hoveredId) {
        this.hoveredId = hitId;
        this.container.style.cursor = hitId ? "pointer" : "default";
        this.onHover(hitId);
      }
    }

    const w = this.container.clientWidth || window.innerWidth;
    const h = this.container.clientHeight || window.innerHeight;
    const hudPositions = {};

    this.platformMeshes.forEach(({ group, rimMat }, id) => {
      const targetHover = this.hoveredId === id ? 1 : 0;
      group.userData.currentHover += (targetHover - group.userData.currentHover) * smooth;
      const hv = group.userData.currentHover;

      group.position.y = group.userData.baseY + Math.sin(t * 1.1 + group.userData.phase) * 0.1 + hv * 0.22;
      rimMat.emissiveIntensity = 1.1 + hv * 1.5;

      const anchor = group.position.clone();
      anchor.y += 1.65;
      anchor.project(this.camera);
      hudPositions[id] = {
        x: (anchor.x * 0.5 + 0.5) * w,
        y: (-anchor.y * 0.5 + 0.5) * h,
        visible: anchor.z < 1,
      };
    });

    if (this.waveBars) {
      this.waveBars.forEach((bar, i) => {
        bar.scale.y = 0.55 + Math.abs(Math.sin(t * 4.2 + i * 0.9)) * 1.35;
      });
    }

    this.flows.forEach((flow) => {
      const isHovered = this.hoveredId === flow.id;
      flow.tubeMat.opacity += ((isHovered ? 0.92 : 0.38) - flow.tubeMat.opacity) * smooth;
      const speed = isHovered ? 0.52 : 0.26;
      flow.packets.forEach((pkt) => {
        const u = (t * speed + pkt.offset) % 1;
        flow.curve.getPointAt(u, pkt.mesh.position);
      });
    });

    this.renderer.render(this.scene, this.camera);
    this.onHudUpdate(hudPositions);
  }

  dispose() {
    this.disposed = true;
    if (this.rafId) cancelAnimationFrame(this.rafId);
    window.removeEventListener("resize", this._onResize);
    this.container.removeEventListener("pointermove", this._onMove);
    this.container.removeEventListener("click", this._onClick);
    if (this.renderer) this.renderer.dispose();
  }
}


/** Lightweight procedural 3D penguin assistant. Uses the existing Three.js CDN and falls back to the CSS figure. */
export class ProbePenguin3D {
  constructor(canvas) {
    this.canvas = canvas;
    this.state = "idle";
    this.time = 0;
    this.visible = false;
    this.disposed = false;
    this.rafId = null;
  }

  async init() {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches || !window.WebGLRenderingContext) return false;
    try {
      this.THREE = await import(THREE_CDN);
      if (this.disposed) return false;
      this.scene = new this.THREE.Scene();
      this.camera = new this.THREE.PerspectiveCamera(33, 1, 0.1, 30);
      this.camera.position.set(0, 1.55, 5.9);
      this.camera.lookAt(0, 1.15, 0);
      this.renderer = new this.THREE.WebGLRenderer({
        canvas: this.canvas,
        alpha: true,
        antialias: true,
        powerPreference: "low-power",
      });
      this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
      this.renderer.setClearColor(0x000000, 0);
      this.renderer.outputColorSpace = this.THREE.SRGBColorSpace;
      this.scene.add(new this.THREE.HemisphereLight(0xb9efff, 0x071321, 2.0));
      const key = new this.THREE.DirectionalLight(0xe2f8ff, 3.1);
      key.position.set(-3, 5, 5);
      this.scene.add(key);
      const rim = new this.THREE.PointLight(0x42d6e8, 12, 8);
      rim.position.set(2, 2.6, -1.3);
      this.scene.add(rim);
      const fill = new this.THREE.PointLight(0x57dccb, 5, 5);
      fill.position.set(-2, 1.6, 2);
      this.scene.add(fill);
      this._buildBody();
      this._watchSize();
      this._watchVisibility();
      this._animate();
      return true;
    } catch (_error) {
      this.renderer?.dispose();
      return false;
    }
  }

  _material(color, roughness = 0.34, metalness = 0.08) {
    return new this.THREE.MeshStandardMaterial({
      color,
      roughness,
      metalness,
      emissive: color === 0x102f43 ? 0x061b2a : 0x000000,
      emissiveIntensity: 0.35,
    });
  }

  _ellipsoid(parent, material, scale, position) {
    const mesh = new this.THREE.Mesh(new this.THREE.SphereGeometry(1, 32, 24), material);
    mesh.scale.set(...scale);
    mesh.position.set(...position);
    parent.add(mesh);
    return mesh;
  }

  _buildBody() {
    const T = this.THREE;
    this.root = new T.Group();
    this.root.position.y = 0.18;
    this.scene.add(this.root);

    const dark = this._material(0x102f43, 0.27, 0.12);
    const white = this._material(0xeaf7f5, 0.42, 0.02);
    const orange = new T.MeshStandardMaterial({ color: 0xffb861, roughness: 0.36, metalness: 0.03 });
    const cyan = new T.MeshStandardMaterial({ color: 0x37d9d0, roughness: 0.25, metalness: 0.25, emissive: 0x087c78, emissiveIntensity: 0.7 });

    this.body = this._ellipsoid(this.root, dark, [0.67, 0.94, 0.52], [0, 0.92, 0]);
    this.belly = this._ellipsoid(this.root, white, [0.48, 0.68, 0.21], [0, 0.88, 0.405]);

    this.headPivot = new T.Group();
    this.headPivot.position.set(0, 1.75, 0.02);
    this.root.add(this.headPivot);
    this._ellipsoid(this.headPivot, dark, [0.53, 0.51, 0.45], [0, 0.05, 0]);
    this._ellipsoid(this.headPivot, white, [0.39, 0.32, 0.12], [0, -0.01, 0.378]);

    const eyeDark = new T.MeshStandardMaterial({ color: 0x061722, roughness: 0.18, metalness: 0.18, emissive: 0x0a3240, emissiveIntensity: 0.6 });
    const eyeGlow = new T.MeshBasicMaterial({ color: 0x77fff3 });
    [-0.17, 0.17].forEach((x) => {
      this._ellipsoid(this.headPivot, eyeDark, [0.058, 0.071, 0.032], [x, 0.035, 0.49]);
      this._ellipsoid(this.headPivot, eyeGlow, [0.016, 0.016, 0.012], [x + 0.012, 0.058, 0.517]);
    });

    this.beak = new T.Mesh(new T.ConeGeometry(0.115, 0.2, 5), orange);
    this.beak.rotation.x = Math.PI / 2;
    this.beak.position.set(0, -0.13, 0.5);
    this.headPivot.add(this.beak);

    this.wings = [];
    [-1, 1].forEach((side) => {
      const wing = this._ellipsoid(this.root, dark, [0.2, 0.54, 0.22], [side * 0.61, 0.93, 0.02]);
      wing.rotation.z = side * -0.16;
      this.wings.push({ mesh: wing, side });
    });

    [-0.28, 0.28].forEach((x) => {
      const foot = this._ellipsoid(this.root, orange, [0.24, 0.09, 0.31], [x, 0.1, 0.1]);
      foot.rotation.y = x < 0 ? -0.15 : 0.15;
    });

    const chestCore = new T.Mesh(new T.OctahedronGeometry(0.105, 0), cyan);
    chestCore.position.set(0, 0.9, 0.61);
    chestCore.rotation.y = Math.PI / 4;
    this.root.add(chestCore);

    const halo = new T.Mesh(
      new T.TorusGeometry(0.91, 0.012, 8, 80),
      new T.MeshBasicMaterial({ color: 0x43d7da, transparent: true, opacity: 0.48 })
    );
    halo.rotation.x = Math.PI / 2;
    halo.position.y = 0.05;
    this.root.add(halo);

    const shadow = new T.Mesh(
      new T.CircleGeometry(0.88, 48),
      new T.MeshBasicMaterial({ color: 0x02101b, transparent: true, opacity: 0.32, depthWrite: false })
    );
    shadow.rotation.x = -Math.PI / 2;
    shadow.position.set(0, 0.015, 0);
    shadow.scale.set(1.18, 0.48, 1);
    this.scene.add(shadow);
  }

  setState(state) {
    this.state = state || "idle";
  }

  _watchSize() {
    const resize = () => {
      const rect = this.canvas.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      this.camera.aspect = rect.width / rect.height;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(Math.round(rect.width), Math.round(rect.height), false);
    };
    this.resizeObserver = new ResizeObserver(resize);
    this.resizeObserver.observe(this.canvas);
    resize();
  }

  _watchVisibility() {
    if (!("IntersectionObserver" in window)) {
      this.visible = true;
      return;
    }
    this.intersection = new IntersectionObserver((entries) => {
      this.visible = entries.some((entry) => entry.isIntersecting);
    }, { threshold: 0.01 });
    this.intersection.observe(this.canvas);
  }

  _animate = () => {
    if (this.disposed) return;
    this.rafId = requestAnimationFrame(this._animate);
    if (!this.visible || document.hidden) return;

    this.time += 0.016;
    const t = this.time;
    const listening = this.state === "listening";
    const thinking = this.state === "thinking";
    const speaking = this.state === "speaking";
    const success = this.state === "success";
    const warning = this.state === "warning";
    const breathe = Math.sin(t * 1.3) * 0.025;
    this.root.position.y = 0.18 + Math.sin(t * 1.05) * 0.045;
    this.root.rotation.y = Math.sin(t * 0.48) * (listening ? 0.17 : 0.06);
    this.body.scale.y = 0.94 + breathe;
    this.headPivot.rotation.z += (((thinking ? -0.18 : warning ? 0.11 : 0) + Math.sin(t * (listening ? 1.3 : 0.55)) * (listening ? 0.06 : 0.025)) - this.headPivot.rotation.z) * 0.08;
    this.headPivot.rotation.y += ((listening ? 0.18 : Math.sin(t * 0.7) * 0.035) - this.headPivot.rotation.y) * 0.06;
    this.beak.scale.y = speaking ? 1 + Math.abs(Math.sin(t * 8)) * 0.5 : 1;
    this.wings.forEach(({ mesh, side }) => {
      const target = success ? side * -0.52 : (listening && side < 0 ? -0.12 : side * -0.16);
      mesh.rotation.z += (target - mesh.rotation.z) * 0.09;
    });
    this.renderer.render(this.scene, this.camera);
  };

  dispose() {
    this.disposed = true;
    if (this.rafId) cancelAnimationFrame(this.rafId);
    this.resizeObserver?.disconnect();
    this.intersection?.disconnect();
    this.renderer?.dispose();
    this.scene?.traverse((object) => {
      object.geometry?.dispose?.();
      if (Array.isArray(object.material)) object.material.forEach((material) => material.dispose());
      else object.material?.dispose?.();
    });
  }
}
