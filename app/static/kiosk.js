// Lakshan patient kiosk: one question at a time, answered by voice.
"use strict";

const $ = (id) => document.getElementById(id);
const state = {
  config: null,
  lang: null,
  texts: null,
  token: "",
  step: 0,
  answers: {},
  corrections: [],
  fails: 0,
  phase: "start", // start | step | readback | change | done
  readback: null,
};

// ---------- speaking (text to speech) ----------
let currentAudio = null;
async function speak(text) {
  if (!text || state.replay) return; // the sample patient plays its own recorded questions
  if (!text) return;
  if (currentAudio) currentAudio.pause();
  window.speechSynthesis && window.speechSynthesis.cancel();
  if (state.config.key_set) {
    try {
      const res = await postJSON("/api/tts", { text, lang: state.lang });
      currentAudio = new Audio("data:audio/wav;base64," + res.audio);
      await currentAudio.play();
      return;
    } catch (e) {
      console.warn("Sarvam TTS failed, using browser voice", e);
    }
  }
  if ("speechSynthesis" in window) {
    const u = new SpeechSynthesisUtterance(text);
    u.lang = state.lang || "en-IN";
    u.rate = 0.9;
    window.speechSynthesis.speak(u);
  }
}

async function postJSON(url, body) {
  const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}

// ---------- listening (speech to text) ----------
const BrowserRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recorder = null, chunks = [], stream = null, analyser = null, levelTimer = null, recognition = null;
let pressStart = 0, recording = false, busy = false;

function buildLevels() {
  $("levels").innerHTML = "<span></span>".repeat(12);
}

function showLevels() {
  const bars = [...$("levels").children];
  const data = new Uint8Array(analyser.frequencyBinCount);
  levelTimer = setInterval(() => {
    analyser.getByteFrequencyData(data);
    bars.forEach((b, i) => { b.style.height = Math.max(4, data[i * 3] / 255 * 28) + "px"; });
  }, 80);
}

// The microphone is opened once per patient and kept open, so recording starts the
// instant the button is pressed. Opening it on every press lost the first words, and
// a short answer like "seven" came back as a guess such as "hello".
let micCtx = null, starting = false;
async function openMic() {
  if (stream && stream.active) return stream;
  stream = await navigator.mediaDevices.getUserMedia({ audio: { noiseSuppression: true, echoCancellation: true } });
  micCtx = new AudioContext();
  analyser = micCtx.createAnalyser();
  micCtx.createMediaStreamSource(stream).connect(analyser);
  return stream;
}
function closeMic() {
  if (stream) stream.getTracks().forEach((t) => t.stop());
  if (micCtx) micCtx.close();
  stream = null; micCtx = null; analyser = null;
}

async function startListening() {
  if (recording || busy || starting) return;
  if (!state.config.key_set) {
    recording = true;
    markRecording();
    return startBrowserRecognition();
  }
  starting = true;
  try {
    await openMic();
  } catch (e) {
    starting = false;
    resetMic();
    setStatus("Microphone blocked. Allow the microphone, or tap “Type instead”.");
    return;
  }
  starting = false;
  recording = true;
  markRecording();
  showLevels();
  chunks = [];
  const type = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus" : "";
  recorder = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
  recorder.ondataavailable = (e) => e.data.size && chunks.push(e.data);
  recorder.onstop = () => {
    const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
    if (Date.now() - recordStart < 700) { // too short to hold a word
      resetMic();
      return setStatus(ui("ui_hold_longer", "Keep holding the button while you speak."));
    }
    sendAudio(blob);
  };
  recordStart = Date.now();
  recorder.start();
  setTimeout(() => recording && stopListening(), 60000); // max 60 s per answer
}
let recordStart = 0;

function markRecording() {
  $("micBtn").classList.add("recording");
  $("micLabel").textContent = ui("ui_listening", "Listening… release when done");
  setStatus("");
}

function startBrowserRecognition() {
  if (!BrowserRecognition) {
    recording = false;
    resetMic();
    showType(true);
    setStatus("Voice needs a Sarvam key or Chrome. Please type the answer.");
    return;
  }
  recognition = new BrowserRecognition();
  recognition.lang = state.lang && state.lang !== "unknown" ? state.lang : "hi-IN";
  recognition.interimResults = false;
  let got = "";
  recognition.onresult = (e) => { got = [...e.results].map((r) => r[0].transcript).join(" "); };
  recognition.onend = () => handleHeard({ native: got, english: got, empty: !got, language: state.lang });
  recognition.onerror = () => {};
  recognition.start();
}

function stopListening() {
  if (!recording) return;
  recording = false;
  clearInterval(levelTimer);
  buildLevels();
  if (recognition) { recognition.stop(); recognition = null; busyMic(); return; }
  busyMic();
  // Keep recording half a second after release, so the end of the last word isn't cut.
  setTimeout(() => { if (recorder && recorder.state !== "inactive") recorder.stop(); }, 500);
}

function busyMic() {
  busy = true;
  $("micBtn").classList.remove("recording");
  $("micBtn").classList.add("busy");
  $("micLabel").textContent = ui("ui_understanding", "Understanding…");
}

function resetMic() {
  busy = false;
  $("micBtn").classList.remove("recording", "busy");
  $("micLabel").textContent = ui("ui_hold", "Hold to speak");
}

// Button labels in the patient's chosen language (English until one is chosen).
function ui(key, fallback) { return (state.texts && state.texts[key]) || fallback; }

function applyLabels() {
  $("replayLabel").textContent = ui("ui_hear_again", "Hear again");
  $("showType").textContent = ui("ui_type", "Type instead");
  $("typeSend").textContent = ui("ui_next", "Next");
  $("nextPatient").textContent = ui("ui_next_patient", "Next patient");
  $("yesLabel").textContent = ui("ui_yes", "Yes");
  $("noLabel").textContent = ui("ui_no", "No");
  $("manLabel").textContent = ui("ui_man", "Man");
  $("womanLabel").textContent = ui("ui_woman", "Woman");
  $("otherLabel").textContent = ui("ui_other", "Other");
}

// Simple pictures for the danger questions, so the meaning is clear without reading.
const PICTOGRAMS = {
  danger_chest: '<path d="M12 20s-7-4.4-9.2-8.6A4.8 4.8 0 0 1 12 6.4a4.8 4.8 0 0 1 9.2 5C19 15.6 12 20 12 20Z"/><path d="M13 9l-2 3h3l-2 3"/>',
  danger_breath: '<path d="M12 3v8"/><path d="M12 9c-1.6 0-2.5 1-2.5 2.6V18c0 1.3-1 2.2-2.3 2.2S4 19.3 4 17.6V13c0-3.6 2.2-6.5 4.6-6.5"/><path d="M12 9c1.6 0 2.5 1 2.5 2.6V18c0 1.3 1 2.2 2.3 2.2S20 19.3 20 17.6V13c0-3.6-2.2-6.5-4.6-6.5"/>',
  danger_bleed: '<path d="M12 3s6 6.8 6 11a6 6 0 0 1-12 0c0-4.2 6-11 6-11Z"/>',
  danger_faint: '<circle cx="5" cy="15" r="2"/><path d="M8 16h11a2 2 0 0 1 2 2v1H8z"/><path d="M13 5c1 1.5 3 1.5 4 0M15 3v4"/>',
  danger_preg: '<circle cx="11" cy="4" r="2"/><path d="M10 7c-1.2 2-1.2 5 0 7l-1 7"/><path d="M12 7c2.4 1.2 4.2 4.2 3 7-.8 1.8-2.8 2-4 1"/><path d="M11 15l1 6"/>',
  fever_rash: '<path d="M10 4a2 2 0 0 1 4 0v9.5a4 4 0 1 1-4 0z"/><path d="M12 9v6"/>',
  cough_blood: '<path d="M12 3s6 6.8 6 11a6 6 0 0 1-12 0c0-4.2 6-11 6-11Z"/>',
  stomach_blood: '<path d="M12 3s6 6.8 6 11a6 6 0 0 1-12 0c0-4.2 6-11 6-11Z"/>',
  injury_head: '<circle cx="12" cy="10" r="6"/><path d="M8 7l8 6M16 7l-8 6"/>',
  head_weak: '<circle cx="12" cy="10" r="6"/><path d="M12 4v12"/><path d="M8 20h8"/>',
};

function showPictogram() {
  const art = state.phase === "step" && PICTOGRAMS[currentStep().id];
  $("pictogram").innerHTML = art ? `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${art}</svg>` : "";
  $("pictogram").classList.toggle("hidden", !art);
}

async function sendAudio(blob) {
  const lang = state.lang || "unknown";
  // Names are spelled out in English letters and phone numbers kept as digits, not translated.
  const kind = state.phase === "step" ? currentStep().kind : "";
  const mode = kind === "name" || kind === "phone" ? `&mode=${kind}` : "";
  try {
    const res = await fetch(`/api/stt?lang=${encodeURIComponent(lang)}${mode}`, {
      method: "POST", headers: { "Content-Type": blob.type || "audio/webm" }, body: blob,
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Speech service error");
    handleHeard(data);
  } catch (e) {
    resetMic();
    if (state.phase === "start") return setStartHint("Could not understand right now. Please tap your language.");
    setStatus("Could not understand right now (" + e.message + "). Try again or type.");
    showType(true);
  }
}

// ---------- the flow ----------
function setStatus(text) { $("status").textContent = text; }
let welcomeHTML = null;
function setStartHint(text) {
  welcomeHTML = welcomeHTML || $("welcomeText").innerHTML;
  $("welcomeText").textContent = text;
}
function resetStartHint() { if (welcomeHTML) $("welcomeText").innerHTML = welcomeHTML; }
function show(id) {
  ["startScreen", "stepScreen", "doneScreen"].forEach((s) => $(s).classList.toggle("hidden", s !== id));
}
function showType(on) { $("typeBox").classList.toggle("hidden", !on); if (on) $("typeInput").focus(); }

// The server decides the next question from earlier answers (gender, age, the problem described).
function currentStep() { return state.current.step; }

function currentPrompt() {
  if (state.phase === "readback") return state.readback.native + " " + state.texts.readback_ask;
  if (state.phase === "change") return state.texts.change;
  return state.texts[state.current.text_key] || state.texts[currentStep().id];
}

async function askNext() {
  const next = await postJSON("/api/next", { lang: state.lang, answers: state.answers });
  if (next.done) return startReadback();
  state.current = next;
  renderStep();
}

function isYesNo() {
  return state.phase === "readback" || (state.phase === "step" && currentStep().kind === "yesno");
}

function isGender() { return state.phase === "step" && currentStep().kind === "gender"; }
function isScore() { return state.phase === "step" && currentStep().id === "severity"; }

function renderStep() {
  show("stepScreen");
  resetMic();
  state.fails = 0;
  $("heard").classList.add("hidden");
  showType(false);
  // A bar, not "6 / 14": the total grows as follow-up questions are added.
  const pct = state.phase === "step" ? Math.round(((state.current.number - 1) / state.current.total) * 100) : 100;
  $("progressFill").style.width = pct + "%";
  $("progress").setAttribute("aria-valuenow", pct);
  $("promptText").textContent = currentPrompt();
  showPictogram();
  applyLabels();
  // Voice first, but a tap always works too: patients can answer yes/no or gender by touch.
  $("yesNo").classList.toggle("hidden", !isYesNo());
  $("genderPick").classList.toggle("hidden", !isGender());
  $("scorePick").classList.toggle("hidden", !isScore());
  const phoneStep = state.phase === "step" && currentStep().kind === "phone";
  $("typeInput").inputMode = phoneStep ? "numeric" : "text";
  $("typeInput").placeholder = phoneStep ? "98765 43210" : ui("ui_type_placeholder", "Type the answer");
  setStatus("");
  speak(currentPrompt());
}

async function chooseLanguage(code) {
  state.lang = code;
  state.token = $("token").value.trim() || state.config.next_token;
  const res = await fetch(`/api/script?lang=${code}`).then((r) => r.json());
  state.texts = res.texts;
  state.answers = {};
  state.corrections = [];
  state.retries = {};
  if (state.config.key_set) openMic().catch(() => {}); // ask for the mic now, so the first answer isn't cut
  state.phase = "step";
  return askNext();
}

function handleHeard(data) {
  resetMic();
  if (state.phase === "start") { // language detection from the first sentence
    const lang = state.config.languages.find((l) => l.code === data.language);
    return lang ? chooseLanguage(lang.code) : setStartHint("I could not tell the language. Please tap it below.");
  }
  if (data.empty || !data.native) {
    state.fails += 1;
    speak(state.texts.retry);
    setStatus(state.texts.retry);
    if (state.fails >= 2) {
      if (isYesNo()) $("yesNo").classList.remove("hidden");
      else if (isGender()) $("genderPick").classList.remove("hidden");
      else showType(true);
    }
    return;
  }
  $("heardNative").textContent = data.native;
  $("heardEnglish").textContent = data.english !== data.native ? data.english : "";
  $("heard").classList.remove("hidden");
  setTimeout(() => acceptAnswer({ native: data.native, english: data.english || data.native }), 900);
}

async function acceptAnswer(answer) {
  if (state.phase === "readback") {
    const verdict = answerIsYes(answer);
    if (verdict === true) return finish();
    state.phase = "change";
    return renderStep();
  }
  if (state.phase === "change") {
    if (answerIsYes(answer) === false) return finish(); // "nothing to change"
    state.corrections.push(answer);
    const prev = state.answers.complaint || { native: "", english: "" };
    state.answers.complaint = { native: `${prev.native} | ${answer.native}`, english: `${prev.english} | Correction: ${answer.english}` };
    return startReadback();
  }
  const step = currentStep();
  if (!["yesno", "gender"].includes(step.kind)) {
    const fit = await postJSON("/api/check", { step: step.id, kind: step.kind, native: answer.native, english: answer.english }).catch(() => ({ ok: true }));
    if (!fit.ok) {
      state.retries = state.retries || {};
      if (!state.retries[step.id]) { // ask once more, with an example of what we need
        state.retries[step.id] = 1;
        const hint = state.texts[fit.hint] || state.texts.retry;
        $("heard").classList.add("hidden");
        setStatus(hint);
        speak(hint);
        if (isScore()) $("scorePick").classList.remove("hidden");
        return;
      }
      answer = { ...answer, unclear: true }; // keep it, but tell the doctor it is unclear
    }
  }
  state.answers[step.id] = answer;
  if (step.id === "consent" && answerIsYes(answer) === false) {
    speak(state.texts.no_consent);
    $("doneText").textContent = state.texts.no_consent;
    $("doneToken").textContent = state.token;
    return show("doneScreen");
  }
  return askNext();
}

// ---------- sample patient replay (works with no key) ----------
// Plays a real intake recorded with Sarvam (tools/make_sample_patient.py): Lakshan's
// questions and the patient's answers are real Sarvam audio, and the transcripts are
// real Sarvam speech-to-text. The answers go through the normal flow and get saved,
// so the patient then appears on the doctor view.
function playAudio(url) {
  return new Promise((resolve) => {
    const a = new Audio(url);
    currentAudio = a;
    a.onended = a.onerror = () => resolve();
    a.play().catch(() => resolve());
  });
}

async function playSample() {
  const sample = await fetch("/static/sample/sample.json").then((r) => r.json());
  const byId = Object.fromEntries(sample.steps.map((s) => [s.id, s]));
  state.replay = sample;
  await chooseLanguage(sample.lang);
  try {
    for (let guard = 0; guard < 40 && state.phase === "step"; guard++) {
      const rec = byId[currentStep().id];
      if (!rec) break;
      await playAudio(rec.prompt_audio);
      setStatus("Patient is speaking…");
      await playAudio(rec.answer_audio);
      $("heardNative").textContent = rec.native;
      $("heardEnglish").textContent = rec.english !== rec.native ? rec.english : "";
      $("heard").classList.remove("hidden");
      await new Promise((r) => setTimeout(r, 700));
      await acceptAnswer({ native: rec.native, english: rec.english });
    }
    if (state.phase === "readback") {
      await playAudio(sample.readback.prompt_audio);
      await playAudio(sample.readback.answer_audio);
      await acceptAnswer({ native: "হ্যাঁ", english: "Yes" });
      await playAudio(sample.done_audio);
    }
  } finally {
    state.replay = null;
  }
}

function answerIsYes(answer) {
  const words = `${answer.native} ${answer.english}`.toLowerCase();
  if (/(^|\s)(no|not|nahi|नहीं|না|ନା|ಇಲ್ಲ|இல்லை)(\s|$|[.,!])/.test(words)) return false;
  if (/(^|\s)(yes|yeah|haan|ha|हाँ|हां|হ্যাঁ|ହଁ|ಹೌದು|ஆம்|ஆமா)(\s|$|[.,!])/.test(words)) return true;
  return null;
}

async function startReadback() {
  state.phase = "readback";
  $("promptText").textContent = "…";
  try {
    state.readback = await postJSON("/api/readback", { lang: state.lang, answers: state.answers });
  } catch (e) {
    state.readback = { native: "", english: "" };
  }
  if (state.replay) state.readback = { ...state.readback, native: state.replay.readback.native };
  renderStep();
}

async function finish() {
  let saved;
  try {
    saved = await postJSON("/api/intake", { token: state.token, lang: state.lang, answers: state.answers, corrections: state.corrections });
  } catch (e) {
    setStatus("Could not save: " + e.message);
    return;
  }
  state.phase = "done";
  const name = (saved.patient || {}).name_native || ""; // "my name is …" already removed by the server
  $("doneText").textContent = (name ? name + " · " : "") + state.texts.done;
  state.token = saved.token; // the server may give a different number if this one was taken
  $("doneToken").textContent = state.token;
  show("doneScreen");
  speak(state.texts.done);
  setTimeout(() => state.phase === "done" && reset(), 20000);
}

async function reset() {
  closeMic();
  state.config = await fetch("/api/config").then((r) => r.json());
  state.phase = "start";
  state.lang = null;
  $("token").value = state.config.next_token;
  state.texts = null;
  applyLabels();
  resetStartHint();
  show("startScreen");
  armIdle();
}

// ---------- wiring ----------
function bindHoldToTalk(btn) {
  btn.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    if (recording) return stopListening(); // second tap stops a tap-started recording
    pressStart = Date.now();
    startListening();
  });
  btn.addEventListener("pointerup", () => { if (recording && Date.now() - pressStart > 400) stopListening(); });
  btn.addEventListener("keydown", (e) => { if (e.code === "Space" && !e.repeat) { e.preventDefault(); startListening(); } });
  btn.addEventListener("keyup", (e) => { if (e.code === "Space") stopListening(); });
}

async function init() {
  state.config = await fetch("/api/config").then((r) => r.json());
  $("keyNotice").classList.toggle("hidden", state.config.key_set);
  $("staffBtn").addEventListener("click", () => {
    const open = $("staffPanel").classList.toggle("hidden") === false;
    $("staffBtn").setAttribute("aria-expanded", String(open));
  });
  $("token").value = state.config.next_token;
  $("langGrid").innerHTML = state.config.languages
    .map((l) => `<button class="lang" data-lang="${l.code}">${l.name}<small>${l.english}${l.beta ? " · beta" : ""}</small></button>`).join("");
  $("langGrid").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-lang]");
    if (b) chooseLanguage(b.dataset.lang);
  });
  buildLevels();
  bindHoldToTalk($("micBtn"));
  const startMic = $("speakToStart");
  startMic.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    if (!state.config.key_set) { // browser speech can't detect the language: ask for a tap
      setStartHint("Please tap your language below.");
      return;
    }
    state.lang = "unknown";
    startMic.classList.add("recording");
    setStartHint("Listening…");
    startListening();
  });
  startMic.addEventListener("pointerup", () => {
    if (!recording) return;
    startMic.classList.remove("recording");
    setStartHint("Understanding…");
    stopListening();
  });
  $("replayBtn").addEventListener("click", () => speak(currentPrompt()));
  $("showType").addEventListener("click", () => showType(true));
  $("typeSend").addEventListener("click", sendTyped);
  $("typeInput").addEventListener("keydown", (e) => { if (e.key === "Enter") sendTyped(); });
  $("yesNo").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-answer]");
    if (!b) return;
    const yes = b.dataset.answer === "yes";
    acceptAnswer({ native: yes ? "yes" : "no", english: yes ? "Yes" : "No" });
  });
  $("genderPick").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-gender]");
    if (b) acceptAnswer({ native: b.dataset.gender, english: b.dataset.gender });
  });
  $("scorePick").innerHTML = Array.from({ length: 10 }, (_, i) => `<button data-score="${i + 1}">${i + 1}</button>`).join("");
  $("scorePick").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-score]");
    if (b) acceptAnswer({ native: b.dataset.score, english: b.dataset.score });
  });
  $("nextPatient").addEventListener("click", reset);
  $("playSample").addEventListener("click", playSample);
  setupAttract();
}

// ---------- welcome screen and idle reset ----------
// The animated story plays whenever the kiosk is idle on the start screen. Any tap or
// key hides it. An intake left half-finished is cleared after a while, so the next
// patient never sees someone else's answers.
const ATTRACT_AFTER = 40000; // ms idle on the start screen before the story plays
const ABANDON_AFTER = 90000; // ms with no activity mid-intake before the kiosk resets
let lastActive = Date.now();

function showAttract() {
  if (state.phase !== "start" || state.replay) return;
  const frame = $("attractFrame");
  if (!frame.getAttribute("src")) frame.src = "/static/attract.html"; // story starts from the top
  $("attract").classList.remove("hidden");
}

function hideAttract() {
  $("attract").classList.add("hidden");
  $("attractFrame").removeAttribute("src"); // unload the 3D scene so it stops using the GPU
}

function attractShowing() { return !$("attract").classList.contains("hidden"); }

// Any touch or key counts as activity.
function armIdle() { lastActive = Date.now(); }

// Checked every 2 s against whatever screen is showing *now*, so a tap that changes
// the screen can never leave a stale timer behind.
function checkIdle() {
  if (attractShowing()) return;
  if (recording || busy || state.replay) return armIdle(); // speaking, waiting on the server, or the demo
  const idle = Date.now() - lastActive;
  if (state.phase === "start" && idle >= ATTRACT_AFTER) showAttract();
  else if (state.phase !== "start" && state.phase !== "done" && idle >= ABANDON_AFTER) {
    if (currentAudio) currentAudio.pause();
    reset().then(showAttract);
  }
}

function setupAttract() {
  $("attractTap").addEventListener("click", () => { hideAttract(); armIdle(); });
  for (const type of ["pointerdown", "keydown"]) document.addEventListener(type, armIdle, true);
  document.addEventListener("keydown", (e) => { if (attractShowing() && e.key !== "Tab") hideAttract(); }, true);
  setInterval(checkIdle, 2000);
  // Open with the story when the kiosk starts, unless the visitor asked for less motion.
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) showAttract();
}

function sendTyped() {
  const text = $("typeInput").value.trim();
  if (!text) return;
  $("typeInput").value = "";
  acceptAnswer({ native: text, english: text });
}

init();
