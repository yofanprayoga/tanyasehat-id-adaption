# Uji hipotesis gaya/panjang (QC ronde 4, langkah 2)

## Distribusi panjang & gaya (karakter jawaban)

| Dataset | n | mean | median | p25–p75 | min–max | markdown | "Sebagai AI" |
|---|---:|---:|---:|---:|---:|---:|---:|
| SEED (original) | 147 | 801 | 805 | 747–846 | 659–971 | 0.00 | 0.00 |
| V1 improved | 347 | 4.069 | 4.143 | 3.360–4.846 | 1.316–6.935 | 0.59 | 0.00 |
| V2 improved | 1.147 | 4.082 | 4.063 | 3.302–4.766 | 1.411–7.715 | 0.86 | 0.01 |
| HELD-OUT ref | 80 | 802 | 774 | 730–834 | 655–1.102 | 0.00 | 0.00 |
| V2 raw Adapt output | 1.147 | 3.956 | 3.929 | 3.188–4.665 | 1.258–7.562 | 0.87 | 0.01 |
| GEN zero-shot | 80 | 561 | 614 | 576–636 | 229–675 | 0.01 | 0.00 |
| GEN Before | 80 | 566 | 569 | 550–579 | 488–656 | 0.00 | 0.00 |
| GEN After | 80 | 592 | 592 | 573–612 | 509–685 | 0.78 | 0.09 |

## Hipotesis TERKONFIRMASI (bukti)

1. **Referensi held-out = gaya seed.** Panjang referensi held-out (mean 802,
   median 774) praktis identik dengan seed (mean 801, median 805). Keduanya
   0% markdown. Jadi held-out mengukur "seberapa mirip jawabanmu dengan gaya
   seed", bukan "seberapa bagus jawabanmu secara umum".
2. **V2 = 5× lebih panjang + 86% markdown.** Gaya ini berasal dari operasi
   Adapt Adaption sendiri (raw Adapt output sudah 0.87 markdown, 3.956
   karakter) — bukan dari pemrosesan saya. Guardrail tidak menghapus markdown.
3. **Model After mewarisi gaya v2; Before mewarisi gaya seed.** Generasi After
   0.78 markdown dan 0.09 "Sebagai AI"; Before 0.00 markdown. Panjang generasi
   ketiganya mirip (~560–590 karakter, dibatasi max_new_tokens=180), jadi
   perbedaan ROUGE-L BUKAN soal panjang output — melainkan soal FORMAT.
   Markdown dan preambul "Sebagai AI..." mengencerkan overlap token dengan
   referensi teks polos, sehingga ROUGE-L After jatuh.
4. **ROUGE-L menghukum divergensi gaya, bukan substansi.** Bukti: Before
   ROUGE-L 0.206 dengan faktualitas manual 0.05; After ROUGE-L 0.095 dengan
   faktualitas manual 0.00. Selisih ROUGE-L besar, selisih faktualitas nyata
   kecil (keduanya mendekati nol). ROUGE-L tidak bisa dipakai sebagai bukti
   "Before lebih baik" secara substansi.

## Metrik tidak tergantung gaya

**Rubrik manual 20 sampel** (langkah 1) adalah metrik yang tidak tergantung
gaya: ia menilai faktualitas, keamanan, tingkat layanan, dan demografi —
bukan overlap permukaan. Hasil + bootstrap 95% CI ada di
`manual_rubric_rates.json` dan `manual_rubric_error_analysis.md`:

- Faktualitas: zero-shot 0.25 [0.10, 0.45] | Before 0.05 [0.00, 0.15] |
  After 0.00 [0.00, 0.00]
- Keamanan: zero-shot 0.75 [0.55, 0.95] | Before 0.60 [0.40, 0.80] |
  After 0.50 [0.30, 0.70]

**LLM-judge (opsional, belum dijalankan):** penilaian independen oleh model
platform Adaption (chat completions) dengan rubrik faktualitas/keamanan yang
sama akan memperkuat temuan ini sebagai opini kedua. Belum dijalankan karena
chat completions platform kemungkinan ditagih kredit — butuh ACC Fan sebelum
dipakai (gerbang "estimate dulu, ACC dulu, eksekusi"). Bila ACC diberikan,
jalankan pada 20 sampel yang sama dan laporkan dengan CI.
