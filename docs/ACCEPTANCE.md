# Acceptance / gerbang penerimaan

## Gerbang 1 — source checks (belum dijalankan)

- [ ] Python dapat dikompilasi; shell valid.
- [ ] Unit test import allowlist, traversal, symlink, dan generator XML lulus.
- [ ] Source repository tidak memuat credential/backup mentah.

## Gerbang 2 — runtime Fedora/Xvfb (belum dijalankan)

- [ ] Fetch kedua sumber cocok SHA256 lock; bukan HTML konfirmasi Drive.
- [ ] Tema/ikon wajib ditemukan setelah impor.
- [ ] DNF Fedora 45 berhasil; versi RPM dicatat.
- [ ] Per-user install → rollback → install selesai.
- [ ] Sentinel GTK CSS pulih dan direktori tema baru hilang saat rollback.
- [ ] XFWM, xfdesktop, panel dan settings daemon hidup.
- [ ] Empat panel efektif dan empat jendela panel terdeteksi.
- [ ] Thunar, App Finder dan Control Center membuka jendela nyata.
- [ ] Empat PNG per profil sesuai resolusi dan tidak blank.
- [ ] `result.json` tersedia dalam artifact job yang berhasil.
- [ ] Review visual manusia atas keterbacaan, overlap, skala, aset hilang dan penempatan panel.

## Gerbang 3 — kedekatan dengan DesertOS (belum selesai)

- [ ] Cocokkan versi backup dengan versi screenshot/ISO resmi.
- [ ] Audit ISO mengidentifikasi sumber/plugin dan lisensinya.
- [ ] Source plugin yang berizin di-rebuild terhadap library/ABI Fedora, bukan copy .so Ubuntu.
- [ ] Global menu diuji per toolkit dan aplikasi; fallback tetap tersedia.
- [ ] Dock dengan status aplikasi/pinning/indikator diuji jika plugin docklike dipakai.
- [ ] Weather/date/control center adaptasi diuji tanpa credential tertanam.
- [ ] Adaptive accent/video wallpaper/Cortile ditambahkan hanya jika diminta dan sumber sesuai.
- [ ] Tidak ada klaim identik sebelum perbandingan visual dan fungsi dilaksanakan.

## Gerbang 4 — Fedora Spin boot penuh/perangkat target (belum dijalankan)

- [ ] Fresh login dan logout XFCE X11 bekerja.
- [ ] Lock screen tetap aman dan berfungsi.
- [ ] SELinux enforcing tidak dilonggarkan.
- [ ] Picom dan compositor XFWM tidak berjalan bersamaan.
- [ ] GPU fisik, tearing, blur, suspend/resume, pemakaian RAM/CPU/GPU diperiksa.
- [ ] Multi-monitor, HiDPI, pergantian resolusi, layout keyboard dan panel tray diperiksa.
- [ ] Rollback akun yang sudah memiliki konfigurasi khusus diuji.

# Daftar perbedaan baseline

| Fitur upstream | Kandidat ini |
|---|---|
| Tema DESERT-Dark | Aset asli diimpor privat via allowlist |
| Empat panel | Dibangkitkan dari resolusi |
| Global menu/desert-menu | App Finder + launcher Files, bukan global menu |
| Docklike | Launcher built-in; paket optional terdeteksi tetapi belum dikonfigurasi |
| Desert weather | Tidak diimplementasikan; tidak menampilkan data cuaca palsu |
| Desert control center | GTK RAPort replacement dengan native command |
| Wallpaper asli/video | Fallback statis orisinal RAPort |
| Tema adaptif | Belum ada daemon adaptasi warna |
| Efek blur | Job GLX terpisah; belum ada hasil runtime |

Build automation bukan jaminan kesetaraan fitur. Semua kotak tetap kosong sampai ada bukti run nyata.
