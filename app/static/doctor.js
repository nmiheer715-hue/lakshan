// Lakshan doctor view: queue sorted by danger signs, five-line summaries, plan read-back.
"use strict";

const $ = (id) => document.getElementById(id);
const LANG_NAMES = { "bn-IN": "Bengali", "hi-IN": "Hindi", "od-IN": "Odia", "kn-IN": "Kannada", "ta-IN": "Tamil", "en-IN": "English" };
const QUESTION_LABELS = {
  consent: "Consent", name: "Name", phone: "Mobile number", gender: "Gender", age: "Age", complaint: "Main problem",
  fever_rash: "Rash?", fever_chills: "Shivering?", cough_blood: "Blood in cough?", cough_long: "Cough > 2 weeks?",
  stomach_blood: "Blood in vomit/stool?", stomach_water: "Vomits water?", injury_how: "How it happened",
  injury_head: "Hit head?", head_sudden: "Sudden/worst headache?", head_weak: "Blurred vision / weakness?",
  sugar_wound: "Foot wound?", sugar_check: "Last sugar check", urine_burn: "Burning/blood in urine?",
  women_period: "Last period", danger_chest: "Chest pain?", danger_breath: "Breathing trouble?",
  danger_bleed: "Heavy bleeding?", danger_faint: "Fainted?", danger_preg: "Possibly pregnant?",
  since: "Since when", severity: "How bad (1–10)", meds: "Medicines", allergies: "Allergies",
};
let keySet = false;
const openPanels = new Set();
let editing = false;

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function level(item) {
  const statuses = item.flags.map((f) => f.status);
  if (statuses.includes("confirmed")) return "red";
  return statuses.length ? "amber" : "";
}

function minutesAgo(ts) {
  const m = Math.round((Date.now() / 1000 - ts) / 60);
  return m < 1 ? "just now" : `${m} min ago`;
}

function card(item) {
  const lvl = level(item);
  const pill = lvl === "red" ? '<span class="pill red">Danger sign</span>' : lvl === "amber" ? '<span class="pill amber">Nurse to confirm</span>' : "";
  const lines = item.summary.map((l) =>
    `<dt>${esc(l.label)}</dt><dd class="${l.label === "Danger signs" && item.flags.length ? (lvl === "red" ? "danger" : "warn") : ""}">${esc(l.text)}</dd>`).join("");
  const transcript = Object.entries(item.answers).map(([k, a]) =>
    `<div><span class="q">${esc(QUESTION_LABELS[k] || k)}:</span> ${esc(a.native)}${a.english && a.english !== a.native ? ` <span class="q">→ ${esc(a.english)}</span>` : ""}</div>`).join("");
  // The doctor must check the back-translation (doses, days, numbers) before it is read to the patient.
  const plan = item.plan
    ? `<div class="plan-out"><strong>Will be read to patient (${esc(LANG_NAMES[item.lang])}):</strong> ${esc(item.plan.native)}
         ${item.plan.back ? `<div class="step-count" style="margin-top:6px"><strong>Check, translated back to English:</strong> ${esc(item.plan.back)}</div>` : ""}
         ${item.plan.written_by || item.plan.approved_by ? `<div class="step-count">${item.plan.written_by ? "Written by " + esc(item.plan.written_by) : ""}${item.plan.approved_by ? " · approved by " + esc(item.plan.approved_by) : ""}</div>` : ""}
         <div class="row" style="margin-top:6px">
           ${item.plan.confirmed
             ? `<button class="primary" data-act="play" data-id="${item.id}">Play to patient</button>`
             : `<button class="primary" data-act="confirm" data-id="${item.id}">Doses and numbers match: approve</button>`}
         </div></div>`
    : "";
  const p = item.patient || {};
  const phone = p.phone ? `phone ••••••${esc(p.phone.slice(-4))}` : p.phone_said ? "phone unclear, ask patient" : "no phone given";
  const history = (item.history || []).map((h) =>
    `<div><span class="q">${new Date(h.created * 1000).toLocaleDateString("en-IN", { day: "numeric", month: "short" })} · token ${esc(h.token)}:</span>
       ${esc(h.complaint)}<br><span class="q">Danger signs:</span> ${esc(h.danger)}${h.plan ? `<br><span class="q">Plan:</span> ${esc(h.plan)}` : ""}</div>`).join("");
  return `
  <article class="card patient ${lvl} ${item.seen ? "seen" : ""}" data-id="${item.id}">
    <h3>${esc(p.name || "Name not given")} <span class="step-count">${esc(p.name_native && p.name_native !== p.name ? p.name_native : "")}</span>
      <span class="pill">Token ${esc(item.token)}</span>
      <span class="pill">${esc(LANG_NAMES[item.lang] || item.lang)}</span> ${pill}
      ${item.visit > 1 ? `<span class="pill">Visit ${item.visit}</span>` : ""}
      ${item.doctor ? `<span class="pill ${me && item.doctor.username === me.username ? "" : "amber"}">With ${esc(item.doctor.name)}</span>` : ""}
      ${item.demo ? '<span class="pill">sample</span>' : ""}
      <span class="step-count" style="margin-left:auto">${minutesAgo(item.created)}</span></h3>
    <div class="row" style="justify-content:space-between">
      <div class="step-count">${[p.gender === "female" ? "Female" : p.gender === "male" ? "Male" : "", p.age ? `${p.age} yrs` : ""].filter(Boolean).join(", ") || "Gender/age not given"} · ${phone}</div>
      ${!item.doctor
        ? `<button class="primary" data-act="take" data-id="${item.id}">Take this patient</button>`
        : me && item.doctor.username === me.username
          ? `<button data-act="release" data-id="${item.id}">Release</button>` : ""}
    </div>
    <dl class="lines">${lines}</dl>
    ${history ? `<details data-panel="h-${item.id}" ${openPanels.has("h-" + item.id) ? "open" : ""}>
      <summary>Previous visits (${item.history.length})</summary>
      <div class="transcript">${history}</div></details>` : ""}
    <details data-panel="t-${item.id}" ${openPanels.has("t-" + item.id) ? "open" : ""}>
      <summary>What the patient said (${item.corrections.length ? "corrected by patient" : "confirmed by patient"})</summary>
      <div class="transcript">${transcript}</div>
    </details>
    <details data-panel="p-${item.id}" ${openPanels.has("p-" + item.id) ? "open" : ""}>
      <summary>Plan for the patient</summary>
      <div class="row" style="margin:8px 0">
        <button data-act="dictate" data-id="${item.id}" ${keySet ? "" : "disabled"}>Hold to dictate plan</button>
        <span class="step-count" id="st-${item.id}"></span>
      </div>
      <textarea id="plan-${item.id}" placeholder="Type or dictate the plan in English">${esc(item.plan ? item.plan.english : "")}</textarea>
      <div class="row" style="margin-top:8px">
        <button class="primary" data-act="plan" data-id="${item.id}" ${keySet ? "" : "disabled"}>Translate for patient</button>
        <button data-act="seen" data-id="${item.id}">${item.seen ? "Mark not seen" : "Mark seen"}</button>
      </div>
      ${item.seen_by ? `<div class="step-count">Seen by ${esc(item.seen_by)}</div>` : ""}
      ${plan}
    </details>
  </article>`;
}

let me = null;
async function refresh() {
  if (editing) return; // don't redraw while the doctor is typing or dictating
  const res = await fetch("/api/queue").catch(() => null);
  if (!res) return;
  if (res.status === 401) return (location.href = "/login"); // session expired or logged out
  const data = await res.json();
  keySet = data.key_set;
  me = data.me;
  $("whoami").innerHTML = `<strong>${esc(me.name)}</strong>${me.department ? " · " + esc(me.department) : ""}`;
  $("keyNotice").classList.toggle("hidden", keySet);
  window.__items = data.items;
  const mineOnly = $("mineOnly").checked;
  const shown = data.items.filter((i) => !mineOnly || !i.doctor || i.doctor.username === me.username);
  $("queue").innerHTML = shown.map(card).join("") || '<p class="card">No patients yet.</p>';
}

async function post(url, body) {
  const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}

async function playPlan(id) {
  const item = (window.__items || []).find((i) => i.id === id);
  if (!item || !item.plan || !item.plan.confirmed) return;
  try {
    const res = await post("/api/tts", { text: item.plan.native, lang: item.lang });
    new Audio("data:audio/wav;base64," + res.audio).play();
  } catch (e) {
    const u = new SpeechSynthesisUtterance(item.plan.native);
    u.lang = item.lang;
    speechSynthesis.speak(u);
  }
}

// Dictation: record English, transcribe with Sarvam, drop it into the textarea.
let rec = null, recStream = null, recChunks = [];
async function startDictation(id) {
  editing = true;
  recStream = await navigator.mediaDevices.getUserMedia({ audio: true });
  recChunks = [];
  rec = new MediaRecorder(recStream);
  rec.ondataavailable = (e) => e.data.size && recChunks.push(e.data);
  rec.onstop = async () => {
    recStream.getTracks().forEach((t) => t.stop());
    $("st-" + id).textContent = "Transcribing…";
    const blob = new Blob(recChunks, { type: rec.mimeType || "audio/webm" });
    try {
      const res = await fetch("/api/stt?lang=en-IN", { method: "POST", headers: { "Content-Type": blob.type }, body: blob });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error);
      const box = $("plan-" + id);
      box.value = (box.value ? box.value + " " : "") + data.native;
      $("st-" + id).textContent = data.empty ? "Didn't catch that, try again." : "";
    } catch (e) {
      $("st-" + id).textContent = "Could not transcribe: " + e.message;
    }
  };
  rec.start();
  $("st-" + id).textContent = "Listening…";
}

document.addEventListener("pointerdown", (e) => {
  const b = e.target.closest('button[data-act="dictate"]');
  if (b && !b.disabled) startDictation(b.dataset.id);
});
document.addEventListener("pointerup", () => { if (rec && rec.state === "recording") rec.stop(); });
document.addEventListener("focusin", (e) => { if (e.target.tagName === "TEXTAREA") editing = true; });
document.addEventListener("focusout", (e) => { if (e.target.tagName === "TEXTAREA") setTimeout(() => { editing = false; }, 300); });
document.addEventListener("toggle", (e) => {
  const key = e.target.dataset && e.target.dataset.panel;
  if (key) e.target.open ? openPanels.add(key) : openPanels.delete(key);
}, true);

document.addEventListener("click", async (e) => {
  const b = e.target.closest("button[data-act]");
  if (!b) return;
  const id = b.dataset.id;
  try {
    if (b.dataset.act === "seen") {
      const item = window.__items.find((i) => i.id === id);
      await post(`/api/intake/${id}/seen`, { seen: !item.seen });
    } else if (b.dataset.act === "plan") {
      const text = $("plan-" + id).value.trim();
      if (!text) return;
      b.disabled = true;
      await post(`/api/intake/${id}/plan`, { text });
      editing = false;
      return refresh(); // shows the back-translation; doctor approves before playing
    } else if (b.dataset.act === "take" || b.dataset.act === "release") {
      await post(`/api/intake/${id}/take`, { take: b.dataset.act === "take" });
    } else if (b.dataset.act === "confirm") {
      await post(`/api/intake/${id}/confirm`, {});
    } else if (b.dataset.act === "play") {
      return playPlan(id);
    } else {
      return;
    }
  } catch (err) {
    alert(err.message);
  }
  editing = false;
  refresh();
});

$("mineOnly").addEventListener("change", refresh);
$("logoutBtn").addEventListener("click", async () => {
  await fetch("/api/logout", { method: "POST" });
  location.href = "/login";
});

refresh();
setInterval(refresh, 4000);
