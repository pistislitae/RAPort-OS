# DesertOS → Fedora Xfce: port pengujian dan add-on

> **Belum release produksi atau 100% setara.** Desktop, tema, panel, ikon dan aplikasi asli DesertOS tetap dasar. Tidak ada rename OS, promosi installer final, atau perubahan otomatis pada laptop. Tambahan Power Tools tidak mengganti shell/layout DesertOS.

## Tidak menemukan `laptop_preflight.py`?

Halaman awal GitHub membuka **main**, sedangkan pengembangan ada di **[testing/original-desert-unfinished](https://github.com/pistislitae/RAPort-OS/tree/testing/original-desert-unfinished)**. Main/runtime release tetap dibekukan. Pilih branch tersebut; jangan mengikuti link unduhan branch yang berbeda.

- **[Buka skrip preflight](https://github.com/pistislitae/RAPort-OS/blob/testing/original-desert-unfinished/scripts/laptop_preflight.py)**
- **[Unduh skrip mentah](https://raw.githubusercontent.com/pistislitae/RAPort-OS/testing/original-desert-unfinished/scripts/laptop_preflight.py)** — simpan sebagai `laptop_preflight.py`, periksa isinya.
- **[Petunjuk pengujian laptop](docs/LAPTOP-INSTALLATION-GATES.md)**

Jalankan **di laptop Fedora Xfce**, sebagai pengguna biasa, di dalam sesi desktop:

```sh
python3 laptop_preflight.py
```

Tidak perlu sudo. Hanya baca, tanpa jaringan, instalasi atau perubahan konfigurasi. Tidak mengambil username/hostname/serial/MAC/IP/UUID. Tinjau JSON sebelum membagikan. Halaman unduhan Fedora tidak membuktikan versi, arsitektur atau sesi yang sedang terpasang.

## Tutorial Publik Lengkap & GUI Installer 0.5.0 (Semua Laptop Fedora XFCE + DNF5)

- **[TUTORIAL LENGKAP PEMASANGAN DI SEMUA LAPTOP FEDORA XFCE (X11)](docs/TUTORIAL-LENGKAP-LAPTOP-FEDORA-XFCE.md)** — panduan publik langkah demi langkah mulai dari verifikasi SHA-256, staging lengkap paket `@commandline` ke transaksi tersimpan DNF5, verifikasi hash tema presisi pasca-replay, perbaikan otomatis error `packages.toml` (`dnf5#1908` / `umask 0022`), kompatibilitas `rpm 6` & layar HiDPI untuk semua laptop, pemasangan Desktop DESERT Lengkap (Tema, Ikon, Kursur, Font, Wallpaper, XFWM4 & 4-Panel Docklike), pemilihan aplikasi opsional DNF5, hingga cara pemulihan (*rollback*) tema & panel.
- **[Ringkasan Arsitektur GUI Installer 0.5.0](docs/GUI-INSTALLER-XFCE-DNF.md)**

```sh
git clone --single-branch --branch testing/original-desert-unfinished https://github.com/pistislitae/RAPort-OS.git
cd RAPort-OS
bash scripts/jalankan-installer-gui.sh
```

Jalankan tanpa `sudo` sebagai pengguna desktop biasa. Checkbox basis DESERT terkunci wajib; aplikasi tambahan bersifat opsional (otomatis menandai paket yang `[sudah terpasang]`). GUI memakai GTK3 native, XFCE tetap sesi desktop, dan DNF5 satu-satunya backend pemasangan dengan `umask=0o022` bersih serta perbaikan otomatis izin `/usr/lib/sysimage/libdnf5` bila sebelumnya terkunci.

Tinjau rencana dependency dalam GUI lalu konfirmasi sekali; DNF replay memakai satu persetujuan transaksi sistem (`--assumeyes`) sesudah persetujuan GUI dan autentikasi PolicyKit normal. Penyimpanan/unduhan rencana juga dikonfirmasi otomatis, tetapi tidak memasang paket. Tidak ada mengetik `y` per paket. Perubahan inventaris/hashes membatalkan rencana lama.

Log lengkap lokal: `~/.local/state/desert-gui-installer/<RUN-ID>/`, mencakup stdout/stderr langsung dan tersimpan, waktu/argumen/exitcode, status pilihan/provider, inventaris/delta RPM dan backup pengaturan tema. Ada tombol **Ekspor log ZIP** dan **Pulihkan tema**. Pemulihan tema bukan rollback paket/sistem; tidak ada upload log otomatis atau penghapusan paket lama massal.

**Sumber asli wajib, tidak ada pengganti palsu.** Checkout/ZIP publik tidak menyertakan aset/RPM DesertOS asli. Tanpa basis asli yang sudah terverifikasi atau RPM privat kandidat yang tepat, pemasang berhenti sebelum memasang aplikasi. Paket privat khusus penerima dapat menyertakan RPM evaluasi, tetapi tidak dipromosikan menjadi rilis publik/produksi. Penerapan GTK/ikon/xfwm melalui xfconf bukan bukti seluruh panel/wallpaper/perilaku asli, boot/hardware, atau seluruh fitur Winux/Zorin Pro telah selesai.

## Mencoba add-on tanpa memasang port desktop penuh

Ambil branch yang benar (bukan installer dari repo referensi), lalu periksa kode:

```sh
git clone --single-branch --branch testing/original-desert-unfinished https://github.com/pistislitae/RAPort-OS.git
cd RAPort-OS
python3 scripts/laptop_preflight.py
python3 src/powertools_addon/powertools.py --state
python3 src/powertools_addon/powertools.py
```

GUI terakhir hanya tambahan dan memakai GTK3/tema yang sudah aktif. Memerlukan `gi`/GTK3 native yang sudah terpasang; bila import gagal, berhenti dan kirim pesan error, jangan menjalankan installer root sebagai jalan pintas. Ini **bukan** preview boot/installer penuh dan tidak menjamin semua fitur katalog. Jangan menjalankan `--apply` identitas ikon sebelum meninjau plan dan menyediakan rollback.

## Ikon Launcher ↔ dock/taskbar ↔ aplikasi terbuka

`application_identity.py` memakai metadata aplikasi XDG yang sama, bukan daftar ikon yang dipilih manual:

1. Hormati desktop entry pengguna dan masking `Hidden=true`.
2. Ikon custom yang valid dan cocok dengan identitas aplikasi didahulukan, mengikuti `Inherits=` tema aktif (termasuk parent asli), bukan hanya folder tema aktif.
3. Bila tidak ada custom yang cocok, gunakan `Icon=` bawaan aplikasi dan tema native yang dapat ditemukan.
4. Canonical desktop ID, `StartupWMClass`, Exec executable dan WM_CLASS aktual dipakai untuk mencocokkan identitas. Match ambigu tidak dipaksa ke aplikasi pertama.
5. Tidak menciptakan ikon generic/default pengganti jika identitas/ikon belum terselesaikan. Laporkan unresolved untuk diperbaiki.
6. Override hanya per pengguna; Exec, desktop actions dan metadata aplikasi dipertahankan. Rollback memulihkan byte/mode; edit pengguna dilindungi.

Preview tidak mengubah konfigurasi:

```sh
python3 scripts/application_identity.py
```

**Eksperimental dan opt-in**, sesudah meninjau preview/backup. Lakukan saat panel berhenti/logout agar pin tidak ditimpa xfconfd/plugin:

```sh
python3 scripts/application_identity.py --apply
# Pemulihan, tanpa menghapus edit pengguna secara diam-diam:
python3 scripts/application_identity.py --rollback
```

Tidak ada tabel manual app→ikon, tidak mengganti binary dock asli. Seluruh aplikasi/Qt/Electron/Flatpak, pixel equality dock, hotplug dan persistensi login **belum** boleh dinyatakan lulus dari tes metadata saja. Mode `--apply` bukan installer OS.

## Power Tools: tambahan, bukan mengganti DesertOS

Sumber permintaan: [rayfc786/RAPort-OS-2](https://github.com/rayfc786/RAPort-OS-2), dipin pada `845a1cfe11ecfc067e7fc322e57ab3f6e2baa14b`. Katalog GPL-3.0 berisi **33 entri**, bukan bukti 33 fitur sudah berfungsi. Driver add-on independen; lisensi dan atribusi ada di [NOTICE](src/powertools_addon/NOTICE.md).

- GUI memakai tema GTK aktif DesertOS; tidak memasang tema/wallpaper/Start/taskbar dari repo lain.
- Bisa membuka aplikasi yang benar-benar terpasang melalui desktop entry uniknya, termasuk ikon aplikasi tersebut.
- Status binary tersedia dipisahkan dari functional acceptance.
- Rencana/kueri DNF dan Flatpak dipisahkan; nama katalog belum dianggap provider Fedora yang terverifikasi.
- Penggantian shell dan 12 layout dari repo sumber diblokir agar tidak mengganti DesertOS.
- Tidak ada hidden installer, `curl|sh`, autogrant PolicyKit, aktivasi remote/repo, domain join, perubahan PAM, firewall, ZFS atau service diam-diam.

```sh
python3 src/powertools_addon/powertools.py --state
python3 src/powertools_addon/powertools.py --plan wine
# Kueri tanpa instalasi/perubahan konfigurasi; DNF dapat memperbarui cache metadata. Butuh koneksi/repo/remote yang memang sudah dipercaya:
python3 src/powertools_addon/powertools.py --query wine
# GUI add-on memerlukan Python GI/GTK3 native Fedora:
python3 src/powertools_addon/powertools.py
```

Katalog mencakup produktivitas, Wine/Bottles, gaming, kreatif, backup, konektivitas ponsel, cloud dan enterprise. Itu **bukan** klaim sudah menyalin/mengimplementasikan seluruh Zorin OS Pro atau Winux Pro. Tidak menyalin proprietary paid assets; fitur harus diuji per fungsi dan legalitas/distribusinya.

## Bukti aktual dan pengujian

**[48093640913 PASS](https://github.com/pistislitae/RAPort-OS/actions/runs/48093640913)**, source `af6f46b68c0e9eb195d059027c6dc8b1153f6db0`, kandidat5.5.10: 68 anggota bukti privat diautentikasi, tiga frame aktual diperiksa/RGB diverifikasi. Software/Settings asli cocok dengan desktop entry dan ikon aplikasi custom dari parent tema `DESERT`; enam gate identitas/add-on wajib lulus. Tujuh pin asli ter-resolve dari metadata; ini **bukan** bukti pixel/grouping dock atau semua aplikasi. GUI Power Tools dan preservasi DesertOS lulus, **bukan 33 fitur berfungsi**. Run sebelumnya48091003447 gagal dua gate ikon dan tetap dicatat sebagai gagal. [Rincian hasil](docs/application-identity-additive-tools-actual-result.json).

**[Audit APT/DNF48096144968](https://github.com/pistislitae/RAPort-OS/actions/runs/48096144968)** melakukan pencarian aktual66 nama non-Flatpak pada masing-masing distro: **56 ditemukan tepat di repo Fedora45 aktif;10 tidak ditemukan**. Ubuntu26.04 menyimpan policy aktual, bukan dianggap pemetaan ekuivalen. Tidak menginstal aplikasi katalog/menambah repo; Flatpak, fungsi, transaksi UI, keamanan dan legalitas belum lulus. Nama tidak ditemukan bukan bukti tidak tersedia di seluruh repo dunia. [Hasil dan daftar nama yang belum ditemukan](docs/Power-Tools-package-audit-actual-result.json).

Regresi runtime signedRPM/OLE, versioned dependency, aksi Software/Settings/theme dan install/verify/rollback/reinstall tetap lulus pada run48093640913. Import plugin bukan decoder semua format; RPM historis bertanda tangan bukan otomatis current-repository/security acceptance.
- [Status terbaru](docs/STATUS.md)
- [Bukti launcher RPM](docs/packaged-default-launchers-actual-result.json)
- [Ledger fungsi dan blocker](docs/feature-acceptance-ledger.json)
- [Kontrak pengujian laptop/rilis](docs/LAPTOP-INSTALLATION-GATES.md)
- [Histori README](docs/HISTORICAL-README.md)

```sh
python3 -m unittest discover -s tests
python3 scripts/check_repository.py
```

Bukti tangkapan asli dan RPM evaluasi disimpan privat/terenkripsi. Cache Actions hanya dependency/kode publik, bukan aset asli, credential atau RPM privat. Galeri lokal `HASIL-TERBARU/index.html` mengikuti bukti Actions terautentikasi; bukan mockup pengganti UI.

## Mengapa installer penuh belum dilepas?

Belum ada bukti semua blocker selesai: JPEG8 resmi/current-repository dan keamanan, transaksi UI/PolicyKit, otomatisasi tema/location/scheduler, seluruh baseline/perilaku asli, boot/login/suspend/GPU/perangkat fisik/SELinux. Container/Xvfb, load library dan daftar paket bukan bukti semua itu.

Target awal diuji secara eksplisit Fedora45/Xfce/X11/x86_64. Tidak menjanjikan semua laptop/arsitektur/rilis/session langsung cocok. Dukungan diperluas lewat matriks distro/arsitektur/session/GPU/multimonitor dan boot/login/perangkat fisik, bukan menghapus gate.

Tidak ada instalasi laptop yang dijalankan oleh perubahan repo ini. Jangan memasang RPM evaluasi sebagai installer final. Jalan aman: preflight → staging/backup → VM normal + SELinux enforcing → uji perangkat dengan persetujuan pengguna → rollback → penerimaan per perilaku → baru release.

## Lisensi

Kode port utama MIT; pemasang kandidat `scripts/laptop_installer.py` dan integrasi katalog terkait GPL-3.0-or-later. **Komponen `src/powertools_addon` GPL-3.0-or-later / katalog upstream GPL-3.0**, lihat LICENSE/NOTICE di direktori itu. Aset/helper DesertOS asli tidak dianggap MIT atau otomatis boleh didistribusikan; tetap privat sampai haknya jelas.
