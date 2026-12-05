"""동봉한 클리셰X4 Steam 2.0의 한글 표시와 복장 선택 기능을 같은 게임 사본에서 시작한다."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import base_launcher as base


def run(args):
    directory=args.spec.resolve(strict=True)
    game=args.game.resolve(strict=True)
    profile=base.read(directory/'story.json')
    prefix='nativeDX10/X4/romPC/'
    for name,expected in profile['resources'].items():
        if Path(name).name!=name or not name.endswith('.arc'):
            raise ValueError('잘못된 리소스 이름')
        if sha256((game/prefix/name).read_bytes()).hexdigest()!=expected:
            raise ValueError('한글판 조합을 확인해 주세요. '+name)
    result=base.run(args)
    if args.check:
        return {**result,'한글판 자원':len(profile['resources'])}
    import release_paths
    from scripts import steam_title_position
    settings=release_paths.ROOT/'work/steam_port_20261109'
    with base.session_lock(release_paths.ROOT/'session.lock'):
        for name in ('dialogue_display_patch','dialogue_runtime_patch'):
            record=base.read(directory/'language'/(name+'.json'))
            record['installed_requirements']={rel:profile['resources'][Path(rel).name] for rel in record['installed_requirements']}
            base.save(settings/(name+'.json'),record)
        korean=steam_title_position.apply()
        if korean['pid']!=result['pid'] or len(korean['dialogue_code_patches'])!=4 or len(korean['loading_data_patches'])!=4:
            raise RuntimeError('한글 대화와 로딩을 적용할 수 없습니다.')
        result['한글']=True
        if profile.get('zero_palettes'):
            from scripts import steam_dialogue_outfits
            registered=base.read(settings/'portrait_builds.json')
            base.save(settings/'dialogue_variant_runtime.json',dict(zero_palettes=profile['zero_palettes'],
                installed_requirements={prefix+r['target_arc']:r['output_sha256'] for r in registered}))
            variants=steam_dialogue_outfits.apply()
            if not variants['active'] or variants['pid']!=result['pid']:
                raise RuntimeError('대화창의 장비 복장을 적용할 수 없습니다.')
            result['대화 복장']=True
        base.save(settings/'result.json',result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    folder=Path(__file__).resolve().parent
    parser.add_argument('--game',type=Path,default=folder.parent)
    parser.add_argument('--spec',type=Path,default=folder)
    parser.add_argument('--attach',action='store_true')
    parser.add_argument('--check',action='store_true')
    try:
        print(json.dumps(run(parser.parse_args()),ensure_ascii=False))
    except (OSError,ValueError,RuntimeError) as error:
        print(str(error),file=sys.stderr)
        raise SystemExit(1)
