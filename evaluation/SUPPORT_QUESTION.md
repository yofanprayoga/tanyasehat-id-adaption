# Opsi D — Pertanyaan ke support Adaption (inference model terlatih)

**Status: DRAFT — belum terkirim. Gmail Yofan belum terhubung ke Muse
(status: not_connected, dicek 2026-11-30), jadi email tidak bisa dikirim
dari sini sampai Gmail dihubungkan atau Yofan mengirimnya sendiri.**

## Kanal resmi (terverifikasi browser, 2026-11-30 17:25–17:28 WIB)

- **Email support: `support@adaptionlabs.ai`** — tercantum di
  https://docs.adaptionlabs.ai/resources/support/ ("Email us at
  support@adaptionlabs.ai for private support inquiries"), di FAQ
  (https://docs.adaptionlabs.ai/resources/faq/), dan di Privacy Policy.
- **Discord: https://discord.gg/sHhG8kwVav** — "Join our Discord server",
  tercantum di halaman Support docs, homepage docs, dan footer adaptionlabs.ai.
- Bukan kanal support: `info@adaptionlabs.ai` (Terms, umum),
  `legal@adaptionlabs.ai` (DMCA/privasi). Tidak ada link GitHub support umum;
  halaman contact-us (adaptionlabs.ai/contact-us) 404.
- In-app help di belakang login — belum terverifikasi (butuh sign-in Yofan).

## Draf pertanyaan (kirim dalam bahasa Inggris)

> **Subject: How to run inference on a fine-tuned model from an AutoScientist run?**
>
> Hi Adaption team,
>
> I completed an AutoScientist training run (experiment ID
> `018bc465-bcf0-4700-a8e1-0cbde6b4895e`, base model Qwen3.6 35B A3B, LoRA
> r=8, status `succeeded`, best_win_rate 0.4375) and downloaded the LoRA
> adapter successfully. I am building an Indonesian primary-health triage
> dataset for the Hackyard x Adaption Dataset Challenge (deadline 6 Dec 2026)
> and I need to evaluate the trained model against the base model on my own
> held-out set of 80 questions.
>
> Questions:
> 1. Is there a hosted inference endpoint or a playground in the web app
>    where I can chat with the fine-tuned model from this run? I tried
>    `chat.completions.create` with the run ID and with `Qwen/Qwen3.6-35B-A3B`
>    as the model — both returned 404 `model_not_found` — and the model does
>    not appear in `models.list()`.
> 2. If hosted inference is not available, what is the recommended way to
>    serve the downloaded adapter (e.g. publish to Hugging Face and use an
>    inference endpoint, or another path)?
> 3. What does `best_win_rate` measure exactly — which judge scores the
>    head-to-head comparisons, how many evaluation prompts are used, and are
>    those prompts a held-out split of the training dataset? (The docs say
>    "evaluations derived from your dataset" but do not name the judge or the
>    split.)
>
> Account email: yofanprayoga@gmail.com. No API keys or credentials are
> included in this message.
>
> Thank you,
> Yofan Surya Prayoga (TanyaSehat-ID)

## Bukti jawaban

(Tambahkan di sini setelah jawaban diterima: tanggal, kanal, isi jawaban,
dan tindak lanjut yang diambil.)

## Cara kirim (untuk Yofan)

- **Opsi 1 (gua yang kirim):** hubungkan Gmail ke Muse (link koneksi dari
  Muse), lalu beri gua lampu hijau — gua kirim draf di atas apa adanya dari
  yofanprayoga@gmail.com ke support@adaptionlabs.ai.
- **Opsi 2 (Yofan kirim sendiri):** copy draf di atas ke Gmail/Discord
  (discord.gg/sHhG8kwVav), kirim dari akun Yofan.
- Jangan kirim dari alamat lain (mis. Muse Mail) — pertanyaan ini menyangkut
  akun Adaption yofanprayoga@gmail.com, jadi pengirim harus alamat itu supaya
  support bisa mengidentifikasi akunnya.
