# Hasil pembongkaran komponen DesertOS → RAPort OS

## Kesimpulan

**Komponen utama yang sebelumnya hilang sudah diperoleh langsung dari ISO resmi lewat GitHub Actions. Anda tidak perlu mengirim backup tambahan untuk audit tahap ini.** Ini hasil pengumpulan dan pemeriksaan statis, **bukan** bukti bahwa binary Ubuntu tersebut sudah berjalan atau sudah terintegrasi pada Fedora.

Target RAPort OS tetap **Fedora 45 / XFCE / X11**, bukan mengganti Fedora dengan Ubuntu.

## Asal dan bukti

- ISO: `DESERT_5.5.2_26.04_LTS_amd64.iso`, distribusi resmi melalui SourceForge.
- SHA256 terkunci: `d217de2c2d1f96025d90c12fcfaa8a0977b64df6c0a3ee429783360e57e20c8d`.
- Hash cocok dengan checksum yang dipublikasikan pada host upstream yang sama; **tidak ada verifikasi tanda tangan independen**.
- Ekstraksi awal sukses: https://github.com/pistislitae/RAPort-OS/actions/runs/47674816061
- Pemeriksaan provider dependensi Fedora sukses: https://github.com/pistislitae/RAPort-OS/actions/runs/47675402683
- Repo alat pengumpulan: https://github.com/pistislitae/RAPort-OS

ISO diunduh/dibongkar pada runner Actions memakai container Fedora 45. Workspace agent hanya menerima hasil terpilih, mendekripsi, lalu membaca hasil analisis. Tidak menjalankan installer, program, atau plugin ELF dari ISO; tidak menggunakan `ldd`, `chroot`, atau mengganti library sistem Fedora.

## Status pengumpulan terakhir dan cakupan

Ekstraksi awal menghasilkan **1.638 berkas / 26.775.379 byte data reguler** (sekitar 25,5 MiB), termasuk 58 ELF. Arsip transfer terkompresi berukuran 12.564.636 byte. Tidak ada berkas terpilih yang dibuang karena batas ukuran, tetapi pemilihan memang sengaja tidak mencakup seluruh ISO, seluruh ikon/font dan video media.

Percobaan tambahan untuk memasukkan helper `video-wallpapers` (tanpa awalan `desert-`) **gagal tertutup pada pemeriksaan hash**, sebelum ekstraksi: https://github.com/pistislitae/RAPort-OS/actions/runs/47675601910 . ISO yang diterima pada unduhan ulang tidak cocok dengan SHA256 terkunci. Penyebabnya belum dipastikan; tidak diasumsikan sebagai perubahan resmi atau serangan. Checksum tidak diubah, dan run itu tidak menghasilkan artifact komponen.

Karena itu **paket yang diserahkan adalah hasil awal yang terverifikasi**, bukan hasil unduhan ulang. Helper executable video wallpaper belum diperoleh; descriptor autostart-nya sudah ada. Jangan menyimpulkan semua isi ISO/source/fitur telah lengkap.

## Peta komponen

Path di bawah relatif terhadap root filesystem ISO; hasil ekstraknya berada dalam `desert-components-review/filesystem-0/`.

| Fitur | Komponen yang diperoleh | Hasil cross-check / pekerjaan tersisa |
|---|---|---|
| Global menu | `usr/lib/x86_64-linux-gnu/xfce4/panel/plugins/libdesertglobalmenu.so` + `usr/share/xfce4/panel/plugins/desert-global-menu.desktop` | Plugin XFCE API 2.0. String statis menunjukkan GTK menu object paths dan protokol `com.canonical.AppMenu.Registrar` / `com.canonical.dbusmenu`; aplikasi juga harus mengekspor menu. Source lengkap plugin belum ditemukan. |
| Weather | `libdesertweather.so` pada direktori plugin yang sama + `desert-weather.desktop` + resource `usr/share/desert-weather/` | Membutuhkan `libsoup-2.4.so.1` dan JSON-GLib. Host yang dirujuk: Open-Meteo/geocoding serta `ip-api.com`; lokasi otomatis merupakan pertimbangan privasi. Tidak ada panggilan ke layanan itu yang dilakukan dalam audit ini. |
| Adaptive accent | `usr/local/bin/desert-theme-update` dan `desert-theme-daemon` | Keduanya binary, bukan skrip Python biasa. Update memuat referensi wallpaper XFConf, warna GTK, tema dan ikon DESERT. Daemon memiliki penanda UPX dan metadata dinamis sangat terbatas; perilakunya belum terverifikasi. |
| Control center | `libdesertcontrolcenter.so` + descriptor | Plugin asli diperoleh. Referensi command/path Ubuntu dan interaksi setting perlu ditinjau sebelum port Fedora. |
| Kalender/jam | `libdesertdatetime.so` + descriptor | Plugin asli diperoleh; belum diuji interaksi/runtime Fedora. |
| Menu utama / launcher | `libdesertmenu.so`, `libdesertapp.so` + descriptor masing-masing | Bukan sekadar tema; keduanya komponen panel tersendiri. |
| Dock / window buttons | `libdocklike.so`, `libwckbuttons.so`, `libwindowck.so` | Binary referensi ada. Untuk deployment gunakan build Fedora/sumber berlisensi yang sesuai, bukan menyalin isi direktori multiarch Ubuntu. |
| Blur / rounded corners | `usr/local/bin/picom`, `desert-picom`, `desert.conf` | Config asli memakai GLX, dual-kawase dan aturan radius panel. Wrapper memilih XFWM compositor saat mendeteksi VM. Kesamaan efek pada Xvfb/GPU nyata belum dibuktikan. |
| Hot corners / workspaces | `desert-corners`, `desert-dynamic-workspaces` + autostart | Berkas tersedia. Default ISO yang dikumpulkan menandai autostart keduanya `Hidden=true`; keberadaan fitur tidak berarti otomatis aktif. |
| Tiling | `usr/local/bin/cortile` + konfigurasi terpilih bila ada | Binary referensi diperoleh; bukan bukti port/rebuild native Fedora. |
| Video wallpaper | `etc/xdg/autostart/desert-video-wallpapers.desktop` | Descriptor memanggil `video-wallpapers`, default `Hidden=true`. **Executable helper belum diperoleh** karena unduhan tambahan ditolak checksum; video media sengaja tidak dikumpulkan. |
| LightDM | Resource/theme dan sebagian source Python/C/JS | Merupakan kandidat sumber, bukan source lengkap semua komponen. Login/lock screen tidak diuji oleh container/Xvfb sebelumnya. |

## Pemeriksaan dependensi Fedora 45

Workflow `component-dependencies.yml` membaca metadata ELF, lalu menanyakan provider SONAME pada repository Fedora 45 yang aktif. Tidak memuat library Ubuntu ke proses desktop.

- **56 SONAME unik** dari **58 berkas ELF** pada ekstraksi awal: semua memiliki provider di repo yang diperiksa; tidak ada query provider yang gagal.
- Contoh provider terkonfirmasi: `xfce4-panel-4.20.8-4.fc45.x86_64`, `libsoup-2.74.3-12.fc45.x86_64`, `json-glib-1.10.8-11.fc45.x86_64`.
- Paket native yang terdeteksi antara lain `xfce4-weather-plugin`, `xfce4-docklike-plugin`, `xfdashboard` dan `picom`.
- Pencarian nama `*appmenu*` pada repo aktif saat audit hanya menghasilkan keluarga `appmenu-qt5`; ini **tidak** membuktikan bahwa rantai ekspor global menu GTK sudah tersedia/terpasang, dan **bukan** pernyataan bahwa source global menu tidak ada.
- Tidak dilakukan downgrade, konversi DEB ke RPM, penambahan repo acak, atau penyalinan library Ubuntu.

**Provider SONAME tersedia ≠ ABI cocok ≠ program aman ≠ fitur bekerja.** Pemeriksaan ini belum mencakup seluruh simbol ekspor, plugin loading, akses D-Bus, aplikasi GTK/Qt/Electron yang berbeda, perubahan warna aktual, cuaca jaringan, multi-monitor, dan sesi login penuh. Berkas packed/static tanpa `NEEDED` tidak boleh ditafsirkan sebagai kompatibel atau tanpa dependensi.

## Source dan lisensi

Kandidat source yang ditemukan terutama terkait installer dan LightDM. Belum ditemukan source lengkap yang dapat digunakan untuk membangun ulang keenam plugin panel atau program accent. Binary global menu mengandung nama sumber/fungsi, tetapi informasi itu **bukan source code** dan tidak membuktikan asal fork yang identik.

Pemindaian awal `license_candidates` sempat ikut menghitung nama ikon seperti `license.svg`/`authors.svg`. Itu **bukan bukti lisensi perangkat lunak**; filter alat sudah diperbaiki. Ketiadaan dokumen pada ekstraksi selektif juga bukan bukti bahwa software tidak berlisensi. Hak penggunaan/redistribusi plugin, artwork, dan tema custom tetap perlu dipastikan sebelum dimasukkan ke rilis publik RAPort OS. Raw file tidak dikomit ke repo publik.

Jalur sumber terbuka pembanding (bukan klaim source identik DesertOS):

- Vala Panel AppMenu: https://gitlab.com/vala-panel-project/vala-panel-appmenu
- XFCE Weather: https://gitlab.xfce.org/panel-plugins/xfce4-weather-plugin
- Kontak upstream untuk source dan lisensi custom tercantum di situs resmi: https://sites.google.com/view/desertoslinux

## Isi paket workspace

- `desert-components-review.tar.gz`: raw berkas terpilih dan laporan detail untuk pemeriksaan; **bukan installer Fedora**. Jangan menjalankan berkas binarinya hanya karena sudah diekstrak.
- `desert-components-review/file-manifest.json`: ukuran, tipe, dan SHA256 setiap berkas.
- `desert-components-review/review-report.json`: peta fitur dan hasil inspeksi statis.
- `desert-components-review/binary-analysis/`: hasil `readelf`/`strings`, bukan program yang perlu dijalankan.
- `fedora45-dependency-probe.json`: bukti query provider native Fedora untuk ekstraksi awal.

Raw transfer dienkripsi pada runner memakai public key penerima; private key tidak dikirim ke GitHub. Setelah dekripsi sukses, private key transfer sekali pakai dihapus. Raw bundle tetap berada di workspace, bukan bagian source publik. Jangan mempublikasikan seluruh bundle/strings sebelum memeriksa lisensi dan data tertanam.

## Langkah porting yang tepat

1. Minta upstream source + lisensi + instruksi build plugin dan program accent.
2. Jika source tersedia, build RPM terhadap SDK/library Fedora 45 dan uji di Actions/Xvfb. Utamakan paket Fedora untuk komponen umum.
3. Jika source custom tidak tersedia, implementasi pengganti perlu dibuat dan diberi label sebagai rekonstruksi, **bukan dianggap plugin asli telah berhasil diport**.
4. Uji global menu dengan aplikasi eksportir nyata, weather dengan pilihan lokasi yang jelas, accent dengan pergantian wallpaper dan rollback. Setelah itu uji VM Fedora Spin/sesi login penuh dan GPU fisik.

Tidak ada perubahan runtime/deployment pada build RAPort OS sebelumnya dalam tahap audit ini. Screenshot sebelumnya tetap bukti baseline lama, bukan bukti bahwa fitur-fitur baru di atas sudah aktif.

## Pengumpulan opsional helper video yang masih kurang

Hanya jika Anda sedang memakai instalasi/live DesertOS dan ingin melengkapi helper video, jalankan skrip `collect_video_wallpaper_helpers.py` yang disertakan:

```bash
python3 collect_video_wallpaper_helpers.py
```

Tidak perlu `sudo`. Skrip hanya membaca lima path sistem yang tetap (dua lokasi `video-wallpapers`, dua lokasi `xwinwrap`, dan descriptor autostart), tidak menjalankan helper, tidak mengikuti symlink, dan tidak mengambil profil pengguna. Upload privat `video-wallpaper-helpers.tar.gz` bila berkas tersedia. Periksa `collection-manifest.json` dalam arsip: status tidak ditemukan/skipped tetap dicatat, bukan dianggap sukses terambil. Jangan menjalankannya pada Fedora dengan harapan memperoleh komponen DesertOS yang belum terpasang.

## Alternatif terminal untuk mengulang audit ISO

Untuk mengulang pengumpulan dari ISO resmi pada mesin Fedora sendiri (ruang kosong sekitar 8 GB direkomendasikan):

```bash
sudo dnf install -y git python3 python3-pynacl 7zip squashfs-tools binutils file tar gzip
git clone https://github.com/pistislitae/RAPort-OS.git
cd RAPort-OS
python3 scripts/extract_desert_components.py --local
```

Hasil lokal: `artifacts/deep-iso-review/desert-components-review.tar.gz`. Upload hanya secara privat bila dibutuhkan; jangan unggah sebagai issue/commit publik. Perintah ini mengunduh ISO, bukan mengumpulkan profil pribadi dari instalasi Anda.

**Keamanan akun:** PAT yang sebelumnya ditempel di percakapan harus dicabut setelah pekerjaan Actions selesai.
