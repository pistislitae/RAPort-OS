# Status terkini — belum 100% setara Desert OS

**Main `43dc29ae6a8656e744b919567ec6922cac498ff6` dan release tetap dibekukan. Rename RAPort OS belum dilakukan.**

## Bukti GitHub Actions terbaru

| Lingkup | Run | Hasil yang benar-benar diverifikasi |
|---|---:|---|
| Software asli, cohort bertanda tangan Fedora45 | 48051304942 | UI asli dan pencarian Mousepad lulus; core Python `3.14.4-2.fc45`, 7 RPM diverifikasi dengan kunci Fedora45; provenance pustaka termuat dan Python sistem tetap utuh. Bukti privat terautentikasi 38 anggota, frame asli diperiksa. |
| Runtime cohort Fedora45 | 48050535798 | 9 pemeriksaan runtime lulus: interpreter/library versi sama, GI/Pillow/ephem, stdlib SSL/kompresi/sqlite/FFI, JPEG, astronomi, maps prefix, Python sistem tidak berubah. |
| Python45 historis — statis | 48048825432 | Signature dengan full fingerprint Fedora45 lulus; `_PyRuntime` 316592 byte cocok prasyarat ELF asli. Ini bukan bukti seluruh ABI/API. |
| Settings asli + tema one-shot | 48048583223 | 10 halaman, perubahan tinggi panel melalui UI dan pemulihan, 119 pustaka termuat berprovenance RPM, counterfactual tema pada xfconf/gsettings dan exact restore lulus. 44 anggota bukti terautentikasi. Bukan otomatisasi tema atau kesetaraan visual penuh. |
| Global menu asli | 48016898673 | 7 aksi + 6 visual/konfigurasi + 8 setup lulus: local menubar tersembunyi, global File → New Window menciptakan jendela nyata, exact restore. Exporter aplikasi dikecualikan dari panel konsumen menu. |

## Batas paket dan keamanan

- Core Python kini mempunyai kandidat **build Fedora45 yang benar-benar ditandatangani resmi**, bukan hanya build Fedora44. Namun tetap historis; query NVR tepat pada updates saat uji kosong. Belum current-repository/security approval.
- Cairo `1.28.0-5.fc44` dan ephem `4.2-7.fc44` adalah build carry-over dengan signature resmi Fedora45. Sufiks release tidak diubah/disamarkan; semua extension harus memerlukan `python(abi) = 3.14`. Ini tidak membuktikan seluruh closure ada di repo Fedora45 saat ini.
- `openssl3-libs 3.5.9-1.fc45` benar-benar ditemukan melalui DNF search/provides sebelum instalasi; dipakai bersama SSL4 tanpa mengganti Python sistem.
- JPEG8: candidate COPR komunitas dan 9 simbol versioned helper asli cocok secara statis. **Bukan repo resmi Fedora, bukan turbo-equivalence, belum diterima keamanan/decode/overview penuh.**
- Badge **DEB masih terlihat salah**. Transaksi UI/PolicyKit, manajemen repo/paket lokal/Flatpak/AppImage/Pacstall belum diterima penuh. Diagnostic badge bersifat read-only, bukan klaim perbaikan.
- Tema one-shot bukan scheduler/lokasi/solar/LightDM/Plymouth. Hardware/login/PAM/SELinux/GPU nyata dan baseline perbandingan asli belum lengkap. Inner sandbox Glycin memberi peringatan dalam outer container; bukan security approval produksi.

## Hasil terbaru dan cache

Workspace `HASIL-TERBARU/index.html` kini dihasilkan ulang dari bukti terautentikasi, bukan galeri lama yang hanya diberi judul baru. Run/commit/hash dan batas setiap lingkup ditampilkan. Capture terbaru ditanamkan lossless; hasil lingkup lama hanya diringkas dengan run aslinya. Verifikasi: `agent-control/verify_latest_results.py`.

Setiap Actions feature run menghasilkan gallery baru di dalam bundle **terenkripsi**, serta manifest metadata publik. Setelah autentikasi lokal, gallery current diperbarui otomatis. Tidak ada aset asli mentah yang dipublikasikan atau dimasukkan ke cache.

Cache GHA hanya untuk image dependensi publik dan RPM resmi. Prefix RPM ditempatkan sebelum lapisan kode adapter yang sering berubah, dan selalu sebelum overlay asli privat. Cache analisis lokal yang dapat dibuat ulang dihapus; satu arsip bukti historis unik dipertahankan, bukan ditampilkan sebagai hasil terbaru.

## Pemeriksaan lokal

Terakhir: **159 unit tests PASS** sebelum pembaruan dokumen akhir. Ini bukan jumlah fungsi desktop yang telah setara 100%. Gate branding tetap fail-closed.

Detail mesin: `original-Software-Fedora45-cohort-actual-result.json`, `official-Fedora45-signed-Python314-runtime-actual-result.json`, `official-Fedora45-Python3144-actual-static-result.json`, `original-Settings-official-RPM-actual-result.json`, `official-unity-original-globalmenu-combined-result.json`.
