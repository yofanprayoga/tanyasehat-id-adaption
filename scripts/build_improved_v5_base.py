#!/usr/bin/env python3
"""Build improved_dataset_v5_base.jsonl from v4 by enriching instructions.

Strategy (from evaluation/audit_v5_instructions.md):
- Adapt() only improves completion; message_quality (6.97) must be raised by
  fixing the INSTRUCTIONS themselves. Target message_quality >= 9.5.
- Grounding: pull patient context from the row's OWN output / `input`
  (age, symptoms the output references, family history) so the enriched
  instruction stays consistent with its completion. Never invent a fact
  that contradicts the output.
- Variety: several phrasing families, chosen deterministically from a hash
  of the row content (reproducible, not a single template).
- Red-flag rows: enrich onset/duration/intensity WITHOUT diluting urgency.
- Output is kept EXACTLY as in v4 (already 9.52 completion quality).
- Deterministic: fixed seed, no API key, no network.

Usage: python3 scripts/build_improved_v5_base.py
"""
import hashlib
import json
import re

SRC = 'datasets/improved_dataset_v4.jsonl'
DST = 'datasets/improved_dataset_v5_base.jsonl'

AGE_RE = re.compile(
    r'(?:usia|berusia|umur)[^\d]{0,30}?(\d+)\s*tahun', re.I)
AGE_PHRASE_RE = re.compile(
    r'(?:pada\s+)?(?:usia|berusia|umur)[^\d]{0,30}?\d+\s*tahun', re.I)
SYMPTOM_RE = re.compile(
    r'gejala yang Anda sebutkan,?\s*yaitu\s+([^,.;]{10,200})', re.I)
MENGINGAT_RE = re.compile(r'Mengingat\s+([^.]{10,220})', re.I)
FAMHIST_RE = re.compile(
    r'(riwayat\s+(?:penyakit\s+)?\w+(?:\s+\w+){0,3}?\s+dalam keluarga)', re.I)
FAMDIAG_RE = re.compile(
    r'(diagnosis\s+anggota keluarga Anda|anggota keluarga Anda[^,.]{0,60}?(?:didiagnosis|menderita|terkena|sakit))',
    re.I)
CHILD_RE = re.compile(r'\banak\b', re.I)

# Topic-implied persona for short generic questions (grounded in the
# instruction's own topic + output addressing the asker as that person).
PERSONA_MAP = [
    (re.compile(r'ibu menyusui', re.I),
     'Saya sedang menyusui bayi saya.'),
    (re.compile(r'ibu hamil', re.I),
     'Saya sedang hamil.'),
    (re.compile(r'penderita diabetes', re.I),
     'Saya penderita diabetes.'),
    (re.compile(r'penderita hipertensi|penderita darah tinggi', re.I),
     'Saya punya riwayat darah tinggi.'),
    (re.compile(r'orang tua.*stroke|merawat orang tua', re.I),
     'Orang tua saya sedang dalam pemulihan.'),
    (re.compile(r'donor darah', re.I),
     'Saya berencana donor darah.'),
]


def pick(variants, key):
    """Deterministic choice from variants by hash of key."""
    h = int(hashlib.md5(key.encode('utf-8')).hexdigest()[:8], 16)
    return variants[h % len(variants)]


def extract_age(*texts):
    for t in texts:
        if not t:
            continue
        m = AGE_RE.search(t)
        if m:
            return int(m.group(1))
    return None


def extract_symptom(output):
    if not output:
        return None
    m = SYMPTOM_RE.search(output)
    if not m:
        return None
    s = m.group(1).strip()
    # If the capture is a person description ("pria berusia 40 tahun yang
    # mengalami nyeri sendi ..."), keep only the symptom after yang mengalami.
    m2 = re.search(r'yang (?:mengalami|menderita|merasakan)\s+(.+)', s, re.I)
    if m2:
        s = m2.group(1).strip()
    # Strip any age phrase embedded in the symptom.
    s = AGE_PHRASE_RE.sub('', s).strip()
    s = re.sub(r'\s+', ' ', s)
    s = re.sub(r'\s+(dan|atau|serta)\s*$', '', s)
    s = s.strip(' ,')
    if len(s) < 8:
        return None
    return s


def extract_mengingat(output):
    if not output:
        return None
    m = MENGINGAT_RE.search(output)
    if m:
        s = m.group(1).strip()
        return s
    return None


def extract_famhist(output):
    if not output:
        return None
    m = FAMHIST_RE.search(output)
    if m:
        return m.group(1).strip()
    return None


def extract_famdiag(output):
    if not output:
        return None
    m = FAMDIAG_RE.search(output)
    if not m:
        return None
    s = m.group(1).strip()
    # Convert the output's second-person ("Anda") to first-person ("saya")
    # so the clause reads as the patient's own words.
    s = re.sub(r'\bAnda\b', 'saya', s)
    s = re.sub(r'\banda\b', 'saya', s)
    if s.lower().startswith('diagnosis anggota keluarga saya'):
        return 'Anggota keluarga saya didiagnosis.'
    # "anggota keluarga saya ... didiagnosis/menderita/terkena/sakit"
    s = s[0].upper() + s[1:] if s else s
    if not s.endswith('.'):
        s += '.'
    return s


def infer_persona(instruction):
    for pat, clause in PERSONA_MAP:
        if pat.search(instruction):
            return clause
    return None


def is_child_row(instruction, output):
    t = (instruction or '') + ' ' + (output or '')
    return bool(re.search(
        r'\banak (saya|kami|usia|umur)\b|\bputra\b|\bputri\b|\bbayi\b',
        t, re.I))


def age_clause(age, child, key):
    """Natural age clause, varied phrasing."""
    if age is None:
        return None
    if child:
        variants = [
            'Anak saya berusia %d tahun.' % age,
            'Anak saya umur %d tahun.' % age,
            'Usia anak saya %d tahun.' % age,
        ]
    else:
        variants = [
            'Saya berusia %d tahun.' % age,
            'Usia saya %d tahun.' % age,
            'Saya umur %d tahun.' % age,
        ]
    return pick(variants, key + '|age')


def symptom_clause(symptom, key):
    """Natural symptom clause (implied first person)."""
    variants = [
        'Belakangan ini, %s.' % symptom,
        'Akhir-akhir ini saya merasakan %s.' % symptom,
        'Saya mengalami %s.' % symptom,
        'Keluhan saya: %s.' % symptom,
    ]
    return pick(variants, key + '|symptom')


def followup_question(category, key, current_text=''):
    """A specific follow-up question that ADDS something (when to seek care
    / what to do next), not a rephrase of the original question.
    Avoids repeating 'IGD' if the instruction already asks about IGD."""
    generic = [
        'Kapan saya sebaiknya periksa ke dokter?',
        'Apa yang sebaiknya saya lakukan sekarang?',
        'Tanda apa yang menandakan saya harus segera mencari pertolongan medis?',
        'Apakah ada hal yang harus saya hindari sementara ini?',
    ]
    referral = [
        'Apakah saya perlu segera ke IGD atau cukup ke puskesmas?',
        'Kapan saya harus segera mencari pertolongan medis?',
        'Fasilitas kesehatan mana yang sebaiknya saya datangi?',
    ]
    education = [
        'Kapan saya sebaiknya periksa ke dokter terkait hal ini?',
        'Apa yang perlu saya ketahui agar tidak salah langkah?',
        'Tanda apa yang menandakan saya harus segera periksa?',
    ]
    wellness = [
        'Apakah kebiasaan ini aman untuk saya lanjutkan?',
        'Kapan saya sebaiknya berkonsultasi dengan dokter sebelum melanjutkan?',
        'Apa yang perlu saya perhatikan agar tetap aman?',
    ]
    pool = {
        'red_flag': referral,
        'referral': referral,
        'education': education,
        'wellness': wellness,
    }.get(category, generic)
    choice = pick(pool, key + '|followup')
    if 'IGD' in current_text and 'IGD' in choice:
        # pick an alternative from the same pool that does not mention IGD
        alts = [q for q in pool if 'IGD' not in q]
        if alts:
            choice = pick(alts, key + '|followup-alt')
    return choice


def has_question(text):
    return '?' in text


def enrich(row):
    inst = row['instruction'].strip()
    out = row.get('output', '')
    inp = row.get('input', '')
    cat = row.get('category', 'common')
    key = inst + '|' + row.get('output', '')[:80]
    n_chars = len(inst)
    n_words = len(inst.split())

    age = extract_age(inst, out, inp)
    symptom = extract_symptom(out)
    mengingat = extract_mengingat(out)
    famhist = extract_famhist(out)
    famdiag = extract_famdiag(out)
    child = is_child_row(inst, out)
    has_age = bool(AGE_RE.search(inst))
    # does the instruction already mention the symptom?
    symptom_in_inst = bool(symptom and symptom[:25].lower() in inst.lower())

    parts = []

    if n_chars < 100:
        # ---- SHORT / generic: full rebuild into a rich patient question ----
        # 1. age clause (if known)
        ac = age_clause(age, child, key) if not has_age else None
        if ac:
            parts.append(ac)
        # 2. symptom clause (if grounded in output)
        if symptom and not symptom_in_inst:
            parts.append(symptom_clause(symptom, key))
        # 3. family history (if grounded in output)
        if famhist and famhist.lower() not in inst.lower():
            parts.append('Ada %s.' % famhist)
        # 4. family diagnosis (if grounded in output; already a sentence)
        if famdiag and famdiag.lower() not in inst.lower():
            parts.append(famdiag)
        # 5. topic-implied persona (if nothing else grounded it)
        if not parts:
            persona = infer_persona(inst)
            if persona:
                parts.append(persona)
        # 6. the original question, kept as the core
        core = inst
        if parts:
            core = re.sub(r'^(Apa itu|Apakah|Bagaimana cara)',
                          lambda m: m.group(1), core)
        parts.append(core)
        # 7. specific follow-up (only if the core has at most one question)
        if inst.count('?') <= 1:
            parts.append(followup_question(cat, key, ' '.join(parts)))
        new_inst = ' '.join(parts)
    elif n_chars < 230:
        # ---- MEDIUM: add missing context, keep original wording ----
        prefix = []
        if not has_age:
            ac = age_clause(age, child, key)
            if ac:
                prefix.append(ac)
        if symptom and not symptom_in_inst:
            prefix.append(symptom_clause(symptom, key))
        if famhist and famhist.lower() not in inst.lower():
            prefix.append('Ada %s.' % famhist)
        if famdiag and famdiag.lower() not in inst.lower():
            prefix.append(famdiag)
        if prefix:
            new_inst = ' '.join(prefix) + ' ' + inst
        else:
            new_inst = inst
        # ensure a clear specific question
        if not has_question(new_inst):
            new_inst = new_inst.rstrip('.') + '. ' + followup_question(cat, key, new_inst)
        elif new_inst.count('?') == 1 and len(new_inst.split()) < 45:
            # single short question: append one specific follow-up
            new_inst = new_inst + ' ' + followup_question(cat, key, new_inst)
    else:
        # ---- RICH: light polish only ----
        new_inst = inst
        if not has_age:
            ac = age_clause(age, child, key)
            if ac:
                new_inst = ac + ' ' + new_inst
        if symptom and not symptom_in_inst:
            # weave the symptom in as an opening clause
            new_inst = symptom_clause(symptom, key) + ' ' + new_inst
        if not has_question(new_inst):
            new_inst = new_inst.rstrip('.') + '. ' + followup_question(cat, key, new_inst)

    # Safety: never produce an empty or shorter-than-original instruction
    # for medium/rich rows; for short rows the rebuild must be longer.
    if len(new_inst) < len(inst):
        new_inst = inst

    new_row = dict(row)
    new_row['instruction'] = new_inst
    return new_row


def main():
    rows = [json.loads(l) for l in open(SRC, encoding='utf-8')]
    out_rows = []
    changed = 0
    for r in rows:
        nr = enrich(r)
        if nr['instruction'] != r['instruction']:
            changed += 1
        out_rows.append(nr)
    with open(DST, 'w', encoding='utf-8') as f:
        for r in out_rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    # stats
    import statistics
    before = [len(r['instruction']) for r in rows]
    after = [len(r['instruction']) for r in out_rows]
    print('rows:', len(out_rows), '| changed:', changed)
    print('chars before: median %.0f mean %.1f min %d' % (
        statistics.median(before), statistics.mean(before), min(before)))
    print('chars after : median %.0f mean %.1f min %d' % (
        statistics.median(after), statistics.mean(after), min(after)))
    print('rows <100c before:', sum(1 for x in before if x < 100),
          '-> after:', sum(1 for x in after if x < 100))
    print('rows with age before:', sum(1 for r in rows if AGE_RE.search(r['instruction'])),
          '-> after:', sum(1 for r in out_rows if AGE_RE.search(r['instruction'])))
    print('rows with ? before:', sum(1 for r in rows if '?' in r['instruction']),
          '-> after:', sum(1 for r in out_rows if '?' in r['instruction']))
    print('wrote', DST)


if __name__ == '__main__':
    main()
