"""어비스X4 시험 사본 생성, 조합 설치·교체와 순정 복원. Python 3.10 이상, Windows."""
import argparse
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import errno
import hashlib
import json
import msvcrt
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
from tempfile import NamedTemporaryFile, mkdtemp
from zipfile import ZipFile

INDEX = Path(__file__).with_name('조합목록.json')
PRISTINE = 'original'


def sha(path):
    with path.open('rb') as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_atomic(path, data):
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def save(path, doc):
    write_atomic(path, (json.dumps(doc, ensure_ascii=False, indent=2)+'\n').encode())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked_path(root, name):
    part = PurePosixPath(name)
    require(part.as_posix() == name and not part.is_absolute() and
            all(p not in ('', '.', '..') and ':' not in p and '\\' not in p for p in part.parts),
            f'파일 목록의 경로 형식을 확인하세요. {name}')
    path = root.joinpath(*part.parts)
    require(root in path.parents and path.resolve() == path, f'연결된 경로입니다. {path}')
    return path


def current(path):
    if path.is_file():
        return sha(path)
    require(not path.exists(), f'파일 자리에 폴더가 있습니다. {path}')
    return None


@contextmanager
def locked(workspace):
    require(workspace.is_dir() and workspace.resolve()==workspace, '시험 폴더의 실제 경로를 확인하세요.')
    with (workspace/'관리잠금').open('a+b') as handle:
        handle.seek(0)
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise ValueError('이 사본에서 다른 설치 작업이 진행 중입니다.') from exc
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


@contextmanager
def idle_game(game,expected):
    """사본 EXE를 읽기 전용 독점 핸들로 잡아 파일 교체 도중 새로 실행될 수 없게 한다."""
    exe=checked_path(game,'RXC1.exe')
    tasks=subprocess.run(['tasklist','/FI','IMAGENAME eq RXC1.exe','/FO','CSV','/NH'],
                         capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    require(b'"rxc1.exe"' not in tasks.stdout.lower(),'게임을 종료한 뒤 조합 설치 또는 복원을 다시 실행하세요.')
    api=ctypes.WinDLL('kernel32',use_last_error=True)
    api.CreateFileW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,wintypes.LPVOID,
                              wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
    api.CreateFileW.restype=wintypes.HANDLE
    handle=api.CreateFileW(str(exe),0x80000000,0,None,3,0x80,None)
    if handle==ctypes.c_void_p(-1).value:
        code=ctypes.get_last_error()
        if code in (32,33):raise ValueError('게임 사본이 사용 중입니다. 창을 종료하고 다시 시도하세요.')
        raise ctypes.WinError(code)
    with os.fdopen(msvcrt.open_osfhandle(handle,os.O_RDONLY|os.O_BINARY),'rb') as stream:
        h=hashlib.sha256()
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
        require(h.hexdigest()==expected,'사본 실행 파일의 Steam 빌드가 다릅니다.')
        yield


def initialize(workspace, original, config):
    workspace=Path(workspace).absolute()
    source = original.resolve(strict=True)
    require(workspace!=source and workspace not in source.parents and source not in workspace.parents,
            '원본과 새 시험 폴더는 서로의 바깥에 있어야 합니다.')
    empty=workspace.is_dir() and not any(workspace.iterdir())
    require(not workspace.exists() or empty, '새 폴더 또는 비어 있는 사본 폴더를 지정하세요.')
    require(current(source/'RXC1.exe')==config['exe'], 'Steam 빌드 21253628의 RXC1.exe가 필요합니다.')
    for name, expected in config['stock'].items():
        require(current(checked_path(source,name))==expected, f'순정 원본과 다른 파일입니다. {name}')
    require(workspace.resolve()==workspace,'연결된 사본 경로입니다.')
    workspace.parent.mkdir(parents=True,exist_ok=True)
    staging=Path(mkdtemp(prefix='.abyss-init-',dir=workspace.parent))
    game=staging/'게임'
    try:
        game.mkdir()
        for name in ('RXC1.exe','steam_api.dll','config.ini','steam_appid.txt'):
            if (source/name).is_file():
                shutil.copy2(source/name,game/name)
        shutil.copytree(source/'nativeDX10',game/'nativeDX10')
        folders=set()
        for name,expected in config['stock'].items():
            path=checked_path(game,name)
            require(current(path)==expected,f'순정 사본이 다릅니다. {name}')
            folders.update(p.relative_to(game).as_posix() for p in path.parents if game in p.parents and p.is_dir())
        save(staging/'사본상태.json',dict(source=str(source),game=str(workspace/'게임'),index=sha(INDEX),
             active=PRISTINE,pending=None,original_folders=sorted(folders)))
        if empty:workspace.rmdir()
        try:staging.rename(workspace)
        except OSError:
            if empty and not workspace.exists():workspace.mkdir()
            raise
    finally:
        if staging.exists() and staging.resolve()==staging and staging.parent==workspace.parent and staging.name.startswith('.abyss-init-'):
            shutil.rmtree(staging)
    return workspace/'게임'


def apply(workspace, archive, config, *, pair=None, materialize=None):
    workspace=Path(workspace).absolute()
    state_file = workspace/'사본상태.json'
    require(state_file.is_file(),'먼저 init으로 만든 시험 폴더를 지정하세요.')
    with locked(workspace),idle_game(workspace/'게임',config['exe']):
        state=read(state_file)
        game=workspace/'게임'
        source=Path(state['source'])
        require(game.is_dir() and game.resolve()==game and str(game)==state['game'] and
                source.is_dir() and source.resolve()==source and source!=game and
                source not in workspace.parents and workspace not in source.parents and workspace!=source,
                '시험 폴더 또는 순정 원본의 위치가 달라졌습니다.')
        revision=sha(INDEX)
        require(current(source/'RXC1.exe')==config['exe'],'순정 게임 빌드가 달라졌습니다.')
        previous=config.get('previous',{})
        revisions={rec['index']:rec for rec in config.get('predecessors',[])}
        known={**{'prior-'+k:v for k,v in previous.get('packages',{}).items()},**config['packages']}
        for revision_id,record in revisions.items():
            known.update({'from-'+revision_id+'-'+k:v for k,v in record['packages'].items()})
        if state['index']!=revision:
            old_revision=state['index']
            require(old_revision==previous.get('index') or old_revision in revisions,'사본을 만든 조합 목록과 지원하는 판본이 다릅니다.')
            prefix='prior-' if old_revision==previous.get('index') else 'from-'+old_revision+'-'
            def older(value):
                if value in (None,PRISTINE) or value.startswith(('prior-','from-')):return value
                return prefix+value
            for label in ('active','pending'):
                state[label]=older(state[label])
            if 'recoverable' in state:state['recoverable']=[older(v) for v in state['recoverable']]
            state['index']=revision
        packages=config['packages']
        stock=config['stock']
        app_file='steam_appid.txt'
        app_id=config['app_id'].encode('ascii')
        app_digest=hashlib.sha256(app_id).hexdigest()
        target=PRISTINE;incoming={}
        if pair is not None:
            require(archive is None and pair in packages and callable(materialize),'지원되지 않는 조합입니다.')
            target=pair;incoming=materialize(source,pair)
        if archive:
            fingerprint=sha(archive)
            target=next((k for k,p in known.items() if p['sha256']==fingerprint),None)
            require(target is not None,'이 빌드의 검증된 네 조합 ZIP 중 하나를 지정하세요.')
            with ZipFile(archive) as z:
                names=z.namelist()
                require(sorted(names)==sorted(known[target]['files']),'ZIP의 파일 목록이 다릅니다.')
                for n in names:
                    blob=z.read(n)
                    incoming[n]=blob
        if target!=PRISTINE:
            required=known[target]['files']
            require(incoming.keys()==required.keys(),'설치에 필요한 파일 목록이 다릅니다.')
            for n,blob in incoming.items():
                require(hashlib.sha256(blob).hexdigest()==required[n],f'설치할 파일 내용이 다릅니다. {n}')
            incoming[app_file]=app_id
        def expected(which,n):
            if which!=PRISTINE and n==app_file:
                return app_digest
            return stock[n] if which==PRISTINE else known[which]['files'].get(n,stock[n])
        accepted=set(state.get('recoverable',[]))|{state['active']}
        if state['pending'] is not None:accepted.add(state['pending'])
        require(all(s==PRISTINE or s in known for s in accepted),'사본의 이전 작업 정보를 확인하세요.')
        seen={};changes={}
        for n,original in stock.items():
            path=checked_path(game,n)
            seen[n]=current(path)
            allowed={expected(s,n) for s in accepted}
            require(seen[n] in allowed,f'시험 사본에서 다른 수정이 발견됐습니다. {n}')
            needed=expected(target,n)
            if seen[n]==needed:
                continue
            if n in incoming:
                changes[n]=incoming[n]
            elif original is None:
                changes[n]=None
            else:
                blob=checked_path(source,n).read_bytes()
                require(hashlib.sha256(blob).hexdigest()==original,f'복원 원본이 달라졌습니다. {n}')
                changes[n]=blob
        # 복원 자체가 또 끊겨도 이미 쓴 순정·직전·설치 목표의 지문을 모두 허용한다.
        state['recoverable']=sorted(accepted|{target})
        state['pending']=target
        save(state_file,state)
        absent_dirs=set()
        for n,blob in changes.items():
            path=checked_path(game,n)
            if blob is None:
                path.unlink()
            else:
                path.parent.mkdir(parents=True,exist_ok=True)
                write_atomic(path,blob)
        for n in stock:
            path=checked_path(game,n)
            require(current(path)==expected(target,n),f'설치 후 지문이 다릅니다. {n}')
            absent_dirs.update(p for p in path.parents if game in p.parents and
                               p.relative_to(game).as_posix() not in state['original_folders'])
        for directory in sorted(absent_dirs,key=lambda p:-len(p.parts)):
            if directory.is_dir():
                try:
                    directory.rmdir()
                except OSError as err:
                    if err.errno not in (errno.ENOTEMPTY,errno.EEXIST) and getattr(err,'winerror',0)!=145:
                        raise
        state.update(active=target,pending=None)
        state.pop('recoverable',None)
        save(state_file,state)
        return dict(조합=target,바뀐파일=len(changes),게임폴더=str(game))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    groups=cli.add_subparsers(dest='action',required=True)
    for action,help_text in [('init','순정 게임을 새 시험 폴더에 복사'),('use','시험 사본에 조합 적용·교체'),('restore','시험 사본을 순정으로 복원')]:
        group=groups.add_parser(action,help=help_text)
        group.add_argument('workspace',type=Path,help='별도로 사용할 시험 폴더')
        if action=='init':
            group.add_argument('original',type=Path,help='순정 RXC1.exe가 있는 폴더')
        if action=='use':
            group.add_argument('zip',type=Path,help='사용할 조합 ZIP')
    args=cli.parse_args();config=read(INDEX);workspace=args.workspace.absolute()
    if args.action=='init':
        print('순정 사본 생성 완료',initialize(workspace,args.original,config))
    else:
        print(json.dumps(apply(workspace,getattr(args,'zip',None),config),ensure_ascii=False))

if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError) as error:
        raise SystemExit(str(error))
