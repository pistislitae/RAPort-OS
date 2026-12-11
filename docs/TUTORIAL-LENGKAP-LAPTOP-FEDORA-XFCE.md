# Tutorial Lengkap Publik: Pemasangan & Upgrade Desktop RAPort OS 1.0.1 untuk Semua Laptop Fedora XFCE (X11)

Dokumen ini adalah panduan publik lengkap langkah demi langkah untuk memasang maupun meng-upgrade **Desktop RAPort OS 1.0.1 Lengkap** beserta aplikasi opsional berbasis **DNF5 native** pada **seluruh laptop Fedora 45+ XFCE (X11, `x86_64`)** menggunakan **RAPort OS GUI Installer `1.0.1`**.

> **Kebijakan Keamanan & Privasi:** Seluruh kode sumber pemasang dan dokumentasi tutorial ini bersifat **publik**. Kredensial pribadi (token GitHub, kunci enkripsi privat) tidak pernah disertakan di repositori maupun di paket installer.

---

## 1. Apa yang Baru dan Diperbaiki Tuntas pada RAPort OS `1.0.1`?

### Perbaikan 1.0.1: Upgrade dari v0.5.0 Tidak Lagi Gagal di `Running transaction`
- **Akar masalah 1.0.0:** paket `desert-original-evaluation` (v0.5.0) memasang `/usr/share/icons/DESERT-Dark/apps/scalable` sebagai **symlink** ke `../../DESERT/apps/scalable`, sedangkan RPM 1.0.0 mengirim jalur yang sama sebagai **direktori**. RPM tidak pernah mengizinkan perubahan tipe direktori <-> symlink saat upgrade, sehingga `dnf5 replay` berhenti dengan `file /usr/share/icons/DESERT-Dark/apps/scalable from install of raport-os-desktop-1.0.0-1.fc45.x86_64 conflicts with file from package desert-original-evaluation-5.5.10-1.fc45.x86_64`.
- **Perbaikan:** RPM `raport-os-desktop-1.0.1-1.fc45.x86_64.rpm` mempertahankan symlink asli (ikon tambahan ditempatkan di direktori target `DESERT/apps/scalable`), builder kini menolak setiap perubahan tipe direktori <-> non-direktori, CI Fedora 45 menguji jalur `dnf5 install --store` + `dnf5 replay` yang sama persis dengan installer GUI terhadap paket lama bersymlink, dan installer memeriksa konflik tipe ini **sebelum** meminta sandi PolicyKit.
- Transaksi 1.0.0 yang gagal tidak mengubah sistem (RPM membatalkan sebelum menyalin berkas), jadi cukup jalankan installer 1.0.1.

### A. Rebranding Penuh & Identitas Visual RAPort OS
- Nama paket basis diperbarui menjadi **`raport-os-desktop-1.0.1-1.fc45.x86_64.rpm`** dengan deklarasi `Obsoletes: desert-original-evaluation < 5.5.11`, sehingga laptop yang sebelumnya sudah memasang v0.5.0 akan **di-upgrade otomatis secara bersih dalam 1 klik** tanpa konflik paket.
- Logo menu kiri-atas kini menggunakan vektor tajam huruf **R** (`raport-logo`), ditemani tema GTK3 & XFWM4 **`RAPort-Dark`**, tema ikon **`RAPort-Dark`**, tema kursor **`RAPort-White`**, wallpaper **`RAPort-v1.jpg`**, dan katalog terjemahan Inggris + Bahasa Indonesia untuk seluruh aplikasi bawaan (**RAPort Settings**, **RAPort Software**, **RAPort Calculator**, **RAPort Calendar**).

### B. Perbaikan Total Seluruh Ikon (App Grid, Control Center, Top Bar & Dock)
- **Ikon App Grid Tampil Penuh & Tajam:** Memperbaiki generator identitas aplikasi agar selalu menulis nama ikon bertema (`Icon=<nama-ikon>` tanpa path absolut `/usr/share/...`) serta men-sanitasi berkas `.desktop` lama dari v0.5.0 secara otomatis sehingga seluruh aplikasi di App Grid muncul dengan ikon tajam.
- **Ikon Control Center & Tray Kontras Tinggi:** Menyediakan ikon vektor putih murni (`#ffffff`) untuk tombol **Control Center** di panel atas, ikon vektor 3x3 penuh warna untuk tombol **App Grid** di dock bawah, fallback `hicolor` + `Adwaita`, perbaikan 47 symlink ikon cuaca/kursor yang rusak, serta pembaruan cache ikon otomatis (`gtk-update-icon-cache`) dan sinkronisasi `xfsettingsd` + `gsettings`.

### C. Tata Letak 3-Panel Harmonis, Tombol `Super` App Grid, & Sudut Membulat
1. **Top Bar (`panel-1`, Atas):**
   - Kiri: Tombol Menu **R** (`desert-menu`), tombol kontrol jendela saat *maximize* (`wckbuttons`), dan **Global Menu** aplikasi aktif.
   - Kanan: Keyboard layout, baterai, tray Wi-Fi/Bluetooth proporsional, volume suara, indikator, tombol **Control Center**, dan **Tanggal & Jam 1 baris horizontal** tepat di sebelahnya (klik tanggal/jam untuk membuka popup Kalender interaktif).
2. **Bottom-Left Pill (`panel-2`, Kiri-Bawah):** Tombol **Overview** (`xfdashboard`) dan informasi **Cuaca** (`desert-weather`).
3. **Bottom-Center Unified Dock (`panel-3`, Tengah-Bawah):** Aplikasi tersemat & aktif (**Docklike**) menyatu harmonis dalam satu kapsul kaca membulat bersama garis pemisah halus dan tombol **App Grid Launcher** (`desert-app`). Panel ke-4 di kanan-bawah telah dihapus sepenuhnya agar layar bersih dan lapang.
4. **Tombol Keyboard `Super` / Windows (`raport-super-key`):** Daemon ringan berbasis XInput2 mendeteksi ketukan tunggal tombol `Super` untuk membuka/menutup **App Grid** secara instan tanpa mengganggu kombinasi pintasan `<Super>+tombol lain`.
5. **Sudut Membulat & Bayangan Kaca (`desert-picom`):** Memperbaiki izin `/usr/local/bin/desert.conf` dari `0600` menjadi `0644` sehingga kompositor `picom` merender sudut membulat (`corner-radius`) dan bayangan lembut pada panel, dock, menu, dan jendela secara mulus (dengan fallback otomatis ke kompositor `xfwm4` pada VM).

---

## 2. Prasyarat Sistem (Semua Laptop)

- **Distro:** Fedora Linux 45 atau lebih baru (`x86_64`) dengan desktop **XFCE**
- **Sesi Login:** Sesi grafis **XFCE X11** aktif
- **Ruang Kosong Disk:** Minimal `1.0 GiB` tersedia pada partisi `/`
- **Akun:** Jalankan sebagai pengguna desktop biasa (**TANPA `sudo`**).
- **Koneksi Internet:** Aktif (untuk mengunduh dependensi RPM resmi Fedora yang belum ada di laptop serta aplikasi opsional baru yang Anda centang).

---

## 3. Cara Mengekstrak, Memverifikasi, dan Menjalankan RAPort OS GUI Installer `1.0.1`

### Langkah 1 — Siapkan Paket Lengkap
Simpan berkas **`raport-os-gui-installer-1.0.1-fedora-xfce-lengkap.zip`** ke folder `~/Downloads` pada laptop Anda.

### Langkah 2 — Ekstrak & Verifikasi Keutuhan SHA-256
Buka **Terminal XFCE** sebagai user biasa (tanpa `sudo`), lalu jalankan:

```bash
cd ~/Downloads
rm -rf raport-os-gui-installer-1.0.1
unzip -q raport-os-gui-installer-1.0.1-fedora-xfce-lengkap.zip
cd raport-os-gui-installer-1.0.1
sha256sum -c SHA256SUMS
```

Pastikan seluruh baris menampilkan status **`OK`** (termasuk `base/raport-os-desktop-1.0.1-1.fc45.x86_64.rpm: OK`).

### Langkah 3 — Buka Jendela Pemasang GUI
Masih di folder `~/Downloads/raport-os-gui-installer-1.0.1`, jalankan sebagai user biasa:

```bash
bash scripts/jalankan-installer-gui.sh
```

---

## 4. Langkah Pemasangan / Upgrade di Dalam Jendela GUI

1. **Periksa Basis Wajib RAPort OS:**
   - Kotak centang **WAJIB — Desktop RAPort OS 1.0.1 Lengkap** aktif otomatis.
   - Kolom **Paket RPM Basis RAPort OS** otomatis terisi `base/raport-os-desktop-1.0.1-1.fc45.x86_64.rpm` (serta menampilkan `[Siap upgrade otomatis dari 0.5.0]` bila laptop sebelumnya memakai v0.5.0).
2. **Pilih Aplikasi Opsional (Sesuai Keinginan):**
   - Aplikasi yang sudah ada di laptop ditandai otomatis **`[sudah terpasang]`** sehingga tidak diunduh ulang.
3. **Klik Tombol `1. Periksa & buat rencana`:**
   - Tunggu hingga DNF5 selesai menyiapkan transaksi tersimpan dan menampilkan **`Rencana siap`**.
4. **Klik Tombol `2. Pasang pilihan + terapkan RAPort OS`:**
   - Klik **OK** pada konfirmasi, lalu masukkan kata sandi akun Anda pada dialog **PolicyKit** standar.
   - Tunggu hingga status menampilkan: **`SELESAI (selesai_desktop_RAPort_OS_dan_aplikasi_pilihan_terpasang)`**.
5. **Logout & Login Sekali (Disarankan):**
   - Tema `RAPort-Dark`, ikon vektor tajam, tata letak 3-Panel harmonis, sudut membulat `picom`, dan tombol keyboard **`Super`** langsung aktif seketika!
   - Lakukan **Logout** lalu **Login** kembali satu kali agar sesi Global Menu (`~/.config/xfce4/xinitrc`) aktif penuh untuk seluruh aplikasi yang dibuka.

---

## 5. Cara Memulihkan Tema & Panel XFCE Semula (Rollback Konfigurasi)

Sebelum mengubah pengaturan desktop apa pun, installer otomatis menyimpan cadangan penuh kondisi XFCE Anda di:

```text
~/.local/state/desert-gui-installer/<ID-RUN>/theme-backup.json
```

Untuk mengembalikan tata letak panel dan tema sebelumnya tanpa menghapus paket aplikasi yang sudah terpasang:
1. Jalankan `bash scripts/jalankan-installer-gui.sh`.
2. Klik tombol **`Pulihkan tema & panel`**, pilih **`theme-backup.json`** dari folder run yang diinginkan, lalu klik **OK**.
