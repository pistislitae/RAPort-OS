> **HISTORIS v0.1: jangan gunakan alur seluruh katalog ini untuk permintaan XFCE/DNF-only. Gunakan [GUI0.2](GUI-INSTALLER-XFCE-DNF.md). Tidak ada penghapusan otomatis paket lama.**

# Pemasang kandidat laptop + log lengkap — bukan release penuh

Target: **Fedora45 / Xfce / X11 / x86_64 / SELinux Enforcing**. Laporan preflight yang diberikan pengguna sudah cocok dengan target dasar (Python sistem3.15, glibc2.44, AMD Vega). Ini menghapus ketidakpastian versi/sesi target pengguna, **bukan** bukti fungsi GPU, boot/login atau SELinux aplikasi.

**Yang benar-benar dilakukan:** memeriksa provider paket aktual, memasang provider fitur pilihan memakai DNF Fedora / opsional Flatpak pengguna, memasang GUI add-on Power Tools per pengguna, mencatat hasil dan perubahan dependency. Tidak mengganti shell, panel, wallpaper, tema, Python sistem, PAM, LightDM atau konfigurasi SELinux. Keberadaan provider **tidak** berarti seluruh deskripsi fitur upstream sudah diimplementasikan. Integrasi cloud, context menu, overlay game, backup terjadwal dan sebagainya membutuhkan konfigurasi/pengujian terpisah.

**Yang belum disediakan dalam unduhan publik:** aset/helper asli DesertOS, RPM privat, pemasangan profil desktop asli secara otomatis, 33 fitur lengkap/setara Zorin/Winux Pro, boot/login/hardware acceptance atau jaminan produksi. Jika belum memakai desktop DesertOS, pemasang add-on ini **tidak mengubah Fedora Xfce Anda menjadi desktop DesertOS penuh**. Status tersebut tercatat di report, bukan disembunyikan.

## Unduh dan jalankan sebagai pengguna desktop, tanpa `sudo`

Backup data penting terlebih dahulu; file log bukan pengganti backup sistem. Pastikan internet, daya, dan ruang penyimpanan cukup. Paket kreatif/gaming dapat berukuran besar. Tinjau kode dari branch pengujian:

```sh
git clone --single-branch --branch testing/original-desert-unfinished https://github.com/pistislitae/RAPort-OS.git
cd RAPort-OS
python3 scripts/laptop_installer.py list
python3 scripts/laptop_installer.py plan --features all
bash scripts/pasang-kandidat.sh
```

Jika sudah punya checkout, gunakan direktori baru atau perbarui checkout hanya setelah menyimpan perubahan lokal Anda. Jangan menjalankan `scripts/install.py` lama sebagai jalan pintas; itu adaptor profil lain, bukan pemasang kandidat berlog ini.

`plan` melakukan query metadata jaringan dan menulis log lokal, tetapi tidak memasang paket/aplikasi atau mengubah desktop. DNF dapat memperbarui cache. `install` mengulang pemeriksaan aktual, menampilkan rencana, meminta Anda mengetik **PASANG KANDIDAT**, lalu meminta autentikasi **PolicyKit normal** saat perlu. Setiap DNF/Flatpak juga memperlihatkan ringkasan transaksi dan meminta persetujuan; tidak memakai `-y`. Baca paket, ukuran dan perubahan yang ditampilkan; batalkan jika tidak sesuai. Jangan menjalankan instalasi DNF/Flatpak lain bersamaan.

Untuk subset:

```sh
python3 scripts/laptop_installer.py install --features browsers,notes,downloader
```

Tanpa `--features`, subset default adalah browsers,archive,notes,downloader; skrip `pasang-kandidat.sh` secara eksplisit memilih **all**. Semua33 entri selalu muncul dalam laporan, termasuk yang tidak dipilih/diblokir/tidak tersedia. Dependensi GUI add-on `python3-gobject`/`gtk3` dicatat sebagai entri tambahan `addon-runtime`. `--skip-addon` melewatinya.

### Flatpak

Secara default Flatpak tidak dipasang dari katalog. `--flatpak` hanya mengizinkan aplikasi **per pengguna** dari remote bernama `flathub` yang **sudah ada** dengan URL resmi yang dikenali. Pemasang tidak menambahkan/mengubah remote dan tidak menganggap remote sistem sebagai remote pengguna. Bila belum ada, statusnya diblokir dengan alasan, bukan berpura-pura terpasang.

```sh
python3 scripts/laptop_installer.py install --features all --flatpak
```

Kepercayaan remote, kebijakan organisasi, arsitektur, akses sandbox dan fungsi setiap aplikasi tetap perlu diperiksa. Pasang/konfigurasikan remote hanya melalui prosedur resmi yang Anda tinjau secara terpisah; tidak ada `remote-add` tersembunyi.

### RPM asli privat — opsional, tidak dibundel

Jika Anda sudah memperoleh **secara sah dan privat** RPM kandidat5.5.10 yang terautentikasi, ada jalur eksplisit:

```sh
python3 scripts/laptop_installer.py install --features all --original-rpm /lokasi/absolut/desert-original-evaluation-5.5.10-1.fc45.x86_64.rpm
```

Pemasang menolak SHA256/identitas RPM lain; tidak mendownload/mendekripsi aset, menyertakan credential, atau menonaktifkan pemeriksaan signature DNF. RPM tersebut masih evaluasi, bukan rilis produksi. Jika DNF menolak dependency/signature, **berhenti dan periksa log**; jangan memakai `--nogpgcheck`, mengganti Python sistem atau memasang library Ubuntu. Opsi ini memasang RPM saja, **tidak otomatis menerapkan profil desktop, mengaktifkan autostart atau menguji reboot/login**. Tanpa berkas tersebut report mencatat `not_supplied_private_artifact`, bukan sukses desktop penuh. Tidak ada janji bahwa RPM privat tersedia sebagai unduhan publik.

## Lokasi dan isi log

Setiap eksekusi plan/install/rollback mencetak direktori unik:

```text
~/.local/state/desert-laptop-installer/<RUN-ID>/
```

File pointer `~/.local/state/desert-laptop-installer/latest.json` menunjukkan run terakhir. Plan/rollback juga membuat run baru; simpan ID **run install** untuk rollback.

| File | Isi |
|---|---|
| `report.txt` | Ringkasan per fitur/paket: sudah ada, tersedia, dipasang, gagal/dibatalkan, tidak tersedia, tidak dipilih, atau diblokir |
| `report.json` | Hasil terstruktur, provider yang ditemukan, versi sebelum/sesudah, command ID dan exit code, serta acceptance yang belum terbukti |
| `events.jsonl` | Jurnal append+fsync: waktu UTC, mulai/selesai perintah, argumen, hasil pemasangan/restore, error |
| `NNNN.command.json` | Argumen persis, waktu mulai/akhir, return code, timeout/error dan nama log stdout/stderr |
| `NNNN.stdout.log`, `NNNN.stderr.log` | Output penuh proses terpisah tanpa pemotongan oleh pemasang; juga ditampilkan saat transaksi |
| `preflight.json` | Fakta target yang benar-benar dibaca, bukan hasil target yang dipaksakan |
| `rpm-before.json`, `rpm-after.json` | Inventaris RPM lengkap lokal sebelum/sesudah, termasuk dependency, multilib dan versi kernel paralel |
| `rpm-delta.json`, `NNNN.rpm-delta.json` | Paket ditambah/dihapus/versi berubah untuk run dan transaksi terkait |
| `flatpak-before.json`, `flatpak-after.json`, `flatpak-delta.json` | Jika `--flatpak`: daftar seluruh kolom aplikasi/runtime/remote pengguna sebelum-sesudah dan perbedaan baris; output lengkap juga ada di command log |
| `local-backup.json`, `*.backup` | Manifest write-ahead dan backup byte/mode file add-on/launcher sebelum ditulis |

Log lokal tidak diunggah otomatis. Inventaris paket, lokasi home dan output repositori dapat sensitif; tinjau sebelum membagikan. Password autentikasi tidak diminta/direkam oleh pemasang—ditangani dialog autentikasi sistem. Kematian proses mendadak/power loss bisa menyisakan jurnal tanpa event selesai; itu **bukan sukses**. Output yang belum di-flush oleh proses eksternal tidak bisa dijamin tersimpan saat listrik padam.

Status `providers_installed` hanya berarti semua provider entri itu hadir dan perintah pemasangan yang dijalankan berhasil; **bukan** fungsi/keamanan/konfigurasi layanan sudah diterima. `already_installed` tidak memaksa upgrade versi yang sudah ada. `partial` berarti sebagian provider ada, lainnya belum. Exit code2 berarti run dibatalkan/gagal/tidak lengkap; memilih `all` akan tetap menghasilkan ketidaklengkapan selama ada entri yang memang diblokir/belum tersedia. Baca report, bukan hanya exit code.

## Yang sengaja tidak dipaksakan

- Penggantian shell/layout diblokir demi mempertahankan DesertOS.
- Domain/PAM/SSO, firewall, remote-access/server, storage/ZFS, system-management/virtualisasi dan Waydroid diblokir sampai integrasi administrasinya diuji. Memasang paket dapat menjalankan scriptlet upstream; tidak menjanjikan tidak ada efek sistem dari DNF.
- Nama paket katalog yang tidak tersedia dicatat persis, bukan diganti paket mirip tanpa review.
- Tidak ada pengaktifan repository/remote, bypass PolicyKit/signature, perubahan core loader atau pemasangan seluruh katalog secara root tanpa konfirmasi.

## Pemulihan

File add-on/launcher memiliki backup tepat byte/mode sebelum perubahan. Untuk memulihkannya:

```sh
python3 scripts/laptop_installer.py rollback-local --run RUN-ID-INSTALL
```

Gunakan ID yang benar, bukan teks contoh. Pemasang menolak symlink, manifest tidak valid, backup rusak dan file yang sudah diedit pengguna; tidak ada `--force` yang menimpa edit Anda. Backup/log tetap disimpan. Direktori kosong hasil pemasangan mungkin tetap ada.

**Rollback ini hanya file lokal add-on, bukan rollback seluruh sistem/paket.** RPM/Flatpak dan dependency sengaja tidak dihapus otomatis: paket bisa sudah dipakai aplikasi lain dan `dnf history undo` bisa memerlukan versi lama yang tidak lagi ada. Gunakan backup sistem Anda dan tinjau `rpm-delta.json` serta `dnf history list`/`dnf history info` sebelum memutuskan pemulihan paket. Jangan menjalankan penghapusan massal berdasarkan daftar log.

Jika terputus/timeout: jangan langsung mengulang. Pastikan transaksi DNF/Flatpak sebelumnya benar-benar selesai, periksa log dan status paket. Proses root mungkin masih berjalan setelah jendela ditutup; pemasang mencatat ketidakpastian, bukan mengklaim rollback. Menjalankan kembali setelah pemeriksaan akan melakukan deteksi ulang paket yang sudah terpasang; tidak memutar ulang perintah lama secara buta.

## Batas bukti pengujian

Unit test memakai simulasi khusus test untuk memeriksa kegagalan/rollback/otorisasi, bukan mengaku telah memasang ke laptop. Uji subprocess logger memakai proses sungguhan. Audit integrasi metadata Fedora memakai DNF/RPM sungguhan tanpa memasang aplikasi katalog. Autentikasi PolicyKit normal, transaksi instalasi kandidat pada laptop, GUI setelah login, reboot, GPU/suspend dan SELinux aplikasi **belum terbukti hanya dari unit test atau metadata**.
