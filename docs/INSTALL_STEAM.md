# Steam판 설치와 복원

Windows용 **Mega Man X Legacy Collection 1**이 필요합니다. 검사한 게임은 Steam 앱 `743890`, 빌드 `21253628`입니다. 컬렉션에서 X4를 한 번 실행할 수 있는지 확인한 뒤 게임을 종료하세요. 별도 플레이 사본에는 약 3GB의 빈 공간이 필요합니다. [Steam 상점](https://store.steampowered.com/app/743890/)

## 처음 설치할 때

1. 릴리스의 **AbyssX4_Steam_1.1.5.zip**을 다운로드하고 ZIP 전체를 한 폴더에 풉니다. `AbyssX4.exe`, `patches.zip`, `설치목록.json`이 같은 곳에 있어야 합니다. [플레이용 ZIP 다운로드](https://github.com/MelissaJSM/AbyssX4/releases/download/v1.1.5/AbyssX4_Steam_1.1.5.zip)
2. `AbyssX4.exe`를 실행합니다. **순정 게임 폴더**에는 Steam이 설치한 컬렉션 폴더를, **플레이 사본 폴더**에는 별도의 빈 폴더를 지정합니다. 순정 경로는 Steam 라이브러리에서 게임을 우클릭하고 **관리 → 로컬 파일 탐색**으로 열 수 있습니다.
3. **통합 설치**가 끝나면 Steam에 로그인한 상태에서 **게임 실행**을 누릅니다.
4. 컬렉션에서 X4에 커서를 두고 **X 키**를 눌러 판본을 고릅니다. **English US**는 토아·랑, **Japanese**는 히요리·메리입니다. X4 타이틀 화면에서는 **스페이스**나 **Z**로 들어갑니다. 판본을 다시 바꾸려면 컬렉션으로 돌아옵니다.

## 갱신과 순정 복원

- **갱신** · 새 배포 ZIP을 별도 폴더에 전부 풉니다. 새 설치기에서 기존 플레이 사본 폴더를 선택하고 **통합 설치**를 누릅니다.
- **순정 복원** · 게임을 종료하고 설치기에서 해당 플레이 사본을 선택한 뒤 **순정 복원**을 누릅니다. 설치기는 지정된 사본에 변경 사항을 적용합니다.
- **세이브** · 실제 플레이와 자동 저장에는 평소 쓰는 Steam 프로필이 사용됩니다. 기존 진행 상황을 보관하려면 플레이 전에 개인 세이브를 백업하세요.

## 다운로드 확인

다운로드한 ZIP의 SHA-256을 같은 릴리스의 `SHA256SUMS.txt`와 비교할 수 있습니다. PowerShell에서 ZIP이 있는 폴더를 열고 다음 명령을 실행하세요. [릴리스 첨부 파일](https://github.com/MelissaJSM/AbyssX4/releases/tag/v1.1.5)

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\AbyssX4_Steam_1.1.5.zip
```

1.1.5 ZIP의 SHA-256은 `9e051587fac882763790b3c3546dbfaf9bc9665a7c19efcf2494c7f618c25c1a`입니다.
