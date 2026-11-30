# Pertanyaan ke support Adaption — STATUS: menunggu dikirim Fan

**JANGAN hubungkan Gmail. Draf ini untuk dikirim manual oleh Yofan ke
`support@adaptionlabs.ai` dan/atau Discord Adaption
(https://discord.gg/sHhG8kwVav). Jangan tulis di mana pun seolah-olah
pertanyaan ini sudah terkirim.**

Kanal resmi (terverifikasi 2026-11-30): email `support@adaptionlabs.ai`
(docs.adaptionlabs.ai/resources/support/ + FAQ + Privacy Policy) dan Discord
`https://discord.gg/sHhG8kwVav`. Bukan kanal support: `info@adaptionlabs.ai`
(umum), `legal@adaptionlabs.ai` (DMCA/privasi). Halaman contact-us 404.
In-app help ada di belakang login (belum terverifikasi).

---

## Copy-paste (kirim apa adanya)

**To:** support@adaptionlabs.ai
**Subject:** How to run inference on a fine-tuned model from AutoScientist run 018bc465?

Hi Adaption team,

I completed an AutoScientist training run (experiment ID
`018bc465-bcf0-4700-a8e1-0cbde6b4895e`, base model Qwen3.6 35B A3B, LoRA r=8,
status `succeeded`, best_win_rate 0.4375) and downloaded the LoRA adapter
successfully. I am building an Indonesian primary-health triage dataset for
the Hackyard x Adaption Dataset Challenge (deadline 6 Dec 2026) and I need to
evaluate the trained model against the base model on my own held-out set of
80 questions.

Questions:

1. How can I run inference with the fine-tuned model from this run? Is there
   a hosted inference endpoint or a playground in the web app where I can
   chat with it? I tried `chat.completions.create` with the run ID and with
   `Qwen/Qwen3.6-35B-A3B` as the model — both returned 404 `model_not_found`
   — and the model does not appear in `models.list()`.
2. If hosted inference is not available, what is the recommended way to
   serve or export the model (e.g. publish the downloaded adapter to
   Hugging Face and use an inference endpoint, or another path)?
3. What does `best_win_rate` measure exactly? Which judge scores the
   head-to-head comparisons, how many evaluation prompts are used, and are
   those prompts a held-out split of the training dataset? (The docs say
   "evaluations derived from your dataset" but do not name the judge, the
   prompt count, or the split.)

Account email: yofanprayoga@gmail.com. No API keys or credentials are
included in this message.

Thank you,
Yofan Surya Prayoga (TanyaSehat-ID)

---

## Bukti jawaban

(Tambahkan di sini setelah jawaban diterima: tanggal, kanal, isi jawaban,
dan tindak lanjut yang diambil.)
