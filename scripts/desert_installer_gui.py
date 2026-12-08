#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Native GTK3 installer: mandatory DESERT, optional native apps, XFCE/DNF only."""
import argparse
import json
from pathlib import Path
import sys
import threading
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--smoke', action='store_true', help='CI visual test only: no installation, no fake target/theme acceptance')
    parser.add_argument('--capture', type=Path, help='Screenshot during CI smoke only')
    args = parser.parse_args()
    if args.capture and not args.smoke:
        parser.error('--capture only with --smoke')
    import gi
    gi.require_version('Gtk', '3.0')
    gi.require_version('Gdk', '3.0')
    from gi.repository import Gtk, Gdk, GLib
    from desert_installer_engine import Engine, APPS
    GLib.set_prgname('desert-installer')
    errors = []
    ready = {'busy': False, 'plan': False}
    window = Gtk.Window(title='DESERT — Installer XFCE / DNF')
    window.set_default_size(1120, 780)
    root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    root.set_border_width(18)
    window.add(root)
    title = Gtk.Label(xalign=0)
    title.set_markup('<span size="xx-large" weight="bold">DESERT Installer</span>  •  XFCE / DNF5')
    root.pack_start(title, False, False, 0)
    warning = Gtk.Label(label='Basis DESERT wajib. Aplikasi tambahan boleh dipilih. Tidak memasang desktop GNOME/Plasma atau memakai Flatpak.\nKandidat pengujian: bukan seluruh fitur Winux/Zorin Pro atau desktop asli 100% diterima.', xalign=0)
    warning.set_line_wrap(True)
    root.pack_start(warning, False, False, 0)
    base = Gtk.CheckButton(label='WAJIB — DESERT GTK + ikon + dekorasi XFWM asli (tidak dapat dilewati)')
    base.set_active(True)
    base.set_sensitive(False)
    root.pack_start(base, False, False, 0)
    file_row = Gtk.Box(spacing=10)
    file_row.pack_start(Gtk.Label(label='RPM asli privat (jika basis belum terpasang):'), False, False, 0)
    chooser = Gtk.FileChooserButton(title='Pilih RPM evaluasi asli yang terverifikasi', action=Gtk.FileChooserAction.OPEN)
    filt = Gtk.FileFilter()
    filt.set_name('RPM')
    filt.add_pattern('*.rpm')
    chooser.add_filter(filt)
    private_base = Path(__file__).resolve().parents[1] / 'base/desert-original-evaluation-5.5.10-1.fc45.x86_64.rpm'
    if private_base.is_file():
        chooser.set_filename(str(private_base))  # Preselect only; validate + consent still required.
    file_row.pack_start(chooser, True, True, 0)
    root.pack_start(file_row, False, False, 0)
    paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
    root.pack_start(paned, True, True, 0)
    left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    left.pack_start(Gtk.Label(label='Aplikasi opsional — tidak dipilih secara otomatis', xalign=0), False, False, 0)
    scroll = Gtk.ScrolledWindow()
    listing = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
    listing.set_border_width(8)
    scroll.add(listing)
    left.pack_start(scroll, True, True, 0)
    paned.pack1(left, resize=True, shrink=False)
    checks = {}
    for ident, name, packages, category in APPS:
        button = Gtk.CheckButton(label=category + ' — ' + name)
        button.set_tooltip_text('DNF: ' + ', '.join(packages) + '\nProvider tidak sama dengan fungsi sudah dikonfigurasi.')
        listing.pack_start(button, False, False, 0)
        checks[ident] = button
    right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    right.pack_start(Gtk.Label(label='Rencana transaksi & log langsung (lengkap juga disimpan ke disk)', xalign=0), False, False, 0)
    text_scroll = Gtk.ScrolledWindow()
    text = Gtk.TextView(editable=False, cursor_visible=False, monospace=True)
    text.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
    text_scroll.add(text)
    right.pack_start(text_scroll, True, True, 0)
    paned.pack2(right, resize=True, shrink=False)
    paned.set_position(430)
    status = Gtk.Label(label='Pilih aplikasi, lalu Periksa & buat rencana. Basis DESERT tidak boleh dilewati.', xalign=0)
    status.set_line_wrap(True)
    root.pack_start(status, False, False, 0)
    row = Gtk.Box(spacing=10)
    spinner = Gtk.Spinner()
    plan_button = Gtk.Button(label='1. Periksa & buat rencana')
    install_button = Gtk.Button(label='2. Pasang pilihan + terapkan DESERT')
    install_button.set_sensitive(False)
    export_button = Gtk.Button(label='Ekspor log ZIP')
    restore_button = Gtk.Button(label='Pulihkan tema')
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
        footer.set_text('Log lokal: ' + str(engine.journal.directory) + '\nTidak ada upload otomatis. Rollback tema/file bukan rollback paket sistem.')
    except Exception as error:
        dialog = Gtk.MessageDialog(transient_for=window, modal=True, message_type=Gtk.MessageType.ERROR,
                                   buttons=Gtk.ButtonsType.CLOSE, text=str(error))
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

    def busy(value):
        ready['busy'] = value
        plan_button.set_sensitive(not value and not args.smoke)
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
                    status.set_text('Gagal/diblokir: ' + error + ' — baca log; tidak ada fallback non-XFCE.')
                else:
                    done(result)
                return False
            GLib.idle_add(finish)
        threading.Thread(target=execute, daemon=False).start()

    def plan(unused):
        selected = [i for i, button in checks.items() if button.get_active()]
        rpm = chooser.get_filename()
        def done(result):
            append(json.dumps(result['resolved_transaction'], indent=2))
            status.set_text('Rencana siap. Tinjau SEMUA paket/dependensi pada log sebelum konfirmasi sekali.')
        work(lambda: engine.prepare(selected, rpm), done)

    def install(unused):
        dialog = Gtk.MessageDialog(transient_for=window, modal=True, message_type=Gtk.MessageType.WARNING,
                                   buttons=Gtk.ButtonsType.OK_CANCEL,
                                   text='Terapkan DESERT dan satu transaksi paket yang sudah ditinjau?')
        dialog.format_secondary_text('Ini kandidat pengujian. Satu persetujuan GUI mengizinkan DNF --assumeyes untuk transaksi tersimpan ini saja; autentikasi PolicyKit tetap normal. Tidak ada penghapusan/downgrade otomatis untuk rollback paket. Basis DESERT wajib dan kegagalannya bukan sukses. Pastikan backup data penting tersedia.')
        response = dialog.run()
        dialog.destroy()
        if response == Gtk.ResponseType.OK:
            work(lambda: engine.install(consent=True), lambda result: status.set_text(engine.report['status'] + ' — detail lengkap di log. Fungsi aplikasi belum otomatis diterima.'))

    def export(unused):
        if ready['busy']:
            status.set_text('Tunggu operasi selesai agar ekspor mencakup seluruh log.')
            return
        dialog = Gtk.FileChooserDialog(title='Simpan log (tinjau informasi sensitif sebelum berbagi)', parent=window,
                                      action=Gtk.FileChooserAction.SAVE)
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_SAVE, Gtk.ResponseType.OK)
        dialog.set_current_name('desert-installer-log.zip')
        dialog.set_do_overwrite_confirmation(True)
        if dialog.run() == Gtk.ResponseType.OK:
            destination = Path(dialog.get_filename())
            # Only direct log/backup files. NEVER include stored transaction RPM downloads.
            with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED) as archive:
                for path in engine.journal.directory.iterdir():
                    if path.is_file() and not path.is_symlink() and path.suffix in {'.log', '.json', '.jsonl', '.txt', '.backup'}:
                        archive.write(path, path.name)
            status.set_text('Log diekspor lokal: ' + str(destination))
        dialog.destroy()

    def restore(unused):
        if ready['busy']:
            return
        dialog = Gtk.FileChooserDialog(title='Pilih theme-backup.json dari run sebelumnya (paket tetap dipertahankan)', parent=window,
                                      action=Gtk.FileChooserAction.OPEN)
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        if dialog.run() == Gtk.ResponseType.OK:
            source = Path(dialog.get_filename())
            dialog.destroy()
            if source.name != 'theme-backup.json':
                status.set_text('Pilih theme-backup.json yang dibuat pemasang ini.')
                return
            confirm = Gtk.MessageDialog(transient_for=window, modal=True, message_type=Gtk.MessageType.QUESTION,
                                        buttons=Gtk.ButtonsType.OK_CANCEL, text='Pulihkan pengaturan tema sebelum run tersebut?')
            confirm.format_secondary_text('Tidak menghapus paket. Edit pengguna yang berbeda dari nilai terapan akan dilindungi.')
            answer = confirm.run()
            confirm.destroy()
            if answer == Gtk.ResponseType.OK:
                invalidate()
                work(lambda: engine.restore_theme(source.parent), lambda count: status.set_text(str(count) + ' properti tema dipulihkan. Paket tetap ada.'))
        else:
            dialog.destroy()

    def closing(*unused):
        if ready['busy']:
            status.set_text('Operasi masih berjalan. Jangan tutup pemasang/transaksi DNF di tengah jalan.')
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
        chooser.set_sensitive(False)
        export_button.set_sensitive(False)
        restore_button.set_sensitive(False)
        append('UJI GUI NYATA SAJA — semua operasi instalasi dinonaktifkan. Tidak memalsukan aset atau penerimaan laptop.')
        status.set_text('CI visual smoke: basis DESERT belum disediakan; tidak ada klaim tema telah diterapkan.')
        def capture():
            if args.capture:
                args.capture.parent.mkdir(parents=True, exist_ok=True)
                pixbuf = Gdk.pixbuf_get_from_window(window.get_window(), 0, 0, window.get_allocated_width(), window.get_allocated_height())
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
        raise SystemExit(main())
    except ImportError as error:
        print('Butuh Python GI/GTK3 native Fedora; jangan pakai pip/root workaround:', error, file=sys.stderr)
        raise SystemExit(2)
