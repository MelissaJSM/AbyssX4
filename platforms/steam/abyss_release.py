"""어비스X4 미국판과 일본판을 한 Steam 사본에 설치하고 실행·복원한다."""
import argparse
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog,ttk
from zipfile import BadZipFile
import abyss_copy as tool
from abyss_delta import Patch

EDITIONS='editions'

class Release:
    def __init__(self):
        frozen=getattr(sys,'frozen',False)
        self.folder=Path(sys.executable if frozen else __file__).resolve().parent
        seal_dir=Path(sys._MEIPASS) if frozen else self.folder
        self.seal=tool.read(seal_dir/'release_seal.json')
        tool.INDEX=self.folder/'설치목록.json'
        tool.require(tool.sha(tool.INDEX)==self.seal['index'],'설치목록.json의 지문이 다릅니다. 배포 ZIP을 다시 확인하세요.')
        self.index=tool.read(tool.INDEX)

    def apply(self,workspace,pair):
        if pair is None:return tool.apply(workspace,None,self.index)
        patch=Patch(self.folder/'patches.zip',self.index,self.seal)
        return tool.apply(workspace,None,self.index,pair=pair,materialize=patch.files)

    def play(self,workspace,check=False):
        workspace=workspace.absolute()
        with tool.locked(workspace):
            state=tool.read(workspace/'사본상태.json');game=workspace/'게임';pair=state['active']
            tool.require(state['pending'] is None and pair==EDITIONS,'먼저 미국판·일본판 통합 설치를 마치세요.')
            tool.require(game.resolve()==game and str(game)==state['game'] and state['index']==self.seal['index'],'사본 경로나 설치 목록이 다릅니다.')
            player='abyss-hq/AbyssPlayer.exe'
            tool.require(tool.sha(tool.checked_path(game,player))==self.index['packages'][pair]['files'][player],'게임 실행기의 지문이 다릅니다.')
            args=[str(game/player)]+(['--check'] if check else [])
            cp=subprocess.run(args,cwd=game,stdin=subprocess.DEVNULL,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
            msg=cp.stderr.decode('utf-8','replace').strip()
            if cp.returncode:raise ValueError(msg or f'게임 실행기가 오류 {cp.returncode}로 종료했습니다.')
            return json.loads(cp.stdout.decode('utf-8-sig').strip())

def steam_folder():
    import re
    import winreg
    roots=[Path(os.environ.get('ProgramFiles(x86)','C:/Program Files (x86)'))/'Steam']
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as key:
            roots.insert(0,Path(winreg.QueryValueEx(key,'SteamPath')[0]))
    except OSError:pass
    libraries=list(roots)
    for root in roots:
        path=root/'steamapps/libraryfolders.vdf'
        if path.is_file():
            libraries.extend(Path(v.replace('\\\\','\\')) for v in re.findall(r'"path"\s+"([^"]+)"',path.read_text(encoding='utf-8',errors='replace')))
    choices=[p/'steamapps/common/Mega Man X Legacy Collection' for p in libraries]
    return next((d for d in choices if (d/'RXC1.exe').is_file()),choices[0])

def gui(release):
    window=tk.Tk();window.title('어비스X4');window.minsize(630,330)
    panel=ttk.Frame(window,padding=18);panel.pack(expand=True,fill='both');panel.columnconfigure(1,weight=1)
    ttk.Label(panel,text='어비스X4',font=('맑은 고딕',19,'bold')).grid(row=0,column=0,columnspan=3,sticky='w',pady=(0,12))
    source=tk.StringVar(value=str(steam_folder()))
    workspace=tk.StringVar(value=str(Path.home()/'Documents'/'AbyssX4 플레이'))
    options=[]
    for i,(label,var) in enumerate([('순정 게임 폴더',source),('플레이 사본 폴더',workspace)],1):
        ttk.Label(panel,text=label).grid(row=i,column=0,sticky='w',padx=(0,10),pady=5)
        entry=ttk.Entry(panel,textvariable=var);entry.grid(row=i,column=1,sticky='ew')
        def browse(v=var):
            selected=filedialog.askdirectory(initialdir=str(Path(v.get()).parent),mustexist=False)
            if selected:v.set(selected)
        button=ttk.Button(panel,text='찾아보기',command=browse);button.grid(row=i,column=2,padx=(8,0))
        options.extend((button,entry))
    ttk.Label(panel,text='게임 안에서 판본 선택').grid(row=3,column=0,sticky='nw',pady=10)
    ttk.Label(panel,text='미국판    시즈키 토아 · 코가네 랑\n일본판    하나요 히요리 · 토키노 메리',
              justify='left').grid(row=3,column=1,columnspan=2,sticky='w',pady=8)
    foot=ttk.Frame(panel);foot.grid(row=4,column=0,columnspan=3,sticky='w',pady=(10,12))
    info=tk.StringVar(value='처음 설치하면 지정한 폴더에 게임 사본을 만듭니다.')
    ttk.Label(panel,textvariable=info,wraplength=585,justify='left').grid(row=5,column=0,columnspan=3,sticky='w')
    events=queue.Queue();busy=False
    def start(action):
        nonlocal busy
        if busy:return
        dest=Path(workspace.get()).expanduser().absolute();origin=Path(source.get()).expanduser().absolute()
        busy=True
        for w in options:w.state(['disabled'])
        info.set({'use':'순정과 패치를 대조하고 있습니다.','restore':'사본의 원래 파일을 복원하고 있습니다.','play':'게임을 시작하고 있습니다.'}[action])
        def job():
            try:
                if action=='use':
                    if not (dest/'사본상태.json').is_file():tool.initialize(dest,origin,release.index)
                    result=release.apply(dest,EDITIONS);message='두 판본을 설치했습니다. 게임 실행 후 컬렉션의 X4에서 X 키로 판본을 바꿀 수 있습니다.'
                elif action=='restore':
                    result=release.apply(dest,None);message=f"순정 사본 복원 완료 · 변경한 파일 {result['바뀐파일']}개"
                else:
                    release.play(dest);message='게임을 시작했습니다. 컬렉션의 X4에서 X 키로 판본을 고르세요.'
            except Exception as err:message='작업을 마치지 못했습니다. '+str(err)
            events.put(message)
        threading.Thread(target=job,daemon=False).start()
    for action,label in [('use','통합 설치'),('play','게임 실행'),('restore','순정 복원')]:
        w=ttk.Button(foot,text=label,command=lambda a=action:start(a));w.pack(side='left',padx=(0,8));options.append(w)
    def tick():
        nonlocal busy
        try:msg=events.get_nowait()
        except queue.Empty:pass
        else:
            info.set(msg);busy=False
            for w in options:w.state(['!disabled'])
        window.after(100,tick)
    window.protocol('WM_DELETE_WINDOW',lambda:info.set('작업을 마친 후 창을 닫을 수 있습니다.') if busy else window.destroy())
    tick();window.mainloop()

def main():
    for stream in (sys.stdout,sys.stderr):
        if stream is not None:stream.reconfigure(encoding='utf-8')
    release=Release()
    if len(sys.argv)==1:return gui(release)
    p=argparse.ArgumentParser(description=__doc__);subs=p.add_subparsers(dest='action',required=True)
    for action in ('init','install','use','restore','play','check'):
        sub=subs.add_parser(action);sub.add_argument('workspace',type=Path)
        if action=='init':sub.add_argument('original',type=Path)
    args=p.parse_args();workspace=args.workspace.absolute()
    if args.action=='init':result={'게임폴더':str(tool.initialize(workspace,args.original,release.index))}
    elif args.action in ('play','check'):result=release.play(workspace,args.action=='check')
    else:result=release.apply(workspace,EDITIONS if args.action in ('install','use') else None)
    print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,RuntimeError,BadZipFile,subprocess.SubprocessError) as err:
        if len(sys.argv)==1:
            from tkinter import messagebox
            root=tk.Tk();root.withdraw();messagebox.showerror('어비스X4',str(err));root.destroy()
        else:print(str(err),file=sys.stderr)
        raise SystemExit(1)
