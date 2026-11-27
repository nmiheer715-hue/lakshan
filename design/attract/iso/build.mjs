// Lakshan welcome ("attract") screen, option A: a crafted isometric OPD waiting hall.
// A patient walks in, sits at the Lakshan kiosk, speaks in Bengali, gets a token,
// and is called to the doctor. Everything is SVG drawn with the isometric kit.
//   node design/attract/iso/build.mjs   ->  design/attract/iso/lakshan-iso.html
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as k from "../vendor/iso-kit.mjs";
import * as G from "../vendor/lathe.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const W = 980, H = 640;

// ---------- world (units ≈ 1 cm; x right-forward, y left-forward, z up) ----------
const FLOOR = { x: -220, y: -160, w: 390, d: 272, r: 3 };
const WALL_H = 150;
const DOOR_IN = { y0: -6, y1: 66, top: 108 };          // entrance, left wall (x = -220)
const DOOR_DR = { x0: 96, x1: 150, top: 112 };          // doctor's room, back wall (y = -160)
const KIOSK = [36, 44];                                  // kiosk stand
const STOOL = [76, 8];                                   // where the patient sits
const BENCH = { x: -168, y: -150, w: 128, d: 26, r: 2 }; // waiting bench against the back wall

const P = k.fitProjection(
  [...k.boxCorners(FLOOR, -8, WALL_H + 6), [-226, -166, WALL_H + 6], [FLOOR.x + FLOOR.w, FLOOR.y + FLOOR.d, -8]],
  W, H, { pad: 26, azimuth: 45, elevation: 30 },
);
const at = (p) => k.iso(p, P);
const S = (paths, o) => k.solidSvg(paths, o);
const L = (d, o) => k.lineSvg(d, o);
const D = (pts, o) => k.dotsSvg(pts, o);
const box = (plan, z, h, o = {}, steps = 3, bevel = 0) => S(k.slabOf(plan, z, h, P, steps, bevel), o);
const post = (x, y, r, z, h, o = {}, steps = 20) => S(k.cylinder(x, y, r, z, h, P, steps), o);
const ball = (c, r, o = {}) => S(G.sphereOf(c, r, P), o);
const fmt = (n) => Math.round(n * 10) / 10;

// A flat "screen" on the +x face of a part (x = const): local 2D coords (u along +y... we use -y so text reads),
// v up. Returns an SVG transform so ordinary rects and text can be drawn on that face.
function faceX(x, y0, z0) {
  const o = at([x, y0, z0]), ux = at([x, y0 - 1, z0]), vz = at([x, y0, z0 + 1]);
  return `matrix(${fmt(ux[0] - o[0])} ${fmt(ux[1] - o[1])} ${fmt(o[0] - vz[0])} ${fmt(o[1] - vz[1])} ${fmt(o[0])} ${fmt(o[1])})`;
}
// The same on the +y face (y = const), u along +x.
function faceY(y, x0, z0) {
  const o = at([x0, y, z0]), ux = at([x0 + 1, y, z0]), vz = at([x0, y, z0 + 1]);
  return `matrix(${fmt(ux[0] - o[0])} ${fmt(ux[1] - o[1])} ${fmt(o[0] - vz[0])} ${fmt(o[1] - vz[1])} ${fmt(o[0])} ${fmt(o[1])})`;
}

// ---------- room ----------
function floor() {
  const out = [`<path class="iso-halo" d="${k.haloOf(k.insetPlan(FLOOR, -6), -8, 2, P)}" style="filter:blur(6px)"/>`];
  out.push(box(FLOOR, -8, 8, { tone: "mid", className: "paint-floor" }, 3, 1));
  const lines = [];
  for (let x = FLOOR.x + 40; x < FLOOR.x + FLOOR.w; x += 40) lines.push(k.lineOnTop([x, FLOOR.y], [x, FLOOR.y + FLOOR.d], 0, P));
  for (let y = FLOOR.y + 40; y < FLOOR.y + FLOOR.d; y += 40) lines.push(k.lineOnTop([FLOOR.x, y], [FLOOR.x + FLOOR.w, y], 0, P));
  out.push(L(lines.join(""), { tone: "faint" }));
  // yellow "walk here" guide strip from the door to the kiosk, like hospital floor tape
  const tape = [[-216, 30], [-120, 30], [-40, 14], [34, 2], [56, 4]];
  out.push(`<path class="tape" d="${k.onTop(tape, 0.2, P)}"/>`);
  for (let i = 1; i < tape.length - 1; i += 1) out.push(D([at([...tape[i], 0.2])], { size: 1.2, tone: "mid" }));
  return out.join("");
}

function walls() {
  const out = [];
  // back wall (y = -166..-160) and left wall (x = -226..-220), with a skirting band
  out.push(box({ x: -226, y: -166, w: FLOOR.w + 6, d: 6, r: 0 }, 0, WALL_H, { tone: "mid", className: "paint-wall" }, 2));
  out.push(box({ x: -226, y: -166, w: 6, d: FLOOR.d + 6, r: 0 }, 0, WALL_H, { tone: "mid", className: "paint-wall2" }, 2));
  out.push(box({ x: -220, y: -160, w: FLOOR.w, d: 1.2, r: 0 }, 0, 10, { tone: "lo", className: "paint-skirt" }, 2));
  out.push(box({ x: -220, y: -160, w: 1.2, d: FLOOR.d, r: 0 }, 0, 10, { tone: "lo", className: "paint-skirt" }, 2));
  return out.join("");
}

function entrance() {
  const out = [];
  // daylight seen through the doorway: a pale panel on the wall face, with a path and a tree
  out.push(`<g transform="${faceX(-219.6, DOOR_IN.y1, 0)}"><rect class="sky" x="0" y="${-DOOR_IN.top}" width="${DOOR_IN.y1 - DOOR_IN.y0}" height="${DOOR_IN.top}"/>
    <rect class="sky-ground" x="0" y="-18" width="${DOOR_IN.y1 - DOOR_IN.y0}" height="18"/>
    <circle class="sky-tree" cx="16" cy="-46" r="13"/><rect class="sky-trunk" x="14.5" y="-34" width="3" height="16"/>
    <circle class="sun" cx="56" cy="-86" r="7"/></g>`);
  // the two sliding glass leaves (moved by the live script)
  for (const [name, y0] of [["leafA", DOOR_IN.y0], ["leafB", (DOOR_IN.y0 + DOOR_IN.y1) / 2]]) {
    const leaf = { x: -219.5, y: y0, w: 2, d: (DOOR_IN.y1 - DOOR_IN.y0) / 2, r: 0 };
    out.push(`<g data-part="${name}">${box(leaf, 0, DOOR_IN.top - 2, { tone: "lo", className: "glass" }, 2)}
      ${L(k.segment([-217.5, y0 + 4, 52], [-217.5, y0 + leaf.d - 4, 52], P), { tone: "mid" })}</g>`);
  }
  // frame: two posts and a lintel with a small "ENTRY" lamp
  out.push(box({ x: -220, y: DOOR_IN.y0 - 5, w: 5, d: 5, r: 0.5 }, 0, DOOR_IN.top + 6, { tone: "mid", className: "paint-frame" }, 2, 0.5));
  out.push(box({ x: -220, y: DOOR_IN.y1, w: 5, d: 5, r: 0.5 }, 0, DOOR_IN.top + 6, { tone: "mid", className: "paint-frame" }, 2, 0.5));
  out.push(box({ x: -220, y: DOOR_IN.y0 - 5, w: 5, d: DOOR_IN.y1 - DOOR_IN.y0 + 10, r: 0.5 }, DOOR_IN.top, 6, { tone: "mid", className: "paint-frame" }, 2, 0.5));
  out.push(D([at([-215, DOOR_IN.y0 - 2.5, DOOR_IN.top + 3]), at([-215, DOOR_IN.y1 + 2.5, DOOR_IN.top + 3])], { size: 0.6 }));
  // a health poster beside the door: a big heart and three rule lines
  const px = -219.4, py = -76, pz = 56;
  out.push(`<g transform="${faceX(px, py, pz)}"><rect class="poster" x="0" y="-44" width="34" height="44" rx="1.5"/>
    <path class="poster-heart" d="M17 -29c-3-5-11-4-11 2 0 6 11 12 11 12s11-6 11-12c0-6-8-7-11-2z"/>
    <path class="poster-rule" d="M7 -10h20M7 -6h14"/></g>`);
  return out.join("");
}

function backWallThings() {
  const out = [];
  // tube light
  out.push(box({ x: -120, y: -159, w: 120, d: 3, r: 1 }, 128, 4, { tone: "lo", className: "lamp" }, 3));
  // wall clock (hands driven live)
  const C = [-60, -159.4, 100];
  out.push(`<g transform="${faceY(C[1], C[0], C[2])}"><circle class="clock" cx="0" cy="0" r="12"/>
    ${Array.from({ length: 12 }, (_, i) => { const a = (i / 12) * Math.PI * 2; return `<path class="clock-tick" d="M${fmt(Math.sin(a) * 9.5)} ${fmt(-Math.cos(a) * 9.5)}L${fmt(Math.sin(a) * 11)} ${fmt(-Math.cos(a) * 11)}"/>`; }).join("")}
    <path data-part="hourHand" class="clock-hand" d="M0 0L0 -6"/><path data-part="minHand" class="clock-hand thin" d="M0 0L0 -9"/>
    <circle class="clock-pin" r="1"/></g>`);
  // doctor's room: frame, door leaf, nameplate, and the token board above it
  const { x0, x1, top } = DOOR_DR;
  out.push(box({ x: x0 - 5, y: -160, w: 5, d: 5, r: 0.5 }, 0, top + 6, { tone: "mid", className: "paint-frame" }, 2, 0.5));
  out.push(box({ x: x1, y: -160, w: 5, d: 5, r: 0.5 }, 0, top + 6, { tone: "mid", className: "paint-frame" }, 2, 0.5));
  out.push(box({ x: x0 - 5, y: -160, w: x1 - x0 + 10, d: 5, r: 0.5 }, top, 6, { tone: "mid", className: "paint-frame" }, 2, 0.5));
  out.push(`<g data-part="drDoor">${box({ x: x0, y: -159.5, w: x1 - x0, d: 2.5, r: 0 }, 0, top - 1, { tone: "mid", className: "paint-door" }, 2)}
    ${D([at([x1 - 7, -157, 54])], { size: 1.3, tone: "hi" })}</g>`);
  out.push(`<g transform="${faceY(-156.8, x0 + 6, 82)}"><rect class="plate" x="0" y="-9" width="${x1 - x0 - 12}" height="9" rx="1"/>
    <text class="plate-text" x="${(x1 - x0 - 12) / 2}" y="-2.6">DOCTOR · OPD 2</text></g>`);
  // token board: a dark display that shows the number being called
  const board = { x: x0 - 2, y: -159, w: x1 - x0 + 4, d: 4, r: 1 };
  out.push(box(board, top + 10, 18, { tone: "mid", className: "board" }, 3, 0.6));
  out.push(`<g transform="${faceY(-155, x0 + 1, top + 12)}"><rect class="board-face" x="0" y="-14" width="${x1 - x0 - 2}" height="14" rx="1"/>
    <text data-part="boardText" class="board-text" x="${(x1 - x0 - 2) / 2}" y="-3.6">NOW · A-016</text></g>`);
  return out.join("");
}

// ---------- people ----------
// A person built from turned parts: feet, legs or skirt, torso, arms, head, hair.
// paint: { body, legs, skin, hair } class names. Built at the origin; moved with translateAlong.
function person({ body = "paint-shirt", legs = "paint-trouser", skin = "paint-skin", hair = "paint-hair", saree = false, seated = false, bun = false, part = "", face = [1, 0] } = {}) {
  const [fx, fy] = face, [sx, sy] = [-fy, fx];
  const out = [`<path class="iso-halo" d="${k.haloOf({ x: -9, y: -9, w: 18, d: 18, r: 9 }, 0, 0.1, P)}" style="filter:blur(3px)"/>`];
  const hip = seated ? 34 : 46;
  if (seated) {
    // thighs reach forward (toward -x, the kiosk) and shins hang down to the floor
    out.push(box({ x: -18, y: -7, w: 16, d: 14, r: 4 }, hip - 7, 7, { tone: "mid", className: saree ? body : legs }, 4));
    out.push(post(-16, -3.5, 3, 0, hip - 7, { tone: "mid", className: saree ? body : legs }, 14));
    out.push(post(-16, 3.5, 3, 0, hip - 7, { tone: "mid", className: saree ? body : legs }, 14));
    out.push(box({ x: -22, y: -6, w: 8, d: 4, r: 1.5 }, 0, 2.5, { tone: "lo", className: "paint-shoe" }, 3));
    out.push(box({ x: -22, y: 2, w: 8, d: 4, r: 1.5 }, 0, 2.5, { tone: "lo", className: "paint-shoe" }, 3));
  } else if (saree) {
    out.push(`<g data-part="${part}footA">${box({ x: -3, y: -5.5, w: 8, d: 4, r: 1.5 }, 0, 2.5, { tone: "lo", className: "paint-shoe" }, 3)}</g>`);
    out.push(`<g data-part="${part}footB">${box({ x: -3, y: 1.5, w: 8, d: 4, r: 1.5 }, 0, 2.5, { tone: "lo", className: "paint-shoe" }, 3)}</g>`);
    out.push(S(G.solidOf([[0, 11], [hip - 4, 8.2, 1], [hip, 7.6]], G.frameAlong([0, 0, 2], [0, 0, 1]), P), { tone: "mid", className: body }));
  } else {
    for (const [name, y] of [["legA", -3.6], ["legB", 3.6]]) {
      out.push(`<g data-part="${part}${name}">${box({ x: -3, y: y - 2, w: 8, d: 4, r: 1.5 }, 0, 2.5, { tone: "lo", className: "paint-shoe" }, 3)}${post(0, y, 3, 2, hip - 2, { tone: "mid", className: legs }, 14)}</g>`);
    }
  }
  // torso, a little wider at the shoulders, with a seam at the waist
  const F = G.frameAlong([0, 0, hip - 2], [0, 0, 1]);
  out.push(S(G.solidOf([[0, 8.2], [10, 8.6, 1], [20, 9.4, 1], [26, 8.4], [28, 4]], F, P), { tone: "mid", className: body, inner: L(G.arcOf(F, 3, 8.3, P), { tone: "lo" }) }));
  if (saree) {
    // the pallu: a draped band over the left shoulder
    out.push(box({ x: -2, y: 5.4, w: 6, d: 4, r: 1.5 }, hip + 2, 26, { tone: "mid", className: "paint-pallu" }, 3));
  }
  // arms (a little in front of the body so they swing visibly)
  for (const [name, y] of [["armA", -10.5], ["armB", 10.5]]) {
    out.push(`<g data-part="${part}${name}">${post(0, y, 2.6, hip + 2, 23, { tone: "mid", className: seated ? skin : body }, 12)}${ball([0, y, hip + 1.5], 2.6, { tone: "mid", className: skin })}</g>`);
  }
  // neck, head, hair
  out.push(post(0, 0, 2.6, hip + 26, 4, { tone: "mid", className: skin }, 12));
  out.push(ball([0, 0, hip + 37], 8, { tone: "mid", className: skin }));
  // hair sits on the back and top of the head, away from the face
  out.push(ball([-fx * 2.2, -fy * 2.2, hip + 39.6], 7.4, { tone: "mid", className: hair }));
  if (bun) out.push(ball([-fx * 7.2, -fy * 7.2, hip + 38.4], 3.8, { tone: "mid", className: hair }));
  // face on the side the person looks toward: two eyes, a small smile, a bindi
  const f = (along, side, z) => [fx * along + sx * side, fy * along + sy * side, z];
  out.push(D([at(f(7.2, 2.8, hip + 38.4)), at(f(7.2, -2.8, hip + 38.4))], { size: 0.95, tone: "hi" }));
  out.push(L(k.segment(f(7.5, -1.8, hip + 34.2), f(7.5, 1.8, hip + 34.2), P), { tone: "hi" }));
  if (saree) out.push(D([at(f(7.8, 0, hip + 41.4))], { size: 0.85, tone: "red" }));
  return out.join("");
}

function bench() {
  const out = [`<path class="iso-halo" d="${k.haloOf(BENCH, 0, 0.1, P)}" style="filter:blur(3px)"/>`];
  for (const x of [BENCH.x + 8, BENCH.x + BENCH.w - 8]) {
    out.push(box({ x: x - 2, y: BENCH.y + 3, w: 4, d: 4, r: 0.5 }, 0, 24, { tone: "mid", className: "paint-metal" }, 2));
    out.push(box({ x: x - 2, y: BENCH.y + BENCH.d - 7, w: 4, d: 4, r: 0.5 }, 0, 24, { tone: "mid", className: "paint-metal" }, 2));
  }
  out.push(box({ x: BENCH.x, y: BENCH.y, w: BENCH.w, d: 4, r: 1 }, 24, 30, { tone: "mid", className: "paint-seat" }, 3, 0.6));
  out.push(box(BENCH, 24, 4, { tone: "mid", className: "paint-seat" }, 3, 0.8));
  const screws = [];
  for (let x = BENCH.x + 14; x < BENCH.x + BENCH.w; x += 26) screws.push(at([x, BENCH.y + BENCH.d - 3, 28]));
  out.push(D(screws, { size: 0.5, tone: "lo" }));
  return out.join("");
}

function plant() {
  const out = [];
  const [x, y] = [-196, -136];
  out.push(`<path class="iso-halo" d="${k.haloOf({ x: x - 13, y: y - 13, w: 26, d: 26, r: 13 }, 0, 0.1, P)}" style="filter:blur(3px)"/>`);
  out.push(S(G.solidOf([[0, 8], [20, 11], [22, 12], [24, 12]], G.frameAlong([x, y, 0], [0, 0, 1]), P), { tone: "mid", className: "paint-pot" }));
  for (const [dx, dy, dz, r] of [[-4, 2, 34, 9], [5, -3, 38, 8], [0, 0, 48, 9], [-2, 6, 44, 7], [4, 5, 32, 7]]) out.push(ball([x + dx, y + dy, dz], r, { tone: "mid", className: "paint-leaf" }));
  return out.join("");
}

// ---------- the Lakshan kiosk ----------
function kioskBack() {
  const [x, y] = KIOSK;
  const out = [`<path class="iso-halo" d="${k.haloOf({ x: x - 20, y: y - 20, w: 40, d: 40, r: 20 }, 0, 0.1, P)}" style="filter:blur(4px)"/>`];
  out.push(S(G.solidOf([[0, 18], [2, 18], [3.2, 16.4, 1], [4, 14]], G.frameAlong([x, y, 0], [0, 0, 1]), P), { tone: "mid", className: "paint-kiosk" }));
  out.push(post(x, y, 3.4, 4, 76, { tone: "mid", className: "paint-metal" }, 18));
  out.push(L([20, 40, 60].map((z) => k.sideArc(x, y, 3.4, z, P, 12)).join(""), { tone: "faint" }));
  // stool for the patient
  out.push(post(STOOL[0], STOOL[1], 9, 0, 1.6, { tone: "lo", className: "paint-metal" }, 24));
  out.push(post(STOOL[0], STOOL[1], 2, 1.6, 26, { tone: "mid", className: "paint-metal" }, 12));
  out.push(post(STOOL[0], STOOL[1], 10, 27.5, 4, { tone: "mid", className: "paint-kiosk" }, 28));
  return out.join("");
}

function kioskHead() {
  const [x, y] = KIOSK;
  const out = [];
  // the tablet head: a thick housing whose +x face carries the screen, a speaker grille and a mic
  const housing = { x: x - 6, y: y - 30, w: 10, d: 60, r: 3 };
  out.push(box(housing, 80, 44, { tone: "mid", className: "paint-kiosk" }, 4, 1));
  // token printer slot under the screen
  out.push(box({ x: x + 3.4, y: y - 10, w: 1.4, d: 20, r: 0.4 }, 84, 3, { tone: "lo", className: "paint-slot" }, 2));
  // the screen (live): drawn in the plane of the +x face
  out.push(`<g data-part="screen" transform="${faceX(x + 4.1, y + 26, 90)}">
    <rect class="screen" x="0" y="-31" width="52" height="31" rx="1.6"/>
    <g data-screen="idle"><text class="scr-title" x="26" y="-19">লক্ষণ</text><text class="scr-sub" x="26" y="-11">कहिए · বলুন · Speak</text>
      <circle class="scr-mic" cx="26" cy="-4.6" r="2.6"/></g>
    <g data-screen="ask" opacity="0"><text class="scr-q" x="26" y="-21">আপনার সমস্যার কথা</text><text class="scr-q" x="26" y="-15">নিজের ভাষায় বলুন</text>
      ${[0, 1, 2, 3, 4, 5, 6].map((i) => `<rect data-bar="${i}" class="scr-bar" x="${15 + i * 3.4}" y="-8" width="2" height="4" rx="1"/>`).join("")}</g>
    <g data-screen="done" opacity="0"><circle class="scr-ok" cx="26" cy="-18" r="7"/><path class="scr-tick" d="M22.4 -18.2l2.6 2.6 5.2-5.4"/>
      <text class="scr-token" x="26" y="-4.4">টোকেন A-017</text></g>
  </g>`);
  out.push(D([at([x + 4.2, y - 26, 118]), at([x + 4.2, y - 24, 118]), at([x + 4.2, y - 22, 118])], { size: 0.5, tone: "lo" }));
  // the printed token slip (slides out of the slot live)
  out.push(`<g data-part="slip" opacity="0">${box({ x: x + 3.8, y: y - 6, w: 10, d: 12, r: 0.4 }, 85.6, 0.6, { tone: "lo", className: "paper" }, 2)}</g>`);
  return out.join("");
}

// ---------- assemble ----------
const people = [
  `<g transform="${k.translateAlong(P, [BENCH.x + 30, BENCH.y + 16, 0])}">${person({ seated: true, body: "paint-kurta", legs: "paint-trouser", hair: "paint-grey", face: [0.6, 0.8] })}</g>`,
  `<g transform="${k.translateAlong(P, [BENCH.x + 92, BENCH.y + 16, 0])}">${person({ seated: true, saree: true, body: "paint-saree2", hair: "paint-hair", bun: true, face: [0.8, 0.6] })}</g>`,
];

const svg = k.figureSvg({
  width: W,
  height: H,
  label: "An isometric hospital outpatient hall. A woman in a marigold saree walks in through the glass doors, follows the yellow floor tape to the Lakshan kiosk, sits, and speaks in Bengali. The kiosk screen listens, shows a tick and prints token A-017; the token board above the doctor's door calls A-017 and she walks to the doctor.",
  body: [
    floor(),
    walls(),
    entrance(),
    backWallThings(),
    plant(),
    bench(),
    ...people,
    `<g data-slot="behind"></g>`,
    kioskBack(),
    `<g data-slot="middle"></g>`,
    kioskHead(),
    `<g data-slot="front"></g>`,
    // the walking patient and her seated pose (moved between slots by depth)
    `<g data-part="walker">${person({ saree: true, body: "paint-saree", bun: true, part: "w", face: [0.94, 0.34] })}</g>`,
    `<g data-part="walker2" opacity="0">${person({ saree: true, body: "paint-saree", bun: true, part: "v", face: [0.24, -0.97] })}</g>`,
    `<g data-part="sitter" opacity="0">${person({ saree: true, body: "paint-saree", bun: true, seated: true, face: [-0.74, 0.67] })}</g>`,
    // speech: sound waves and a bubble near her head (screen space, placed live)
    `<g data-part="voice" opacity="0">
      <path class="wave" d="M0 -8a10 10 0 0 1 0 16"/><path class="wave" d="M5 -13a16 16 0 0 1 0 26"/><path class="wave" d="M10 -18a22 22 0 0 1 0 36"/>
    </g>`,
    `<g data-part="bubble" opacity="0">
      <path class="bubble" d="M0 0h112a8 8 0 0 1 8 8v20a8 8 0 0 1-8 8H30l-10 10 2-10H8a8 8 0 0 1-8-8V8a8 8 0 0 1 8-8z"/>
      <text class="bubble-text" x="60" y="22">চার দিন ধরে জ্বর…</text>
    </g>`,
  ],
});

// ---------- live ----------
const kit = readFileSync(join(HERE, "../vendor/iso-kit.mjs"), "utf8").replace(/^export /gm, "");
const live = `
const P = ${JSON.stringify(P)};
const KIOSK = ${JSON.stringify(KIOSK)}, STOOL = ${JSON.stringify(STOOL)};
const svg = document.querySelector(".iso-stage svg");
const $ = (q) => svg.querySelector(q);
const walkerIn = $('[data-part="walker"]'), walkerOut = $('[data-part="walker2"]'), sitter = $('[data-part="sitter"]');
const slots = { behind: $('[data-slot="behind"]'), middle: $('[data-slot="middle"]'), front: $('[data-slot="front"]') };
const readout = document.querySelector("[data-readout]");
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const ease = (t) => t < 0 ? 0 : t > 1 ? 1 : t * t * (3 - 2 * t);
const lerp = (a, b, t) => a + (b - a) * t;

// The story, in seconds. Every beat is a crossfade or an eased move, never a jump.
const T = 26;
const PATH_IN = [[-236, 30], [-190, 30], [-120, 30], [-40, 14], [34, 0], [STOOL[0], STOOL[1] - 26], [STOOL[0], STOOL[1]]];
const PATH_OUT = [[STOOL[0], STOOL[1]], [STOOL[0] + 10, -40], [123, -110], [123, -146]];
function along(path, t) {
  const segs = []; let total = 0;
  for (let i = 1; i < path.length; i++) { const l = Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]); segs.push(l); total += l; }
  let d = ease(t) * total;
  for (let i = 0; i < segs.length; i++) { if (d <= segs[i]) { const f = segs[i] ? d / segs[i] : 0; return [lerp(path[i][0], path[i + 1][0], f), lerp(path[i][1], path[i + 1][1], f), i]; } d -= segs[i]; }
  return [...path[path.length - 1], segs.length - 1];
}
const show = (el, o) => el.setAttribute("opacity", o.toFixed(3));
const beats = [
  [0, "The doors open. A patient arrives at the OPD."],
  [3.2, "She follows the yellow tape to the Lakshan kiosk."],
  [9.4, "She sits. The kiosk greets her in Bengali, Hindi and English."],
  [11.4, "She describes the problem in her own words: “চার দিন ধরে জ্বর…”"],
  [16.4, "Lakshan understands, sends five English lines to the doctor, and prints token A-017."],
  [19.6, "The board calls A-017. Off she goes to the doctor."],
];
const door = (open) => { const s = 28 * ease(open); $('[data-part="leafA"]').setAttribute("transform", translateAlong(P, [0, -s, 0])); $('[data-part="leafB"]').setAttribute("transform", translateAlong(P, [0, s, 0])); };
function place(el, x, y, z) { el.setAttribute("transform", translateAlong(P, [x, y, z])); }
function slotFor(x, y) {
  const d = x + y, kd = KIOSK[0] + KIOSK[1];
  return d < kd - 18 ? slots.behind : d < kd + 4 ? slots.middle : slots.front;
}
function draw(t) {
  // doors: open 0–1.6 s, close again 5–6.4 s; reopen nothing
  door(t < 5 ? ease(t / 1.6) : 1 - ease((t - 5) / 1.4));
  // walking in 0.8–9.4, sitting 9.4–19.6, walking out 19.6–24, fade 24–26
  let x, y, z = 0, walking = false, seated = 0, alpha = 1;
  if (t < 9.4) { [x, y] = along(PATH_IN, (t - 0.8) / 8.6); walking = t > 0.8 && t < 9.2; }
  else if (t < 19.6) { [x, y] = STOOL; seated = ease((t - 9.4) / 0.6) * (1 - ease((t - 19.0) / 0.6)); }
  else { [x, y] = along(PATH_OUT, (t - 19.6) / 4.6); walking = t < 24.1; }
  if (t > 24) alpha = 1 - ease((t - 24) / 1.2);
  if (t < 0.8) alpha = ease(t / 0.8);
  const phase = t * 6.2;
  const step = walking ? Math.sin(phase) : 0;
  z = walking ? Math.abs(Math.cos(phase)) * 1.4 : 0;
  const leaving = t >= 19.6, walker = leaving ? walkerOut : walkerIn, other = leaving ? walkerIn : walkerOut;
  show(other, 0);
  place(walker, x, y, z);
  place(sitter, ...STOOL, 0);
  // legs/feet and arms swing in opposite phase
  const pre = leaving ? "v" : "w";
  for (const [name, s] of [[pre + "footA", 1], [pre + "footB", -1]]) { const el = $('[data-part="' + name + '"]'); if (el) el.setAttribute("transform", translateAlong(P, leaving ? [0, step * 4 * s, 0] : [-step * 4 * s, 0, 0])); }
  for (const [name, s] of [[pre + "armA", -1], [pre + "armB", 1]]) { const el = $('[data-part="' + name + '"]'); if (el) el.setAttribute("transform", translateAlong(P, leaving ? [0, step * 3 * s, 0] : [-step * 3 * s, 0, 0])); }
  const slot = slotFor(x, y);
  if (walker.parentNode !== slot) slot.appendChild(walker);
  show(walker, alpha * (1 - seated));
  show(sitter, seated);
  if (sitter.parentNode !== slots.front) slots.front.appendChild(sitter);
  // kiosk screen: idle → ask (listening bars) → done (tick + token)
  const ask = ease((t - 9.8) / 0.6) * (1 - ease((t - 16.2) / 0.5));
  const done = ease((t - 16.4) / 0.6) * (1 - ease((t - 23) / 1));
  show($('[data-screen="idle"]'), 1 - Math.max(ask, done));
  show($('[data-screen="ask"]'), ask);
  show($('[data-screen="done"]'), done);
  const talking = t > 11.4 && t < 16 ? 1 : 0;
  svg.querySelectorAll("[data-bar]").forEach((bar, i) => {
    const h = 2 + (talking ? (Math.sin(t * 13 + i * 1.7) * 0.5 + 0.5) * 9 * Math.sin(Math.PI * Math.min(1, (t - 11.4) / 4.6)) : 0);
    bar.setAttribute("height", h.toFixed(2)); bar.setAttribute("y", (-4 - h).toFixed(2));
  });
  // voice waves and bubble next to her head
  const head = iso([STOOL[0] - 9, STOOL[1], 76], P);
  const voice = $('[data-part="voice"]');
  voice.setAttribute("transform", "translate(" + (head[0] - 2) + " " + head[1] + ") scale(-1 1)");
  show(voice, talking * (0.55 + 0.45 * Math.sin(t * 9)));
  const bubble = $('[data-part="bubble"]');
  bubble.setAttribute("transform", "translate(" + (head[0] + 4) + " " + (head[1] - 74) + ")");
  show(bubble, ease((t - 11.8) / 0.5) * (1 - ease((t - 15.8) / 0.5)));
  // token slip
  const slip = $('[data-part="slip"]');
  const out = ease((t - 17) / 1.2);
  slip.setAttribute("transform", translateAlong(P, [out * 9, 0, 0]));
  show(slip, Math.min(1, (t - 16.9) * 4) > 0 && t < 23.5 ? 1 - ease((t - 22.6) / 0.8) : 0);
  // token board and the doctor's door
  const call = t > 19.2 && t < 25.5;
  const board = $('[data-part="boardText"]');
  const text = call ? "NOW · A-017" : "NOW · A-016";
  if (board.textContent !== text) board.textContent = text;
  board.classList.toggle("called", call && Math.floor(t * 2.5) % 2 === 0 && t < 21);
  const open = ease((t - 22.6) / 0.8) * (1 - ease((t - 25) / 0.8));
  $('[data-part="drDoor"]').setAttribute("transform", translateAlong(P, [-48 * open, 0, 0]));
  // wall clock keeps real time
  const now = new Date();
  const m = (now.getMinutes() + now.getSeconds() / 60) / 60, h = ((now.getHours() % 12) + m) / 12;
  $('[data-part="minHand"]').setAttribute("transform", "rotate(" + (m * 360).toFixed(1) + ")");
  $('[data-part="hourHand"]').setAttribute("transform", "rotate(" + (h * 360).toFixed(1) + ")");
  // narration
  const beat = beats.filter(([at]) => t >= at).pop();
  if (readout.textContent !== beat[1]) readout.textContent = beat[1];
}
let start = performance.now(), frame = 0, visible = true;
function tick(now) {
  const t = ((now - start) / 1000) % T;
  draw(t);
  frame = visible ? requestAnimationFrame(tick) : 0;
}
document.addEventListener("visibilitychange", () => { visible = !document.hidden; if (visible && !frame) frame = requestAnimationFrame(tick); });
const fixed = new URLSearchParams(location.search).get("t");
if (fixed !== null) draw(+fixed); else if (still) draw(13); else frame = requestAnimationFrame(tick);
window.__lakshanSeek = (t) => { cancelAnimationFrame(frame); frame = 0; draw(t); };
`;

const STYLE = `
<style>
.iso[data-theme="light"]{--anatomy-page:#efeae0;--anatomy-card:#fbf8f2}
.tape{fill:none;stroke:#e9b52b;stroke-width:3.2;stroke-linecap:round;stroke-linejoin:round;opacity:.85}
.sky{fill:#cfe7f1}.sky-ground{fill:#bcd7a5}.sky-tree{fill:#7fb069}.sky-trunk{fill:#8a6a4a}.sun{fill:#f6d77a}
.poster{fill:#fff;stroke:var(--anatomy-lo);stroke-width:.6}.poster-heart{fill:#e5484d}.poster-rule{stroke:var(--anatomy-mid);stroke-width:.8;fill:none}
.clock{fill:#fff;stroke:var(--anatomy-hi);stroke-width:1}.clock-tick{stroke:var(--anatomy-hi);stroke-width:.7}.clock-hand{stroke:var(--anatomy-hi);stroke-width:1.4;stroke-linecap:round}.clock-hand.thin{stroke-width:.8}.clock-pin{fill:var(--anatomy-hi)}
.plate{fill:#fff;stroke:var(--anatomy-mid);stroke-width:.5}.plate-text{font:600 4.4px ui-sans-serif,system-ui;fill:var(--anatomy-hi);text-anchor:middle;letter-spacing:.4px}
.board-face{fill:#14201b}.board-text{font:700 7.6px ui-monospace,Consolas,monospace;fill:#7ee0a8;text-anchor:middle;letter-spacing:.6px}
.board-text.called{fill:#fff36b}
.screen{fill:#0f3d31}.scr-title{font:700 9px "Noto Sans Bengali",system-ui;fill:#fff;text-anchor:middle}.scr-sub{font:4.2px "Noto Sans Devanagari","Noto Sans Bengali",system-ui;fill:#bfe9d7;text-anchor:middle}
.scr-mic{fill:#ffd166}.scr-q{font:600 4.6px "Noto Sans Bengali",system-ui;fill:#fff;text-anchor:middle}.scr-bar{fill:#ffd166}
.scr-ok{fill:#2fbf71}.scr-tick{fill:none;stroke:#fff;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}.scr-token{font:700 5.4px "Noto Sans Bengali",system-ui;fill:#fff;text-anchor:middle}
.wave{fill:none;stroke:#0b6b52;stroke-width:1.6;stroke-linecap:round}
.bubble{fill:#fff;stroke:#0b6b52;stroke-width:1.2}.bubble-text{font:600 12px "Noto Sans Bengali",system-ui;fill:#123;text-anchor:middle}
${paint("paint-floor", "#e9e3d6", "#d8d0bf")}${paint("paint-wall", "#f3efe6", "#e4ddcd")}${paint("paint-wall2", "#ece6da", "#ddd5c4")}
${paint("paint-skirt", "#8fb5a8", "#7aa093")}${paint("paint-frame", "#5d7b72", "#4d685f")}${paint("paint-door", "#c99a62", "#b48550")}
${paint("glass", "#d6ecf2", "#c2dde5")}${paint("lamp", "#ffffff", "#ecebe6")}${paint("board", "#2a3a34", "#1f2c27")}
${paint("paint-kiosk", "#f7f7f4", "#dfe3df")}${paint("paint-metal", "#9aa6a2", "#808c88")}${paint("paint-slot", "#5c6461", "#4a514f")}${paint("paper", "#ffffff", "#eeeeea")}
${paint("paint-seat", "#5d8fa6", "#4b7a90")}${paint("paint-pot", "#c4744a", "#ad613b")}${paint("paint-leaf", "#4f9a5a", "#3f824a")}
${paint("paint-saree", "#f2a33a", "#de8d24")}${paint("paint-pallu", "#c2264b", "#a91e3f")}${paint("paint-saree2", "#7b5fb0", "#674c99")}
${paint("paint-kurta", "#e8e4d8", "#d4cfc0")}${paint("paint-shirt", "#4f7cac", "#416a95")}${paint("paint-trouser", "#4a4f5c", "#3c404b")}
${paint("paint-skin", "#c98e63", "#b47a51")}${paint("paint-hair", "#2b2420", "#1f1a17")}${paint("paint-grey", "#bdbab3", "#a7a39b")}${paint("paint-shoe", "#3b3430", "#2d2724")}
.iso-plate-corner[data-corner="readout"]{max-width:62%;text-align:right;color:var(--anatomy-strong)}
</style>`;
function paint(cls, top, side) {
  return `.${cls}>.iso-fill{fill:${side}}.${cls}>.iso-top{fill:${top}}.${cls}>.iso-shade[data-shade="0"]{fill:color-mix(in srgb,${side} 78%,#000)}.${cls}>.iso-shade[data-shade="1"]{fill:color-mix(in srgb,${side} 86%,#000)}.${cls}>.iso-shade[data-shade="2"]{fill:color-mix(in srgb,${side} 93%,#000)}.${cls}>.iso-shade[data-shade="3"]{fill:${side}}`;
}

const body = STYLE + k.plateHtml({
  fig: "Lakshan",
  title: "Speak your symptoms before you see the doctor",
  hint: "A patient's visit, start to finish",
  readout: "The doors open. A patient arrives at the OPD.",
  caption: "Welcome screen for the Lakshan kiosk: it plays while nobody is using the kiosk, and shows new patients what to do.",
  body: `<div class="iso-stage">${svg}</div>`,
});
writeFileSync(join(HERE, "lakshan-iso.html"), k.pageHtml({ title: "Lakshan · welcome", theme: "light", body, script: kit + live, width: 1040 }));
console.log("wrote lakshan-iso.html");
