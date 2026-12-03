// Pack Count QC dashboard: state over a WebSocket, the annotated stream as MJPEG, the browser camera upload.
"use strict";
const $ = (id) => document.getElementById(id);
const SEV = { high: "#ef4444", medium: "#f59e0b", low: "#3b82f6", info: "#94a3b8" };
let state = null, events = [], muted = false, lastAlert = false, audio = null;
const t0 = Date.now() / 1000;

function fmtTime(t) { const d = new Date(t * 1000); return d.toLocaleTimeString("id-ID", { hour12: false }); }
function esc(s) { return String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }

// ------------------------------------------------------------------ state
function connect() {
  const ws = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/ws");
  ws.onopen = () => { $("conn").innerHTML = '<i class="dot"></i>live'; };
  ws.onclose = () => { $("conn").innerHTML = '<i class="dot off"></i>offline'; setTimeout(connect, 1500); };
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.events && d.events.length) { for (const e of d.events) events.unshift(e); events = events.slice(0, 60); renderFeed(); }
    state = d.state; render();
  };
}

async function loadEvents() {
  try { events = await (await fetch("/api/events?limit=60")).json(); renderFeed(); } catch (e) { /* offline */ }
}

function render() {
  const s = state; if (!s) return;
  const n = s.slots_total;
  $("product").textContent = s.product;
  $("srcLabel").textContent = s.source + (s.source_error ? " · " + s.source_error : "");
  $("srcChip").querySelector(".dot").className = "dot" + (s.source_error ? " off" : "");
  $("camName").textContent = "CAM 01 · " + s.source;
  $("perf").textContent = `${s.fps.toFixed(1)} fps · ${Math.round(s.infer_ms)} ms/frame`;
  // KPIs
  $("kCount").textContent = s.count ?? "–"; $("kTotal").textContent = "/" + n;
  $("kCount").className = s.alert ? "red" : (s.count === n ? "green" : "");
  $("kBox").textContent = s.box ? `Box #${s.box.id} · ${s.verdict.toLowerCase()}` : "tidak ada box di station";
  const c = s.counters;
  $("kDone").textContent = c.complete + c.incomplete + c.unchecked;
  $("kDoneSub").textContent = `${c.complete} komplit · ${c.incomplete} kurang` + (c.unchecked ? ` · ${c.unchecked} tak diperiksa` : "");
  $("kAlerts").textContent = c.alerts;
  $("kAlertSub").textContent = s.alert ? "ALERT AKTIF sekarang" : (c.alerts ? "tidak ada yang aktif" : "belum ada");
  $("kFps").textContent = s.fps.toFixed(1);
  $("kFpsSub").textContent = `frame/detik · deteksi ${Math.round(s.infer_ms)} ms`;
  // slot map
  const el = $("slots");
  el.style.gridTemplateColumns = `repeat(${Math.min(n, 6)}, 1fr)`;
  el.innerHTML = s.slots.map((sl, k) => {
    const cls = sl.hidden || sl.state === "unknown" ? "unknown" : sl.state;
    const txt = sl.hidden ? "tertutup tangan" : ({ filled: "ada pack", empty: "KOSONG", unknown: "membaca…" }[sl.state]);
    const r = sl.ratio == null ? "" : `isi ${(sl.ratio * 100).toFixed(0)}% · ambang ${(s.thresholds[k] * 100).toFixed(0)}%`;
    return `<div class="slot ${cls}"><div>${sl.name}</div><div><div class="st">${txt}</div><div class="rt">${r}</div></div></div>`;
  }).join("");
  const filled = s.slots.filter((x) => x.state === "filled").length, empty = s.slots.filter((x) => x.state === "empty").length;
  $("slotSub").textContent = s.box ? `Box #${s.box.id} · ada ${filled} · kosong ${empty} · standar ${n}` : "menunggu box";
  // alert banner + sound
  const b = $("banner");
  if (s.alert && s.box) {
    const miss = s.slots.filter((x) => x.state === "empty").map((x) => x.name).join(", ");
    $("bannerTitle").textContent = `PACK TIDAK KOMPLIT · Box #${s.box.id} · ${s.count}/${n}`;
    $("bannerSub").textContent = `slot kosong: ${miss} · tambah ${n - s.count} pack sebelum box ditutup`;
    b.hidden = false;
    if (!lastAlert) muted = false;
    if (s.beep && !muted) beep();
  } else { b.hidden = true; }
  lastAlert = s.alert;
  renderHistory(); drawChart(); renderTimeline();
  $("stdN").textContent = n;
  if (s.cal_status && s.cal_status.status !== "idle") $("calInfo").textContent = `Kalibrasi ${s.cal_status.kind}: ${s.cal_status.status} (${s.cal_status.samples} sampel)`;
}

function renderFeed() {
  $("evCount").textContent = `${events.length} event`;
  $("feed").innerHTML = events.slice(0, 30).map((e) => `
    <div class="ev ${e.severity}">${e.snapshot ? `<img src="/api/snapshots/${esc(e.snapshot)}" loading="lazy" onclick="zoom(this.src)">` : ""}
      <div style="min-width:0"><div class="t1">${esc(e.title)}</div><div class="t2">${esc(e.detail)}</div></div>
      <span class="tm">${fmtTime(e.t)}</span></div>`).join("");
}

function renderHistory() {
  const h = state.history || [];
  $("hist").innerHTML = h.slice(0, 6).map((b) => {
    const pill = b.status === "KOMPLIT" ? "ok" : (b.status === "TIDAK KOMPLIT" ? "bad" : "mid");
    const act = b.status === "KOMPLIT" ? "Lanjut seal & kirim" : (b.status === "TIDAK KOMPLIT" ? `Tahan, tambah ${b.slots - b.count} pack` : "Periksa ulang");
    return `<tr><td><b>#${b.id}</b></td><td>${b.ended ? fmtTime(b.ended) : "–"}</td><td>${b.count ?? "–"}/${b.slots}</td>
      <td><span class="pill ${pill}">${b.status.toLowerCase()}</span></td><td>${(b.empty || []).join(", ") || "–"}</td><td>${act}</td></tr>`;
  }).join("") || `<tr><td colspan="6" style="color:#657485">Belum ada box yang selesai. Record box ditutup saat tutup box ditutup, box keluar gambar, atau tombol "Box selesai".</td></tr>`;
}

function drawChart() {
  const cv = $("chart"), ctx = cv.getContext("2d");
  const W = cv.clientWidth, H = cv.clientHeight, dpr = window.devicePixelRatio || 1;
  if (cv.width !== W * dpr) { cv.width = W * dpr; cv.height = H * dpr; }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
  const n = state.slots_total, ser = state.series || [];
  const L = 28, R = 8, T = 8, B = 20, now = state.t, span = 120;
  const x = (t) => L + (W - L - R) * (1 - (now - t) / span), y = (v) => T + (H - T - B) * (1 - v / n);
  ctx.font = "11px Inter"; ctx.fillStyle = "#657485"; ctx.strokeStyle = "#1d2833"; ctx.lineWidth = 1;
  for (let v = 0; v <= n; v++) { ctx.beginPath(); ctx.moveTo(L, y(v)); ctx.lineTo(W - R, y(v)); ctx.stroke(); ctx.fillText(v, 8, y(v) + 4); }
  for (let s = 0; s <= span; s += 30) { ctx.fillText(s ? `-${s}s` : "sekarang", x(now - s) - (s ? 12 : 44), H - 4); }
  ctx.setLineDash([5, 4]); ctx.strokeStyle = "#657485"; ctx.beginPath(); ctx.moveTo(L, y(n)); ctx.lineTo(W - R, y(n)); ctx.stroke(); ctx.setLineDash([]);
  ctx.strokeStyle = "#3b82f6"; ctx.lineWidth = 2; ctx.fillStyle = "rgba(59,130,246,.14)";
  let path = [];
  const flush = () => {
    if (path.length < 2) { path = []; return; }
    ctx.beginPath(); ctx.moveTo(path[0][0], y(0)); for (const p of path) ctx.lineTo(p[0], p[1]); ctx.lineTo(path[path.length - 1][0], y(0)); ctx.fill();
    ctx.beginPath(); path.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.stroke(); path = [];
  };
  let prev = null;
  for (const [t, v] of ser) {
    if (now - t > span) continue;
    if (v == null) { flush(); prev = null; continue; }
    if (prev != null && prev !== v) path.push([x(t), y(prev)]);
    path.push([x(t), y(v)]); prev = v;
  }
  flush();
}

function renderTimeline() {
  const el = $("tl"), now = state.t, span = 600;
  const pts = events.filter((e) => now - e.t <= span && e.kind !== "box_in").slice(0, 80);
  el.innerHTML = '<div class="bar"></div>' + pts.map((e) =>
    `<span class="pt" title="${esc(fmtTime(e.t) + " · " + e.title)}" style="left:${(100 * (1 - (now - e.t) / span)).toFixed(2)}%;background:${SEV[e.severity]}"></span>`).join("");
}

function beep() {
  try {
    audio = audio || new (window.AudioContext || window.webkitAudioContext)();
    if (audio.state === "suspended") audio.resume();
    if (beep.last && Date.now() - beep.last < 1200) return;
    beep.last = Date.now();
    const o = audio.createOscillator(), g = audio.createGain();
    o.type = "square"; o.frequency.value = 880; g.gain.value = 0.06;
    o.connect(g); g.connect(audio.destination); o.start(); o.stop(audio.currentTime + 0.25);
  } catch (e) { /* no audio */ }
}
window.zoom = (src) => { const z = document.createElement("div"); z.className = "zoom"; z.innerHTML = `<img src="${src}">`; z.onclick = () => z.remove(); document.body.appendChild(z); };

// ------------------------------------------------------------------ browser camera
let camStream = null, camWs = null, camTimer = null;
async function listCams() {
  const devs = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === "videoinput");
  const sel = $("camSelect");
  sel.innerHTML = devs.map((d, i) => `<option value="${d.deviceId}">${esc(d.label || "Kamera " + (i + 1))}</option>`).join("");
  sel.hidden = devs.length < 2;
}
async function startCam(deviceId) {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    alert("Browser tidak mengizinkan kamera di alamat ini. Buka lewat http://localhost:8000 di komputer yang kameranya dipakai, atau pakai HTTPS.");
    return;
  }
  stopCam();
  const constraints = { video: deviceId ? { deviceId: { exact: deviceId }, width: 1280, height: 720 } : { width: 1280, height: 720, facingMode: "environment" }, audio: false };
  camStream = await navigator.mediaDevices.getUserMedia(constraints);
  await listCams();
  const video = document.createElement("video"); video.srcObject = camStream; video.muted = true; video.playsInline = true; await video.play();
  const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d");
  camWs = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/ws/camera");
  camWs.binaryType = "arraybuffer";
  camWs.onopen = () => {
    camTimer = setInterval(() => {
      if (camWs.readyState !== 1 || camWs.bufferedAmount > 2e6 || !video.videoWidth) return;
      const w = Math.min(1280, video.videoWidth), h = Math.round(video.videoHeight * w / video.videoWidth);
      canvas.width = w; canvas.height = h; ctx.drawImage(video, 0, 0, w, h);
      canvas.toBlob((b) => b && camWs.readyState === 1 && camWs.send(b), "image/jpeg", 0.8);
    }, 1000 / 12);
  };
  camWs.onclose = () => stopCam();
  $("camBtn").classList.add("on"); $("camBtnText").textContent = "Kamera browser aktif (stop)";
}
function stopCam() {
  if (camTimer) clearInterval(camTimer); camTimer = null;
  if (camWs) { camWs.onclose = null; camWs.close(); } camWs = null;
  if (camStream) camStream.getTracks().forEach((t) => t.stop()); camStream = null;
  $("camBtn").classList.remove("on"); $("camBtnText").textContent = "Pakai kamera browser";
}
$("camBtn").onclick = () => (camStream ? stopCam() : startCam().catch((e) => alert("Kamera tidak bisa dibuka: " + e.message)));
$("camSelect").onchange = (e) => startCam(e.target.value);

// ------------------------------------------------------------------ settings
async function api(method, url, body) {
  const r = await fetch(url, { method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
  if (!r.ok) { const t = await r.text(); alert(t); throw new Error(t); }
  return r.json();
}
$("setBtn").onclick = async () => {
  const s = await api("GET", "/api/settings");
  $("srcInput").value = s.source; $("rotate").value = s.rotate; $("slotsN").value = s.slots;
  $("thr").value = s.fill_threshold; $("settle").value = s.settle_s; $("alertAfter").value = s.alert_after_s; $("beep").checked = s.beep;
  const c = await api("GET", "/api/calibrate");
  $("calInfo").textContent = `Ambang per slot: ${c.thresholds.map((v) => (v * 100).toFixed(0) + "%").join(" · ")}` +
    (c.calibration.full ? ` · penuh ${c.calibration.full.map((v) => (v * 100).toFixed(0)).join("/")}` : "") +
    (c.calibration.empty ? ` · kosong ${c.calibration.empty.map((v) => (v * 100).toFixed(0)).join("/")}` : "");
  $("drawer").hidden = false;
};
$("closeSet").onclick = () => ($("drawer").hidden = true);
$("drawer").onclick = (e) => { if (e.target.id === "drawer") $("drawer").hidden = true; };
$("srcApply").onclick = async () => { await api("POST", "/api/source", { source: $("srcInput").value.trim() }); };
$("saveSet").onclick = async () => {
  await api("PUT", "/api/settings", { rotate: +$("rotate").value, slots: +$("slotsN").value, fill_threshold: +$("thr").value,
    settle_s: +$("settle").value, alert_after_s: +$("alertAfter").value, beep: $("beep").checked });
  $("drawer").hidden = true;
};
$("calFull").onclick = () => api("POST", "/api/calibrate", { kind: "full" });
$("calEmpty").onclick = () => api("POST", "/api/calibrate", { kind: "empty" });
$("calReset").onclick = () => api("DELETE", "/api/calibrate");
$("finishBox").onclick = () => api("POST", "/api/box/finish");
$("resetAll").onclick = () => { if (confirm("Hapus semua event, record box dan snapshot?")) api("POST", "/api/reset").then(() => { events = []; renderFeed(); }); };
$("ackBtn").onclick = () => { muted = true; };
document.addEventListener("click", () => { if (audio && audio.state === "suspended") audio.resume(); }, { once: true });

setInterval(() => { $("clock").textContent = new Date().toLocaleTimeString("id-ID", { hour12: false }); }, 500);
loadEvents(); connect();
