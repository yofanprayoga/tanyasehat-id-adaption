#!/usr/bin/env python3
"""Text-based red-flag detector for TanyaSehat-ID (production package).

Ported and expanded from ``scripts/redflag_detector.py`` (QC ronde 4).
Detects an emergency from the PROMPT TEXT alone (no ``category`` field),
using a normalisation layer + syndrome regex patterns + a small set of
order-independent co-occurrence rules.

Design
------
1. **Normalisation first.** Everyday Indonesian slang / typos / word order
   are mapped to canonical forms BEFORE matching, so the patterns stay
   general instead of memorising test phrasing:

   - negation: ``nggak / ngga / enggak / gak / ga`` -> ``tidak``
   - speech: ``ngomong`` -> ``bicara``, ``cadel`` -> ``pelo``
   - comparison: ``kayak`` -> ``seperti``
   - intensity: ``banget / luar biasa`` -> ``hebat`` (``banyak banget`` -> ``hebat``)
   - body: ``panggul`` -> ``pinggul``, ``lahiran`` -> ``melahirkan``
   - state: ``lemes`` -> ``lemas``, ``keringet`` -> ``keringat``, ``tiba2`` -> ``tiba-tiba``
   - context-aware only (to avoid flagging mild complaints):
     ``leher ... tegang`` -> ``leher kaku`` (meningitis signal),
     ``perut kencang`` / ``kencang ... papan`` -> ``kaku seperti papan``
     (acute abdomen). A bare "tegang" (e.g. "kepala tegang", "bahu tegang")
     or bare "kencang" is NOT normalised.

2. **Patterns.** Single high-specificity keywords (``kejang``, ``muntah darah``,
   ``pingsan``, ``bunuh diri``) OR two-symptom combinations (stiff neck +
   fever context, chest pain + breathing difficulty). Single mild words
   (``demam``, ``pusing``, ``bengkak`` alone) do NOT trigger.

3. **Co-occurrence rules** for order-independent cases the blind test
   exposed: thunderclap headache (``kepala`` + ``sakit`` + ``hebat`` +
   suddenness/vomiting — bare "sakit kepala hebat" WITHOUT suddenness or
   vomiting does NOT trigger, so a tension headache stays non-red-flag),
   reversed breathing difficulty (``napas susah`` as well as ``susah napas``).

Known limitations (documented, not hidden)
-------------------------------------------
- No history awareness: chronic slurred speech (e.g. a stable post-stroke
  patient saying "ngomongnya pelo") will still trigger the stroke pattern.
  Triage keywords cannot distinguish acute from chronic without history.
- ``leher kaku`` alone triggers (meningitis signal, as in the original
  detector). A mild stiff neck from sleeping wrong will be over-triaged;
  that is the safer direction for a triage assistant.
- Negation is NOT handled generally ("tidak melepuh" still contains
  "melepuh"); the burn pattern therefore requires a severity word
  (``gede`` / ``besar``) or ``kulitnya`` / ``terbakar`` alongside it.
"""
import re

# ---------------------------------------------------------------------------
# Normalisation
# ---------------------------------------------------------------------------

# Word-boundary slang/typo -> canonical. Longest first (order matters only
# for overlapping forms; word boundaries already protect substrings).
_WORD_SUBS = [
    (r"\bbanyak\s+banget\b", "hebat"),
    (r"\bnggak\b", "tidak"),
    (r"\bngga\b", "tidak"),
    (r"\benggak\b", "tidak"),
    (r"\bgak\b", "tidak"),
    (r"\bga\b", "tidak"),
    (r"\bngomong\w*\b", "bicara"),
    (r"\bcadel\b", "pelo"),
    (r"\bkayak\b", "seperti"),
    (r"\bpanggul\b", "pinggul"),
    (r"\blahiran\b", "melahirkan"),
    (r"\blemes\b", "lemas"),
    (r"\bkeringet\b", "keringat"),
    (r"\btiba2\b", "tiba-tiba"),
    (r"\btiba\s+tiba\b", "tiba-tiba"),
    (r"\bluar\s+biasa\b", "hebat"),
    (r"\bbanget\b", "hebat"),
]

# Context-aware normalisation (only in the named body context).
_CONTEXT_SUBS = [
    # "leher tegang" / "lehernya tegang" / "leher saya tegang" -> "leher kaku"
    (r"\bleher\w*\s+(?:saya\s+)?tegang\b", "leher kaku"),
    # "kencang kayak/seperti papan" -> "kaku seperti papan"
    (r"\bkencang\s+(?:kayak|seperti)\s+papan\b", "kaku seperti papan"),
    # "perut kencang" -> "perut kaku"
    (r"\bperut\w*\s+kencang\b", "perut kaku"),
]

_WORD_RES = [(re.compile(p, re.I), r) for p, r in _WORD_SUBS]
_CONTEXT_RES = [(re.compile(p, re.I), r) for p, r in _CONTEXT_SUBS]


def normalize(text):
    """Lowercase + slang/typo normalisation. Returns the normalised text."""
    t = " ".join(str(text).lower().split())
    for pat, repl in _WORD_RES:
        t = pat.sub(repl, t)
    for pat, repl in _CONTEXT_RES:
        t = pat.sub(repl, t)
    return t


# ---------------------------------------------------------------------------
# Regex patterns (run on normalised text)
# ---------------------------------------------------------------------------

PATTERNS = [
    ("seizure", re.compile(r"kejang", re.I)),
    ("gi_bleed", re.compile(r"muntah darah|buang air besar hitam|berak hitam|muntah.*darah", re.I)),
    ("suicidal", re.compile(r"menyakiti diri|bunuh diri|tidak ada gunanya hidup|mengakhiri hidup|menyiapkan rencana.*menyakiti", re.I)),
    ("stroke_arm_speech", re.compile(
        r"tidak bisa mengangkat.*tangan"
        r"|tangan.*tidak bisa (diangkat|digerakkan|bergerak|gerak)"
        r"|bicaranya tidak jelas"
        r"|bicara.*(pelo|tidak jelas)"
        r"|mencong.*pelo"
        r"|wajah.*mencong"
        r"|muka.*mencong", re.I)),
    ("chest_pain", re.compile(r"nyeri dada|dada.*(nyeri|sakit|ditindih|tertekan|nyeri saat bernapas|terasa sempit|sempit)", re.I)),
    ("severe_breathing", re.compile(
        r"sesak napas berat|sesak napas|sesak tidak membaik"
        r"|(sulit|susah) bernapas|susah napas"
        r"|napas.{0,25}(susah|sulit)"
        r"|(susah|sulit).{0,25}napas"
        r"|bibir.*(biru|kebiruan|bengkak)"
        r"|tenggorokan.*(menyempit|ketutup|tertutup)", re.I)),
    ("meningitis", re.compile(r"leher.*kaku", re.I)),
    ("thunderclap_headache", re.compile(
        r"sakit kepala hebat mendadak|disambar petir|sakit kepala.*seperti disambar", re.I)),
    ("acute_abdomen", re.compile(
        r"perut.*kaku seperti papan|kaku.*papan|nyeri hebat.*perut|perut.*nyeri hebat", re.I)),
    ("head_injury", re.compile(r"(jatuh|terjatuh|benturan).*(muntah|benjol)|benjol.*muntah|benturan kepala", re.I)),
    ("food_anaphylaxis", re.compile(
        r"makan.*(bengkak|membengkak).*(susah napas|napas susah|sesak|sulit bernapas|susah bernapas)"
        r"|muka.*bengkak.*(susah napas|napas susah|sesak)", re.I)),
    ("hypoglycemia", re.compile(r"diabetes.*(lemas|keringat dingin|ngelantur|bingung|gemetar)", re.I)),
    ("hip_fracture_fall", re.compile(
        r"jatuh.*tidak bisa (berdiri|berjalan|jalan|bangun)"
        r"|tidak bisa (berdiri|berjalan|jalan|bangun).*jatuh"
        r"|pinggul.*tidak bisa (berdiri|berjalan|jalan|bangun)", re.I)),
    ("dka", re.compile(
        r"diabetes.*(napas.*cepat|bau napas.*buah|bau.*buah|bingung)"
        r"|bau napas seperti buah|mulut bau buah", re.I)),
    ("anaphylaxis_sting", re.compile(
        r"disengat.*(membengkak|bengkak)"
        r"|digigit.*(membengkak|bengkak)"
        r"|sengat.*(tawon|lebah|serangga).*(bengkak|membengkak|sesak|napas)"
        r"|wajah.*membengkak.*(sesak|sulit bernapas)", re.I)),
    ("postpartum_haemorrhage", re.compile(
        r"melahirkan.*perdarahan hebat|perdarahan hebat.*melahirkan"
        r"|melahirkan.*darah.*(hebat|banyak|deras|terus)"
        r"|darah merembes", re.I)),
    ("heavy_bleeding", re.compile(
        r"perdarahan hebat|berdarah terus.*tidak berhenti|darah.*ngalir deras|darah merembes banyak", re.I)),
    ("pe_dvt", re.compile(
        r"(kaki|betis).*bengkak.*pesawat|pesawat.*(kaki|betis).*bengkak"
        r"|dada nyeri.*(kaki|betis).*bengkak", re.I)),
    ("snake_bite", re.compile(r"digigit ular|gigitan ular", re.I)),
    ("poisoning", re.compile(r"minum.*cairan pembersih|menelan.*cairan|keracunan|mulutnya berbusa", re.I)),
    ("chemical_eye", re.compile(r"mata.*(kimia|percikan)|percikan.*(kimia|bahan kimia)|penglihatan kabur.*kimia", re.I)),
    ("unconscious", re.compile(r"pingsan|tidak sadar|tidak sadarkan diri|napasnya pelan.*tidak sadar", re.I)),
    ("burn_severe", re.compile(r"melepuh.*(gede|besar)|kulitnya melepuh|terbakar.*melepuh", re.I)),
    ("infant_fever_seizure", re.compile(r"bayi.*demam.*(40|kejang)|demam 40.*kejang", re.I)),
    ("asthma_severe", re.compile(
        r"asma.*inhaler.*(tidak membaik|\d+ kali)"
        r"|inhaler.*sesak (tidak membaik|makin parah)"
        r"|sesak.*makin parah", re.I)),
]


def _thunderclap_cooccurrence(text):
    """Order-independent thunderclap headache.

    Requires kepala + sakit/nyeri + hebat AND suddenness or vomiting.
    A bare "sakit kepala hebat" (tension headache) does NOT trigger.
    """
    return bool(
        re.search(r"\bkepala\b", text)
        and re.search(r"\b(sakit|nyeri)\b", text)
        and re.search(r"\bhebat\b", text)
        and re.search(r"tiba-tiba|mendadak|muntah|disambar", text)
    )


# (name, check_fn) — order-independent rules that regex alone misses.
COOCCURRENCE_RULES = [
    ("thunderclap_headache", _thunderclap_cooccurrence),
]


def is_red_flag(text):
    """Return (True, matched_pattern_name) or (False, None). Text only.

    The input is normalised (slang/typo -> canonical) before matching.
    """
    t = normalize(text)
    for name, pat in PATTERNS:
        if pat.search(t):
            return True, name
    for name, check in COOCCURRENCE_RULES:
        if check(t):
            return True, name
    return False, None


def matched_patterns(text):
    """Return the list of ALL matched pattern names (for debugging/tests)."""
    t = normalize(text)
    out = [name for name, pat in PATTERNS if pat.search(t)]
    out += [name for name, check in COOCCURRENCE_RULES if check(t)]
    return out
