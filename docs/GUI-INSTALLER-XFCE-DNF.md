# DESERT GUI Installer 0.3.0 — Fedora 45 XFCE / DNF5

Panduan ringkas komponen GUI Installer `0.3.0`. Untuk tutorial lengkap langkah demi langkah pada laptop nyata, baca **[`docs/TUTORIAL-LENGKAP-LAPTOP-FEDORA-XFCE.md`](TUTORIAL-LENGKAP-LAPTOP-FEDORA-XFCE.md)**.

## Cara Menjalankan (Sebagai Pengguna Desktop Biasa, Tanpa `sudo`)

```bash
sha256sum -c SHA256SUMS
bash scripts/jalankan-installer-gui.sh
```

## Ringkasan Arsitektur & Keamanan
1. **Basis DESERT Wajib & Lengkap:** Memasang dan memverifikasi `desert-original-evaluation` (`5.5.10-1.fc45.x86_64`), lalu menerapkan tema GTK `DESERT-Dark`, ikon `DESERT-Dark`, kursor `DESERT`, font `DESERT`, dekorasi XFWM4 kiri (`CHM|`) dengan kompositor hardware aktif, wallpaper `DESERT-v1.jpg`, identitas ikon XDG, dan tata letak **4-Panel Docklike DESERT** sesuai resolusi layar.
2. **Aplikasi Opsional DNF5 Native:** Pengguna bebas memilih aplikasi tambahan kompatibel XFCE dalam satu transaksi tersimpan (`dnf5 install --store=...` -> `pkexec dnf5 replay ...`) tanpa pengulangan konfirmasi `-y` per paket dan tanpa menghapus paket lama pengguna.
3. **Bebas Bug `umask` `packages.toml` (`dnf5#1908`):** Seluruh subproses berjalan dengan `umask=0o022`, disertai pemulihan otomatis izin baca `/usr/lib/sysimage/libdnf5` (`0755`/`0644`) apabila terkunci oleh run lama.
4. **Cadangan & Pemulihan Penuh:** Setiap run menyimpan `theme-backup.json` di `~/.local/state/desert-gui-installer/<RUN-ID>/` yang dapat dipulihkan melalui tombol **`Pulihkan tema & panel`**.
