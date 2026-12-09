# RAPort OS GUI Installer 1.0.0 — Universal Fedora 45+ XFCE / DNF5 Laptop Edition

Panduan ringkas komponen **RAPort OS GUI Installer `1.0.0`** (siap pakai untuk **semua** laptop Fedora 45+ XFCE X11, baik instalasi baru maupun upgrade langsung dari v0.5.0). Untuk tutorial lengkap langkah demi langkah pada laptop nyata, baca **[`docs/TUTORIAL-LENGKAP-LAPTOP-FEDORA-XFCE.md`](TUTORIAL-LENGKAP-LAPTOP-FEDORA-XFCE.md)**.

## Cara Menjalankan (Sebagai Pengguna Desktop Biasa, Tanpa `sudo`)

```bash
sha256sum -c SHA256SUMS
bash scripts/jalankan-installer-gui.sh
```

## Ringkasan Arsitektur & Penyempurnaan Desktop (`1.0.0`)
1. **Basis Desktop RAPort OS 1.0.0 Lengkap (`raport-os-desktop-1.0.0-1.fc45.x86_64.rpm`):** Meng-upgrade otomatis paket lama `desert-original-evaluation` v0.5.0 via DNF5 `Obsoletes`, menerapkan tema GTK3/XFWM4 `RAPort-Dark`, ikon vektor tajam `RAPort-Dark` dengan fallback `Adwaita` + `hicolor`, kursor `RAPort-White`, logo menu vektor huruf **R** (`raport-logo`), wallpaper `RAPort-v1.jpg`, serta lokalisasi Inggris & Bahasa Indonesia.
2. **Perbaikan Menyeluruh Ikon App Grid, Control Center, dan Tray:** Membangun cache ikon otomatis saat instalasi RPM (`gtk-update-icon-cache`), memperbaiki 47 symlink ikon rusak, menggunakan nama ikon bertema (`Icon=<stem>`) pada berkas `.desktop` pengguna agar `libdesertapp.so` merender seluruh ikon aplikasi secara tajam, serta menyediakan ikon vektor `#ffffff` kontras tinggi untuk Control Center dan Top Bar.
3. **Tata Letak 3-Panel Harmonis + Tombol `Super` + Sudut Membulat (`picom`):**
   - **Top Bar (`panel-1`):** Menu logo **R** di kiri, Window Controls, Global Menu, Tray sistem proporsional, serta **Control Center** dan **Tanggal & Jam 1 baris** berdampingan di kanan atas (klik membuka popup Kalender).
   - **Bottom-Left Pill (`panel-2`):** Overview (`xfdashboard`) + Cuaca (`desert-weather`).
   - **Bottom-Center Unified Dock (`panel-3`):** Dock aplikasi (`docklike`) menyatu harmonis bersama pemisah halus dan tombol **App Grid Launcher** (`desert-app`), tanpa panel kanan-bawah yang menumpuk.
   - **Tombol Keyboard `Super` (`raport-super-key`):** Menekan tombol `Super` tunggal langsung membuka/menutup App Grid tanpa memblokir pintasan `<Super>+tombol lain`.
   - **Kompositor Sudut Membulat (`desert.conf` `0644` + `desert-picom`):** Panel, dock, menu, dan jendela tampil membulat halus dengan bayangan kaca elegan serta fallback otomatis ke kompositor `xfwm4` bila GLX tidak tersedia.
4. **Cadangan & Pemulihan Penuh:** Setiap run menyimpan `theme-backup.json` di `~/.local/state/desert-gui-installer/<RUN-ID>/` yang dapat dipulihkan kapan saja melalui tombol **`Pulihkan tema & panel`**.
