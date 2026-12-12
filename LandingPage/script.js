/* AI Gym Coach — interactions */
const STREAMLIT_APP_URL = "https://ai-realtime-gym-coach.streamlit.app/";
document.querySelectorAll("[data-app-launch]").forEach((link) => {
  link.href = STREAMLIT_APP_URL;
});

document.documentElement.classList.add("js");
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;

/* scroll progress + cursor spotlight */
const bar = document.getElementById("progress");
addEventListener("scroll", () => {
  const h = document.documentElement;
  bar.style.width = (h.scrollTop / (h.scrollHeight - h.clientHeight)) * 100 + "%";
}, { passive: true });
addEventListener("pointermove", (e) => {
  document.body.style.setProperty("--mx", e.clientX + "px");
  document.body.style.setProperty("--my", e.clientY + "px");
});

/* reveal on scroll (staggered within a group) */
const io = new IntersectionObserver((entries) => {
  entries.forEach((en) => {
    if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); }
  });
}, { threshold: 0.15 });
document.querySelectorAll(".reveal").forEach((el, i) => {
  el.style.setProperty("--d", (i % 4) * 0.08 + "s");
  io.observe(el);
});

/* count-up metrics */
document.querySelectorAll("[data-count]").forEach((el) => {
  const end = +el.dataset.count, t0 = performance.now(), dur = 1400;
  const tick = (t) => {
    const p = Math.min((t - t0) / dur, 1);
    el.textContent = Math.round(end * (1 - Math.pow(1 - p, 3)));
    if (p < 1) requestAnimationFrame(tick);
  };
  reduce ? (el.textContent = end) : requestAnimationFrame(tick);
});

/* scanner reveal: beam travels the real image height */
const setBeamHeight = () => document.querySelectorAll(".card-img-wrap").forEach((w) => w.style.setProperty("--h", w.clientHeight + "px"));
setBeamHeight(); addEventListener("resize", setBeamHeight);

/* 3D tilt + light on gallery cards */
document.querySelectorAll("[data-tilt]").forEach((card) => {
  const inner = card.querySelector(".card-inner");
  card.addEventListener("pointermove", (e) => {
    const r = card.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
    if (!reduce) card.style.transform = `rotateY(${(x - 0.5) * 10}deg) rotateX(${(0.5 - y) * 10}deg) translateY(-6px)`;
    inner.style.setProperty("--gx", x * 100 + "%");
    inner.style.setProperty("--gy", y * 100 + "%");
  });
  card.addEventListener("pointerleave", () => (card.style.transform = ""));
});

/* ---------- Live pose HUD: animated squat skeleton ---------- */
(() => {
  const cv = document.getElementById("pose");
  const ctx = cv.getContext("2d");
  const $ = (id) => document.getElementById(id);
  const ui = { reps: $("reps"), angle: $("angle"), depth: $("depth"), fb: $("fb") };
  let W, H, dpr, reps = 0, atBottom = false, last = performance.now(), frames = 0, fpsT = last;

  const resize = () => {
    dpr = Math.min(devicePixelRatio || 1, 2);
    W = cv.clientWidth; H = cv.clientHeight;
    cv.width = W * dpr; cv.height = H * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };
  resize(); addEventListener("resize", resize);

  const rad = (d) => (d * Math.PI) / 180;
  const ease = (t) => (1 - Math.cos(Math.PI * t)) / 2;

  function pose(d) { // d: 0 standing -> 1 bottom. y is up, units = limb length
    const phi = rad(36 * d), beta = rad(78 * d), gam = rad(14 + 30 * d);
    const ankle = { x: 0, y: 0 };
    const knee = { x: Math.sin(phi), y: Math.cos(phi) };
    const hip = { x: knee.x - Math.sin(beta), y: knee.y + Math.cos(beta) };
    const sh = { x: hip.x + 1.1 * Math.sin(gam), y: hip.y + 1.1 * Math.cos(gam) };
    const head = { x: sh.x + 0.28 * Math.sin(gam * 0.6), y: sh.y + 0.32 };
    const toe = { x: 0.45, y: 0 };
    const hand = { x: sh.x + 0.25, y: sh.y - 0.1 };
    const elbow = { x: sh.x + 0.12, y: sh.y - 0.42 };
    return { ankle, knee, hip, sh, head, toe, hand, elbow };
  }

  function draw(now) {
    const dt = now - last; last = now;
    const cycle = reduce ? 0.5 : (now / 1000 / 3.6) % 1;
    const tri = cycle < 0.5 ? cycle * 2 : (1 - cycle) * 2;
    const d = ease(tri);
    const p = pose(d);

    const s = Math.min(H / 4.2, W / 3.4);
    const ox = W * 0.42 - 0.1 * s, oy = H * 0.9;
    const P = (q) => [ox + q.x * s, oy - q.y * s];

    ctx.clearRect(0, 0, W, H);

    // floor + scan grid
    ctx.strokeStyle = "rgba(255,255,255,.06)"; ctx.lineWidth = 1;
    for (let x = 0; x < W; x += 40) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = 0; y < H; y += 40) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    ctx.strokeStyle = "rgba(245,166,35,.5)";
    ctx.beginPath(); ctx.moveTo(W * 0.1, oy); ctx.lineTo(W * 0.9, oy); ctx.stroke();

    // scan sweep
    const sy = ((now / 30) % (H + 60)) - 30;
    const g = ctx.createLinearGradient(0, sy - 30, 0, sy + 30);
    g.addColorStop(0, "transparent"); g.addColorStop(.5, "rgba(0,212,255,.10)"); g.addColorStop(1, "transparent");
    ctx.fillStyle = g; ctx.fillRect(0, sy - 30, W, 60);

    // bones
    const kneeAng = 180 - (36 * d + 78 * d);
    const bad = kneeAng < 78;
    const bones = [["ankle","knee"],["knee","hip"],["hip","sh"],["sh","head"],["sh","elbow"],["elbow","hand"],["ankle","toe"]];
    ctx.lineCap = "round"; ctx.lineWidth = 3;
    bones.forEach(([a, b]) => {
      const [x1, y1] = P(p[a]), [x2, y2] = P(p[b]);
      const gr = ctx.createLinearGradient(x1, y1, x2, y2);
      gr.addColorStop(0, "#00d4ff"); gr.addColorStop(1, "#f5a623");
      ctx.strokeStyle = gr; ctx.shadowColor = "rgba(0,212,255,.5)"; ctx.shadowBlur = 10;
      ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
    });
    ctx.shadowBlur = 0;

    // barbell on shoulders
    const [bx, by] = P(p.sh);
    ctx.strokeStyle = "rgba(255,255,255,.75)"; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(bx - 70, by - 4); ctx.lineTo(bx + 70, by - 4); ctx.stroke();
    ctx.fillStyle = "#f5a623"; ctx.fillRect(bx - 74, by - 18, 8, 28); ctx.fillRect(bx + 66, by - 18, 8, 28);

    // joints
    const names = ["ankle","knee","hip","sh","head","elbow","hand","toe"];
    names.forEach((n) => {
      const [x, y] = P(p[n]);
      ctx.beginPath(); ctx.arc(x, y, n === "head" ? 9 : 5, 0, 7);
      ctx.fillStyle = n === "knee" ? (bad ? "#f5a623" : "#3ddc97") : "#0a0b0d";
      ctx.fill(); ctx.strokeStyle = "#f5a623"; ctx.lineWidth = 2; ctx.stroke();
    });

    // knee angle arc + label
    const [kx, ky] = P(p.knee);
    ctx.strokeStyle = bad ? "#f5a623" : "#3ddc97"; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(kx, ky, 26, 0, Math.PI * 2 * (kneeAng / 360)); ctx.stroke();
    ctx.font = "500 12px JetBrains Mono, monospace"; ctx.fillStyle = "#ececec";
    ctx.fillText(`KNEE ${Math.round(kneeAng)}°`, kx + 36, ky - 6);
    ctx.fillStyle = "rgba(255,255,255,.4)";
    ctx.fillText(`HIP ${Math.round(160 - 70 * d)}°`, P(p.hip)[0] - 72, P(p.hip)[1] + 4);

    // depth guide line (parallel)
    const [, ty] = P({ x: 0, y: 0.82 });
    ctx.setLineDash([4, 6]); ctx.strokeStyle = "rgba(61,220,151,.45)"; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(W * 0.1, ty); ctx.lineTo(W * 0.9, ty); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = "rgba(61,220,151,.7)"; ctx.fillText("TARGET DEPTH", W * 0.1, ty - 6);

    // rep logic + readouts
    if (d > 0.97 && !atBottom) { atBottom = true; }
    if (d < 0.05 && atBottom) { atBottom = false; reps++; ui.reps.textContent = reps; }
    ui.angle.textContent = Math.round(kneeAng) + "°";
    ui.depth.textContent = Math.round(d * 100) + "%";
    const msg = d < 0.08 ? ["Stand tall", 0] : d < 0.9 ? (cycle < 0.5 ? ["Descend, chest up", 0] : ["Drive through heels", 0]) : ["Depth reached. Good rep", 0];
    if (ui.fb.textContent !== msg[0]) ui.fb.textContent = msg[0];
    ui.fb.classList.toggle("warn", d >= 0.9 ? false : cycle >= 0.5 && d > 0.4 && d < 0.6);

    // fps readout
    frames++;
    if (now - fpsT > 1000) { $("fps").textContent = Math.round((frames * 1000) / (now - fpsT)) + " FPS"; frames = 0; fpsT = now; }
    if (!reduce) requestAnimationFrame(draw);
  }
  requestAnimationFrame(draw);
})();
