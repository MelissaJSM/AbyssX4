"""Windows X4의 동영상 로더에 ASCII 게임 경로를 전달한다."""
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

def short_name(path):
    api=ctypes.windll.kernel32
    buf=ctypes.create_unicode_buffer(32768)
    length=api.GetShortPathNameW(str(path),buf,len(buf))
    if 0<length<len(buf) and buf.value.isascii():
        result=Path(buf.value)
        if result.samefile(path):return result
    return None

@contextmanager
def game_path(folder):
    folder=Path(folder).resolve(strict=True)
    direct=folder if str(folder).isascii() else short_name(folder)
    if direct:
        yield direct
        return
    api=ctypes.WinDLL('kernel32',use_last_error=True)
    api.QueryDosDeviceW.argtypes=[wintypes.LPCWSTR,wintypes.LPWSTR,wintypes.DWORD]
    api.DefineDosDeviceW.argtypes=[wintypes.DWORD,wintypes.LPCWSTR,wintypes.LPCWSTR]
    subst=Path(os.environ['SystemRoot'])/'System32'/'subst.exe'
    buf=ctypes.create_unicode_buffer(32768)
    wanted='\\??\\'+str(folder)
    for letter in 'ZYXWVUTSRQPONMLKJIHGFED':
        drive=letter+':'
        if api.QueryDosDeviceW(drive,buf,len(buf)):continue
        if ctypes.get_last_error()!=2:continue
        made=subprocess.run([str(subst),drive,str(folder)],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
        if made.returncode:continue
        if not api.QueryDosDeviceW(drive,buf,len(buf)):raise ctypes.WinError(ctypes.get_last_error())
        target=buf.value
        if target.casefold()!=wanted.casefold():raise RuntimeError('임시 실행 경로가 사본을 가리키지 않습니다.')
        try:
            alias=Path(drive+'/')
            if not alias.samefile(folder):raise RuntimeError('임시 경로의 실제 폴더가 다릅니다.')
            yield alias
        finally:
            if not api.DefineDosDeviceW(1|2|4|8,drive,target) and ctypes.get_last_error()!=2:
                raise ctypes.WinError(ctypes.get_last_error())
        return
    raise RuntimeError('게임 실행 중 사용할 임시 드라이브 문자가 필요합니다. 영문 경로의 사본에서도 실행할 수 있습니다.')

def write_status(path,**items):
    draft=path.with_suffix('.tmp')
    draft.write_text(json.dumps(items,ensure_ascii=False),encoding='utf8')
    draft.replace(path)

def native_session(folder,status):
    """자식 게임이 닫히면 그 게임용으로 만든 드라이브 정의만 해제한다."""
    status=Path(status).resolve()
    if (status.name!='ready.json' or status.exists() or not status.parent.name.startswith('AbyssX4-') or
        status.parent.parent!=Path(tempfile.gettempdir()).resolve()):raise ValueError('실행 대기 파일의 위치가 다릅니다.')
    try:
        with game_path(folder) as alias:
            game=subprocess.Popen([str(alias/'RXC1.exe')],cwd=alias,stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:write_status(status,pid=game.pid)
            finally:game.wait()
    except Exception as err:
        if status.parent.is_dir() and not status.exists():write_status(status,error=str(err))
        raise

def start_game(folder):
    folder=Path(folder).resolve(strict=True)
    quick=folder if str(folder).isascii() else short_name(folder)
    if quick:
        subprocess.Popen([str(quick/'RXC1.exe')],cwd=quick)
        return
    bundled=getattr(sys,'frozen',False)
    with tempfile.TemporaryDirectory(prefix='AbyssX4-') as scratch:
        status=Path(scratch)/'ready.json'
        args=[sys.executable,'--native-session'] if bundled else [sys.executable,'-B',str(Path(__file__).resolve())]
        watcher=subprocess.Popen([*args,str(folder),str(status)],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW,
            env={**os.environ,'PYINSTALLER_RESET_ENVIRONMENT':'1'})
        end=time.monotonic()+45
        while not status.is_file() and watcher.poll() is None and time.monotonic()<end:time.sleep(.08)
        if not status.is_file():raise RuntimeError('한글 경로의 게임 사본을 시작하지 못했습니다.')
        report=json.loads(status.read_text(encoding='utf8'))
        if 'error' in report:raise RuntimeError(report['error'])
        if not report.get('pid'):raise RuntimeError('게임의 실행 식별자를 확인할 수 없습니다.')

if __name__=='__main__':native_session(*sys.argv[1:])
