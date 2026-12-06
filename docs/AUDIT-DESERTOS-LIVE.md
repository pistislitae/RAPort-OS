# Audit menyeluruh referensi DesertOS dari sesi live/terpasang

## Apa yang berbeda dari kolektor helper lama?

Skrip baru `audit_desertos_live.py` memeriksa **referensi desktop DesertOS secara menyeluruh dalam cakupan yang dijelaskan di bawah**, bukan hanya dua helper video. Jalankan pada sesi DesertOS yang ingin ditiru. Fedora tidak diuji pada mesin ini; pengujian Fedora tetap melalui GitHub Actions.

Kesalahan pertama pada terminal sebelumnya terjadi karena skrip ada di Downloads, bukan home. Kolektor lama menulis `video-wallpaper-helpers.tar.gz`, **bukan** `collect-video-wallpaper_helper.tar.gz`. Nama harus persis sama, termasuk tanda minus/underscore dan huruf besar/kecil. Skrip baru memakai nama bertimestamp dan berkas petunjuk lokasi sehingga tidak menimpa arsip lama.

## Langkah menjalankan

1. Unduh `audit_desertos_live.py`, simpan tepat di `~/Downloads/`.
2. Buka terminal dari desktop DesertOS **sebagai pengguna biasa**, jangan `sudo`, jangan dari sesi SSH bila ingin informasi layar lokal.
3. Jalankan:

```bash
python3 "$HOME/Downloads/audit_desertos_live.py" \
  --output-dir "$HOME/Downloads" \
  --include-assets --max-mib 384
```

Perintah ini tidak mengambil screenshot. Metadata dan file referensi yang dikumpulkan bisa memerlukan beberapa menit. Batas salinan file reguler 384 MiB adalah anggaran isi, bukan ukuran arsip. Jika lebih dari batas, file tersisa tetap dicatat sebagai inventory-only; jangan menganggap semua asset tersalin. File individual di atas 24 MiB, symlink, serta video/audio tidak disalin.

### Jika ingin menyertakan screenshot desktop saat ini

**Tutup dulu jendela pribadi, chat, browser, notifikasi sensitif dan password manager.** Tambahkan `--screenshot`:

```bash
python3 "$HOME/Downloads/audit_desertos_live.py" \
  --output-dir "$HOME/Downloads" \
  --include-assets --max-mib 384 --screenshot
```

Skrip mengambil satu screenshot penuh dari layar saat ini menggunakan `xfce4-screenshooter`, jika tersedia. Ia tidak membuka menu, mengubah wallpaper, merestart Picom, logout atau memaksa layar login. Screenshot tidak disensor. Tampilan popup cuaca/global menu/login tidak boleh dianggap sudah diuji hanya karena screenshot desktop berhasil.

### Menemukan hasil

```bash
cat "$HOME/Downloads/HASIL-AUDIT-DESERTOS.txt"
ls -lh -- "$HOME/Downloads"/DesertOS-Live-Audit-*.tar.gz
```

Arsipnya bernama **`DesertOS-Live-Audit-TANGGAL-JAM-ID.tar.gz`**. Huruf besar/kecil penting. Ada berkas `.sha256` di sampingnya. `HASIL-AUDIT-DESERTOS.txt` selalu menunjuk arsip dari run terakhir yang selesai. Jika muncul traceback atau tidak ada pesan SELESAI, run belum selesai; kirim pesan error, jangan menganggap arsip lama sebagai hasil terbaru.

Upload arsip `.tar.gz` terbaru secara privat ke percakapan, bukan skrip `.py` dan bukan file petunjuk `.txt`. Jika terlalu besar, jalankan ulang tanpa `--include-assets`, karena aset umum juga sudah tersedia dari referensi sebelumnya.

Untuk melihat daftar isi tanpa menjalankan komponen:

```bash
tar -tzf "/lokasi/persis/DesertOS-Live-Audit-TANGGAL-JAM-ID.tar.gz" | head -60
```

Ganti lokasi contoh itu dengan path yang tercetak di terminal; jangan menyalin nama placeholder apa adanya.

## Cakupan bukti yang diambil

| Area | Bukti yang dikumpulkan |
|---|---|
| Identitas sistem | os-release, versi kernel/arsitektur, virtualisasi; tidak mengambil hostname atau daftar pengguna |
| Paket | Nama paket, versi, arsitektur melalui dpkg-query/rpm; tidak mengambil daftar repo berkredensial |
| Panel | Plugin `.so`, descriptor, konfigurasi default dan konfigurasi desktop pengguna aktif yang dipilih |
| Global menu | Plugin/appmenu resources, metadata dependensi, variabel ekspor menu terpilih, keberadaan pemilik D-Bus registrar (bukan isi menu aplikasi) |
| Weather | Plugin dan resource pendukung; tidak menghubungi layanan lokasi/cuaca |
| Accent | Helper tema, tema GTK, konfigurasi dan nilai XFConf saat ini; tidak mengubah wallpaper/warna |
| Control center/menu/calendar | Helper, plugin, descriptor, resource/source kandidat |
| Video wallpaper | Helper bernama desert*, video-wallpapers/xwinwrap/widget, autostart, proses terkait; hanya path/ukuran argumen video lokal, bukan seluruh command line atau salinan video |
| GPU/compositor | Renderer GLX/EGL/Vulkan jika utilitas tersedia, ID perangkat GPU, nama proses compositor, XRandR, setting XFWM/Picom |
| Login | Konfigurasi LightDM/greeter yang terbaca tanpa root, source/resource custom, session descriptor, status unit display-manager dan proses terkait |
| Tiling/workspace | Cortile, hot corners, dynamic workspaces, shortcut dan konfigurasi terkait |
| Source/lisensi | Kandidat source, build files, copyright/license dalam direktori komponen terkait; keberadaannya bukan jaminan lengkap/buildable |
| Aset | Inventaris tema/ikon/font/background; salinan aset statis tambahan jika `--include-assets` dan anggaran masih cukup |

Direktori custom utama seperti `/usr/share/desert*`, `/usr/lib/desert*`, `/opt/*desert*`, helper bernama `desert*`, dan metadata paket terkait ikut diperiksa. Skrip tidak mencari seluruh disk/home. Konfigurasi atau media custom di lokasi lain, berkas root-only, symlink target, binary packed/source yang memang tidak disertakan bisa tetap belum tersedia. Semua status skip/izin/batas dicatat di manifest; itu bukan PASS.

## Isi arsip

- `README.md`: panduan baca dan batas pemeriksaan.
- `SUMMARY.json`: status, peta fitur, kandidat source/lisensi dan keterbatasan.
- `file-manifest.json`: path, status, ukuran, hash asli dan hash sesudah penyensoran bila file disalin.
- `elf-static-analysis.json`: metadata `readelf`; tidak menggunakan `ldd`/chroot atau memuat plugin.
- `runtime/*.json`: keluaran probe dan status unavailable/error/timeout yang eksplisit.
- `files/`: komponen referensi, resource serta konfigurasi teks tersaring. Mode execute salinan file dihapus.
- `screenshots/current-desktop.png`: hanya dengan izin flag `--screenshot`.

## Keamanan dan batas uji

- Tidak memasang/menghapus paket, mengubah konfigurasi, mengaktifkan fitur, restart service, logout, menjalankan installer/helper yang dikumpulkan, atau melakukan upload otomatis.
- Tidak membaca browser, password manager, keyring, SSH key, profil jaringan, history shell/clipboard, atau dump environment seluruh proses.
- Berkas kunci/kredensial tertentu dikecualikan. Redaksi teks username/home/email/token/password adalah **best effort**, bukan jaminan bebas data pribadi. Nama aplikasi, path, config, binary berisi key tertanam, ikon/foto custom dan screenshot masih bisa sensitif. Periksa sebelum membagikan dan **jangan commit arsip ke repo publik**.
- Tidak butuh sudo. Akses yang ditolak dicatat; tidak meminta password atau melewati izin.
- Tidak mengeksekusi helper/binary custom untuk mencoba tombol. Diagnostic sistem seperti `glxinfo` dan `xfconf-query` hanya dipakai untuk membaca bukti sesi. Utilitas yang tidak tersedia dilaporkan, bukan dipasang otomatis.
- Pemeriksaan konfigurasi login ≠ uji login interaktif. Renderer yang dilaporkan adalah milik mesin/sesi DesertOS ini, bukan Fedora runner.
- Keberadaan plugin ≠ fungsi bekerja. Pengumpulan ini sendiri tidak membuktikan kesamaan 1:1 atau kompatibilitas ABI Fedora.

## Bagaimana bukti ini dipakai untuk Fedora di GitHub Actions?

1. Cross-check manifest, panel, helper, asset, source/lisensi dan kondisi aktif DesertOS dengan implementasi RAPort OS.
2. Build/test native Fedora 45, bukan menjalankan Ubuntu sebagai target. Gunakan Actions/Xvfb untuk panel, popup, menu, accent, wallpaper dan smoke test yang sesuai.
3. Login manager/boot/session/video yang memerlukan sistem penuh harus diuji dengan **VM Fedora di Actions**, bukan diklaim teruji hanya dari container/Xvfb. Workflow/hasil VM ini belum dibuat atau dijalankan oleh paket kolektor ini.
4. Runner GitHub-hosted standar tidak menyediakan GPU fisik mesin Anda. VM dapat menguji rendering GPU virtual/software; **tidak boleh dilabeli verifikasi hardware GPU nyata**. Output GLX/EGL/Vulkan dari DesertOS adalah referensi hardware, bukan bukti hasil Fedora hardware.
5. Fitur custom tanpa source/lisensi yang jelas memerlukan penelusuran upstream atau implementasi pengganti yang diberi label dengan jujur. Jangan memasukkan binary Ubuntu ke direktori sistem Fedora secara membabi buta.

Paket skrip ini belum dijalankan pada mesin DesertOS Anda atau pada sesi Fedora baru; hasil sesungguhnya ditentukan oleh arsip yang Anda kirim dan run Actions yang dilakukan kemudian.
