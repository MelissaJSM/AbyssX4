"""설치된 네이티브 어비스X4 런처를 같은 게임 폴더의 포함된 Python으로 실행한다."""
from pathlib import Path
import os
import runpy
import sys

def main():
    for stream in (sys.stdout,sys.stderr):
        if stream is not None:stream.reconfigure(encoding='utf-8')
    if getattr(sys,'frozen',False):
        import ctypes
        ctypes.windll.kernel32.SetDllDirectoryW(None)
    folder=Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent
    target=folder/'launcher.py'
    if not target.is_file():
        raise SystemExit('게임 폴더에 abyss-hq/launcher.py가 없습니다.')
    os.chdir(folder.parent)
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(folder))
    if sys.argv[1:2]==['--native-session']:
        from native_path import native_session
        if len(sys.argv)!=4 or Path(sys.argv[2]).resolve()!=folder.parent:
            raise SystemExit('이 실행기가 설치된 게임 사본을 지정하세요.')
        native_session(sys.argv[2],sys.argv[3])
        return
    sys.argv=[str(target),*sys.argv[1:]]
    runpy.run_path(str(target),run_name='__main__')

if __name__=='__main__':main()
