# Opsi D — Pertanyaan ke support Adaption (inference model terlatih)

**Status: DRAFT — menunggu kanal support resmi (hasil recon browser masih jalan).
Belum terkirim.**

## Kanal yang sudah dicek (2026-11-30)

- SDK Python `adaption` 0.20.0: tidak ada resource `deploy`/`evaluate`/`compare`.
  `chat.completions` hanya melayani 9 model platform; model terlatih tidak ada
  di `models.list()`.
- Docs (docs.adaptionlabs.ai): "Interpreting results" + "Download the model"
  — deliverable adalah arsip checkpoint untuk di-deploy sendiri; tidak ada
  endpoint inference model terlatih yang didokumentasikan.
- Web search: tidak menemukan alamat email support atau invite Discord resmi
  Adaption Labs yang terverifikasi (adaptionlabs.com yang muncul di hasil
  pencarian adalah perusahaan aplikasi mobile lain, bukan platform AI ini).
- Recon browser (task `browser-task:6b1164df-…`) sedang memeriksa footer/header
  adaptionlabs.ai dan docs.adaptionlabs.ai untuk email support / Discord /
  GitHub resmi.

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
