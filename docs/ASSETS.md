# 어비스X4 원화와 도트

트레일러의 네 캐릭터 소개 장면은 1.1.5 실제 플레이 영상에서 뽑았습니다. 아래는 화면을 만드는 데 사용한 원화와 제작 단계에서 동작을 대조한 시트입니다. 게임에서는 프레임 조립, 인덱스 팔레트, 파츠 상태에 따라 표시가 달라집니다. [트레일러](https://youtu.be/x8h-JcbRhfE) · [실제 화면 모음](../assets/showcase)

| 그림 | 수록 내용 |
| --- | --- |
| [캐릭터 선택](../assets/art/selection) | 토아·랑·히요리·메리의 선택 원화 |
| [일시정지](../assets/art/pause) | 네 사람의 기본 초상화와 파츠·재킷·수영복·블랙 메리 변형 |
| [무기와 기술 습득](../assets/art/acquisition) | 보스를 격파한 뒤의 네 캐릭터 원화 |
| [일본판 타이틀 등장](../assets/art/jp-intro) | 시작 화면을 가로지르는 히요리와 메리 |
| [로고와 배너](../assets/art/title) | 어비스X4 로고 벡터와 컬렉션 배너 |

## 필드 동작

| 인물 | 노멀 제작 프레임 | 변형과 동작을 비교한 시트 |
| --- | --- | --- |
| 시즈키 토아 | [샷건과 이동](../assets/sprites/toa/normal) | [한복](../assets/sheets/toa-hanbok.png) · [수영복](../assets/sheets/toa-swim.png) · [사다리와 호버](../assets/sheets/toa-ladder-hover.png) |
| 하나요 히요리 | [유령불과 이동](../assets/sprites/hiyori/normal) | [한복](../assets/sheets/hiyori-hanbok.png) · [재킷](../assets/sheets/hiyori-jacket.png) · [수영복](../assets/sheets/hiyori-swim.png) |
| 코가네 랑 | [도깨비방망이와 기술](../assets/sprites/rang/normal) | [랑과 백호 랑의 탑승 자세](../assets/sheets/rang-rides.png) |
| 토키노 메리 | [마리오네트 곰인형과 기술](../assets/sprites/mary/normal) | [메리와 블랙 메리](../assets/sheets/mary-costumes.png) |

토아와 히요리의 노멀 제작 자료는 각각 206장입니다. 랑과 메리는 일반 동작·특수기·효과를 합쳐 각각 484장입니다. 각 파일은 작업 당시의 픽셀 크기와 팔레트를 보존했습니다. 도트와 원화의 이용 조건은 권리 안내를 확인하세요. [이용 조건](../LICENSE.md)

## 헌터베이스와 무기 효과

헌터베이스 시트는 128×128픽셀 한 칸마다 게임 프레임 한 장을 담습니다. 가로는 게임의 자세 순서이며, 세로는 착장별로 한 줄입니다. 토아·히요리는 노멀, 획득한 한복 파츠 조합 15종, 재킷 수영복, 재킷을 벗은 수영복 순서입니다. 랑·메리는 노멀과 변신 두 줄입니다. [토아](../assets/sheets/hunter-base/toa.png) · [히요리](../assets/sheets/hunter-base/hiyori.png) · [랑](../assets/sheets/hunter-base/rang.png) · [메리](../assets/sheets/hunter-base/mary.png)

충전 시트는 왼쪽 위부터 가로로 읽습니다. 처음 10칸은 흡수 입자, 마지막 4칸은 캐릭터 주위의 빛무리입니다. 랑과 메리의 검기 PNG는 각 캐릭터의 노멀 제작 자료에서 동작에 따라 `effects`, `special/effects`, `common/effects`에 나뉩니다. [토아 충전 시트](../assets/sheets/toa-charge.png) · [히요리 충전 시트](../assets/sheets/hiyori-charge.png) · [검기와 몸 동작 비교](../assets/showcase/weapon-sweeps.png)
