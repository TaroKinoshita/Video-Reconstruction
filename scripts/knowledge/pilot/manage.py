"""Start/stop only the owned headless Blender pilot; no user preferences changed."""
import argparse
import json
import socket
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
STATE = ROOT / 'runs/knowledge_pilot/blender'
BINARY = Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
ADDON = Path('C:/Users/kinos/Claude/blend-ai/addon')
PORT = 19876


def listening():
    try:
        with socket.create_connection(('127.0.0.1', PORT), timeout=1):
            return True
    except OSError:
        return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['start', 'serve', 'stop', 'status'])
    args = parser.parse_args()
    if args.action == 'status':
        print(json.dumps(dict(listening=listening(), ready=json.loads((STATE/'ready.json').read_text()) if (STATE/'ready.json').exists() else None)))
        return
    if args.action == 'stop':
        if not (STATE/'owned_process.json').exists():
            raise RuntimeError('No owned process record; refusing stop')
        (STATE/'stop').touch()
        print('Requested graceful stop of owned pilot only.')
        return
    if listening():
        if not (STATE/'owned_process.json').exists():
            raise RuntimeError('Port occupied; no owned record. Refusing to reuse another Blender.')
        print('Pilot listener already present; run protocol smoke to verify identity.')
        return
    assert BINARY.is_file() and (ADDON/'server.py').is_file()
    STATE.mkdir(parents=True, exist_ok=True)
    for name in ['stop', 'ready.json']:
        (STATE/name).unlink(missing_ok=True)
    command = [str(BINARY), '--background', '--factory-startup', '--python', str(Path(__file__).with_name('blender_bootstrap.py')),
               '--', str(ADDON), str(STATE), str(PORT)]
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    with (STATE/'process.log').open('w', encoding='utf-8') as log:
        process = subprocess.Popen(command, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
            startupinfo=startup, creationflags=subprocess.CREATE_NO_WINDOW)
    (STATE/'owned_process.json').write_text(json.dumps(dict(pid=process.pid, command=command, port=PORT), indent=2), encoding='utf-8')
    for _ in range(100):
        if (STATE/'ready.json').exists() and listening():
            print((STATE/'ready.json').read_text(), flush=True)
            if args.action == 'serve':
                process.wait()
            return
        if process.poll() is not None:
            raise RuntimeError((STATE/'process.log').read_text(encoding='utf-8', errors='replace')[-6000:])
        time.sleep(0.1)
    raise TimeoutError('Pilot startup not ready after 10 seconds; inspect process.log')


if __name__ == '__main__':
    main()
