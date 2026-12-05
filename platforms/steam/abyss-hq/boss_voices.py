"""설치된 보스 음성을 클리셰X4의 검증된 개전 재생 기능에 연결한다."""
from pathlib import Path
from hashlib import sha256
import base_launcher as base


def check_files(directory, game):
    rows=base.read(Path(directory)/'boss_voices.json')['files']
    for row in rows:
        if sha256((game/row['relative_path']).read_bytes()).hexdigest()!=row['output_sha256']:
            raise ValueError('미국판 보스 음성 파일을 확인해 주세요. '+row['relative_path'])
    return len(rows)


def enable(directory, settings, pid):
    from scripts import steam_audio_runtime
    config=base.read(Path(directory)/'boss_voices.json')
    rows=config['files']
    requirements={row['relative_path']:row['output_sha256'] for row in rows}
    (settings/'audio').mkdir(exist_ok=True)
    base.save(settings/'audio/independent_verification.json',config['reference_check'])
    base.save(settings/'audio_builds.json',rows)
    base.save(settings/'audio_runtime.json',{'installed_requirements':requirements})
    result=steam_audio_runtime.apply()
    if not result.get('active') or result['pid']!=pid or result['installed_files']!=len(rows):
        raise RuntimeError('미국판 보스 개전 음성을 시작할 수 없습니다.')
    return True
