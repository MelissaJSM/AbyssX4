# Steam 실행기 소스

`platforms/steam/`에는 1.1.8 배포본의 `source_review.zip`에 들어 있는 Python 파일 25개와 설치 목록, 배포 패치의 SHA-256을 담은 `release_seal.json`이 있습니다. [공개 소스](../platforms/steam) · [Steam 배포본](https://github.com/MelissaJSM/AbyssX4/releases/tag/v1.1.8)

| 파일 | 역할 |
| --- | --- |
| `abyss_release.py` | 설치·실행·복원 GUI와 명령줄 진입점 |
| `abyss_copy.py` | 플레이 사본 생성, 파일 지문 확인과 복원 |
| `abyss_delta.py` | 순정 입력과 배포 차분으로 설치 파일 재생성 |
| `abyss_player.py`, `abyss_native_path.py` | Windows 게임 실행과 한글 경로 처리 |
| `abyss-hq/` | 게임 안의 판본·초상화·대사·음향 표시를 연결하는 실행 코드 |

## 설치기를 소스로 실행하기

Windows의 Python 3.13과 Tk를 사용합니다. 다음 명령은 저장소 루트에서 실행하세요. 설치에 쓸 때는 위 릴리스의 플레이용 ZIP에서 `patches.zip`을 꺼내 `platforms/steam/`에 넣어 주세요.

```powershell
cd platforms/steam
py -3.13 -B abyss_release.py --help
py -3.13 -B abyss_release.py
```

## 설치기 빌드

배포에 사용한 환경은 CPython 3.13.14와 PyInstaller 6.22.3입니다. `platforms/steam/`에서 실행하면 `dist/AbyssX4.exe`가 생성됩니다. 실행 파일을 사용할 때 같은 폴더에 해당 버전의 `설치목록.json`과 `patches.zip`을 함께 둡니다.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install PyInstaller==6.22.3
.\.venv\Scripts\python -m PyInstaller --noconfirm --noupx --onefile --console --log-level WARN --name AbyssX4 --hide-console hide-early --add-data "release_seal.json;." abyss_release.py
```

설치기가 사용하는 파일별 지문은 목록에, 플레이용 ZIP의 지문은 릴리스 명세에 있습니다. 설치기에서 순정 Steam 파일을 읽고 배포 차분을 조합해 별도 사본을 만듭니다. [설치 목록](../platforms/steam/설치목록.json) · [릴리스 명세](../release-manifest.json) · [배포 검수](VALIDATION.md)

배포 ZIP과 내부 파일 14개의 SHA-256은 Python 3.11 이상에서 직접 검사할 수 있습니다. 저장소 루트에서 `python tools/verify_release.py <다운로드한 ZIP 경로>`를 실행하세요. [검사 도구](../tools/verify_release.py)
