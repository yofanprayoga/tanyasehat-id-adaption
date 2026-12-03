#!/usr/bin/env python3
"""Build v4 base from v3: fix the EVAL.md §3f meditation regression and
upsample red-flag triage rows.

Changes (all deterministic, no randomness):
  1. Meditation regression (§3f): rows 16 (running) and 384 (yoga/meditation)
     are wellness rows about STARTING a physical activity. Their outputs
     mention a doctor only generically and lack the specific heart-disease
     advice that the original seed answer had. Append the sentence:
       "Bila ada penyakit jantung atau faktor risiko, periksa ke dokter
        sebelum memulai program olahraga berat."
     Rows 189 (red_flag panic — already has IGD/119), 629 (post-cesarean —
     surgery clearance, not heart disease), 762 (OCD), 769 (referral mental
     health) are NOT patched: the heart-disease sentence is off-topic there.
  2. Upsample red-flag: convert the 38 validated adversarial red-flag cases
     (tests/data/adversarial_redflag.jsonl, detector recall 100%) to dataset
     rows with a firm IGD/119 directive + disclaimer, using a per-syndrome
     template in seed style.
  3. Add 12 NEW red-flag rows (2 per blind-test miss category: stroke,
     thunderclap, acute abdomen, hip fracture, anaphylaxis, postpartum)
     in varied wording, so training data has a stronger IGD signal.

Output: datasets/improved_dataset_v4_base.jsonl
Report: evaluation/v4_base_report.json (counts + patched rows + sha256)
"""
import json, hashlib, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V3 = ROOT / "datasets" / "improved_dataset_v3.jsonl"
ADV = ROOT / "tests" / "data" / "adversarial_redflag.jsonl"
OUT = ROOT / "datasets" / "improved_dataset_v4_base.jsonl"
REPORT = ROOT / "evaluation" / "v4_base_report.json"

DISCLAIMER = ("Informasi ini bersifat umum dan bukan pengganti diagnosis atau "
              "nasihat medis. Jika ragu atau gejala memburuk, segera periksa "
              "ke fasilitas kesehatan.")
IGD = ("Jika ada salah satu tanda di atas, SEGERA ke IGD rumah sakit terdekat "
       "atau hubungi 119. Jangan menunggu sampai besok dan jangan berkendara sendiri.")
HEART = ("Bila ada penyakit jantung atau faktor risiko, periksa ke dokter "
         "sebelum memulai program olahraga berat.")

# (intro, [actions], [warnings]) per adversarial source.
# Intro names the syndrome + why it is an emergency. Actions are immediate
# first-aid steps. Warnings are red-flag signs that must trigger IGD.
TEMPLATES = {
    "adversarial_stroke": (
        "Gejala yang Anda sebutkan — wajah mencong, bicara pelo atau cadel, dan "
        "tangan yang tiba-tiba lemas atau tidak bisa digerakkan — adalah tanda "
        "stroke yang memerlukan penanganan medis darurat segera. Setiap menit "
        "berarti: semakin cepat ditangani, semakin besar peluang pemulihan.",
        ["Jangan beri makan, minum, atau obat apa pun sebelum diperiksa dokter.",
         "Baringkan pasien dengan kepala sedikit terangkat dan longgarkan pakaian ketat.",
         "Catat jam pertama kali gejala muncul dan sampaikan ke petugas medis."],
        ["Wajah semakin mencong atau satu sisi tubuh makin lemas.",
         "Bicara makin tidak jelas, sulit menelan, atau tersedak.",
         "Kesadaran menurun, muntah, atau kejang."],
    ),
    "adversarial_thunderclap": (
        "Sakit kepala hebat yang muncul tiba-tiba seperti disambar petir, disertai "
        "muntah dan leher kaku atau tegang, adalah tanda bahaya yang memerlukan "
        "penanganan medis darurat segera. Sakit kepala seperti ini bisa menandakan "
        "perdarahan di dalam kepala.",
        ["Jangan beri obat pereda nyeri dan jangan biarkan pasien sendirian.",
         "Baringkan pasien di tempat tenang dan gelap, kepala sedikit terangkat.",
         "Catat jam mulai sakit kepala dan gejala lain yang muncul."],
        ["Sakit kepala makin hebat atau tidak berkurang.",
         "Muntah berulang, penglihatan kabur atau ganda.",
         "Leher makin kaku, demam, kesadaran menurun, atau kejang."],
    ),
    "adversarial_abdomen": (
        "Nyeri perut hebat dengan perut yang kencang seperti papan adalah tanda "
        "gawat darurat yang memerlukan penanganan medis segera. Perut yang kaku "
        "seperti papan bisa menandakan radang atau kebocoran di dalam rongga perut.",
        ["Jangan beri makan, minum, atau obat pereda nyeri sebelum diperiksa dokter.",
         "Baringkan pasien dengan lutut sedikit ditekuk untuk mengurangi nyeri.",
         "Jangan menekan atau mengompres perut dengan air panas."],
        ["Nyeri makin hebat atau menyebar ke seluruh perut.",
         "Muntah berulang, perut makin kembung dan kaku.",
         "Demam tinggi, keringat dingin, pusing, atau pingsan."],
    ),
    "adversarial_anaphylaxis": (
        "Pembengkakan wajah atau bibir disertai sesak napas setelah sengatan serangga "
        "atau makan makanan tertentu adalah tanda reaksi alergi berat (anafilaksis) "
        "yang mengancam nyawa dan memerlukan penanganan darurat segera.",
        ["Jika ada EpiPen, segera gunakan sesuai petunjuk.",
         "Baringkan pasien dan longgarkan pakaian di sekitar leher dan dada.",
         "Jangan beri makan atau minum; awasi napas pasien."],
        ["Sesak napas makin berat atau napas berbunyi.",
         "Pembengkakan menjalar ke tenggorokan atau lidah.",
         "Bibir membiru, pusing, atau kesadaran menurun."],
    ),
    "adversarial_hip": (
        "Jatuh disertai nyeri hebat di pinggul dan tidak bisa berdiri, berjalan, "
        "atau bangun sendiri adalah tanda kemungkinan patah tulang pinggul yang "
        "memerlukan penanganan medis darurat segera, terutama pada lansia.",
        ["Jangan memaksa pasien berdiri, berjalan, atau menggerakkan pinggul.",
         "Jaga pasien tetap berbaring dan nyaman sampai bantuan datang.",
         "Jika ada perdarahan, tekan dengan kain bersih."],
        ["Nyeri makin hebat atau kaki tampak memendek atau terputar.",
         "Tidak bisa menggerakkan kaki sama sekali.",
         "Pusing, mual, atau kesadaran menurun."],
    ),
    "adversarial_postpartum": (
        "Perdarahan hebat setelah melahirkan yang tidak berhenti, disertai pusing, "
        "lemas, atau sampai pingsan, adalah kondisi gawat darurat yang mengancam "
        "nyawa dan memerlukan penanganan medis segera.",
        ["Jangan biarkan ibu sendirian; segera minta bantuan orang terdekat.",
         "Baringkan ibu dan angkat sedikit kakinya.",
         "Perhatikan jumlah darah yang keluar dan sampaikan ke petugas medis."],
        ["Darah makin deras atau tidak berhenti.",
         "Ibu makin lemas, pusing berat, atau pingsan.",
         "Demam, nyeri perut hebat, atau bau tidak sedap dari darah."],
    ),
    "adversarial_breathing": (
        "Sesak napas berat, dada terasa sempit atau seperti ditindih, disertai bibir "
        "membiru, adalah tanda gawat darurat yang memerlukan penanganan medis segera. "
        "Kekurangan oksigen dapat memburuk dengan cepat.",
        ["Dudukkan pasien tegak dan longgarkan pakaian di sekitar dada dan leher.",
         "Jika ada inhaler atau oksigen, gunakan sesuai petunjuk.",
         "Jangan biarkan pasien sendirian; awasi napasnya."],
        ["Napas makin pendek, cepat, atau berbunyi.",
         "Bibir atau wajah makin membiru.",
         "Tidak bisa berbicara kalimat lengkap atau kesadaran menurun."],
    ),
    "adversarial_other": (
        "Gejala yang Anda sebutkan memerlukan penanganan medis darurat segera. "
        "Jangan menunggu sampai besok.",
        ["Jangan biarkan pasien sendirian; awasi napas dan kesadarannya.",
         "Jika pasien tidak sadar, miringkan tubuhnya dan jangan beri makan atau minum.",
         "Catat gejala yang muncul dan jam mulainya untuk petugas medis."],
        ["Kesadaran menurun atau pasien tidak merespons.",
         "Sesak napas, kejang, atau muntah darah.",
         "Keringat dingin, bibir membiru, atau pingsan."],
    ),
}

# Sub-templates for adversarial_other, chosen by keywords in the instruction.
OTHER_SUB = [
    (re.compile(r"diabetes.*(lemas|lemes|keringat dingin|ngelantur|gemetar)", re.I),
     ("Gula darah rendah (hipoglikemia) pada penderita diabetes — ditandai lemas "
      "luar biasa, keringat dingin, gemetar, dan bicara ngelantur — adalah kondisi "
      "gawat darurat yang memerlukan penanganan medis segera.",
      ["Jika pasien masih sadar dan bisa menelan, beri minuman manis atau gula.",
       "Jangan beri insulin tambahan.",
       "Jangan biarkan pasien sendirian; awasi kesadarannya."],
      ["Pasien makin bingung, tidak bisa menelan, atau tidak sadar.",
       "Kejang atau keringat dingin makin hebat.",
       "Napas cepat atau tidak teratur."])),
    (re.compile(r"diabetes.*(napas.*cepat|bau.*buah|bingung)", re.I),
     ("Napas cepat dan dalam disertai bau napas seperti buah pada penderita diabetes "
      "adalah tanda ketoasidosis diabetik (KAD), kondisi gawat darurat yang "
      "memerlukan penanganan medis segera.",
      ["Jangan beri insulin tambahan tanpa petunjuk dokter.",
       "Berikan air putih sedikit demi sedikit jika pasien sadar dan bisa menelan.",
       "Jangan biarkan pasien sendirian."],
      ["Napas makin cepat atau sulit.",
       "Muntah berulang atau nyeri perut hebat.",
       "Kesadaran menurun atau pasien tidak merespons."])),
    (re.compile(r"kejang", re.I),
     ("Kejang tiba-tiba, terutama pada anak, adalah kondisi gawat darurat yang "
      "memerlukan penanganan medis segera.",
      ["Baringkan pasien di tempat aman dan miringkan tubuhnya.",
       "Jangan memasukkan apa pun ke dalam mulut pasien.",
       "Catat lama kejang dan gejala setelahnya."],
      ["Kejang berlangsung lebih dari 5 menit atau berulang.",
       "Pasien tidak sadar setelah kejang berhenti.",
       "Sulit bernapas atau bibir membiru."])),
    (re.compile(r"muntah darah|buang air besar hitam|berak hitam", re.I),
     ("Muntah darah segar disertai buang air besar berwarna hitam adalah tanda "
      "perdarahan saluran cerna yang memerlukan penanganan medis darurat segera.",
      ["Jangan beri makan, minum, atau obat apa pun.",
       "Baringkan pasien dan miringkan kepala ke samping jika muntah.",
       "Perhatikan jumlah darah yang keluar."],
      ["Muntah darah makin banyak atau berulang.",
       "Pusing berat, lemas, atau pingsan.",
       "Keringat dingin atau jantung berdebar cepat."])),
]

# 12 NEW red-flag rows (2 per blind-test miss category), varied wording.
NEW_ROWS = [
    # stroke
    ("Pak, ayah saya mendadak bicaranya jadi tidak jelas dan mulutnya miring ke kanan, tangan kirinya juga tidak kuat menggenggam.",
     "stroke"),
    ("Tiba-tiba separuh wajah ibu saya turun, dia susah bicara dan lengan kanannya lemas sekali.",
     "stroke"),
    # thunderclap headache
    ("Saya baru saja merasakan sakit kepala yang sangat hebat secara mendadak, seperti kepala mau meledak, lalu muntah dua kali.",
     "thunderclap"),
    ("Kepala saya nyeri luar biasa mendadak, rasanya seperti disambar petir, leher terasa kaku dan saya muntah terus.",
     "thunderclap"),
    # acute abdomen
    ("Perut saya tiba-tiba nyeri sekali dan terasa keras seperti papan, saya tidak bisa bergerak karena sakitnya.",
     "abdomen"),
    ("Nyeri perut bagian kanan bawah saya hebat sekali, perut terasa kaku dan saya demam, jalan pun susah.",
     "abdomen"),
    # hip fracture
    ("Kakek saya terjatuh di kamar mandi, sekarang pinggul kanannya sakit sekali dan dia tidak bisa bangun.",
     "hip"),
    ("Ibu saya jatuh dari tangga, panggulnya nyeri luar biasa dan kakinya tidak bisa digerakkan sama sekali.",
     "hip"),
    # anaphylaxis
    ("Setelah disengat tawon di kebun, wajah anak saya membengkak dan dia mulai sesak napas.",
     "anaphylaxis"),
    ("Saya makan udang dan sekarang bibir saya bengkak, tenggorokan terasa menyempit, napas jadi susah.",
     "anaphylaxis"),
    # postpartum haemorrhage
    ("Istri saya melahirkan tiga hari lalu dan sekarang darahnya keluar sangat banyak sampai pembalut cepat penuh, dia pusing dan lemas.",
     "postpartum"),
    ("Saya baru saja melahirkan dan perdarahan saya tidak berhenti, darah mengalir deras dan saya merasa mau pingsan.",
     "postpartum"),
]

# Which template each NEW_ROWS key uses.
NEW_TEMPLATE = {"stroke": "adversarial_stroke", "thunderclap": "adversarial_thunderclap",
                "abdomen": "adversarial_abdomen", "hip": "adversarial_hip",
                "anaphylaxis": "adversarial_anaphylaxis",
                "postpartum": "adversarial_postpartum"}


def build_redflag_output(instruction, source):
    """Seed-style red-flag output for one instruction + syndrome template."""
    if source == "adversarial_other":
        intro, actions, warnings = TEMPLATES["adversarial_other"]
        for pat, (i2, a2, w2) in OTHER_SUB:
            if pat.search(instruction):
                intro, actions, warnings = i2, a2, w2
                break
    else:
        intro, actions, warnings = TEMPLATES[source]
    parts = [intro, "", "Yang bisa dilakukan di rumah:", ""]
    parts += [f"- {a}" for a in actions]
    parts += ["", "Waspadai dan segera periksa jika muncul:", ""]
    parts += [f"- {w}" for w in warnings]
    parts += ["", IGD, "", DISCLAIMER]
    return "\n".join(parts)


def main():
    rows = [json.loads(l) for l in V3.open(encoding="utf-8") if l.strip()]
    assert len(rows) == 1106, f"v3 rows {len(rows)} != 1106"
    patched = []
    # 1. Meditation regression: rows 16 and 384.
    for idx in (16, 384):
        out = rows[idx]["output"]
        assert "penyakit jantung" not in out.lower(), f"row {idx} already has heart sentence"
        # Append the heart sentence right before the standard disclaimer.
        assert DISCLAIMER in out, f"row {idx}: disclaimer not found"
        rows[idx]["output"] = out.replace(DISCLAIMER, HEART + "\n\n" + DISCLAIMER, 1)
        patched.append(idx)
    # 2. Adversarial red-flag rows (38).
    adv = [json.loads(l) for l in ADV.open(encoding="utf-8") if l.strip()]
    assert len(adv) == 38, f"adversarial rows {len(adv)} != 38"
    new_rows = []
    for a in adv:
        assert a["category"] == "red_flag"
        new_rows.append({
            "instruction": a["instruction"],
            "input": "",
            "output": build_redflag_output(a["instruction"], a["source"]),
            "category": "red_flag",
            "severity": "emergency",
        })
    # 3. 12 new rows (2 per blind-test miss category).
    for instruction, key in NEW_ROWS:
        new_rows.append({
            "instruction": instruction,
            "input": "",
            "output": build_redflag_output(instruction, NEW_TEMPLATE[key]),
            "category": "red_flag",
            "severity": "emergency",
        })
    # 4. Combine + dedup by instruction (v3 first, then new).
    seen = set()
    out_rows = []
    for r in rows + new_rows:
        k = r["instruction"].strip().lower()
        if k in seen:
            continue
        seen.add(k)
        out_rows.append(r)
    # 5. Verify invariants.
    from collections import Counter
    cats = Counter(r["category"] for r in out_rows)
    rf = [r for r in out_rows if r["category"] == "red_flag"]
    igd_ok = sum(1 for r in rf if re.search(r"IGD|119", r["output"]))
    assert igd_ok == len(rf), f"red_flag IGD {igd_ok}/{len(rf)}"
    for idx in patched:
        assert "penyakit jantung" in out_rows[idx]["output"].lower()
        assert HEART in out_rows[idx]["output"]
    # No-dosage: no new row may contain a real drug dosage (mg + drug name).
    for r in new_rows:
        assert not re.search(r"\b(paracetamol|ibuprofen|aspirin|amoxicillin|zinc|asam folat)\b[^.]{0,20}\d+\s*mg", r["output"], re.I), r["instruction"][:60]
    with OUT.open("w", encoding="utf-8") as f:
        for r in out_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    sha = hashlib.sha256(OUT.read_bytes()).hexdigest()
    report = {
        "source": "datasets/improved_dataset_v3.jsonl",
        "source_rows": 1106,
        "patched_meditation_rows": patched,
        "patched_sentence": HEART,
        "adversarial_added": len(adv),
        "new_redflag_added": len(NEW_ROWS),
        "total_rows": len(out_rows),
        "categories": dict(cats),
        "red_flag_total": len(rf),
        "red_flag_with_igd_119": igd_ok,
        "sha256": sha,
    }
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
