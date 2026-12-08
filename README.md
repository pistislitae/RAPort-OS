## Penyesuaian native Fedora — backend APT sedang dipindahkan ke RPM/DNF

Arahan pengguna dipertegas: library/dependency Ubuntu diekstrak/diinventarisasi untuk dianalisis, lalu dicari provider/ABI/API native Fedora atau dibangun dari source di Fedora bila perlu. **Bukan memasukkan runtime Ubuntu.** Binary/UI DesertOS asli dipertahankan; perintah dan backend khusus distro boleh disesuaikan menjadi native Fedora. Nama paket APT tidak diasumsikan satu-ke-satu sama dengan DNF: fungsi, SONAME/ABI, Python/GI API, path, versi, transaksi dan hak akses harus diuji.

Percobaan5.5.6 sekarang menambahkan adapter API legacy originalSoftware yang membaca **database RPM dan metadata DNF sungguhan**, memakai pembandingan versi librpm, native AppStream/Flatpak, dan meneruskan callback install/remove/update ke helper **DNF5 nyata** dengan autentikasi PolicyKit normal. Modul API bernama `apt` hanya karena import tetap pada binary asli; implementasinya milik port ini, dibatasi ke proses Software, bukan python-apt/libapt Ubuntu. Tidak ada katalog/keberhasilan transaksi palsu, perubahan loader global, autogrant PolicyKit, atau UIpengganti. Operasi DEB/dpkg/repo yang belum ada mapping valid ditolak eksplisit, bukan dinyatakan selesai.

Pengujian berikut wajib: install→update→remove RPMfixture sungguhan melalui DNF pada containerFedora sekali pakai, cocoknya stateRPM native dengan APIfrontend, dan pencarianMousepad lewat UIasli+actualOCR/tangkapan. Fixture transaksi membuktikan backend, bukan end-to-end tombolUI/PolicyKit; seluruh katalog/repos/DEB/Pacstall/AppImage dan aksi installUI tetap terbuka.99unittests lokal dan safety122sourcefileslulus; runtime eksperimen **belum diketahui**. Semua tetapbranchtesting; main/releasefrozen.

Trace47983109689 sudah diautentikasi: **helpertema asli ternyata melakukan native xfconf/gsettings lalu keluar0**, sedangkan `where-am-i` tidak ditemukan. Jadi liveness lama bukan model aksi yang tepat; runlama tetapgagal, tidak diubahgreen. Ada bukti syscall nativewrites, tetapi gate aksi baru perlu menguji counterfactualstate/perubahanaktual/restorasi, bukan exit0semata. Nativeephem sudah nyata lulus. Lokasi/otomatis/LightDM belum lulus.

## Native ephem berhasil; eksekusi theme-daemon masih ditolak

Run47982022350 **FAILURE**, kode507a54687ed294614f1b1b90a5da8779381dcca8. Build ephem4.2.1 dari source hashlocked di Fedora SUKSES; nativeCPython3.14extension terbangun, solarfixture noon+1.5383rad/midnight−1.5374rad lulus. RPM transaksi/hash/rollback tetap lulus. **Originaltheme-daemon kemudian keluar0 tanpa log**, sehingga gate runtime/liveness tetap GAGAL; exit0 tidak diubah menjadi pass. Dua aksithemeUI47980471851 dipertahankan, tidak diulang; Softwareapt tetap gagal dan tidak direrun tanpa backendfix.

Pemeriksaan statik binary asli menunjukkan `where-am-i`, ephem.Observer/Sun serta native xfconf/gsettings dan percobaan write LightDM. Tidak ada bukti originalprogram benar-benar daemon panjang; mungkin oneshot atau earlyexit saat lokasi tidak tersedia. Diagnostik berikut menambahkan Python-import log dan tracing syscall terhadap originalELF tanpa mengubah gate/konfigurasi/privilege atau memasok koordinat palsu. Belum hasil runtime baru, bukan bukti temaotomatis/login. Tidak ada promosi main/release.

## Hasil terverifikasi terbaru: GLX dalam RPM dan selector tema

- **47979683266 SUCCESS**, kode`fb26530d5055538315e9d750b39fadd489af6320`: RPM evaluasi5.5.3 install/hash/erase/reinstall dan profil23file apply/rollback lulus,2file native preexisting dipertahankan. Library nativeGLX dan original compositor ELF diverifikasi; actualHome→Panel dari launcherRPM lulus TANPA tester menyisipkan preload. Evidence terautentikasi, kedua fullframe ditinjau manual; bukan sekadar sourcechecks. Empat jalur aktual piksel lulus. Tidak membuktikan physicalGPU/seluruh efek/performance/fullparity.
- RPM terenkripsi terbaru60338691bytes, sealedSHA/decryptedplainSHA terverifikasi; plainRPM tidak ditulis ke workspace. Tetap **private evaluation**, bukan releaseproduksi. SalinanRPM lama diganti setelah autentikasi.
- **47980471851 FAILURE keseluruhan**, kode`22d9962c17ba12de5e3b704e11badd29a4ca9826`: **dua aksi GTKtheme lulus** lewat originalSettingsUI dan native xfconf, DESERT-Dark→DESERT→DESERT-Dark; screenshot terang ditinjau manual. **Software asli gagal** karena importapt/apt.debfile; **theme daemon gagal** karena ModuleNotFoundError:ephem. Evidence terenkripsi diautentikasi; bukan blanket incompatibility atau UIpengganti.
- Berikutnya branchtesting5.5.5: build **ephem4.2.1 dari source hashlocked di Fedora**, cek astronomi sungguhan siang/malamfixture dan native extension. Rerun hanya runtime theme daemon yang gagal, dua GTKselectorpasses dipertahankan lewat receiptSHA+identitas16helperasli. Liveness daemon BELUM membuktikan switchinglokasi/siang-malamotomatis/accent/login. SoftwarebackendAPT→nativeFedora masih perlu adaptasi; tidak direrun tanpa perbaikan backend, tidak ada modulaptstub/libraryUbuntu/konversidebpalsu.88tests lokal/safety110sourcefileslulus, bukan bukti runtime ephem/daemon.

Main tetap frozen43dc29ae6a8656e744b919567ec6922cac498ff6. Tidak ada promosi/release sampai semua acceptance pengguna terpenuhi. Bagian lama di bawah adalah histori; ikuti status terbaru ini.

## Pengujian lanjutan — belum hasil runtime

Integrasi GLX RPM5.5.3 run47979683266 (`fb26530d5055538315e9d750b39fadd489af6320`) sedang berjalan, hasil belum diketahui. Dua percobaan packaging47978917739/47979013460 dibatalkan saat inspeksi menemukan COPY modul/receipt belum lengkap dan asumsi compositor termasuk helper-manifest; keduanya sudah diperbaiki dengan regression tests. Bukan kegagalan komponen asli dan tidak pernah diterima sebagai runtimepass. Daftar16helper historis dipertahankan persis; compositor diverifikasi melalui hash/receipt terpisah.

Kode percobaan berikut5.5.4 memperluas dependency launcher native Fedora yang sama ke binary ASLI Software dan theme daemon, dengan pemeriksaan hash dan ukuran simbol `_PyRuntime` sesuai ABI hasil build. UI/backend tidak ditulis ulang. Scope `native-extra-apps-only` menuntut native Python/proses asli+OCR title Software dan perubahan/restorasi native GTK setting melalui UI asli. Belum diuji; Software katalog/search/install/remove dan accent/seluruh tema TIDAK diterima hanya karena window bisa terbuka.85unit tests/safety108sourcefiles lulus lokal, bukan bukti runtime.

## GLX: bukti perubahan frame asli lulus; integrasi RPM sedang diuji

Run [47972103659](https://github.com/pistislitae/RAPort-OS/actions/runs/47972103659) **SUCCESS**, kode `36e2eaf579dec5b103c8ad06faa19cdcb6d580df`. Evidence terenkripsi sudah diverifikasi SHA dan diautentikasi/dekripsi. Tangkapan penuh Home dan Panel ditinjau manual: konten terbaca dan benar-benar berubah, blur tetap tampak. Keempat jalur root/overlay/native XGetImage/framebuffer lulus OCR kedua heading + perubahan piksel. Rata-rata selisih kanal ROI sekitar12.47/13.24/16.45. Ini membuktikan perbaikan frame beku dalam Xvfb/llvmpipe, BUKAN seluruh animasi/GPU/perangkat fisik/efek atau paritas lengkap. Home masih menampilkan identitas DESERT5.5 bawaan aplikasi, bukan bukti boot Fedora.

Penyebab yang ditangani: original picom v12.5 modern GLX menggunakan impor pixmap yang stale pada llvmpipe. Glue native Fedora melakukan release/rebind impor yang sama, tanpa mengganti compositor/aplikasi/konfigurasi/efek asli atau merangkai gambar. Hash ELF asli dan library native dicatat dalam receipt. Percobaan lulus belum otomatis mengubah RPM sebelumnya.

Perubahan berikut khusus branch `testing/original-desert-unfinished`: RPM evaluasi5.5.3 dengan launcher picom per-proses, default opt-in glue hanya efektif di llvmpipe, renderer lain passthrough, bisa nonaktifkan `DESERT_GLX_SOFTWARE_REBIND=0`. Tidak ada `/etc/ld.so.preload`, perubahan library inti, layanan atau greeter otomatis. Native library/source/ELF original harus cocok dengan receipt trial yang lulus; paket dibangun dengan dependency SONAME native. Pengujian berikut wajib transaksi install/verify/erase/reinstall dan frame asli melalui launcher RPM TANPA preload disisipkan tester.79unit tests dan safety106files lulus; itu bukan bukti runtime RPM baru.

**Main tetap43dc29ae6a8656e744b919567ec6922cac498ff6**, tidak dipromosikan sebelum semua kriteria pengguna lulus. Fitur di luar scope masih belum selesai: backend Software, tema/accent, aksi media lengkap, weather online, login/video, autostart/hardware dan bukti paritas efek lengkap. Cortile/corners/video/baseline yang sudah lulus dipertahankan sesuai scope, tidak rerun khusus.



# Original DesertOS desktop → Fedora45 XFCE/X11

An **in-progress port of the original DesertOS desktop layer onto an existing Fedora45 Spin XFCE/X11 installation**. Not a new ISO, a look-alike theme, or replacement RAPort applications presented as DesertOS originals. Full appearance/functionality parity has **not** been achieved.

## Current method

- Verify the locked official ISO SHA256 before extraction on disposable GitHub Actions runners.
- Stage original panel plugins, application/helper ELFs, configuration and assets. Original runtime ELF bytes stay unchanged; hashes are verified again after RPM installation.
- Resolve Fedora-native library providers. Do not bundle Ubuntu runtime libraries or replace Fedora system Python/libraries.
- Build upstream CPython3.14.4, PyGObject/pycairo and Pillow from source on Fedora for the original compiled Settings application. A per-process compatibility launcher selects that isolated native dependency prefix; it is **not** a replacement Settings UI or a rebuild of unavailable custom application source.
- Test actual original UI and actions in a networkless, unprivileged Fedora45/X11/Xvfb container. The GitHub runner may have an Ubuntu host kernel; the tested userland is Fedora. This is not a booted physical Fedora Spin/GPU/login test.
- Keep uncleared original assets, screenshots and evaluation RPM encrypted for the authorized recipient. Do not publicly redistribute original data without resolving rights.

## Latest verified functional milestone

[Run47852738688](https://github.com/pistislitae/RAPort-OS/actions/runs/47852738688), original code `268eec025ca001cd4e722b44538cd0929814cfeb`: **44 of45 mandatory scoped checks pass on BOTH XRender and XFWM; none missing. Only `original_settings_page_video_wallpapers` fails.** This is not a percentage of desktop parity.

Newly proven: all nine safe original Settings pages; real panel-height xfconf changes28→29→28 through original Settings; top-left original system menu; top-right original skippy overview; native dynamic workspace growth/shrink2→3→2 with an anchored two-window fixture. Earlier proven original global menu, calendar, calculator, virtual volume, launcher, six simultaneous plugins and numeric wallpaper-video progress remain accepted within their recorded scopes.

**Failed-only repair accepted:** [Run47959209996](https://github.com/pistislitae/RAPort-OS/actions/runs/47959209996), code `6f54fb8636baba5ce63690bce1aa584541e04d4a`, passes the formerly failed Video Wallpapers page on BOTH XRender and XFWM. Exact original movie SHA/size match; native GStreamer decode exits0; original page is visible and original process stays alive. Fixes: missing original6,141,570-byte movie, Fedora OpenH264 plugin, and native H.264 parser for MP4 AVC→byte-stream negotiation. No replacement/transcode of original video or Settings UI.

The45-check contract is now covered by **10 current checks and35 explicitly retained-not-retested passes per mode**, sourced to the preceding report and unchanged original helper hashes. This is NOT45fresh reruns or full desktop parity. The newly accepted page check is not proof of every Add/Apply/Stop/Plymouth/media-library action.76local unit tests and repository safety101sourcefiles pass on subsequent diagnostic code. Native codec dependencies are explicit in the RPM. Latest authenticated downloaded evaluation RPM:60,315,565encrypted bytes, with sealed SHA and decrypted plain SHA both verified.

**Original Cortile accepted in bounded scope:** [47965291855](https://github.com/pistislitae/RAPort-OS/actions/runs/47965291855) passes actual two-native-window tiling, left/right layout geometry changes and exact geometry restoration, plus original process liveness. Two bottom-left corner passes from47963587831 are explicitly retained, not rerun. Four current + two retained checks with nine required setup checks, not45fresh or all Cortile actions. Original bottom-left daemon launches native Xfdashboard; no full overview/theme parity asserted.

**Previous GLX failures:**47962691017/47964599022/47966646086 were rejected; native import-refresh bridge47972103659 now passes the narrow actual-frame gate; see latest evidence scope above.

The external L4ki/Blur-Glassy Plasma theme and GTK palette adaptation were removed at user direction: no matching component was identified in the reviewed39,780-file original inventory, live inventory or1,639-file reference archive. See [inspection receipt](docs/excluded-external-theme.json). This is not a new DesertOS requirement.

Native JPEG8 passed211upstream CTests; original skippy ELF is unchanged with process-scoped native dependencies. RPM transaction/install/hash/erase/reinstall and23-file profile apply/rollback passed;2identical preexisting native/shared files are preserved. No Ubuntu runtime libraries or JPEG6→8 symlink.

Run47841276276's earlier false green is NOT accepted as runtime proof. The independent required-check/completion contract, sealer recomputation and workflow gate reject missing checks/crashes. GLX black captures remain rejected. Original Settings Home's DESERT/5.5 fallback is not Fedora container identity.

## Still incomplete

- Full Settings actions/media selection/apply/Stop/Plymouth and complete original media inventory, all dock/menu/corner actions, tiling, all original autostarts, weather and adaptive accent.
- Original Software Center depends on `apt.debfile`/python-apt/apt-get; it is **not** a functional native Fedora package manager port. No Ubuntu Python-apt runtime or replacement UI is being passed off as a solution.
- Automatic theme daemon uses ephem/location tooling and touches the original greeter theme; its behavior has not been accepted.
- Original GLX dual-Kawase blur, rounding/animations, physical GPU/devices, video login/PAM/SELinux and full boot validation.
- Custom original application sources and complete redistribution rights remain unresolved. Unchanged binary compatibility is distinct from a native custom-source rebuild.

## Build/test and safety

Main workflow: **Repair original Desert features and test private Fedora RPM** (`desert-feature-repair.yml`), manual dispatch only. It verifies/extracts/builds, tests original integrated UI in bounded rendering modes, seals evidence/RPM, and refuses an all-scoped pass if required tested behavior still fails. Native-only Docker build cache contains no ISO/original assets/credentials. Evaluation RPMs are private, unsigned and **not production-ready**. No automatic PAM/LightDM/system service enablement.

```sh
python3 -m unittest discover -s tests -v
python3 scripts/check_repository.py
```

For an authorized isolated evaluation, the packaged `desert-original-profile` adapter applies/rolls back only explicitly allowed original user configuration paths from a logged-out TTY. It refuses unsafe symlinks, unapproved destinations and silent overwrite of user edits. Do not treat container transaction tests as daily-driver installation approval.

See [exact-port requirements](docs/EXACT-DESKTOP-PORT.md), [original binary review](docs/ORIGINAL-BINARY-COMPATIBILITY.md) and the workflow source for boundaries. Earlier add-on/visual/compose workflows and documentation remain historical tooling; they do **not** fulfill the original-port acceptance criteria and are not instructions to build another ISO.

Credentials/private Drive identifiers must never enter source, public variables, workflow inputs, logs, URLs or artifacts. Do not run secret-bearing workflows on untrusted PR code. No service-quota, unlimited-free-use or billing guarantee is implied.
