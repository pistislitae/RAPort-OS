#!/usr/bin/env python3
"""Observe a freshly composed Fedora guest display, without pretending it is a login/GPU test."""
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import time


def main():
    out = Path('artifacts/live-vm')
    out.mkdir(parents=True, exist_ok=True)
    candidates = list(Path('work/live-compose').glob('*.iso'))
    report = {'target': 'Fedora45-XFCE-X11-guest', 'qemu_started': False, 'screenshots': [],
              'guest_login_verified': False, 'video_wallpaper_verified': False,
              'physical_gpu_verified': False, 'source_user_screenshots_used': False,
              'limits': ['Guest display observations only; screenshots require human review',
                         'No password login, installation, video playback or real-GPU assertion',
                         'Fresh evaluation guest; no personal audit archive attached; network disabled']}
    if len(candidates) != 1 or not shutil.which('qemu-system-x86_64'):
        report['status'] = 'iso_or_qemu_unavailable'
        (out / 'vm-status.json').write_text(json.dumps(report, indent=2))
        return
    qmp = Path('/tmp/raport-fedora-qmp.sock')
    qmp.unlink(missing_ok=True)
    log = Path('work/live-compose/vm-console.log').open('wb')
    command = ['qemu-system-x86_64', '-machine', 'q35,accel=kvm:tcg', '-cpu', 'max',
               '-m', '3072', '-smp', '2', '-vga', 'virtio', '-display', 'none',
               '-qmp', 'unix:' + str(qmp) + ',server=on,wait=off', '-nic', 'none',
               '-cdrom', str(candidates[0].resolve()), '-boot', 'd', '-no-reboot']
    firmware_pairs = [
        ('/usr/share/edk2/ovmf/OVMF_CODE.fd', '/usr/share/edk2/ovmf/OVMF_VARS.fd'),
        ('/usr/share/edk2/ovmf/OVMF_CODE_4M.fd', '/usr/share/edk2/ovmf/OVMF_VARS_4M.fd'),
        ('/usr/share/OVMF/OVMF_CODE_4M.fd', '/usr/share/OVMF/OVMF_VARS_4M.fd'),
    ]
    chosen = next(((Path(code), Path(variables)) for code, variables in firmware_pairs if Path(code).is_file() and Path(variables).is_file()), None)
    if chosen is None:
        report['status'] = 'uefi_firmware_unavailable'
        (out / 'vm-status.json').write_text(json.dumps(report, indent=2))
        log.close()
        return
    code, variables = chosen
    runtime_vars = Path('work/live-compose/OVMF_VARS.fd')
    shutil.copyfile(variables, runtime_vars)
    command += ['-drive', 'if=pflash,format=raw,readonly=on,file=' + str(code),
                '-drive', 'if=pflash,format=raw,file=' + str(runtime_vars.resolve())]
    report['firmware'] = 'OVMF UEFI; Secure Boot not asserted'
    process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
    conn = None
    try:
        deadline = time.monotonic() + 30
        while not qmp.exists() and process.poll() is None and time.monotonic() < deadline:
            time.sleep(0.5)
        if process.poll() is not None:
            report['status'] = 'qemu_terminated_before_observation'
            return
        conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        conn.settimeout(20)
        conn.connect(str(qmp))
        stream = conn.makefile('rwb', buffering=0)
        stream.readline()
        def execute(name, arguments=None):
            request = {'execute': name}
            if arguments is not None:
                request['arguments'] = arguments
            stream.write(json.dumps(request).encode() + b'\r\n')
            while True:
                line = stream.readline()
                if not line:
                    raise RuntimeError('QMP connection closed')
                response = json.loads(line)
                if 'return' in response:
                    return response['return']
                if 'error' in response:
                    raise RuntimeError('QMP command failed')
        execute('qmp_capabilities')
        report['qemu_started'] = True
        report['acceleration'] = execute('query-kvm')
        start = time.monotonic()
        from PIL import Image, ImageStat
        for index, seconds in enumerate((90, 180, 300), 1):
            while time.monotonic() - start < seconds and process.poll() is None:
                time.sleep(max(0.01, min(2, seconds - (time.monotonic() - start))))
            if process.poll() is not None:
                break
            ppm = out / ('display-' + str(index) + '.ppm')
            png = out / ('display-' + str(index) + '.png')
            execute('screendump', {'filename': str(ppm.resolve())})
            with Image.open(ppm) as image:
                stats = ImageStat.Stat(image.convert('RGB').resize((160, 100)))
                report['screenshots'].append({'name': png.name, 'seconds_after_qmp': seconds,
                                              'pixel_stddev': stats.stddev, 'size': list(image.size),
                                              'interpretation': 'Display observation; not an automatic boot/login PASS'})
                image.save(png)
            ppm.unlink()
        report['qemu_status_at_end'] = execute('query-status')
        report['status'] = 'display_observations_recorded'
    except Exception:
        report['status'] = 'observation_incomplete'
    finally:
        if conn:
            conn.close()
        process.terminate()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill(); process.wait()
        log.close()
        (out / 'vm-status.json').write_text(json.dumps(report, indent=2))
    print('Fedora guest display observation finished; inspect demo screenshots, not a claimed functional parity test.')


if __name__ == '__main__':
    main()
