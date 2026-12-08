# GUI Installer DESERT — XFCE dan DNF5 saja, kandidat0.2

## Koreksi terhadap pemasang0.1

Pemasang CLI0.1 tidak sesuai untuk permintaan ini: katalog upstream memasukkan aplikasi GNOME/KDE dan menghasilkan satu transaksi per paket. **Jangan gunakan `pasang-kandidat.sh`/CLI0.1 untuk memasang seluruh katalog lagi.** Aplikasi GTK/Qt tidak sama dengan desktop GNOME/Plasma, tetapi beberapa aplikasi tersebut memang menarik komponen non-XFCE yang tidak diminta. Tidak ada penghapusan otomatis paket yang sudah dipasang: menghapus dependency massal dapat merusak aplikasi lain.

GUI baru menggunakan **XFCE/X11 pada Fedora45, native GTK3 untuk jendela installer, DNF5 untuk seluruh paket**. Tidak memakai Flatpak/APT, memasang GNOME Shell/Plasma/session/display manager, mengaktifkan repo, atau mengganti Python sistem/SELinux. Library generik GTK/Qt bukan desktop lain. Profil ketat juga mengecualikan `gnome-*`, `libgnome*`, `kde*`, `kf5-*`, `kf6-*`, `plasma*`, `kwin*`, GDM/SDDM dan keluarga desktop lain saat menyelesaikan dependency; bila aplikasi memerlukannya transaksi ditolak dengan log, **bukan menerobos pembatas atau memasang versi Flatpak diam-diam**. Paket yang sudah ada tidak dihapus.

## Cara membuka

Ekstrak paket GUI atau buka checkout testing terbaru, kemudian sebagai pengguna desktop biasa (bukan sudo):

```sh
bash scripts/jalankan-installer-gui.sh
```

Memerlukan Python GI/GTK3 native yang sudah tersedia. Hasil laptop pengguna sebelumnya menunjukkan import GI/GTK3 lulus; bila pada mesin lain belum tersedia, launcher menampilkan error, bukan menjalankan installer root tersembunyi.

1. **Basis DESERT wajib**: checkbox terkunci. Tidak ada mode memasang aplikasi saja lalu mengaku DESERT sudah diterapkan.
2. Pilih aplikasi tambahan satu per satu. Secara default **tidak ada aplikasi opsional dicentang**. Katalog GUI dikurasi terpisah dari katalog referensi33 entri; ini bukan menyembunyikan fitur yang belum ada sebagai selesai.
3. Jika basis asli belum terpasang, pilih berkas **RPM asli privat5.5.10** yang terautentikasi melalui file chooser. Installer memverifikasi hash/NEVRA persis, bukan menerima sembarang RPM bernama serupa. Berkas itu tidak dibundel dalam ZIP publik.
4. Klik **Periksa & buat rencana**. DNF5 menyelesaikan dependency, mengunduh dan menyimpan transaksi dengan `--store`; **tidak menjalankan transaksi RPM**. Konfirmasi nonmutating download ditangani otomatis agar tidak meminta tombol `y` di terminal. Rencana seluruh dependency ditampilkan dalam log.
5. Tinjau paket/version/action yang akan berubah, lalu klik **Pasang pilihan + terapkan DESERT**, konfirmasi dialog GUI sekali. Transaksi tersimpan hanya dipakai jika hash semua berkas rencana dan inventaris RPM tetap sama.
6. DNF replay mendapat **satu `--assumeyes` untuk transaksi sistem yang secara eksplisit disetujui itu**, bukan per aplikasi. Autentikasi PolicyKit biasa tetap ditampilkan. Tidak ada bypass/pemberian hak otomatis atau input password oleh installer.

Jika paket pilihan tidak ada atau dependency melanggar profil XFCE, rencana gagal sebelum aplikasi dipasang. Baca log dan ubah pilihan; tidak ada `skip-broken` yang berpura-pura memenuhi semuanya. Tidak ada klaim semua paket katalog tersedia pada repo yang sedang aktif.

## Apa arti DESERT wajib?

Saat ini basis wajib memverifikasi paket evaluasi asli dan checksum sentinel tema asli, memverifikasi file RPM (`rpm -V`), lalu menerapkan melalui **xfconf XFCE**:

- `xsettings /Net/ThemeName = DESERT-Dark`
- `xsettings /Net/IconThemeName = DESERT-Dark`
- `xfwm4 /general/theme = DESERT`

Nilai sebelum perubahan di-backup terlebih dahulu dan dibaca ulang setelah perubahan. Tema pengguna dengan nama sama tidak ditimpa: installer berhenti agar shadowing ditinjau. Tidak membuat tema imitasi/generic sebagai pengganti sumber asli.

**Batas yang belum selesai:** ini bukan bukti seluruh profil/panel/wallpaper, semua helper, otomatisasi tema, boot/login, GPU dan seluruh perilaku DesertOS telah diterapkan/diterima. GUI tidak mengimpor profil panel aktif secara diam-diam. Full-original-desktop parity tetap false. Paket dasar asli tetap privat dan paket evaluasi mempunyai blocker keamanan/current-repository yang belum diterima sebagai produksi. ZIP publik **tidak cukup untuk pemasangan DESERT dari nol tanpa berkas dasar asli**; bila belum ada, installer sengaja berhenti dan tidak memasang aplikasi opsional lebih dahulu. Penyampaian/integrasi basis privat bukan dianggap selesai hanya karena GUI tampil.

## Log dan pemulihan

```text
~/.local/state/desert-gui-installer/<RUN-ID>/
```

- `gui-report.json` dan `gui-report.txt`: pilihan/dilewati, tahap/error, provider/versi yang hadir, status basis DESERT, serta batas penerimaan.
- `events.jsonl`: waktu UTC, argumen persis, exitcode, awal/akhir setiap perintah, event persetujuan GUI.
- `NNNN.stdout.log` / `NNNN.stderr.log` / `NNNN.command.json`: output penuh dan metadata proses, juga ditampilkan langsung di jendela GUI.
- `rpm-before.json`, `rpm-after.json`, `rpm-delta.json`: seluruh paket/dependency ditambah, dihapus atau berubah versi.
- `dnf-stored-*/transaction.json`: rencana native DNF5; hash setiap file rencana dicatat. Paket unduhan di dalam rencana tidak ikut ekspor log.
- `theme-backup.json`: nilai string XFCE sebelum/sesudah dan progres perubahan write-ahead.

Klik **Ekspor log ZIP** setelah operasi selesai. Log tetap lokal; tidak ada upload otomatis. Tinjau lokasi home/inventaris/URL repo sebelum membagikannya. Password sistem tidak diminta/direkam oleh kode installer.

Klik **Pulihkan tema**, pilih `theme-backup.json` dari run pemasang ini, lalu konfirmasi. Edit pengguna yang berubah setelah penerapan dilindungi. Pemulihan ini **hanya tiga properti tema**, bukan uninstall paket, restore panel/wallpaper, atau rollback seluruh sistem. Bila penerapan tema gagal, installer mencoba restore properti yang sudah berubah dan tetap mencatat error. Gunakan backup/snapshot sistem Anda untuk pemulihan paket; jangan menghapus485 paket dari log lama secara massal.

## Fitur Pro sebagai referensi, bukan klaim seluruhnya telah disalin

Sumber yang ditinjau: https://zorin.com/os/pro/ dan https://www.winux.is/ serta https://www.winux.is/download/ . Halaman Zorin Pro menyebut layout premium, aplikasi kreatif, Deskflow, Planify, Xournal++, Network Displays, wallpaper dan layanan dukungan. Halaman Winux publik yang terbaca menjelaskan rilis Free, bukan spesifikasi lengkap Pro. Karena itu daftar33 dari repo komunitas tidak boleh dianggap daftar resmi/komplet kedua produk.

- Kreatif/produktif yang tersedia sebagai native RPM dapat dipilih dari GUI; paket hadir bukan otomatis terkonfigurasi/berfungsi pada hardware tertentu.
- Layout yang mengganti identitas Desert, komponen desktop GNOME/KDE dan aplikasi yang memerlukan dependensi terlarang tidak diikutkan ke profil ketat.
- Layanan dukungan resmi berbayar, aset premium/proprietary dan seluruh fitur yang spesifik desktop lain tidak disalin atau diklaim sudah dibuat ulang.
- Cloud login, game/Windows application compatibility, jadwal backup, koneksi perangkat, codec/legalitas dan pengujian perangkat tetap memerlukan implementasi/konfigurasi/pengujian per fungsi.

## Bukti uji

Unit test kebijakan/rollback memakai simulasi berlabel test, bukan klaim instalasi laptop. Probe DNF5 nyata dijalankan sebagai pengguna biasa untuk menyimpan satu transaksi paket publik; inventaris RPM tetap sama. Jendela GTK nyata dibuka dalam Xvfb dan ditangkap, dengan kontrol instalasi sengaja dinonaktifkan pada mode `--smoke`. Screenshot itu **bukan tema DESERT telah terpasang**. Replay dengan autentikasi PolicyKit normal pada laptop dan seluruh penerapan basis asli belum diterima hanya dari kedua probe itu.
