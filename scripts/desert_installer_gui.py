#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Native GTK3 GUI Installer (1.0.1) for RAPort OS on Fedora XFCE / DNF5 laptops:
Mandatory full RAPort OS 3-panel desktop setup + optional user-selectable DNF5 apps.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import threading
import zipfile


def query_installed_names():
    try:
        r = subprocess.run(
            ['/usr/bin/rpm', '-qa', '--qf', '%{NAME}\n'],
            capture_output=True, text=True, timeout=15,
        )
        if r.returncode == 0:
            return set(r.stdout.splitlines())
    except Exception:
        pass
    return set()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--smoke', action='store_true', help='CI visual test only: no installation')
    parser.add_argument('--capture', type=Path, help='Screenshot during CI smoke only')
    args = parser.parse_args()
    if args.capture and not args.smoke:
        parser.error('--capture only with --smoke')

    import gi
    gi.require_version('Gtk', '3.0')
    gi.require_version('Gdk', '3.0')
    from gi.repository import Gtk, Gdk, GLib
    from desert_installer_engine import (
        Engine, APPS, VERSION, BASE_RPM_PACKAGE, LEGACY_BASE_RPM_PACKAGE,
    )

    GLib.set_prgname('raport-os-installer')
    errors = []
    ready = {'busy': False, 'plan': False}
    installed_names = set() if args.smoke else query_installed_names()

    window = Gtk.Window(title=f'RAPort OS Installer {VERSION} — Fedora 45+ XFCE / DNF5')
    window.set_default_size(1160, 800)
    root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    root.set_border_width(18)
    window.add(root)

    title = Gtk.Label(xalign=0)
    title.set_markup(f'<span size="xx-large" weight="bold">RAPort OS Installer {VERSION}</span>  •  Fedora 45+ XFCE / DNF5')
    root.pack_start(title, False, False, 0)

    warning = Gtk.Label(
        label=(
            'Desktop RAPort OS 1.0.1 (Tema RAPort-Dark, Ikon Vektor Tajam, Kompositor Sudut Membulat, Tombol Super App Grid,\n'
            'serta 3-Panel Harmonis: Top Bar Control Center+Tanggal/Jam & Dock Tengah Menyatu) diterapkan secara WAJIB.\n'
            'Aplikasi tambahan di bawah bersifat OPSIONAL (bebas dipilih) dalam satu transaksi DNF5 tanpa menghapus paket lama Anda.'
        ),
        xalign=0,
    )
    warning.set_line_wrap(True)
    root.pack_start(warning, False, False, 0)

    base = Gtk.CheckButton(
        label='WAJIB — Desktop RAPort OS 1.0.1 Lengkap: Tema RAPort-Dark, Ikon Vektor, Tombol Super & Tata Letak 3-Panel Harmonis'
    )
    base.set_active(True)
    base.set_sensitive(False)
    root.pack_start(base, False, False, 0)

    file_row = Gtk.Box(spacing=10)
    file_row.pack_start(Gtk.Label(label='Paket RPM Basis RAPort OS (otomatis terisi dari folder base/):'), False, False, 0)
    chooser = Gtk.FileChooserButton(title='Pilih raport-os-desktop-1.0.1-1.fc45.x86_64.rpm', action=Gtk.FileChooserAction.OPEN)
    filt = Gtk.FileFilter()
    filt.set_name('RPM (*.rpm)')
    filt.add_pattern('*.rpm')
    chooser.add_filter(filt)
    bundled_base = Path(__file__).resolve().parents[1] / 'base/raport-os-desktop-1.0.1-1.fc45.x86_64.rpm'
    if bundled_base.is_file():
        chooser.set_filename(str(bundled_base))
    file_row.pack_start(chooser, True, True, 0)
    if BASE_RPM_PACKAGE in installed_names:
        file_row.pack_start(Gtk.Label(label='[Sudah terpasang di sistem]'), False, False, 0)
    elif LEGACY_BASE_RPM_PACKAGE in installed_names:
        file_row.pack_start(Gtk.Label(label='[Siap upgrade otomatis dari 0.5.0]'), False, False, 0)
    root.pack_start(file_row, False, False, 0)

    paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
    root.pack_start(paned, True, True, 0)

    left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    left_hdr = Gtk.Box(spacing=8)
    left_hdr.pack_start(Gtk.Label(label='Aplikasi Opsional Native DNF5 (centang sesuai kebutuhan):', xalign=0), True, True, 0)
    select_missing_btn = Gtk.Button(label='Pilih yg belum ada')
    clear_btn = Gtk.Button(label='Kosongkan')
    left_hdr.pack_end(clear_btn, False, False, 0)
    left_hdr.pack_end(select_missing_btn, False, False, 0)
    left.pack_start(left_hdr, False, False, 0)

    scroll = Gtk.ScrolledWindow()
    listing = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    listing.set_border_width(8)
    scroll.add(listing)
    left.pack_start(scroll, True, True, 0)
    paned.pack1(left, resize=True, shrink=False)

    checks = {}
    app_all_installed = {}
    for ident, name, packages, category in APPS:
        all_present = bool(installed_names) and all(p in installed_names for p in packages)
        app_all_installed[ident] = all_present
        suffix = '  [sudah terpasang]' if all_present else ''
        button = Gtk.CheckButton(label=f'{category} — {name}{suffix}')
        button.set_tooltip_text('Paket DNF5: ' + ', '.join(packages))
        listing.pack_start(button, False, False, 0)
        checks[ident] = button

    right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    right.pack_start(Gtk.Label(label='Rencana Transaksi & Log Langsung (tersimpan otomatis ke disk):', xalign=0), False, False, 0)
    text_scroll = Gtk.ScrolledWindow()
    text = Gtk.TextView(editable=False, cursor_visible=False, monospace=True)
    text.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
    text_scroll.add(text)
    right.pack_start(text_scroll, True, True, 0)
    paned.pack2(right, resize=True, shrink=False)
    paned.set_position(480)

    status = Gtk.Label(
        label='Langkah 1: Pilih aplikasi opsional (jika perlu), lalu klik "1. Periksa & buat rencana".',
        xalign=0,
    )
    status.set_line_wrap(True)
    root.pack_start(status, False, False, 0)

    row = Gtk.Box(spacing=10)
    spinner = Gtk.Spinner()
    plan_button = Gtk.Button(label='1. Periksa & buat rencana')
    install_button = Gtk.Button(label='2. Pasang pilihan + terapkan RAPort OS')
    install_button.set_sensitive(False)
    export_button = Gtk.Button(label='Ekspor log ZIP')
    restore_button = Gtk.Button(label='Pulihkan tema & panel')
    row.pack_start(plan_button, False, False, 0)
    row.pack_start(install_button, False, False, 0)
    row.pack_start(export_button, False, False, 0)
    row.pack_start(restore_button, False, False, 0)
    row.pack_end(spinner, False, False, 0)
    root.pack_start(row, False, False, 0)

    footer = Gtk.Label(xalign=0, selectable=True)
    footer.set_line_wrap(True)
    root.pack_start(footer, False, False, 0)

    def append(message):
        def show():
            buffer = text.get_buffer()
            buffer.insert(buffer.get_end_iter(), str(message) + ('\n' if not str(message).endswith('\n') else ''))
            text.scroll_to_iter(buffer.get_end_iter(), 0, False, 0, 0)
            return False
        GLib.idle_add(show)

    try:
        engine = Engine(notify=append)
        footer.set_text(
            'Direktori log & cadangan lokal: ' + str(engine.journal.directory) +
            '\nCatatan: Setelah pemasangan selesai, Desktop RAPort OS, sudut membulat & tombol Super aktif langsung; disarankan Logout & Login sekali untuk Global Menu penuh.'
        )
    except Exception as error:
        dialog = Gtk.MessageDialog(
            transient_for=window, modal=True, message_type=Gtk.MessageType.ERROR,
            buttons=Gtk.ButtonsType.CLOSE, text=str(error),
        )
        dialog.run()
        dialog.destroy()
        return 2

    def invalidate(*unused):
        ready['plan'] = False
        engine.prepared = None
        install_button.set_sensitive(False)

    for button in checks.values():
        button.connect('toggled', invalidate)
    chooser.connect('file-set', invalidate)

    def on_select_missing(_btn):
        for ident, btn in checks.items():
            if ident == 'steam':
                continue
            btn.set_active(not app_all_installed.get(ident, False))

    def on_clear(_btn):
        for btn in checks.values():
            btn.set_active(False)

    select_missing_btn.connect('clicked', on_select_missing)
    clear_btn.connect('clicked', on_clear)

    def busy(value):
        ready['busy'] = value
        plan_button.set_sensitive(not value and not args.smoke)
        select_missing_btn.set_sensitive(not value and not args.smoke)
        clear_btn.set_sensitive(not value and not args.smoke)
        chooser.set_sensitive(not value and not args.smoke)
        for button in checks.values():
            button.set_sensitive(not value and not args.smoke)
        install_button.set_sensitive(not value and ready['plan'] and not args.smoke)
        if value:
            spinner.start()
        else:
            spinner.stop()

    def work(operation, done):
        busy(True)

        def execute():
            try:
                result = operation()
                error = None
            except Exception as failure:
                try:
                    engine.fail(failure)
                except Exception as log_error:
                    append('LOG WRITE FAILED: ' + str(log_error))
                result, error = None, str(failure)
                errors.append(error)

            def finish():
                ready['plan'] = engine.prepared is not None
                busy(False)
                if error:
                    status.set_text('Gagal / diblokir: ' + error + ' — periksa detail log di kanan.')
                else:
                    done(result)
                return False
            GLib.idle_add(finish)

        threading.Thread(target=execute, daemon=False).start()

    def plan(unused):
        selected = [i for i, button in checks.items() if button.get_active()]
        rpm = chooser.get_filename()

        def done(result):
            tx_rows = result['resolved_transaction']
            if tx_rows:
                append(f'\n=== RINGKASAN TRANSAKASAN DNF5 ({len(tx_rows)} paket) ===')
                append(json.dumps(tx_rows, indent=2))
                status.set_text(
                    f'Rencana siap ({len(tx_rows)} perubahan paket). Tinjau daftar di log, lalu klik "2. Pasang pilihan + terapkan RAPort OS".'
                )
            else:
                append('\n=== RINGKASAN RENCANA: Semua paket sudah terpasang; siap menerapkan profil penuh desktop RAPort OS ===')
                status.set_text('Rencana siap (tanpa unduhan paket tambahan). Klik "2. Pasang pilihan + terapkan RAPort OS".')

        work(lambda: engine.prepare(selected, rpm), done)

    def install(unused):
        dialog = Gtk.MessageDialog(
            transient_for=window, modal=True, message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text='Pasang paket yang direncanakan dan terapkan Desktop RAPort OS 1.0.1 sekarang?',
        )
        dialog.format_secondary_text(
            'Satu konfirmasi ini mengizinkan eksekusi satu transaksi DNF5 yang baru saja Anda tinjau (melalui dialog sandi PolicyKit standar) '
            'serta penerapan penuh Tema RAPort-Dark, Ikon Vektor, Kursur, Font, Wallpaper, Sudut Membulat, Tombol Super, dan 3-Panel Harmonis RAPort OS.\n'
            'Cadangan konfigurasi XFCE Anda disimpan otomatis di theme-backup.json dan dapat dipulihkan kapan saja.'
        )
        response = dialog.run()
        dialog.destroy()
        if response == Gtk.ResponseType.OK:
            work(
                lambda: engine.install(consent=True),
                lambda result: status.set_text(
                    'SELESAI (' + engine.report['status'] + ') — Desktop RAPort OS 1.0.1 berhasil diterapkan! Silakan Logout & Login sekali untuk mengaktifkan Global Menu sesi penuh.'
                ),
            )

    def export(unused):
        if ready['busy']:
            status.set_text('Tunggu operasi selesai agar ekspor mencakup seluruh log.')
            return
        dialog = Gtk.FileChooserDialog(
            title='Simpan log instalasi (ZIP)', parent=window,
            action=Gtk.FileChooserAction.SAVE,
        )
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_SAVE, Gtk.ResponseType.OK)
        dialog.set_current_name('raport-os-installer-log.zip')
        dialog.set_do_overwrite_confirmation(True)
        if dialog.run() == Gtk.ResponseType.OK:
            destination = Path(dialog.get_filename())
            with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED) as archive:
                for path in engine.journal.directory.iterdir():
                    if path.is_file() and not path.is_symlink() and path.suffix in {'.log', '.json', '.jsonl', '.txt', '.backup'}:
                        archive.write(path, path.name)
            status.set_text('Log diekspor ke: ' + str(destination))
        dialog.destroy()

    def restore(unused):
        if ready['busy']:
            return
        dialog = Gtk.FileChooserDialog(
            title='Pilih theme-backup.json dari folder run di ~/.local/state/desert-gui-installer/',
            parent=window, action=Gtk.FileChooserAction.OPEN,
        )
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        state_root = engine.journal.directory.parent
        if state_root.is_dir():
            dialog.set_current_folder(str(state_root))
        if dialog.run() == Gtk.ResponseType.OK:
            source = Path(dialog.get_filename())
            dialog.destroy()
            if source.name != 'theme-backup.json':
                status.set_text('Pilih file bernama theme-backup.json yang dibuat pemasang ini.')
                return
            confirm = Gtk.MessageDialog(
                transient_for=window, modal=True, message_type=Gtk.MessageType.QUESTION,
                buttons=Gtk.ButtonsType.OK_CANCEL,
                text='Pulihkan tema, wallpaper & panel XFCE ke kondisi sebelum run tersebut?',
            )
            confirm.format_secondary_text('Paket RPM tetap dipertahankan; pengaturan XFCE akan dikembalikan sesuai cadangan.')
            answer = confirm.run()
            confirm.destroy()
            if answer == Gtk.ResponseType.OK:
                invalidate()
                work(
                    lambda: engine.restore_theme(source.parent),
                    lambda count: status.set_text(f'{count} pengaturan/berkas profil XFCE berhasil dipulihkan. Paket tetap dipertahankan.'),
                )
        else:
            dialog.destroy()

    def closing(*unused):
        if ready['busy']:
            status.set_text('Operasi masih berjalan. Jangan tutup pemasang di tengah transaksi DNF.')
            return True
        engine.close()
        Gtk.main_quit()
        return False

    plan_button.connect('clicked', plan)
    install_button.connect('clicked', install)
    export_button.connect('clicked', export)
    restore_button.connect('clicked', restore)
    window.connect('delete-event', closing)
    window.show_all()

    if args.smoke:
        busy(False)
        plan_button.set_sensitive(False)
        select_missing_btn.set_sensitive(False)
        clear_btn.set_sensitive(False)
        chooser.set_sensitive(False)
        export_button.set_sensitive(False)
        restore_button.set_sensitive(False)
        append('UJI GUI NYATA SAJA — semua operasi instalasi dinonaktifkan pada mode --smoke.')
        status.set_text('CI visual smoke: uji tampilan jendela GTK3 saja.')

        def capture():
            if args.capture:
                args.capture.parent.mkdir(parents=True, exist_ok=True)
                pixbuf = Gdk.pixbuf_get_from_window(
                    window.get_window(), 0, 0,
                    window.get_allocated_width(), window.get_allocated_height(),
                )
                pixbuf.savev(str(args.capture), 'png', [], [])
            engine.report['status'] = 'GUI_smoke_only_no_installation'
            engine.save()
            engine.close()
            Gtk.main_quit()
            return False

        GLib.timeout_add(2000, capture)

    Gtk.main()
    return 0 if args.smoke or not errors else 2


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print('ERROR:', exc, file=sys.stderr)
        sys.exit(2)
