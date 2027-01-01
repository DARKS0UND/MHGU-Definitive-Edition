<h1 align="center" style="text-align: center"><img src="../.github/banner.png" width="640" alt="MHGU Definitive Edition"></h1>
<p align="center" style="text-align: center"><b>Monster Hunter Generations Ultimate, 우리 모두가 누려야 마땅했던 기념작</b></p>
<p align="center" style="text-align: center"><a href="../README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <a href="README.es.md">Español</a> · <a href="README.it.md">Italiano</a> · <a href="README.zh_CN.md">简体中文</a> · <a href="README.zh_TW.md">繁體中文</a> · <b>한국어</b></p>
<p align="center" style="text-align: center"><a href="../../../releases/latest"><img src="https://img.shields.io/github/v/release/Scrimas/MHGU-Definitive-Edition?label=release" alt="Release"></a> <a href="../../../releases"><img src="https://img.shields.io/github/downloads/Scrimas/MHGU-Definitive-Edition/total" alt="Downloads"></a> <a href="https://discord.gg/9J4H4x8Fzc"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fdiscord.com%2Fapi%2Fv10%2Finvites%2F9J4H4x8Fzc&query=%24.guild.name&label=Discord&logo=discord&logoColor=white&color=5865f2" alt="Discord"></a> <a href="../LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-blue" alt="License: GPL-3.0-or-later"></a> <img src="https://img.shields.io/badge/MHGU-Switch%20v1.4-c0392b" alt="MHGU v1.4"> <img src="https://img.shields.io/badge/runs%20on-Ryujinx%20%7C%20yuzu%20%7C%20Eden%20%7C%20MHGU%20PC%20Recomp%20%7C%20Switch-555" alt="Runs on Ryujinx, yuzu, Eden, MHGU PC Recomp, Switch"></p>
<p align="center" style="text-align: center"><a href="../../../releases/latest"><b>다운로드</b></a> · <a href="#설치">설치</a> · <a href="#몬스터">몬스터</a> · <a href="#앞으로의-계획">앞으로의 계획</a> · <a href="../COMPATIBILITY.md">호환성</a> · <a href="#discord">Discord</a> · <a href="#기여하기">기여하기</a></p>

> 이 문서는 [영어 README](../README.md)의 번역본입니다. 내용이 서로 다르면 영어 원문이 우선합니다. 링크된 문서는 모두
> 영어입니다. 어색한 문장을 찾으셨나요? PR로 고쳐 주시면 환영합니다.

MHGU가 기념작치고는 잔치 분위기가 좀 부족하다고 느낀 적 있으신가요? 이 모드가 그 아쉬움을 채워 드립니다. 모두가
사랑하지만 잊혀 버린 MH4U와 MH3U의 몬스터들을 다시 데려오며, 단순히 색만 바꾼 것이 아닙니다. 몬스터마다 자신만의
움직임으로 싸우고, 전용 필드와 음악, 퀘스트, 장비, 헌터 노트까지 함께 가지고 돌아옵니다.

## 설치

**쉬운 방법:** [최신 릴리스](../../../releases/latest)에서 *MHGU Definitive Edition Installer*를 받아 실행하세요
(Windows는 `.exe`, Linux는 `.AppImage`. PC는 `x86_64`, Snapdragon용 Windows나 Linux 휴대용 게임기 같은 ARM 기기는
`arm64`). 모드를 설치할 위치(Ryujinx, yuzu / Eden과 그 포크, MHGU PC Recomp, Atmosphère SD 카드, 원하는 폴더)에
체크하면 나머지는 알아서 해 줍니다. 모드를 내려받고, 최신 상태로 유지하고, 제거도 해 주며, 세이브를 건드리기 전에는
반드시 백업합니다.

<details>
<summary><b>수동으로 설치하는 방법</b></summary>

1. [최신 릴리스](../../../releases/latest)에서 `...-<version>-all-in-one.zip`을 받으세요. 앞으로 zip 하나에 담기 어려울
   만큼 큰 릴리스는 여러 파일(`...-all-in-one.part1.zip`, `.part2.zip`...)로 나뉘어 올라옵니다. 그때는 모두 받으세요.
2. 게임의 모드 폴더를 여세요.
   - Ryujinx: MHGU를 마우스 오른쪽 버튼으로 클릭 > *Open Mods Directory*
   - yuzu / Eden: MHGU를 마우스 오른쪽 버튼으로 클릭 > *Open Mod Data Location*
3. 업데이트하시나요? 먼저 기존 `MHGU Definitive Edition` 폴더를 삭제하세요. 이전 릴리스의 파일이 남아 있으면 새 릴리스가
   제대로 작동하지 않습니다.
4. 그 폴더에 zip을 푸세요(여러 파일이면 하나씩 차례로). `MHGU Definitive Edition` 폴더 하나가 생깁니다.

</details>

> [!WARNING]
> - **모드를 제거하기 전에 모드의 방어구와 무기를 모두 해제하세요.** 그러지 않으면 게임이 강제 종료됩니다.
> - **온라인:** 같은 방에 있는 모두가 같은 릴리스를 써야 합니다.
> - **MHGU PC Recomp:** 0.22.4 이상이 필요합니다. 그보다 오래된 버전은 모드 전체를 불러오지 못해, 일부 기능이 아무런 알림
>   없이 작동하지 않습니다.

다른 모드도 함께 쓰시나요? 충돌하는 모드와 정상 작동이 확인된 모드는 [COMPATIBILITY.md](../COMPATIBILITY.md)에 정리되어
있습니다.

## Discord

릴리스와 릴리스 사이에 모드가 살아 숨 쉬는 곳이 바로 [Discord 서버](https://discord.gg/9J4H4x8Fzc)입니다.

- **소식:** 공지, FAQ, 설치 가이드, 몬스터 목록
- **도움:** 막혔을 때는 #install-help, 문제가 생겼을 때는 #bug-reports
- **수렵:** 파티를 찾는 #hunt-lfg, 함께 사냥하는 음성 채널, 최고의 수렵(그리고 가장 웃긴 수레) 장면을 자랑하는
  #clips-showcase
- **아이디어:** 다음에 만나고 싶은 몬스터는 #monster-requests
- **Et pour mes Français :** un salon rien que pour vous mes chéris

## 몬스터

<table>
<tr>
<td align="center"><img src="../.github/icons/Gogmazios.png" width="72" alt=""><br>고그마지오스</td>
<td align="center"><img src="../.github/icons/Dalamadur.png" width="72" alt=""><br>다라 아마듈라</td>
<td align="center"><img src="../.github/icons/Shah_Dalamadur.png" width="72" alt=""><br>다라 아마듈라 아종</td>
<td align="center"><img src="../.github/icons/Tigerstripe_Zamtrios.png" width="72" alt=""><br>자보아자길 아종</td>
<td align="center"><img src="../.github/icons/Stygian_Zinogre.png" width="72" alt=""><br>진오우거 아종</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/Black_Gravios.png" width="72" alt=""><br>그라비모스 아종</td>
<td align="center"><img src="../.github/icons/Monoblos.png" width="72" alt=""><br>모노블로스</td>
<td align="center"><img src="../.github/icons/Tidal_Najarala.png" width="72" alt=""><br>가라라아자라 아종</td>
<td align="center"><img src="../.github/icons/Shrouded_Nerscylla.png" width="72" alt=""><br>네르스큐라 아종</td>
<td align="center"><img src="../.github/icons/Desert_Seltas_Queen.png" width="72" alt=""><br>게넬 셀타스 아종</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/Desert_Seltas.png" width="72" alt=""><br>아르셀타스 아종</td>
<td align="center"><img src="../.github/icons/Crimson_Fatalis.png" width="72" alt=""><br>홍룡 밀라보레아스 (4U)</td>
<td align="center"><img src="../.github/icons/Black_Diablos.png" width="72" alt=""><br>디아블로스 아종</td>
<td align="center"><img src="../.github/icons/Blue_Yian_Kut-Ku.png" width="72" alt=""><br>얀쿡크 아종</td>
<td align="center"><img src="../.github/icons/Red_Khezu.png" width="72" alt=""><br>푸루푸루 아종</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/Purple_Gypceros.png" width="72" alt=""><br>게리오스 아종</td>
<td align="center"><img src="../.github/icons/Pink_Rathian.png" width="72" alt=""><br>리오레이아 아종</td>
<td align="center"><img src="../.github/icons/Azure_Rathalos.png" width="72" alt=""><br>리오레우스 아종</td>
<td align="center"><img src="../.github/icons/Emerald_Congalala.png" width="72" alt=""><br>바바콩가 아종</td>
<td align="center"><img src="../.github/icons/Berserk_Tetsucabra.png" width="72" alt=""><br>테츠카브라 아종</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/Dahren_Mohran.png" width="72" alt=""><br>다렌 모란</td>
<td align="center"><img src="../.github/icons/Rusted_Kushala_Daora.png" width="72" alt=""><br>녹슨 크샬다오라</td>
<td align="center"><img src="../.github/icons/Ash_Kecha_Wacha.png" width="72" alt=""><br>케차와차 아종</td>
<td align="center"><img src="../.github/icons/Plum_Daimyo_Hermitaur.png" width="72" alt=""><br>다이묘자자미 아종</td>
<td align="center"><img src="../.github/icons/Oroshi_Kirin.png" width="72" alt=""><br>키린 아종</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/White_Monoblos.png" width="72" alt=""><br>모노블로스 아종</td>
<td align="center"><img src="../.github/icons/Brute_Tigrex.png" width="72" alt=""><br>티가렉스 아종</td>
<td align="center"><img src="../.github/icons/Molten_Tigrex.png" width="72" alt=""><br>티가렉스 희소종</td>
<td align="center"><img src="../.github/icons/Great_Jaggi.png" width="72" alt=""><br>도스재기</td>
<td align="center"><img src="../.github/icons/Qurupeco.png" width="72" alt=""><br>쿠르페코</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/Crimson_Qurupeco.png" width="72" alt=""><br>쿠르페코 아종</td>
<td align="center"><img src="../.github/icons/Frenzy.png" width="72" alt=""><br>광룡화 몬스터</td>
<td align="center"><img src="../.github/icons/Apex.png" width="72" alt=""><br>극한 개체 몬스터</td>
</tr>
</table>

## 앞으로의 계획

이 목록은 자주 바뀝니다. 최신 내용은 [영어 README](../README.md#coming-next)에서 확인하세요.

계획에 있든 없든 직접 이식해 보고 싶은 몬스터가 있나요? 헌터 둘이서 같은 몬스터를 갈무리하는 일이 없도록, 시작하기 전에
이슈를 열어 주세요. 이식보다는 사냥이 좋으시다고요? [Discord](https://discord.gg/9J4H4x8Fzc)의 #monster-requests에
요청해 주세요.

## 기여하기

- **버그를 찾으셨나요?** 사용 중인 릴리스, 발생한 문제, 로그를 적어 [이슈](../../../issues)를 열어 주세요.
- **버그를 고치거나 몬스터를 이식하려면:** [CONTRIBUTING.md](../CONTRIBUTING.md)(환경 설정, 작업 방식, 규칙)를 읽고,
  이식이라면 이어서 [notes/porting-guide.md](../notes/porting-guide.md)를 보세요.
  [ARCHITECTURE.md](../ARCHITECTURE.md)에는 저장소의 구조와 모드의 작동 방식이 정리되어 있습니다.
- **설치 프로그램을 개선하려면:** Rust만 쓰며 게임 파일은 필요 없습니다. [installer/README.md](../installer/README.md)를
  보세요.

빌드는 **Linux와 Windows**에서 됩니다. Python 3.11+, LLVM(clang, lld), ffmpeg, opus와 약 30 GB의 디스크 공간이
필요하며, `tools/doctor.py`가 컴퓨터를 점검해 빠진 것을 알려 줍니다.

## 크레딧

- [@Rukasu1609](https://github.com/Rukasu1609): 그라비모스 아종부터 도스재기까지, 몬스터 24종 이식
- [@jM5557](https://github.com/jM5557): yuzu, Eden 및 기타 yuzu 기반 에뮬레이터 지원
- [Jeremiah V10](https://fanonmonsterhunter.fandom.com/wiki/User:Jeremiah_V10): 홍룡 밀라보레아스 아이콘

자세한 내용은 [CREDITS.md](../CREDITS.md)에 있습니다.

## 라이선스

GNU General Public License v3.0 이상(GPL-3.0-or-later): 이 라이선스의 버전 3 또는 원하는 경우 그 이후 버전에 따라 이
프로젝트를 재배포하고 수정할 수 있습니다. [LICENSE](../LICENSE)를 참고하세요. 게임 데이터와 에셋은 원래 소유자의 것이며 이
라이선스의 적용을 받지 않습니다.
