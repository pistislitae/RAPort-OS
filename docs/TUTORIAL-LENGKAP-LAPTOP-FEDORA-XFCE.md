# Tutorial Lengkap Publik: Pemasangan Desktop DESERT & Aplikasi Pilihan di Laptop Fedora 45 XFCE (X11)

Dokumen ini adalah panduan publik lengkap langkah demi langkah untuk memasang **Desktop DESERT Lengkap** beserta aplikasi opsional berbasis **DNF5 native** pada laptop **Fedora 45 XFCE (X11, `x86_64`)** menggunakan **DESERT GUI Installer `0.3.0`**.

> **Kebijakan Keamanan & Privasi:** Seluruh kode sumber pemasang dan dokumentasi tutorial ini bersifat **publik**. Kredensial pribadi (token GitHub, kunci enkripsi privat) tidak pernah disertakan di repositori maupun di paket installer.

---

## 1. Mengapa GitHub Actions Berhasil, Sedangkan v0.2.0 Gagal di Laptop pada `packages.toml`?

Saat menjalankan versi `0.2.0` di laptop nyata, langkah **`1. Periksa & buat rencana`** berhenti dengan pesan:

```text
Loading system state TOML file /usr/lib/sysimage/libdnf5/packages.toml failed (see dnf5-system-state(7)):
toml::parse: error opening file "/usr/lib/sysimage/libdnf5/packages.toml"
```

### Akar Masalah Teknis
1. **Bug Upstream DNF5 pada `umask` Ketat (`dnf5#1908` / RHBZ `1154272`):**
   Pada skrip versi awal (`0.1.0` / `0.2.0`), proses Python memanggil `os.umask(0o077)` untuk mengamankan file log lokal, lalu memanggil `pkexec /usr/bin/dnf5 ...` sebagai `root`. Karena `dnf5` mewarisi `umask 0077`, `libdnf5` menulis ulang berkas status sistem `/usr/lib/sysimage/libdnf5/packages.toml` (dan berkas `.toml` lainnya) dengan izin `0600` (`-rw------- root:root`).
2. **Mengapa Tidak Terjadi di GitHub Actions?**
   Container `fedora:45` baru di GitHub Actions dibuat dengan `umask 0022` standar sehingga `/usr/lib/sysimage/libdnf5/packages.toml` memiliki izin `0644` (`-rw-r--r--`, dapat dibaca pengguna biasa). Akibatnya, perintah non-root `dnf5 install --store=...` berjalan mulus di container CI, tetapi langsung ditolak oleh kernel di laptop yang sebelumnya sudah pernah menjalankan `pkexec dnf5` di bawah `umask 0077`.

### Lima Perbaikan Permanen di DESERT GUI Installer `0.3.0`
1. **Penghapusan Total `os.umask(0o077)` & Pemaksaan `umask=0o022` pada Subproses:**
   Seluruh panggilan `dnf5` dan `pkexec` kini selalu dijalankan dengan `umask=0o022` sehingga `/usr/lib/sysimage/libdnf5/*.toml` tidak akan pernah terkunci lagi. Izin `0700`/`0600` hanya diberikan secara eksplisit pada file log lokal di `~/.local/state/`.
2. **Perbaikan Otomatis Izin `/usr/lib/sysimage/libdnf5`:**
   Saat tombol **`1. Periksa & buat rencana`** ditekan, installer otomatis mendeteksi apabila `/usr/lib/sysimage/libdnf5/packages.toml` masih terkunci izin `0600` dari run sebelumnya, lalu meminta autentikasi PolicyKit sekali untuk memulihkan izin baca standar Fedora (`0755` untuk direktori dan `0644` untuk berkas `.toml`). Ini sekaligus memulihkan perintah `dnf search` / `dnf repoquery` normal di terminal Anda.
3. **Pengecualian Sesi Desktop yang Presisi (Tidak Bentrok dengan Paket Laptop):**
   `--exclude` kini hanya memblokir sesi desktop pesaing penuh (`gnome-shell`, `gnome-session`, `plasma-desktop`, `plasma-workspace`, `kwin`, `gdm`, `sddm`, `cinnamon-session*`, `mate-session-manager*`, `cosmic-session*`), sehingga pustaka bersama yang memang sudah terpasang di laptop Anda (`mate-desktop-libs` untuk Atril, `gnome-icon-theme`, `kf6-*` untuk Kdenlive/KDE Connect) tetap aman dan tidak memicu konflik solver `@System`.
4. **Deteksi Otomatis Paket yang Sudah Terpasang & Codec `openh264` + Global Menu:**
   - Aplikasi opsional yang sudah terpasang di laptop Anda ditandai otomatis dengan **`[sudah terpasang]`** di jendela GUI dan tidak diunduh ulang.
   - Paket placeholder `noopenh264` otomatis diganti bersih dengan `openh264` resmi, ditambah `unity-gtk3-module` dari repositori resmi Fedora 45 untuk mendukung **DESERT Global Menu**.
   - Jika seluruh paket sudah terpasang (`Nothing to do`), installer tidak lagi gagal melainkan langsung siap menerapkan profil penuh desktop DESERT.
5. **Penerapan Penuh Desktop DESERT (Setara Hasil Uji GitHub Actions):**
   Bukan lagi sekadar mengganti 3 properti tema, versi `0.3.0` menerapkan seluruh komponen desktop DESERT secara langsung (*live*) dan persisten:
   - Tema GTK3 `DESERT-Dark`, Ikon `DESERT-Dark`, Kursur `DESERT`, Tema Suara `desert`, dan Font keluarga `DESERT` (`fc-cache` otomatis).
   - Dekorasi jendela XFWM4 `DESERT-Dark`, tombol kontrol kiri `CHM|` (`Close, Minimize, Maximize`), judul jendela rata tengah, *borderless maximize*, dan kompositor hardware XFWM4 aktif (mulus di GPU AMD Radeon Vega / Intel / lainnya).
   - Wallpaper resmi `/usr/share/backgrounds/DESERT-v1.jpg` otomatis di seluruh monitor & *workspace* (`xfdesktop --reload`).
   - Resolusi otomatis ikon aplikasi & pin **Docklike** (`desert-application-identity`).
   - Tata letak lengkap **4-Panel DESERT** (Panel Atas dengan *DESERT Menu*, *Window Buttons*, *Global Menu*, *Control Center*; Panel Bawah Kiri *Overview/Weather*; Panel Bawah Tengah **Docklike Dock**; Panel Bawah Kanan *DateTime/App*) yang skalanya otomatis mengikuti resolusi layar laptop Anda.

---

## 2. Prasyarat Sistem

Pastikan laptop Anda memenuhi kondisi berikut (diperiksa otomatis oleh installer):
- **Distro:** Fedora Linux 45 (Spin XFCE) `x86_64`
- **Sesi Login:** XFCE di atas **X11** (`echo $XDG_SESSION_TYPE` menghasilkan `x11`)
- **SELinux:** `Enforcing` (standar Fedora — **jangan** dimatikan)
- **Akun:** Jalankan sebagai pengguna desktop biasa (contoh: `rdani`), **JANGAN** menggunakan `sudo` saat membuka GUI installer.
- **Koneksi Internet:** Aktif (hanya untuk mengunduh dependensi RPM kecil dari repositori resmi Fedora 45 yang belum ada di laptop, seperti `mpv`, `openh264`, `openssl3-libs`, `libsoup`, `openjpeg2`, `unity-gtk3-module`, serta aplikasi opsional baru yang Anda centang).

---

## 3. Cara Mengunduh, Memverifikasi, dan Menjalankan GUI Installer `0.3.0`

### Langkah 1 — Siapkan Paket Lengkap
Unduh berkas **`desert-gui-installer-0.3.0-fedora45-xfce-lengkap.zip`** (tersedia di Google Drive Anda maupun di folder `PAKET-LAPTOP/` pada Workspace), lalu simpan ke folder `~/Downloads`.

### Langkah 2 — Ekstrak & Verifikasi Keutuhan SHA-256
Buka **Terminal XFCE** sebagai user biasa (tanpa `sudo`), lalu jalankan:

```bash
cd ~/Downloads
rm -rf desert-gui-installer-0.3.0
unzip -q desert-gui-installer-0.3.0-fedora45-xfce-lengkap.zip
cd desert-gui-installer-0.3.0
sha256sum -c SHA256SUMS
```

Pastikan semua baris menampilkan status **`OK`** (termasuk `base/desert-original-evaluation-5.5.10-1.fc45.x86_64.rpm: OK`).

### Langkah 3 — Buka Jendela Pemasang GUI
Masih di folder `~/Downloads/desert-gui-installer-0.3.0`, jalankan sebagai user biasa:

```bash
bash scripts/jalankan-installer-gui.sh
```

---

## 4. Langkah Pemasangan di Dalam Jendela GUI

1. **Periksa Basis Wajib DESERT:**
   - Kotak centang **WAJIB — Desktop DESERT Lengkap** sudah aktif dan terkunci.
   - Kolom **Paket RPM Basis DESERT** sudah otomatis menunjuk ke `base/desert-original-evaluation-5.5.10-1.fc45.x86_64.rpm`.
2. **Pilih Aplikasi Opsional (Sesuai Keinginan):**
   - Di panel kiri, aplikasi yang sudah ada di laptop Anda ditandai **`[sudah terpasang]`**.
   - Anda bebas membiarkan semua kosong (jika hanya ingin memasang Desktop DESERT), mencentang beberapa aplikasi tambahan, atau menekan tombol **`Pilih yg belum ada`** untuk memilih paket XFCE tambahan yang belum terpasang.
3. **Klik Tombol `1. Periksa & buat rencana`:**
   - **Khusus pertama kali setelah error v0.2.0:** Installer akan mendeteksi `/usr/lib/sysimage/libdnf5/packages.toml` yang terkunci izin `0600` dan memunculkan dialog sandi **PolicyKit** satu kali untuk memulihkan izin baca standar `0755`/`0644`. Masukkan kata sandi akun laptop Anda.
   - Selanjutnya DNF5 menghitung & menyimpan rencana transaksi secara aman ke folder lokal tanpa memasang apa pun terlebih dahulu.
   - Tinjau daftar paket pada panel log di sebelah kanan hingga muncul pesan **`Rencana siap`**.
4. **Klik Tombol `2. Pasang pilihan + terapkan DESERT`:**
   - Klik **OK** pada kotak konfirmasi sekali di GUI.
   - Masukkan kata sandi pada dialog **PolicyKit** standar ketika diminta oleh DNF5.
   - Tunggu hingga proses selesai dan baris status menampilkan:
     **`SELESAI (selesai_desktop_DESERT_dan_aplikasi_pilihan_terpasang)`**.
5. **Logout & Login Sekali (Disarankan):**
   - Tema GTK, ikon, font, dekorasi jendela, wallpaper DESERT, dan 4-panel Docklike akan langsung berubah saat itu juga.
   - Lakukan **Logout** dari XFCE lalu **Login** kembali satu kali agar pembungkus sesi Global Menu (`~/.config/xfce4/xinitrc` -> `unity-gtk-module` & `UBUNTU_MENUPROXY=1`) aktif penuh untuk seluruh aplikasi GTK3 yang Anda buka.

---

## 5. Aplikasi & Komponen DESERT yang Dapat Langsung Digunakan

Setelah pemasangan selesai, Anda dapat membuka fitur-fitur berikut melalui **DESERT Menu** (pojok kiri atas) maupun **Docklike Dock** (bawah tengah):

| Aplikasi / Komponen | Perintah / Lokasi | Fungsi Utama |
|---|---|---|
| **DESERT Settings** | Menu / Dock (`desert-settings`) | Pengaturan tampilan, panel, wallpaper, font, suara, hot corners |
| **DESERT Software** | Menu / Dock (`desert-software`) | Pusat aplikasi dengan backend native Fedora RPM/DNF |
| **Power Tools** | Menu (`desert-power-tools`) | Utilitas tambahan & manajemen fitur kompatibilitas |
| **DESERT Calculator** | Menu (`desert-calculator`) | Kalkulator bawaan DESERT |
| **DESERT Calendar** | Menu (`desert-calendar`) | Kalender desktop DESERT |
| **DESERT Timezone** | Menu (`desert-timezone`) | Pengaturan zona waktu & bahasa |
| **Skippy-XD** | `skippy-xd` | Ekspos / pratinjau seluruh jendela aktif |
| **Cortile** | `cortile` | Penataan ubin jendela otomatis (*auto-tiling* X11 opsional) |

---

## 6. Cara Memulihkan Tema & Panel XFCE Semula (Rollback Konfigurasi)

Sebelum mengubah pengaturan desktop apa pun, installer otomatis menyimpan cadangan penuh kondisi XFCE Anda (properti `xfconf`, wallpaper, `xfce4-panel.xml`, dan berkas `.rc`) ke:

```text
~/.local/state/desert-gui-installer/<ID-RUN>/theme-backup.json
```

Jika suatu saat Anda ingin mengembalikan tata letak panel dan tema Fedora XFCE semula tanpa menghapus paket aplikasi yang sudah terpasang:
1. Jalankan kembali `bash scripts/jalankan-installer-gui.sh`.
2. Klik tombol **`Pulihkan tema & panel`**.
3. Masuk ke folder run yang diinginkan di `~/.local/state/desert-gui-installer/<ID-RUN>/` lalu pilih berkas **`theme-backup.json`** dan klik **OK**.

---

## 7. Pemecahan Masalah Cepat (Troubleshooting)

- **Jika ingin memperbaiki izin `packages.toml` secara manual lewat terminal (opsional, karena v0.3.0 sudah otomatis melakukannya):**
  ```bash
  pkexec chmod 0755 /usr/lib/sysimage/libdnf5
  pkexec sh -c 'chmod 0644 /usr/lib/sysimage/libdnf5/*.toml'
  ```
- **Mengekspor Log untuk Pemeriksaan:**
  Klik tombol **`Ekspor log ZIP`** di jendela installer untuk menyimpan seluruh catatan perintah ke satu berkas `.zip` lokal (tidak pernah ada pengiriman data otomatis ke internet).
