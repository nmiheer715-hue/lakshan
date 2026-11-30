# Lakshan

**Patients speak their symptoms in their own language while they wait. The doctor reads five clear lines before they sit down.**

Built for the Scaler × Wispr Flow *India Runs on Voice* hackathon (theme: Healthcare access).

**Try it live:** https://lakshan-ef5v.onrender.com (patient kiosk) · https://lakshan-ef5v.onrender.com/doctor (doctor view, use a sample doctor). It runs on Render's free plan, so the first visit after a quiet spell takes about a minute to wake up, and test data resets when it restarts. Please don't enter real patient details.

In a busy government OPD a patient gets about two minutes with the doctor. When the patient doesn't share the doctor's language or can't read, much of that time goes on working out what is wrong. Lakshan uses the waiting time instead:

1. Staff hand over a tablet with the patient's token number.
2. The patient picks a language (or just speaks), gives spoken consent, describes the problem first, and then says their name and mobile number. The name stops token mix-ups; the number links repeat visits, so the doctor sees earlier complaints and plans.
3. They describe the problem in their own words, then answer short spoken questions, danger signs first.
4. Lakshan reads back what it understood, in their language, so they can correct it.
5. The doctor view shows a five-line English summary per token. Danger signs are shown in red and move the patient to the top.
6. The doctor dictates the plan in English; Lakshan translates it and reads it to the patient.

Lakshan never diagnoses. Danger signs come from fixed keyword lists and yes/no answers, not AI judgment; unclear answers are flagged for a nurse to confirm.

## Run it

One command, no keys needed:

```bash
docker compose up --build
```

Then open:

- Patient kiosk: http://localhost:8000/
- Doctor view: http://localhost:8000/doctor

### Doctor login

The patient kiosk is open to everyone; the doctor view needs a login. Each doctor has their own account. Doctors share one queue: **Take this patient** marks a patient as "With Dr. …" for everyone else, and plan approvals and "seen" are recorded with the doctor's name. Passwords are stored as salted PBKDF2 hashes, sessions are HttpOnly cookies that expire after 12 hours, and five wrong passwords lock an address out for five minutes.

**Demo accounts** (created automatically on first start, for judges and testing):

| Username | Password | Name |
|---|---|---|
| `dr.kavya` | `lakshan-demo` | Dr. Kavya Rao |
| `dr.arun` | `lakshan-demo` | Dr. Arun Das |

For a real deployment, add your own doctors and turn the demo accounts off:

```bash
python -m app.auth add dr.meera "Dr. Meera Iyer" "Paediatrics OPD"   # asks for a password
LAKSHAN_DEMO_LOGINS=0 python -m app.server
```

Without a key the app starts in **demo mode**:

1. Open http://localhost:8000/ in **Chrome**. (Browsers only allow the microphone on `localhost` or HTTPS.) The kiosk opens with a short 3D story of a patient using it; tap anywhere to start. The story comes back after 40 s idle on the start screen, and a half-finished intake is cleared after 90 s with no touch, so the next patient never sees someone else's answers. The story loads three.js from a CDN, so it needs internet; without it the kiosk still works.
2. Press **▶ Play a sample patient**. You hear a real intake recorded with Sarvam: a Bengali-speaking woman with fever answers Lakshan's spoken questions. The transcripts on screen are Sarvam's real speech-to-text output, not typed text. Recorded with `python -m tools.make_sample_patient`; the patient is invented.
3. Open http://localhost:8000/doctor and click a sample doctor. The sample patient now appears in the queue with a five-line English summary, next to three seeded patients (Bengali, Hindi, Odia), one with a previous visit.

You can also do your own intake without a key: Chrome's built-in speech works for Hindi and English (Bengali less well), or type the answers.

### Turning on voice

Lakshan uses [Sarvam AI](https://www.sarvam.ai/) for Indian-language speech-to-text, translation and text-to-speech. Copy `.env.example` to `.env`, add your own `SARVAM_API_KEY`, and run `docker compose up` again.

### Environment variables

None are needed to start: `docker compose up` runs in demo mode. Put any of these in a `.env` file next to `docker-compose.yml`.

| Variable | Needed? | Default | What it does |
|---|---|---|---|
| `SARVAM_API_KEY` | Optional (API key) | empty | Turns on Sarvam speech, translation and voice. Without it the app runs in demo mode |
| `SARVAM_STT_MODEL` | Optional | `saaras:v3` | Speech-to-text model |
| `SARVAM_TTS_MODEL` | Optional | `bulbul:v3` | Text-to-speech model |
| `SARVAM_TTS_SPEAKER` | Optional | Sarvam default | Voice used for spoken questions |
| `HOST` / `PORT` | Optional | `0.0.0.0` / `8000` | Where the server listens |
| `LAKSHAN_DATA` | Optional | `data/intakes.json` (`/srv/data/intakes.json` in Docker) | Where intakes are stored |
| `LAKSHAN_DOCTORS` | Optional | `data/doctors.json` | Doctor accounts (hashed passwords) |
| `LAKSHAN_DEMO_LOGINS` | Optional | `1` | `0` turns off the demo doctor accounts |
| `LAKSHAN_HTTPS` | Optional | `0` | `1` marks the login cookie Secure when served over HTTPS |

Only `SARVAM_API_KEY` is passed into the container by `docker-compose.yml`. The rest apply when running without Docker, unless you add them to the `environment:` list in `docker-compose.yml`.

### Without Docker

Python 3.10+ only, no packages to install:

```bash
python -m app.server
```

Tests: `python -m unittest discover tests`

## Questions that adapt to the patient

After name, number, gender and age, the patient describes the problem. Lakshan then picks follow-up questions for what they said: fever → rash and shivering; headache → sudden onset and one-sided weakness; injury → how it happened and head injury; and so on. The pregnancy question is asked only of women aged 12–50, and Hindi questions use the feminine verb forms for women.

Topics are found in two steps (`app/flow.py`):

1. **Keywords** in the patient's words, in English, Hindi, Bengali and other languages.
2. If none match, a **trained classifier** (`app/classifier.py`): naive Bayes over character n-grams, trained on labelled patient phrases in `app/symptoms.json` (English, Hindi, Bengali and romanised Hinglish/Banglish). Character n-grams let it understand spellings and phrasings no keyword list has, such as "bukhaar aa raha hai" or "sar phat raha hai". It is used only when it is at least 60% sure.

On 36 held-out phrases that were never used for training (`tests/heldout_symptoms.json`), keywords alone pick the right topic 72% of the time; keywords plus the model get 97%. **Both the training and the held-out phrases were written by the team (an author-written test set), so this measures consistency, not real-world accuracy.** Run `python -m app.classifier` for a leave-one-out report. The held-out phrases were written by the team, so real patient speech will score lower; the plan is to grow `symptoms.json` from real (consented, anonymised) intakes.

**The model never decides danger signs.** It only chooses extra questions. Danger signs come from fixed keywords and the patient's yes/no answers, so a model mistake can add an unneeded question but cannot hide a red flag.

To teach it more, add phrases to `app/symptoms.json` and restart: it retrains in a fraction of a second at startup.

## Languages

Bengali, Hindi, Odia, Kannada, Tamil and English. Hindi and Bengali prompts are written by hand; the others are translated by Sarvam on first use. People can mix languages in one sentence; speech is sent to the speech-to-text as-is.

## How it handles things going wrong

- **Silence or a noisy hall:** asks again in simpler words; after two failed tries shows large ✓ / ✗ buttons or a typing box.
- **Mishearing:** every intake ends with a read-back; if the patient says it's wrong, they say what to change and it is recorded as a correction.
- **Unclear danger answers:** flagged "unconfirmed" for a nurse rather than ignored.
- **"Blood pressure" is not "bleeding":** danger keywords are phrases, with tests for false alarms.
- **No consent:** nothing is recorded.

## Project layout

```
app/server.py    web server and JSON API (standard library only)
app/sarvam.py    Sarvam speech-to-text, translate, text-to-speech
app/script.py    the question script in each language
app/triage.py    danger-sign checks and the five-line summary
app/static/      kiosk and doctor screens (plain HTML, CSS, JS)
tests/           unit tests for the triage rules
```

## Safety

- **Intake aid, not a diagnosis.** Lakshan never tells the patient what is wrong or what to take.
- **When unsure, it goes to a person.** Unclear danger-sign answers are shown amber for a nurse; a "no" to a direct danger question is the only thing that clears a keyword mention.
- **The doctor checks every translated plan.** Before a plan is read to the patient, the doctor sees it translated back into English and must approve that doses, days and numbers match.
- **Phone numbers stay private.** The doctor view shows only the last four digits; the number is used only to link the same patient's visits. Patients without a phone just say no.
- **A danger sign is never silently cleared.** If a patient mentions chest pain but then answers "no" to the chest-pain question, it stays amber as "mentioned, then said no" for a nurse to check.
- **Short answers are checked.** A one-word "না" (no) can be misheard; when the patient's own words are just a yes or no, the English says exactly that.
- **Consent first.** The patient must say yes before anything is recorded. Lakshan is built to follow India's Digital Personal Data Protection Act, 2023: consent before collection, data used only for the visit and to link the patient's own repeat visits, phone numbers masked on screen, and data kept on the hospital's own server. A real deployment also needs a written privacy notice in the patient's language and a retention period agreed with the hospital.
- **Speaking in a crowded hall.** Some symptoms are private. A deployment should use a handset or a booth, not an open loudspeaker. Demo data in this repo is invented; no real patient data is stored here.

## Built with

The code was written during the hackathon with an AI coding assistant, driven by voice with Wispr Flow. A GitHub Actions workflow (`.github/workflows/docker.yml`) runs the unit tests and checks that `docker compose up` starts with no keys.

## Depends on

- **Sarvam AI** for speech and translation. If it becomes costly or unavailable, the flow, danger-sign rules and summaries still work with typed answers, and the speech layer is one small file (`app/sarvam.py`) that can be swapped for another provider.
- Patient data stays on the server running Lakshan (a JSON file in a Docker volume). Recordings are not stored.
