# DESERT GUI Installer 0.5.0 — Universal Fedora XFCE / DNF5 Laptop Edition

Panduan ringkas komponen GUI Installer `0.5.0` (siap pakai untuk **semua** laptop Fedora 45+ XFCE X11). Untuk tutorial lengkap langkah demi langkah pada laptop nyata, baca **[`docs/TUTORIAL-LENGKAP-LAPTOP-FEDORA-XFCE.md`](TUTORIAL-LENGKAP-LAPTOP-FEDORA-XFCE.md)**.

## Cara Menjalankan (Sebagai Pengguna Desktop Biasa, Tanpa `sudo`)

```bash
sha256sum -c SHA256SUMS
bash scripts/jalankan-installer-gui.sh
```

## Ringkasan Arsitektur & Keamanan Universal (`0.5.0`)
1. **Basis DESERT Wajib & Lengkap:** Memasang dan memverifikasi `desert-original-evaluation` (`5.5.10-1.fc45.x86_64`), lalu menerapkan tema GTK `DESERT-Dark`, ikon `DESERT-Dark`, kursor `DESERT`, font `DESERT`, dekorasi XFWM4 kiri (`CHM|`) dengan kompositor hardware aktif, wallpaper `DESERT-v1.jpg` di seluruh monitor, identitas ikon XDG, dan tata letak **4-Panel Docklike DESERT** secara atomik sesuai resolusi logis layar (termasuk layar HiDPI).
2. **Staging Transaksi Tersimpan DNF5 yang Utuh di Semua Laptop:** Menyalin otomatis seluruh paket `@commandline` lokal ke `<stored>/packages/`, memverifikasi keberadaan dan keterbacaan setiap berkas `.rpm` di `transaction.json` sebelum mengaktifkan tombol pasang, serta menempatkan staging di `/var/tmp` berizin `0755`/`0644` agar `pkexec dnf5 replay` selalu berhasil di semua jenis partisi `/home`.
3. **Kompatibilitas Universal Laptop Fedora XFCE:** Bebas bug `umask` `packages.toml` (`dnf5#1908`), kompatibel dengan `rpm 6` Fedora 45 (`--setopt=localpkg_gpgcheck=0` & verifikasi `rpm -V` non-root untuk `desert.conf`), mendukung SELinux `Enforcing` maupun `Permissive`, deteksi repositori `/usr/share/dnf5/repos.d/`, serta pembersihan lingkungan Python pengguna (`PYTHONHOME`/`PYTHONPATH`).
4. **Cadangan & Pemulihan Penuh:** Setiap run menyimpan `theme-backup.json` di `~/.local/state/desert-gui-installer/<RUN-ID>/` yang dapat dipulihkan kapan saja melalui tombol **`Pulihkan tema & panel`**.
