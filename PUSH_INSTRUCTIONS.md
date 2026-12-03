# Push ke GitHub — instruksi untuk Yofan

**Status 2026-12-03 18:22 WIB: SUDAH PUSH.** Repo live di https://github.com/yofanprayoga/tanyasehat-id-adaption (publik, branch main), HEAD `a2202d7` terverifikasi di GitHub. Dokumen ini disimpan sebagai arsip cara push.

Repo lokal sudah siap di `~/workspace/tanyasehat-adaption/` (28 commit,
HEAD `c4a08c3`, history bersih — gitleaks 8.30.1 0 temuan di fresh clone,
`.env` tidak pernah ter-commit). Yang tersisa: buat repo di GitHub dan
push. Ini harus dari tangan Yofan (auth GitHub).

## 1. Buat repo di GitHub (dari browser/laptop)

1. Buka https://github.com/new
2. Owner: `yofanprayoga`
3. Repository name: `tanyasehat-id-adaption`
4. Description: `TanyaSehat-ID — Indonesian primary-health triage & patient-education dataset (Hackyard x Adaption Dataset Challenge)`
5. Public, **jangan** centang "Add a README" / .gitignore / license (repo lokal sudah punya semuanya)
6. Create repository

## 2. Push dari VM (terminal)

Branch lokal adalah **`master`** (bukan `main`):

```bash
cd ~/workspace/tanyasehat-adaption
git remote add origin https://github.com/yofanprayoga/tanyasehat-id-adaption.git
git push -u origin master
```

Kalau ditanya username/password: pakai Personal Access Token (classic) sebagai
password, atau login lewat `gh auth login` dulu. Jangan pernah paste token ke chat.

## 3. Verifikasi

- Buka https://github.com/yofanprayoga/tanyasehat-id-adaption
- Pastikan file `README.md`, `datasets/`, `evaluation/`, `demo/`, `scripts/` ada.
- Pastikan **tidak ada** file `.env` di repo (cek tab Files — harusnya tidak ada).
- Commit HEAD yang terlihat di GitHub harus `c4a08c3`.

## 4. Setelah push

- Kirim link repo + hash HEAD ke QC (Claude/Jon) untuk review.
- Submit ke app.hackyard.org **hanya setelah QC menyatakan lolos**.
- Link repo inilah yang dimasukkan ke form submission Hackyard.
- **Jangan pakai API key Adaption lama untuk run baru setelah push**
  (rotasi key direkomendasikan — lihat `evaluation/SECRET_SCAN.md`).
