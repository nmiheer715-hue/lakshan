"""A small symptom-topic classifier trained on app/symptoms.json.

Multinomial naive Bayes over character n-grams (2 to 4 letters inside each
word) plus whole words. Character n-grams let it match spelling variants
("bukhar", "bukhaar"), word endings ("दर्द", "दर्दः") and phrases in
Hindi, Bengali, English and romanised text it never saw exactly.

It only picks which follow-up questions to ask. It never decides danger
signs: those stay on fixed keywords and the patient's yes/no answers.

    python -m app.classifier          # leave-one-out accuracy report
"""

import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent / "symptoms.json"
ALPHA = 0.1  # smoothing for unseen features (0.1 scored best in leave-one-out tests)

# Filler words that appear in every topic ("है", "হচ্ছে", "my") and drown out the symptom word.
STOPWORDS = set("""
i my me the a an is are am was have has had for since and with of in on at to it this that very so too
hai hain ho hoti hota rahi raha rhi hoga gaya gayi me mein se ka ki ke ko aa aata aati lagi lage lagta lagti
है हैं हो रही रहा गया गई गयी में से का की के को आ आता आती लगी लगे लगता लगती बहुत और था थी
হচ্ছে হয়েছে হয় ধরে খুব আর লাগছে আছে গেছে গেছি করে থেকে এ কি
hocche hoyeche dhore khub ache gechi lagche
""".split())


def features(text):
    """Character 2–4-grams with word boundaries, plus whole words; filler words dropped."""
    words = [w for w in re.split(r"[\s,.!?।॥;:\"'()\-]+", (text or "").lower()) if w and w not in STOPWORDS]
    feats = []
    for w in words:
        feats.append("w:" + w)
        padded = f"<{w}>"
        for n in (2, 3, 4):
            feats.extend(padded[i:i + n] for i in range(len(padded) - n + 1))
    return feats


class NaiveBayes:
    def __init__(self):
        self.class_counts = Counter()
        self.feat_counts = defaultdict(Counter)
        self.feat_totals = Counter()
        self.vocab = set()

    def train(self, examples):
        """examples: list of (text, label)."""
        for text, label in examples:
            self.class_counts[label] += 1
            for f in features(text):
                self.feat_counts[label][f] += 1
                self.feat_totals[label] += 1
                self.vocab.add(f)
        return self

    def predict(self, text):
        """[(label, probability)] sorted best first."""
        feats = features(text)
        if not feats or not self.class_counts:
            return []
        total = sum(self.class_counts.values())
        v = len(self.vocab)
        scores = {}
        for label, count in self.class_counts.items():
            score = math.log(count / total)
            denom = self.feat_totals[label] + ALPHA * v
            counts = self.feat_counts[label]
            for f in feats:
                score += math.log((counts.get(f, 0) + ALPHA) / denom)
            scores[label] = score
        top = max(scores.values())
        exp = {k: math.exp(s - top) for k, s in scores.items()}
        z = sum(exp.values())
        return sorted(((k, e / z) for k, e in exp.items()), key=lambda kv: kv[1], reverse=True)


def load_examples(path=DATA):
    data = json.loads(path.read_text(encoding="utf-8"))
    return [(text, label) for label, texts in data.items() if not label.startswith("_") for text in texts]


def keyword_examples():
    """Every follow-up keyword in flow.TOPICS is also a one-word training example."""
    from . import flow  # local import: flow imports this module
    return [(word, name) for name, words, _ in flow.TOPICS for word in words]


_model = None


def model():
    global _model
    if _model is None:
        _model = NaiveBayes().train(load_examples() + keyword_examples())
    return _model


def topics(text, min_prob=0.6, limit=2):
    """Topics the description is about, most likely first. "none" and unsure guesses are dropped."""
    picks = [(label, p) for label, p in model().predict(text)[:limit] if p >= min_prob]
    return [label for label, _ in picks if label != "none"]


def leave_one_out():
    """Train on all examples but one, test on that one; repeat for every example."""
    examples = load_examples()
    extra = keyword_examples()
    per_class = defaultdict(lambda: [0, 0])
    mistakes = []
    for i, (text, label) in enumerate(examples):
        nb = NaiveBayes().train(examples[:i] + examples[i + 1:] + extra)
        guess = nb.predict(text)[0][0]
        per_class[label][1] += 1
        if guess == label:
            per_class[label][0] += 1
        else:
            mistakes.append((text, label, guess))
    return per_class, mistakes


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8")
    per_class, mistakes = leave_one_out()
    right = sum(r for r, _ in per_class.values())
    total = sum(t for _, t in per_class.values())
    print(f"Leave-one-out accuracy: {right}/{total} = {right / total:.0%}")
    for label, (r, t) in sorted(per_class.items()):
        print(f"  {label:9s} {r:3d}/{t:<3d} {r / t:.0%}")
    if mistakes:
        print("Mistakes (text -> true / guessed):")
        for text, label, guess in mistakes:
            print(f"  {text!r}: {label} / {guess}")
