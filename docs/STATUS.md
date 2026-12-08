# Status terkini — belum 100% setara Desert OS

**Main `43dc29ae6a8656e744b919567ec6922cac498ff6` dan release tetap dibekukan. Rename RAPort OS belum dilakukan.**

## GUI0.2 — DESERT wajib, aplikasi pilihan, XFCE/DNF-only

GUI GTK3 native dengan basis DESERT wajib, aplikasi opsional tidak dicentang otomatis, stored DNF5 transaction dan satu konfirmasi GUI sebelum satu replay berprivilege, log langsung/ekspor serta restore tiga properti tema sudah diimplementasikan. GNOME/KDE/Plasma dan dependensi keluarganya dibatasi solver; tidak ada Flatpak/APT atau penghapusan paket lama. **Katalog CLI0.1 sebelumnya tidak sesuai batas XFCE dan tidak direkomendasikan untuk all.**

Run **48110762556 SUCCESS**, source `d6ebe95c023958710c10dffe40b230cd2e2712b8`: transaksi DNF5 paket publik benar-benar disimpan sebagai pengguna biasa, inventaris RPM tetap sama; GUI native benar-benar dibuka dan ditangkap pada Xvfb (mode smoke, instalasi dinonaktifkan, tanpa tema asli). Run48110220490 gagal karena prompt download store-only; hasil kegagalan disimpan, lalu diperbaiki dan diuji ulang. Run push48110223220 hanya source tests dan **bukan** bukti job GUI.

**Ini belum seluruh Winux/Zorin Pro atau DesertOS penuh.** Basis asli tetap privat; paket penerima privat dapat menyertakan RPM evaluasi yang hash-nya diverifikasi, bukan rilis publik. Full behavior/current-repository/security, replay dengan PolicyKit normal dan penerapan asli pada laptop masih memerlukan bukti. [Panduan GUI](GUI-INSTALLER-XFCE-DNF.md).

## Pemasang kandidat laptop berlog — tersedia, bukan full-desktop release

Permintaan pengguna untuk melanjutkan pemasang kini diwujudkan pada `scripts/laptop_installer.py` dan `scripts/pasang-kandidat.sh`. Laporan preflight laptop yang diberikan pengguna cocok dengan target dasar Fedora45/Xfce/X11/x86_64/SELinux Enforcing. Pemasang dapat memasang **provider fitur yang tersedia dan add-on** secara eksplisit, dengan autentikasi normal, rencana, per-command stdout/stderr/waktu/exitcode, inventaris/delta RPM dan Flatpak, serta backup file lokal yang dapat dipulihkan tanpa menimpa edit pengguna. Tidak ada perubahan laptop dijalankan dari sesi ini.

**Bukan installer lengkap33 fitur atau pengganti seluruh desktop.** Shell/layout dan integrasi admin yang belum diterima tetap diblokir; aset/helper/RPM asli tidak dibundel publik. Rollback otomatis hanya file add-on, bukan menghapus/mendowngrade dependency sistem. [Panduan pemasangan dan log](LAPTOP-CANDIDATE-INSTALLER.md).

Audit integrasi nyata **48102643876 PASS**, source `22f267c5a18d093731260be2e28a04bf836687c2`, Fedora45/Python3.15.2: DNF/RPM aktual,34 entri rencana termasuk runtime GUI, provider native GI/GTK3 terselesaikan, inventaris RPM sebelum/sesudah sama, tidak memasang aplikasi katalog. Tes ini tidak memalsukan Xfce/SELinux di container dan tidak mengaku menguji PolicyKit/laptop. Run48102176537 sempat sukses perintah tetapi hasil klasifikasi provider ditolak setelah inspeksi menemukan bug format record DNF5; bug diperbaiki dan diberi regresi. [Rincian bukti](laptop-candidate-installer-actual-tests.json).

## Hasil paling baru — ikon aplikasi dan add-on, lulus terbatas

**48093640913 SUCCESS**, source `af6f46b68c0e9eb195d059027c6dc8b1153f6db0`, RPM kandidat5.5.10. Bukti privat68 anggota terautentikasi; tiga frame asli Software/Settings/Power Tools diperiksa manual dan RGB diverifikasi. Semua26 tes fokus +11 aksi original Python +7 Software +11 Settings/theme lulus. Enam gate identitas/add-on wajib semuanya lulus. `DESERT-Dark → DESERT → hicolor` kini diikuti: actual WM_CLASS asli Software/Settings unik dan ikon custom aplikasi termuat cocok desktop entry, tanpa tabel manual. Metadata tujuh pin asli terselesaikan, bukan bukti semua jendela/pixel/grouping dock. Kegagalan dua gate ikon run48091003447 tetap disimpan sebagai kegagalan. Detail: [hasil identitas/add-on](application-identity-additive-tools-actual-result.json).

Power Tools GUI benar-benar tampil memakai tema DesertOS dan gate preservasi lolos. **33 entri katalog bukan33 fitur berfungsi**; shell/layout replacement diblokir. Audit aktual **48096144968 SUCCESS** (source `a9657e8d96f5d8cdfe4c5230ed5cee2e94269259`, mode metadata, job ABI dilewati) mencari66 nama non-Flatpak per distro. Fedora45:56 nama exact tersedia di repo aktif,10 tidak ditemukan; Ubuntu26.04:66 policy dikumpulkan, bukan pemetaan fungsi ekuivalen. Tidak memasang aplikasi katalog, mengaktifkan repo atau menguji Flatpak/fitur. [Hasil audit](Power-Tools-package-audit-actual-result.json).

Suite lokal187 tests/safety195 sourcefiles PASS setelah pembaruan dokumentasi hasil. RPM privat terbaru47,561,647 byte terenkripsi, hash sealed/plain+authenticated decryption lulus; plaintext tidak disimpan. Galeri lokal kini7 lingkup/3 frame aktual run48093640913. **Main/release tetap dibekukan; belum ada instalasi laptop atau klaim100%**. UI PolicyKit, current-repository/security/JPEG8, otomatisasi tema, boot/login, perangkat keras/SELinux dan perilaku referensi penuh tetap terbuka.

## Riwayat baseline — signed OLE, versioned dependency, regresi launcher lulus

**48066452784 SUCCESS**, actual tested source `56ea261d8f01c6acb3a8e847daa536c071e03ec3`. Bukti privat **62 anggota** terautentikasi; dua tangkapan Software/Settings asli diperiksa manual dan RGB diverifikasi. Semua **11 gate Software-original/dependency + 7 Software + 11 Settings/theme + 20 setup/aksi UI PASS**. RPM5.5.8 install/verify/rollback/reinstall lulus; seluruh hash helper asli dan Python sistem tetap utuh.

Tambahan actualRPM `python3-olefile-0.47-13.fc44.noarch` memerlukan ABI3.14 dan signatureFedora45 terverifikasi dengan fingerprint penuh, bukan source build atau copy modul Python3.15. Import olefile+FPX/MIC Pillow terbukti dari prefixRPM3.14; **bukan bukti decoder semua format**. Delapan actualRPM =7cohort+1supplement. **99 dependency eksternal** mempertahankan actualversionedRequires termasuk `libm.so.6(GLIBC_2.43)(64bit)`, `glibc >= 2.43.9000-11`, `tzdata`; bukan SONAME saja. ensurepip dihapus sehingga pip-wheel untuknya tidak dibundel. QueryAPT danDNF aktual dilakukan sebelum persiapan supplement. Detail `packaged-default-launchers-actual-result.json` dan `Pillow-OLE-signed-RPM-actual-result.json`.

Suite lokal terakhir **173 tests/safety181 sourcefiles PASS**; branding gate tetap ditolak104 blockers (tidak ada rename). Assessor supplementaryOLE kini wajib dan diuji lagi terhadap data aktual48066452784; perubahan gate pasca-run bukan klaim rerun executable.

Private RPM terbaru sudah diambil, hash sealed+plain dan authenticated decryption lulus, **47,522,034 byte terenkripsi**; plaintext RPM tidak ditulis ke workspace. Paket lama diganti hanya sesudah verifikasi; receipt lama dipertahankan privat. Hasil ini masih **kandidat focus khusus**, bukan promosi main/default lintas semua mode/perilaku.

`HASIL-TERBARU/index.html` otomatis memakai dua actualframe run48066452784, bukan menempel foto lama. Rencana rilis laptop dan skrip hanya-baca ada di `LAPTOP-INSTALLATION-GATES.md` dan `scripts/laptop_preflight.py`. Semua blocker100% belum lulus; main/release/rename ditahan, belum ada instalasi laptop.

## Kemajuan baru — launcher RPM kandidat, bukan lagi direct ELF/env override

**48064203234 SUCCESS**, source `79044cca38a7f60d654248f9cf9903e55ab8c41b`: 61 anggota bukti privat diautentikasi; dua frame asli Software/Settings diperiksa manual. Semua **9 gate Software-original + 7 gate Software + 11 gate Settings/theme + 20 setup/aksi UI** lulus. RPM kandidat5.5.7 install/verify/rollback/reinstall lulus; 2 shared files native dan core Fedora utuh; 23 berkas profil apply/rollback lulus. **Default launcher Software, Settings, theme daemon** di RPM kandidat memakai 7 RPM cohort resmi bertanda tangan Fedora45; private-built Python/GI/Pillow/ephem tidak tersisa dalam payload kandidat. JPEG8 source-built dipisah dan tetap belum diterima. Audit statis: 45 originalELFs, unresolved static dependencies0; ini bukan bukti semua dlopen/perilaku. `docs/packaged-default-launchers-actual-result.json`.

**Tidak berlaku untuk main/release atau seluruh mode eksperimen lama.** Build kandidat saat ini dipilih lewat focus khusus; promosi default lintas seluruh fungsi belum diterima. Katalog/gambar semua format, transaksi UI/PolicyKit, automation, hardware/login/SELinux dan current repository/security tetap terbuka.

Review lanjutan menemukan metadata RPM Pillow memerlukan `python3-olefile`, sedangkan tiga import/JPEG sebelumnya tidak membuktikan plugin FPX/MIC. Koji aktual: `python3-olefile-0.47-14.fc45` memerlukan ABI3.15 (ditolak untuk prefix3.14); candidate carry-over `0.47-13.fc44` memerlukan ABI3.14 dan mempunyai signatureFedora45. Tambahan signedRPM+uji actualOLE/plugin dan preservasi versioned externalRequires kini PASS48066452784 sebagaimana bagian terbaru di atas; bukan full decoder/format/security acceptance. Paket pip-wheel hanya boleh diabaikan bila ensurepip benar-benar tidak dipaketkan.

Target pengguna: laptop Fedora Spin Xfce. Versi terpasang/arsitektur/sesi belum diverifikasi; `scripts/laptop_preflight.py` hanya baca, tanpa root/network/identitas. Tidak ada perubahan laptop. Pemisahan privat/publik mengikuti pilihan pengguna; tidak ada perubahan visibility repo.

## Bukti GitHub Actions terbaru

| Lingkup | Run | Hasil yang benar-benar diverifikasi |
|---|---:|---|
| Software asli + badge RPM, cohort bertanda tangan Fedora45 | 48054783868 | UI asli dan pencarian Mousepad lulus; core Python `3.14.4-2.fc45`, 7 RPM diverifikasi dengan kunci Fedora45; provenance pustaka termuat dan Python sistem tetap utuh. Badge kartu RPM benar-benar tampil, 8 gate provenance/runtime/badge + 7 gate Software lulus. Bukti privat terautentikasi 39 anggota, frame asli diperiksa. |
| Runtime cohort Fedora45 | 48050535798 | 9 pemeriksaan runtime lulus: interpreter/library versi sama, GI/Pillow/ephem, stdlib SSL/kompresi/sqlite/FFI, JPEG, astronomi, maps prefix, Python sistem tidak berubah. |
| Python45 historis — statis | 48048825432 | Signature dengan full fingerprint Fedora45 lulus; `_PyRuntime` 316592 byte cocok prasyarat ELF asli. Ini bukan bukti seluruh ABI/API. |
| Settings asli + tema one-shot | 48048583223 | 10 halaman, perubahan tinggi panel melalui UI dan pemulihan, 119 pustaka termuat berprovenance RPM, counterfactual tema pada xfconf/gsettings dan exact restore lulus. 44 anggota bukti terautentikasi. Bukan otomatisasi tema atau kesetaraan visual penuh. |
| Global menu asli | 48016898673 | 7 aksi + 6 visual/konfigurasi + 8 setup lulus: local menubar tersembunyi, global File → New Window menciptakan jendela nyata, exact restore. Exporter aplikasi dikecualikan dari panel konsumen menu. |

## Batas paket dan keamanan

Run lama memakai direct ELF/env. Run48064203234 kini membuktikan default launcher di RPM kandidat, berikut install/verify/rollback/reinstall dan Software/Settings/theme scope. Promosi lintas seluruh mode, seluruh fungsi/format, current-repository/security dan main/release belum diterima.

- Core Python kini mempunyai kandidat **build Fedora45 yang benar-benar ditandatangani resmi**, bukan hanya build Fedora44. Namun tetap historis; query NVR tepat pada updates saat uji kosong. Belum current-repository/security approval.
- Cairo `1.28.0-5.fc44` dan ephem `4.2-7.fc44` adalah build carry-over dengan signature resmi Fedora45. Sufiks release tidak diubah/disamarkan; semua extension harus memerlukan `python(abi) = 3.14`. Ini tidak membuktikan seluruh closure ada di repo Fedora45 saat ini.
- `openssl3-libs 3.5.9-1.fc45` benar-benar ditemukan melalui DNF search/provides sebelum instalasi; dipakai bersama SSL4 tanpa mengganti Python sistem.
- JPEG8: candidate COPR komunitas dan 9 simbol versioned helper asli cocok secara statis. **Bukan repo resmi Fedora, bukan turbo-equivalence, belum diterima keamanan/decode/overview penuh.**
- **Badge kartu RPM lulus48054783868**: hanya teks DEB→RPM pada kelas/parent kartu asli yang diamati, setelah provenance cache RPM/DNF diverifikasi. ELF/CSS asli tetap, tidak mengganti UI. Bukan dukungan DEB lokal atau perbaikan semua dialog. Transaksi UI/PolicyKit, manajemen repo/paket lokal/Flatpak/AppImage/Pacstall tetap belum diterima penuh.
- Tema one-shot bukan scheduler/lokasi/solar/LightDM/Plymouth. Hardware/login/PAM/SELinux/GPU nyata dan baseline perbandingan asli belum lengkap. Inner sandbox Glycin memberi peringatan dalam outer container; bukan security approval produksi.

## Hasil terbaru dan cache

Workspace `HASIL-TERBARU/index.html` kini dihasilkan ulang dari bukti terautentikasi, bukan galeri lama yang hanya diberi judul baru. Run/commit/hash dan batas setiap lingkup ditampilkan. Capture terbaru ditanamkan lossless; hasil lingkup lama hanya diringkas dengan run aslinya. Verifikasi: `agent-control/verify_latest_results.py`.

Setiap Actions feature run menghasilkan gallery baru di dalam bundle **terenkripsi**, serta manifest metadata publik. Setelah autentikasi lokal, gallery current diperbarui otomatis. Tidak ada aset asli mentah yang dipublikasikan atau dimasukkan ke cache.

Cache GHA hanya untuk image dependensi publik dan RPM resmi. Log aktual48054783868 membuktikan **27 lapisan CACHED**, termasuk prefix RPM Fedora45 (`Actions-public-cache-actual-result.json`). Prefix RPM ditempatkan sebelum lapisan kode adapter yang sering berubah, dan selalu sebelum overlay asli privat. Cache analisis lokal yang dapat dibuat ulang dihapus; satu arsip bukti historis unik dipertahankan, bukan ditampilkan sebagai hasil terbaru.

## Pemeriksaan lokal

Terakhir: **162 unit tests PASS; safety173 sourcefiles PASS**. Ini bukan jumlah fungsi desktop yang telah setara 100%. Gate branding tetap fail-closed.

Detail mesin: `original-Software-RPM-badge-actual-result.json`, `original-Software-Fedora45-cohort-actual-result.json`, `official-Fedora45-signed-Python314-runtime-actual-result.json`, `official-Fedora45-Python3144-actual-static-result.json`, `original-Settings-official-RPM-actual-result.json`, `official-unity-original-globalmenu-combined-result.json`.
