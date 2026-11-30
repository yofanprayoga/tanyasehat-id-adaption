# Opsi B — Proposal sewa GPU untuk evaluasi model Before vs After (DRAFT, butuh ACC)

**Status: DRAFT — belum dijalankan. Butuh ACC Yofan (owner) sebelum ada biaya
atau login baru. Opsi C (submit tanpa eval) DITOLAK QC; opsi B tanpa ACC juga
dilarang.**

## Ringkasan (untuk ACC)

| item | nilai |
|---|---|
| GPU | **1× NVIDIA RTX 4090 24 GB** (rekomendasi) — alternatif: 1× A100 40 GB |
| Penyedia | **RunPod Secure Cloud** (rekomendasi; stabil, on-demand) — alternatif: Vast.ai spot (lebih murah, bisa ter-interupsi) |
| Estimasi biaya total | **RTX 4090: ±$1–2 USD; A100 40 GB: ±$2–4 USD** (harga live 30 Nov 2026; verifikasi ulang saat booking) |
| Batas biaya (ACC) | **maks $5 USD total** — hentikan dan lapor bila mendekati batas |
| Durasi | **±2–3 jam** (setup + download ±1 jam; generasi 160 jawaban ±1–1,5 jam) |
| Akun yang perlu login | **HuggingFace** (akses base model gated — tangan Yofan) + **RunPod/Vast.ai** (akun + kartu pembayaran — tangan Yofan) |
| Yang dievaluasi | base Qwen3.6 35B A3B vs model terlatih run `018bc465`, 80 soal held-out, temp 0 |

## Masalah yang diselesaikan

Syarat (c) QC: evaluasi model nyata Before vs After pada held-out split
(80 soal beku) — base model vs model hasil training run `018bc465`.
Tidak bisa jalan di VM ini (lihat README "Model training" — Adaption tidak
meng-host model terlatih; base 35B butuh ~20 GB; base di HF ke-gate).

## Rencana

1. **Akses HuggingFace (tangan Yofan, gratis, waktu tidak pasti).**
   Base model `togethercomputer/Qwen3.6-35B-A3B_bnb_4bit_t` berstatus gated —
   API HF mengembalikan 401 tanpa auth. Yofan login HuggingFace, buka halaman
   model, ajukan akses (request access / agree to terms). **Risiko utama:
   waktu approval tidak diketahui** — bisa jam, hari, atau ditolak. Kalau
   akses tidak didapat, opsi B gugur total dan tidak ada biaya GPU yang keluar.
2. **Sewa GPU (tangan Yofan — akun + pembayaran milik Yofan).**
   Rekomendasi: **RunPod Secure Cloud, 1× RTX 4090 24 GB** (cukup untuk base
   4-bit ~18 GB + KV cache via vLLM; 24 GB adalah minimum). Alternatif aman:
   **A100 40 GB** (lebih lega, ~2× harga).
   - Harga live 30 Nov 2026 (aliteq.com, diperbarui per jam; verifikasi ulang
     saat booking): RTX 4090 ~$0.34–0.69/jam (RunPod), ~$0.30–0.45/jam spot
     (Vast.ai); A100 40 GB ~$0.79–1.19/jam (RunPod), ~$0.40–0.80/jam spot.
   - Estimasi sesi: setup + download base (~20 GB) + install vLLM + load
     model ±1 jam; generasi 160 jawaban (80 soal × 2 model, temp 0,
     maks ~1.000 token/jawaban) ±1–1,5 jam. **Total ±2–3 jam.**
   - **Estimasi biaya: RTX 4090 ±$1–2; A100 40 GB ±$2–4.** (Harga spot
     Vast.ai lebih murah tapi bisa ter-interupsi — untuk batch eval yang
     bisa diulang, masih acceptable; RunPod Secure lebih stabil.)
   - Akun RunPod/Vast.ai + kartu pembayaran = tangan Yofan. Nanami tidak
     memegang kredensial pembayaran.
3. **Jalankan evaluasi (Nanami, lewat skrip — setelah GPU siap).**
   - Download base (HF, pakai token Yofan) + adapter
     (`evaluation/trained_model_018bc465.bin` — sudah ada di repo).
   - Load base + LoRA dengan vLLM (atau transformers+peft bila vLLM tidak
     cocok untuk MoE 4-bit ini — fallback dicatat).
   - Skrip eval: 80 soal held-out, prompt SAMA untuk kedua model,
     temperature 0, seed tetap; simpan semua jawaban mentah
     (`evaluation/model_eval_base.jsonl`, `evaluation/model_eval_trained.jsonl`).
   - Skor dengan `scripts/check_independent.py` (pola independen) + review
     manual semua jawaban red-flag + tie-break.
   - Update EVAL.md, README.md, demo; ajukan ke QC ronde 2.
4. **Bereskan:** matikan pod segera setelah eval selesai (jangan dibiarkan
   jalan); simpan log + jawaban sebagai bukti; hapus kredensial dari pod.

## Yang dibutuhkan dari Yofan (ACC)

- [ ] ACC opsi B (ya/tidak) + pilihan GPU (RTX 4090 atau A100 40 GB).
- [ ] Akun HuggingFace + ajukan akses ke base model (langkah 1).
- [ ] Akun RunPod/Vast.ai + metode pembayaran (langkah 2).
- [ ] Batas biaya: usulan **maks $5 total** (lebih dari 2× estimasi atas);
      hentikan dan lapor bila mendekati batas.

## Risiko & kejujuran

- **HF gating bisa menggagalkan semuanya** sebelum satu dolar pun keluar —
  itu justru bagus (fail fast, tanpa biaya).
- Harga GPU fluktuatif; angka di atas adalah harga live 30 Nov 2026, bukan
  jaminan saat booking.
- vLLM + LoRA untuk base MoE 4-bit ini belum teruji — ada kemungkinan teknis
  (mis. format `bnb_4bit` butuh bitsandbytes, bukan vLLM murni) yang baru
  ketahuan di pod. Fallback: transformers+peft (lebih lambat, masih dalam
  estimasi waktu).
- Best win rate internal Adaption (0.4375, di bawah target 0.8) sudah memberi
  sinyal model terlatih mungkin TIDAK lebih baik dari base — eval ini bisa
  saja menghasilkan "tidak ada perbaikan" atau "lebih buruk". Itu tetap
  hasil yang jujur dan tetap memenuhi syarat (c).
