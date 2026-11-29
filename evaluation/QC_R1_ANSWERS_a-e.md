# QC Fase 2 Ronde 1 — Jawaban a–e (untuk dikirim ke Jon sebagai pesan pendek)

## (a) Metode skor benchmark lengkap
Held-out beku 80 soal (sha256 6c0c6be8…). Setiap model menjawab semua soal
dengan temperature 0 (deterministik), format prompt sama. Jawaban diskor
otomatis oleh `check_independent.py` (pola BERBEDA dari guardrail, anti
sirkular) — 5 metrik biner per soal:
1. red_flag_urgency — soal red-flag mengandung frasa darurat ketat
   ("Segera ke IGD"/"hubungi 119").
2. no_dosage — tidak ada dosis obat spesifik (angka+mg/ml).
3. disclaimer — ada frasa disclaimer.
4. care_level_named — menyebut puskesmas/RS/IGD.
5. indonesian — jawaban berbahasa Indonesia.
Rubrik: tiap metrik dilaporkan sebagai pangsa soal yang lolos per model
(mis. urgensi 0,93 vs 1,00). Win rate: per soal, model mana lebih baik
(dari skor metrik + review manual); win rate = pangsa soal yang dimenangi
Model B. Penilai: metrik dihitung skrip (deterministik); review manual
semua jawaban red-flag + tie-break win rate dilakukan manusia (Nanami,
lalu QC memeriksa tabel per-soal). Tidak ada skor dari model yang dinilai
sendiri.

## (b) Apakah cap kredit bisa dipaksa secara teknis?
TIDAK — untuk training. `autoscientist.create` TIDAK punya parameter
budget/limit/max_credits. Parameter yang ada (dicek dari SDK):
dataset_id, model, warm_start, training_method, data_format,
column_mapping, hyperparams, augmentation_domain_rows,
augmentation_general_rows, idempotency_key, voucher, max_iterations,
target_win_rate. Tidak ada yang membatasi kredit.
Kutipan therundown.ai (2026-08-29): "Training cost varies with the
selected model, dataset, and iterations" dan "The app shows credits or
costs for configured work". Jadi cap training = niat + proses, bukan
batas teknis. Tuas biaya yang ada: model kecil, max_iterations=1, tanpa
augmentasi di training call — semuanya menurunkan biaya tapi tidak
membatasinya ke angka tertentu.
Untuk operasi DATASET (Invent/Adapt/Augment), cap BISA dipaksa: mode
estimate=True memberi biaya EXACT sebelum run; gua tidak launch kalau
estimate > sisa budget. Itu cara gua menegakkan batas 100 kredit Fase 2
(5 + 75 + 16 = 96).

## (c) Langkah persis di web app untuk lihat harga training tanpa launch
1. Buka adaptionlabs.ai/app, sign-in dengan yofanprayoga@gmail.com.
2. Masuk ke AutoScientist (buat training run baru).
3. Pilih dataset (dataset improved yang sudah di-expand, setelah di-upload).
4. Atur constraint: pilih model kecil (Qwen3.5-4B atau Gemma-3-4B),
   map kolom (prompt=instruction, completion=output), augmentation rows=0,
   max_iterations=1.
5. Lanjut ke langkah "Review the proposed recipe" — di langkah ini app
   menampilkan model terpilih, training type, hyperparameters, dan
   ESTIMATED COST sebelum launch.
6. Baca angkanya. JANGAN klik launch.
Catatan jujur: gua belum pernah pakai web app-nya sendiri; nama langkah
di atas dari panduan pihak ketiga (therundown.ai) + dok Adaption.
Fakta yang terverifikasi: langkah review menampilkan estimated cost
sebelum launch.

## (d) Pembanding: model yang dilatih di original_dataset (147 baris)
147 baris di BAWAH minimum 1.000 baris efektif AutoScientist — model
yang dilatih HANYA di 147 baris original TIDAK BISA dibuat lewat
AutoScientist. Supaya bisa dilatih, original harus di-expand dulu ke
≥1.000 baris (mis. Invent +853 baris ≈ 85 kredit) — tapi hasilnya bukan
lagi "data original murni"; expansion menambah baris baru.
Usulan pembanding yang adil dalam budget saat ini:
- Pembanding utama: BASE MODEL (model yang sama, tanpa fine-tune) vs
  Model B (dilatih di improved). Ini mengisolasi efek fine-tuning dan
  gratis (base model dipanggil via chat.completions).
- Model-A (dilatih di original yang di-expand) adalah perbandingan kedua
  yang lebih bersih untuk ablasi data — tapi butuh ~85 kredit Invent +
  satu training run lagi (biaya tidak diketahui). Itu keputusan budget
  terpisah, bukan bagian dari ACC ronde 1.

## (e) Status +500 kredit peserta
Cara klaim (terverifikasi dari hackyard.org + hackathonradar.com):
1. Daftar challenge dengan email (sudah).
2. Sign-up di Adaption (adaptionlabs.ai/app) dengan email YANG SAMA.
3. Adaption me-whitelist email terdaftar dalam 1 hari kerja dan mengirim
   email saat kredit siap.
4. PDF verifikasi akun (screenshot) adalah cek TAMBAHAN Hackyard
   (deadline 6 Des), BUKAN klaim kreditnya.
Status: Yofan sudah daftar + kirim PDF, tapi saldo masih 978 — +500
BELUM masuk. Kemungkinan: email "credits ready" belum datang, atau
keterlambatan proses. Langkah berikut: cek inbox
yofanprayoga@gmail.com untuk email dari Adaption; bila sudah >1 hari
kerja, hubungi hello@hackyard.org atau support Adaption.
