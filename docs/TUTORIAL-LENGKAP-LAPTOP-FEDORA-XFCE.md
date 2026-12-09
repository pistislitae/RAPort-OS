# Tutorial Lengkap Publik: Pemasangan Desktop DESERT & Aplikasi Pilihan untuk Semua Laptop Fedora XFCE (X11)

Dokumen ini adalah panduan publik lengkap langkah demi langkah untuk memasang **Desktop DESERT Lengkap** beserta aplikasi opsional berbasis **DNF5 native** pada **seluruh laptop Fedora 45+ XFCE (X11, `x86_64`)** menggunakan **DESERT GUI Installer `0.5.0`**.

> **Kebijakan Keamanan & Privasi:** Seluruh kode sumber pemasang dan dokumentasi tutorial ini bersifat **publik**. Kredensial pribadi (token GitHub, kunci enkripsi privat) tidak pernah disertakan di repositori maupun di paket installer.

---

## 1. Mengapa Versi Sebelumnya Gagal dan Bagaimana v0.5.0 Menjamin Keberhasilan di Semua Laptop?

### A. Penyebab Error `packages.toml` pada v0.2.0 (`dnf5#1908`)
- `pkexec dnf5` yang mewarisi `umask 0077` menulis `/usr/lib/sysimage/libdnf5/packages.toml` dengan izin `0600` (`root:root`) sehingga `dnf5` pengguna biasa gagal membaca status paket.
- **Solusi Permanen:** Seluruh subproses kini berjalan dengan `umask 0022` standar, ditambah fitur **perbaikan otomatis satu klik** apabila `/usr/lib/sysimage/libdnf5` pernah terkunci izin `0600`.

### B. Penyebab Error Langkah 2 (`No such file or directory` saat `pkexec dnf5 replay`) pada v0.3.0
Saat menjalankan **`2. Pasang pilihan + terapkan DESERT`** di v0.3.0, `dnf5 replay` berhenti dengan pesan:

```text
Failed to access RPM ".../packages/desert-original-evaluation-5.5.10-1.fc45.x86_64.rpm": No such file or directory
```

- **Akar Masalah Upstream DNF5:** Perintah `dnf5 install --store=<dir> <file-lokal.rpm> ...` mengunduh seluruh paket repositori jarak jauh ke `<dir>/packages/` dan menulis entri `"repo_id": "@stored_transaction(@commandline)"` serta `"package_path": "./packages/desert-original-evaluation-5.5.10-1.fc45.x86_64.rpm"` di `transaction.json`, **tetapi tidak menyalin berkas `.rpm` lokal `@commandline` ke folder `<dir>/packages/`**.
- **Solusi Permanen & Universal di v0.5.0 (Untuk Semua Laptop):**
  1. **Staging Otomatis `@commandline` & Audit Penuh `package_path`:** Segera setelah `dnf5 install --store` selesai, engine menyalin setiap `.rpm` lokal yang direferensikan `transaction.json` ke `<stored>/packages/`, menormalkan izin baca (`0755`/`0644`), dan memverifikasi keberadaan fisik serta ukuran seluruh berkas `.rpm` sebelum mengizinkan tombol Langkah 2 aktif.
  2. **Penyelarasan Presisi Hash Tema (`desert-theme-required-hashes.json`) Pasca-Replay:** Pada v0.4.0, transaksi DNF5 (`11 paket`, `274.5 MiB`) telah berhasil terpasang penuh (`Complete!`), namun verifikasi pasca-replay membandingkan `gtk.css` dengan hash pra-paket lama. Di v0.5.0, keenam berkas jangkar tema & ikon diselaraskan 100% dengan payload RPM `desert-original-evaluation-5.5.10-1.fc45.x86_64.rpm`, sehingga baik laptop baru maupun laptop yang sudah memasang RPM pada percobaan sebelumnya langsung lulus verifikasi dan menerapkan penuh Desktop DESERT.
  2. **Staging di `/var/tmp` yang Bebas Kendala Partisi `/home`:** Direktori transaksi sementara dibuat di `/var/tmp/desert-gui-installer-<UID>/` milik pengguna sehingga `pkexec dnf5 replay` selalu dapat membacanya meskipun `/home` berada di partisi terenkripsi FUSE, `systemd-homed`, atau NFS, lalu dibersihkan otomatis setelah selesai agar tidak menghabiskan ruang SSD.
  3. **Kompatibilitas `rpm 6` Fedora 45 & Verifikasi Non-Root `desert.conf`:** Menambahkan `--setopt=localpkg_gpgcheck=0` untuk RPM kandidat yang telah diverifikasi SHA-256 penuh serta menangani verifikasi `rpm -V` pengguna biasa pada berkas `0600` `/usr/local/bin/desert.conf`.
  4. **Dukungan Semua Perangkat Keras & Konfigurasi Laptop Fedora 45+ XFCE X11:**
     - Mendukung semua GPU laptop (**AMD Radeon**, **Intel Arc/Iris/UHD**, **NVIDIA**, maupun mesin virtual).
     - Mendukung semua ukuran & skala layar (**1366x768**, **1600x900**, **1920x1080**, **1920x1200**, hingga **QHD/4K HiDPI** dengan `WindowScalingFactor`).
     - Mendukung sistem baru terinstal (*fresh install*) maupun sistem yang sudah banyak terpasang aplikasi, SELinux mode `Enforcing` maupun `Permissive`, serta lokasi repositori baru Fedora 45 di `/usr/share/dnf5/repos.d/`.
     - Penerapan **4-Panel Docklike DESERT** secara atomik tanpa *race condition* dengan `xfce4-session` dan adaptasi otomatis pin browser (Chromium & Firefox bila terpasang).

---

## 2. Prasyarat Sistem (Semua Laptop)

Pastikan laptop memenuhi kondisi berikut (diperiksa otomatis oleh installer):
- **Distro:** Fedora Linux 45 atau lebih baru (`x86_64`) dengan desktop **XFCE**
- **Sesi Login:** Sesi grafis **XFCE X11** aktif
- **Ruang Kosong Disk:** Minimal `1.0 GiB` tersedia pada partisi `/`
- **Akun:** Jalankan sebagai pengguna desktop biasa (**TANPA `sudo`**). Skrip peluncur otomatis menolak `sudo` dan membersihkan variabel `PYTHONPATH`/`conda` agar GTK3 sistem berjalan bersih.
- **Koneksi Internet:** Aktif (untuk mengunduh dependensi RPM resmi Fedora yang belum ada di laptop serta aplikasi opsional baru yang Anda centang).

---

## 3. Cara Mengunduh, Memverifikasi, dan Menjalankan GUI Installer `0.5.0`

### Langkah 1 — Siapkan Paket Lengkap
Simpan berkas **`desert-gui-installer-0.5.0-fedora-xfce-lengkap.zip`** ke folder `~/Downloads` pada laptop Anda.

### Langkah 2 — Ekstrak & Verifikasi Keutuhan SHA-256
Buka **Terminal XFCE** sebagai user biasa (tanpa `sudo`), lalu jalankan:

```bash
cd ~/Downloads
rm -rf desert-gui-installer-0.5.0
unzip -q desert-gui-installer-0.5.0-fedora-xfce-lengkap.zip
cd desert-gui-installer-0.5.0
sha256sum -c SHA256SUMS
```

Pastikan seluruh baris menampilkan status **`OK`** (termasuk `base/desert-original-evaluation-5.5.10-1.fc45.x86_64.rpm: OK`).

### Langkah 3 — Buka Jendela Pemasang GUI
Masih di folder `~/Downloads/desert-gui-installer-0.5.0`, jalankan sebagai user biasa:

```bash
bash scripts/jalankan-installer-gui.sh
```

---

## 4. Langkah Pemasangan di Dalam Jendela GUI

1. **Periksa Basis Wajib DESERT:**
   - Kotak centang **WAJIB — Desktop DESERT Lengkap** sudah aktif secara otomatis.
   - Kolom **Paket RPM Basis DESERT** sudah otomatis menunjuk ke `base/desert-original-evaluation-5.5.10-1.fc45.x86_64.rpm` (atau menampilkan `[Sudah terpasang di sistem]` jika sudah pernah dipasang).
2. **Pilih Aplikasi Opsional (Sesuai Keinginan):**
   - Di panel kiri, aplikasi yang sudah ada di laptop ditandai otomatis **`[sudah terpasang]`** sehingga tidak diunduh ulang.
   - Anda bebas membiarkan semua kosong (jika hanya ingin memasang Desktop DESERT), mencentang beberapa aplikasi tambahan, atau menekan tombol **`Pilih yg belum ada`**.
3. **Klik Tombol `1. Periksa & buat rencana`:**
   - Jika laptop pernah terkena kunci izin `0600` pada `/usr/lib/sysimage/libdnf5/packages.toml`, installer otomatis meminta autentikasi **PolicyKit** satu kali untuk memulihkan izin standar Fedora (`0755`/`0644`).
   - DNF5 mengunduh paket yang dibutuhkan ke direktori transaksi tersimpan, menyalin paket lokal `desert-original-evaluation` ke `packages/`, dan memverifikasi keutuhan seluruh berkas `.rpm`.
   - Tinjau daftar perubahan paket di panel kanan hingga muncul pesan **`Rencana siap`**.
4. **Klik Tombol `2. Pasang pilihan + terapkan DESERT`:**
   - Klik **OK** pada kotak konfirmasi di GUI.
   - Masukkan kata sandi akun Anda pada dialog **PolicyKit** standar ketika diminta oleh DNF5.
   - Tunggu hingga seluruh paket terpasang dan desktop DESERT diterapkan secara *live* sampai baris status menampilkan:
     **`SELESAI (selesai_desktop_DESERT_dan_aplikasi_pilihan_terpasang)`**.
5. **Logout & Login Sekali (Disarankan):**
   - Tema GTK3 `DESERT-Dark`, ikon, kursor, font, dekorasi jendela XFWM4 kiri (`CHM|`), wallpaper `DESERT-v1.jpg`, dan tata letak **4-Panel Docklike** langsung aktif saat itu juga.
   - Lakukan **Logout** dari XFCE lalu **Login** kembali satu kali agar pembungkus sesi Global Menu (`~/.config/xfce4/xinitrc` -> `unity-gtk-module` & `UBUNTU_MENUPROXY=1`) aktif penuh untuk seluruh aplikasi GTK3 yang dibuka.

---

## 5. Aplikasi & Komponen DESERT yang Dapat Langsung Digunakan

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

Sebelum mengubah pengaturan desktop apa pun, installer otomatis menyimpan cadangan penuh kondisi XFCE Anda di:

```text
~/.local/state/desert-gui-installer/<ID-RUN>/theme-backup.json
```

Jika suatu saat Anda ingin mengembalikan tata letak panel dan tema Fedora XFCE semula tanpa menghapus paket aplikasi yang sudah terpasang:
1. Jalankan kembali `bash scripts/jalankan-installer-gui.sh`.
2. Klik tombol **`Pulihkan tema & panel`**.
3. Pilih berkas **`theme-backup.json`** dari folder run di `~/.local/state/desert-gui-installer/<ID-RUN>/` lalu klik **OK**.
