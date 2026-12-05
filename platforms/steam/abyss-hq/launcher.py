"""배포판의 장비 표시기를 검증된 일시정지와 저장 메뉴 자원에 연결한다."""
import argparse
import json
from pathlib import Path
import sys

import story_launcher as story

def run(args):
    result=story.run(args)
    if args.check:
        from boss_voices import check_files
        result['미국판 보스 음성 파일']=check_files(args.spec,args.game)
        return result
    import release_paths
    from scripts import steam_menu_outfits as menu
    profile=story.base.read(args.spec/'story.json')
    folder=release_paths.ROOT/'work/steam_port_20261109'
    names=[f'{role}{region}.arc' for region in ('_eng','') for role in ('pl00','pl01','pl02','load')]
    rows=[dict(target_arc=n,output_sha256=profile['resources'][n]) for n in names]
    registered={'nativeDX10/X4/romPC/'+r['target_arc']:r['output_sha256'] for r in rows}
    with story.base.session_lock(release_paths.ROOT/'session.lock'):
        story.base.save(folder/'pause_builds.json',rows)
        story.base.save(folder/'menu_outfits_runtime.json',{'installed_requirements':registered})
        report=menu.apply()
        if not report.get('active') or report['pid']!=result['pid'] or len(report['hooks'])!=4:
            raise RuntimeError('시험 사본의 일시정지·슬롯 장비 표시기를 확인할 수 없습니다.')
        result['일시정지 장비']=True
        result['저장 장비']=True
        from boss_voices import enable
        result['미국판 보스 음성']=enable(args.spec,folder,result['pid'])
        story.base.save(folder/'result.json',result)
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    folder=Path(__file__).resolve().parent
    parser.add_argument('--game',type=Path,default=folder.parent)
    parser.add_argument('--spec',type=Path,default=folder)
    parser.add_argument('--attach',action='store_true')
    parser.add_argument('--check',action='store_true')
    try:print(json.dumps(run(parser.parse_args()),ensure_ascii=False))
    except (OSError,ValueError,RuntimeError) as err:
        print(str(err),file=sys.stderr)
        raise SystemExit(1)
