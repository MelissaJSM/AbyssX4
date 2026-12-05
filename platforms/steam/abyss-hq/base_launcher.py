"""순정 Steam 빌드에서 클리셰X4 2.0의 본부 복장 선택기를 실행한다."""
import argparse
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def save(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode='w', encoding='utf8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
    os.replace(stream.name, path)


def creation_time(pid):
    api = ctypes.WinDLL('kernel32', use_last_error=True)
    api.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    api.OpenProcess.restype = wintypes.HANDLE
    api.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    api.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = api.OpenProcess(0x1000, False, pid)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        times = [wintypes.FILETIME() for _ in range(4)]
        if not api.GetProcessTimes(handle, *[ctypes.byref(t) for t in times]):
            raise ctypes.WinError(ctypes.get_last_error())
        return f'{pid}_{times[0].dwHighDateTime:08x}{times[0].dwLowDateTime:08x}'
    finally:
        api.CloseHandle(handle)


@contextmanager
def session_lock(path):
    with path.open('a+b') as stream:
        if not stream.tell():
            stream.write(b'1')
            stream.flush()
        stream.seek(0)
        msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def run(args):
    root = args.game.resolve(strict=True)
    bundle = args.spec.resolve(strict=True)
    spec = read(bundle/'spec.json')
    sys.path.insert(0, str(bundle/'runtime'))
    import release_paths
    from src.steam_region_routes import HQ_PRIVATE, SHARED
    from src.steam_executable import validate_executable
    release_paths.EXE = root/'RXC1.exe'
    validate_executable(release_paths.EXE.read_bytes())
    from scripts.steam_runtime import game_window
    common = {name+'.arc' for name in SHARED}
    aliases = {'cliche_br_'+name for name in common}
    all_files = set(HQ_PRIVATE) | aliases | common
    if set(spec['files']) != all_files:
        raise ValueError('본부 파일 목록이 맞지 않습니다.')
    rom = root/'nativeDX10/X4/romPC'
    for name, wanted in spec['files'].items():
        if sha256((rom/name).read_bytes()).hexdigest() != wanted:
            raise ValueError('조합 파일을 다시 확인해 주세요. '+name)
    if args.check:
        return dict(조합=spec['pair'], 파일=len(all_files), 검사='일치')
    if not args.attach:
        tasks = subprocess.check_output(['tasklist','/FI','IMAGENAME eq RXC1.exe','/FO','CSV','/NH'],
                                        creationflags=subprocess.CREATE_NO_WINDOW)
        if b'"rxc1.exe"' not in tasks.lower():
            from native_path import start_game
            start_game(root)
    end = time.monotonic()+60
    while True:
        try:
            _, (_, pid, title) = game_window()
            if title == 'Mega Man X Legacy Collection / ROCKMAN X ANNIVERSARY COLLECTION':
                break
        except (OSError, ValueError):
            pass
        if time.monotonic()>=end:
            raise RuntimeError('이 게임 폴더에서 열린 Steam 게임 창을 찾을 수 없습니다.')
        time.sleep(.4)
    session = Path(os.environ.get('LOCALAPPDATA',tempfile.gettempdir()))/'AbyssX4'/'HQ'/creation_time(pid)
    settings = session/'work/steam_port_20261109'
    (settings/'runtime').mkdir(parents=True, exist_ok=True)
    release_paths.ROOT = session
    with session_lock(session/'session.lock'):
        prefix = 'nativeDX10/X4/romPC/'
        normal = [{'target_arc':n, 'output_sha256':spec['files'][n]} for n in sorted(aliases)]
        save(settings/'portrait_builds.json', normal)
        save(settings/'portrait_routes.json', dict(routes=[
            dict(original_arc=n, private_arc='cliche_br_'+n) for n in sorted(common)],
            requirements={prefix+row['target_arc']:row['output_sha256'] for row in normal}))
        save(settings/'hq_variant_builds.json', [
            dict(target_arc=n, output_sha256=spec['files'][n]) for n in HQ_PRIVATE])
        from scripts.steam_portrait_routes import apply
        result = apply()
        if not (result.get('active') and result.get('hq_variants') and result['pid']==pid):
            raise RuntimeError('본부 복장 전환을 시작하지 못했습니다.')
        receipt = dict(pair=spec['pair'], pid=pid, build=21253628, enabled=True,
                       original_game=result['executable_file_unchanged'], route_sha256=result['blob_sha256'])
        save(settings/'result.json',receipt)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    here = Path(__file__).resolve().parent
    parser.add_argument('--game', type=Path, default=here.parent)
    parser.add_argument('--spec', type=Path, default=here)
    parser.add_argument('--attach', action='store_true')
    parser.add_argument('--check', action='store_true')
    try:
        print(json.dumps(run(parser.parse_args()), ensure_ascii=False))
    except (OSError, ValueError, RuntimeError) as error:
        print(str(error),file=sys.stderr)
        raise SystemExit(1)
