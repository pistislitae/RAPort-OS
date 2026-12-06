# RAPort OS — Audit awal port DesertOS ke Fedora XFCE

Status: audit statis selesai untuk struktur arsip dan konfigurasi utama; implementasi, repository GitHub, Actions, dan screenshot runtime BELUM selesai/dijalankan.

## Sumber yang diperiksa

- `desert-os.tar.gz`: 228.153.233 byte; 11 entri tingkat atas. Berisi lima arsip backup, dump dconf, dan daftar paket/aplikasi.
- `Xfce-Tahoe-Liquid-Glass-Max.zip`: 1.621.404 byte; berisi skrip shell, dua panduan, dan PNG yang disebut mockup oleh panduannya.

Pemeriksaan hanya membaca arsip; tidak mengeksekusi skrip sumber, memulihkan /etc, atau memasang paket di workspace.

## Kesimpulan kelengkapan

**Belum cukup untuk mereplikasi DesertOS secara identik.** Aset tema dan banyak konfigurasi tersedia, tetapi sejumlah program/plugin khusus yang dirujuk konfigurasi tidak ditemukan dalam inventaris arsip yang diperiksa. Belum tersedia screenshot desktop asli yang telah diverifikasi sebagai pembanding visual.

### Komponen terverifikasi

| Komponen | Temuan | Konsekuensi port |
|---|---|---|
| GTK | DESERT dan DESERT-Dark tersedia | Seleksi aset dan pemeriksaan dependensi CSS sebelum dipakai |
| Ikon/kursor | Direktori DESERT, DESERT-Dark, DESERT-Dark-Glass tersedia di backup sistem | Periksa kelengkapan, target symlink, inheritance, dan lisensi |
| Font | Keluarga DESERT dalam beberapa bobot tersedia | Periksa lisensi sebelum redistribusi |
| Panel | Konfigurasi sistem memiliki empat panel | Port layout, bukan sekadar dua panel generik |
| Panel atas | Tinggi 28, panjang 100%, menu/global menu, tray, audio, power, control center | Plugin khusus memerlukan sumber/build Fedora atau pengganti yang dinyatakan jelas |
| Panel bawah | Tiga bagian bawah; xfdashboard/weather, docklike, datetime/app | Posisi sumber mengandung koordinat sekitar layar 1920×1080; perlu adaptasi resolusi |
| Tema aktif | DESERT-Dark; font DESERT 12; kursor DESERT ukuran 16 | Gunakan xfconf, bukan mengandalkan dump dconf GNOME |
| Compositor | Autostart memanggil /usr/local/bin/desert-picom | Program tersebut tidak ditemukan pada inventaris backup sistem |
| Wallpaper | Ada cache thumbnail wallpaper di /etc/skel | Thumbnail bukan bukti tersedianya wallpaper/video asli penuh |
| Penguncian panel | Channel panel sistem memakai locked="*" dan unlocked="root" | Jangan salin penguncian ini ke konfigurasi user Fedora |

Plugin khusus yang dirujuk: desert-menu, desert-global-menu, desert-control-center, desert-weather, desert-datetime, desert-app. Plugin tambahan lain meliputi wckbuttons, docklike, indicator, dan xkb. Ketersediaan paket Fedora dan versi ABI belum diuji.

## Perbandingan build lama

Skrip lama memasang WhiteSur dari upstream, mengganti tema/ikon, tombol jendela, shortcut App Finder, dan profil compositor. Ini bukan port aset DESERT.

Kekurangan yang terverifikasi:

1. Tata panel atas dan dock bawah masih berupa instruksi manual dalam panduan; skrip belum mengotomatiskan layout target.
2. Tidak mengimplementasikan empat panel dan plugin khusus DesertOS.
3. PNG dinyatakan sebagai mockup, bukan screenshot hasil runtime Fedora/Xvfb.
4. Sumber WhiteSur di-clone tanpa pin commit; hasil build dapat berubah.
5. Backup properti xfconf disimpan sebagai teks; pemulihan umumnya memakai tipe string, kecuali satu properti bool, sehingga belum merupakan mekanisme restore bertipe umum.
6. Panduan menyebut Fedora 45, tetapi ini tidak membuktikan versi Fedora yang sedang dipakai pengguna atau keberhasilan pengujian paket pada versi tersebut.

## Keamanan dan sanitasi

Arsip memuat direktori profil browser dan berkas konfigurasi koneksi jaringan. Isinya tidak diperlukan untuk tema desktop. Jangan upload backup mentah ke GitHub, Actions artifacts, atau logs; repository private pun bukan alasan untuk menyertakannya.

Jangan memulihkan /etc dari Ubuntu ke Fedora. Jangan mengimpor dump dconf penuh: terdapat pengaturan non-visual, termasuk pengaturan lockdown yang menonaktifkan lock screen. Pertahankan SELinux, login manager, jaringan, dan penguncian layar Fedora.

Gunakan ekstraksi allowlist untuk aset visual, tolak path traversal/special files, periksa symlink dan lisensi. Jangan menjalankan binary Ubuntu di Fedora sebagai pengganti rebuild sumber.

Token yang pernah ditempel di chat harus dicabut; tidak digunakan dalam audit ini dan tidak disimpan di proyek.

## Rencana validasi GitHub Actions (belum diimplementasikan)

1. Tentukan versi Fedora target dan arsitektur.
2. Host runner GitHub menjalankan lingkungan userland Fedora versi eksplisit; instal paket menggunakan DNF di lingkungan Fedora.
3. Static checks untuk shell, XML xfconf, desktop files, path hardcoded Ubuntu, dependensi aset, dan data sensitif.
4. Jalankan XFCE sebagai user non-root dengan D-Bus session dan Xvfb; jangan mengklaim container sebagai boot penuh Fedora Spin.
5. Terapkan konfigurasi secara offline sebelum xfconfd membaca XML; jangan menimpa XML aktif tanpa mengelola lifecycle daemon.
6. Ambil screenshot desktop bersih, Thunar/terminal, launcher, dan control center jika tersedia pada minimal dua resolusi.
7. Simpan logs, versi paket, status proses, konfigurasi efektif, dan screenshot sebagai artifacts. Workflow harus gagal jika proses inti tidak hidup atau screenshot tidak valid.
8. Uji profil compositor native/XRender lebih dulu. Uji GLX/blur terpisah dengan pencatatan renderer software/hardware. Xvfb tidak membuktikan performa GPU fisik atau kualitas blur di mesin pengguna.
9. Uji instalasi/rollback dalam akun disposable. Uji login/lock screen/multi-monitor dan performa akhir pada VM Fedora boot penuh atau perangkat target.

## Kendala akses dan keputusan yang diperlukan

- Konektor Drive tersedia dan metadata kedua sumber berhasil dibaca.
- Konektor GitHub memberikan status unsupported. Belum ada jalur autentikasi aman untuk membuat repository atau mengeksekusi Actions dari sesi ini.
- Nama repository yang diusulkan: RAPort-OS; nama produk: RAPort OS. Visibilitas private disarankan sampai sanitasi dan lisensi jelas.
- Perlu versi Fedora, jenis sesi X11/Wayland, dan pilihan rekonstruksi plugin hilang vs penyediaan sumber plugin.

Tidak ada screenshot hasil build yang dibuat atau diklaim dalam audit ini. Laporan ini bukan installer dan bukan bukti keberhasilan CI.

## Pembaruan setelah klarifikasi pengguna

Target telah ditentukan: **Fedora 45 XFCE/X11**. Situs resmi
https://sites.google.com/view/desertoslinux dan daftar rilis resmi SourceForge
berhasil dibaca. Gambar fitur situs resmi telah ditinjau sebagai referensi visual,
bukan screenshot hasil port. Situs menampilkan fitur tambahan yang belum dipenuhi
baseline: adaptive accent, video wallpaper, global menu/aplikasi khusus, dan tiling.

Source dan workflow sudah disiapkan; keputusan dan cakupan implementasi terkini
ada pada README dan docs/STATUS.md. Audit awal di atas adalah catatan tahap pertama,
bukan klaim bahwa workflow sudah berjalan.

## Public-source deployment safety

Public deployment uses a new clean history. Archive locations are encrypted Actions
secrets; raw backup/profile contents and imported asset bundles are never public artifacts.
Each visual runner imports its own allowlisted assets ephemerally. Only generated demo
screenshots/logs are published. Earlier private-repository-only workflow design is superseded.
