# Original Ubuntu-built DesertOS plugins on Fedora 45: compatibility path

The user's instruction is to investigate making the ORIGINAL desktop components work on Fedora 45 Spin XFCE/X11, not to stop because the files were built on Ubuntu and not to silently substitute RAPort/upstream alternatives.

There are distinct technical outcomes:

1. **Native source rebuild**: matching corresponding source is compiled against Fedora headers/libraries.
2. **Original binary compatibility**: the unchanged original ELF loads and functions with Fedora libraries. This is possible for compatible Linux ABIs but must be tested; it is not a native-source rebuild.
3. **A compatibility patch/shim**: a narrowly identified dependency/path/API difference is adapted and tested. No replacing system glibc/GTK with Ubuntu copies.
4. **Missing/incompatible component**: unresolved blockers stay explicit. Decompiled/reconstructed source is not automatically the original source, and extraction alone proves no functional parity.

## Isolated original-plugin pilot

Manual workflow: **Original Desert plugins on native Fedora45 - isolated binary pilot**.

- Same locked official ISO as the full desktop extraction; checksum never relaxed.
- Reuses the complete selected desktop extraction, then stages the six original panel `.so` files and original panel metadata, byte-for-byte.
- Native runtime: Fedora 45 XFCE, GTK3, glibc, libwnck, libsoup and JSON-GLib. No Ubuntu runtime libraries copied.
- Original modules run only inside disposable containers with no network, uid 1000, read-only root, all capabilities dropped, no-new-privileges, bounded memory/CPU/PIDs and 45-second per-plugin limits.
- No host desktop/X11, host D-Bus, Docker socket, personal audit, GitHub token, decryption key or greeter authentication is supplied to original code.
- Load checks: original hash retained, loader diagnostics, real xfce4-panel/wrapper process mappings and screenshots. These are NOT complete behavior checks.
- Original plugin screenshots, paths and diagnostic text are encrypted before artifact publication. Only a typed aggregate load matrix is public.
- Uses the same concurrency group as the original-desktop extraction, so the large ISO jobs run sequentially rather than in parallel.
- No ISO compose, no production RPM, no default login-manager change, no billing increase.

A successful mapping establishes that a specific original plugin can load on Fedora's native libraries. It does not certify every button, network function, helper program, stored setting, full layout, video login, GPU or 100% desktop parity. Those are subsequent acceptance tests, not assumptions.

Source availability and rights to redistribute the original components remain separate from whether local evaluation can load the binary. Unknown-license payloads are not committed to the public repository or distributed as plaintext artifacts.
