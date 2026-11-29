# Push ke GitHub — instruksi untuk Yofan

Repo lokal sudah siap di `~/workspace/tanyasehat-adaption/` (2 commit, bersih, tanpa `.env`/API key).
Yang tersisa: buat repo di GitHub dan push. Ini harus dari tangan Yofan (auth GitHub).

## 1. Buat repo di GitHub (dari browser/laptop)

1. Buka https://github.com/new
2. Owner: `yofanprayoga`
3. Repository name: `tanyasehat-id-adaption`
4. Description: `TanyaSehat-ID — Indonesian primary-health triage & patient-education dataset (Hackyard x Adaption Dataset Challenge)`
5. Public, **jangan** centang "Add a README" / .gitignore / license (repo lokal sudah punya semuanya)
6. Create repository

## 2. Push dari VM (terminal)

```bash
cd ~/workspace/tanyasehat-adaption
git remote add origin https://github.com/yofanprayoga/tanyasehat-id-adaption.git
git push -u origin main
```

Kalau ditanya username/password: pakai Personal Access Token (classic) sebagai
password, atau login lewat `gh auth login` dulu. Jangan pernah paste token ke chat.

## 3. Verifikasi

- Buka https://github.com/yofanprayoga/tanyasehat-id-adaption
- Pastikan file `README.md`, `datasets/`, `evaluation/`, `demo/`, `scripts/` ada.
- Pastikan **tidak ada** file `.env` di repo (cek tab Files — harusnya tidak ada).

## 4. Setelah push

- Kirim link repo ke QC (Claude/Jon) untuk review.
- Submit ke app.hackyard.org **hanya setelah QC menyatakan lolos**.
- Link repo inilah yang dimasukkan ke form submission Hackyard.
