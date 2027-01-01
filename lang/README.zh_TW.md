<h1 align="center" style="text-align: center"><img src="../.github/banner.png" width="640" alt="MHGU Definitive Edition"></h1>
<p align="center" style="text-align: center"><b>Monster Hunter Generations Ultimate，我們都應得的週年紀念作</b></p>
<p align="center" style="text-align: center"><a href="../README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <a href="README.es.md">Español</a> · <a href="README.it.md">Italiano</a> · <a href="README.zh_CN.md">简体中文</a> · <b>繁體中文</b> · <a href="README.ko.md">한국어</a></p>
<p align="center" style="text-align: center"><a href="../../../releases/latest"><img src="https://img.shields.io/github/v/release/Scrimas/MHGU-Definitive-Edition?label=release" alt="Release"></a> <a href="../../../releases"><img src="https://img.shields.io/github/downloads/Scrimas/MHGU-Definitive-Edition/total" alt="Downloads"></a> <a href="https://discord.gg/9J4H4x8Fzc"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fdiscord.com%2Fapi%2Fv10%2Finvites%2F9J4H4x8Fzc&query=%24.guild.name&label=Discord&logo=discord&logoColor=white&color=5865f2" alt="Discord"></a> <a href="../LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-blue" alt="License: GPL-3.0-or-later"></a> <img src="https://img.shields.io/badge/MHGU-Switch%20v1.4-c0392b" alt="MHGU v1.4"> <img src="https://img.shields.io/badge/runs%20on-Ryujinx%20%7C%20yuzu%20%7C%20Eden%20%7C%20MHGU%20PC%20Recomp%20%7C%20Switch-555" alt="Runs on Ryujinx, yuzu, Eden, MHGU PC Recomp, Switch"></p>
<p align="center" style="text-align: center"><a href="../../../releases/latest"><b>下載</b></a> · <a href="#安裝">安裝</a> · <a href="#魔物">魔物</a> · <a href="#後續計畫">後續計畫</a> · <a href="../COMPATIBILITY.md">相容性</a> · <a href="#discord">Discord</a> · <a href="#參與貢獻">參與貢獻</a></p>

> 本文是[英文 README](../README.md) 的翻譯：兩者不一致時，以英文版為準。文中連結的文件皆為英文。哪句話讀起來怪怪的？歡迎送 PR 修正。

有沒有覺得 MHGU 作為週年紀念作還不夠熱鬧？這個模組就是來彌補這一點的：它把 MH4U 與 MH3U 裡大家喜愛卻被遺忘的魔物帶了回來，而且不是單純換皮。每隻魔物都用自己的招式戰鬥，並帶回自己的場地、音樂、任務、裝備與獵人筆記。

## 安裝

**簡單的方法**：從[最新版本](../../../releases/latest)下載 *MHGU Definitive Edition Installer*（Windows 用 `.exe`，Linux 用 `.AppImage`；PC 選 `x86_64`，ARM 裝置選 `arm64`，例如 Snapdragon 上的 Windows 或 Linux 掌機），然後執行。勾選要安裝模組的位置（Ryujinx、yuzu / Eden 及其分支、MHGU PC Recomp、Atmosphère SD 卡、任何資料夾），剩下的就交給它：下載模組、保持更新、移除模組，並且在更動任何存檔之前先做好備份。

<details>
<summary><b>手動的方法</b></summary>

1. 從[最新版本](../../../releases/latest)下載 `...-<version>-all-in-one.zip`。以後的版本如果一個 zip 裝不下，會分成幾個部分（`...-all-in-one.part1.zip`、`.part2.zip`……）：請全部下載。
2. 開啟遊戲的模組資料夾：
   - Ryujinx：在 MHGU 上按右鍵 > *Open Mods Directory*
   - yuzu / Eden：在 MHGU 上按右鍵 > *Open Mod Data Location*
3. 是要更新嗎？請先刪除舊的 `MHGU Definitive Edition` 資料夾：舊版本殘留的檔案會讓新版本出問題。
4. 把 zip 解壓縮到那裡（分成幾個部分時，逐一解壓縮）。最後會得到一個 `MHGU Definitive Edition` 資料夾。

</details>

> [!WARNING]
> - **移除模組之前，請先卸下模組的防具與武器**，否則遊戲會當掉。
> - **連線**：集會所裡的所有人都必須使用相同的版本。
> - **MHGU PC Recomp**：需要 0.22.4 或更新的版本。更舊的版本無法載入整個模組，其中一部分會在沒有任何提示的情況下失效。

還在用其他模組？[COMPATIBILITY.md](../COMPATIBILITY.md) 列出了哪些會衝突，哪些已確認可用。

## Discord

兩次發布之間，模組的大本營就在 [Discord 伺服器](https://discord.gg/9J4H4x8Fzc)：

- **消息**：公告、常見問題、安裝指南與魔物列表
- **協助**：卡住了就到 #install-help，出問題了就到 #bug-reports
- **狩獵**：到 #hunt-lfg 找隊友，在語音頻道一起狩獵，在 #clips-showcase 分享你最精彩的狩獵（還有最好笑的貓車）
- **點子**：想要的下一隻魔物，到 #monster-requests 告訴我們
- **Et pour mes Français :** un salon rien que pour vous mes chéris

## 魔物

<table>
<tr>
<td align="center"><img src="../.github/icons/Gogmazios.png" width="72" alt=""><br>巨戟龍</td>
<td align="center"><img src="../.github/icons/Dalamadur.png" width="72" alt=""><br>蛇王龍</td>
<td align="center"><img src="../.github/icons/Shah_Dalamadur.png" width="72" alt=""><br>蛇帝龍</td>
<td align="center"><img src="../.github/icons/Tigerstripe_Zamtrios.png" width="72" alt=""><br>虎鮫鯊</td>
<td align="center"><img src="../.github/icons/Stygian_Zinogre.png" width="72" alt=""><br>獄狼龍</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/Black_Gravios.png" width="72" alt=""><br>黑鎧龍</td>
<td align="center"><img src="../.github/icons/Monoblos.png" width="72" alt=""><br>一角龍</td>
<td align="center"><img src="../.github/icons/Tidal_Najarala.png" width="72" alt=""><br>水蛇龍</td>
<td align="center"><img src="../.github/icons/Shrouded_Nerscylla.png" width="72" alt=""><br>骸蜘蛛</td>
<td align="center"><img src="../.github/icons/Desert_Seltas_Queen.png" width="72" alt=""><br>沙漠重甲蟲</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/Desert_Seltas.png" width="72" alt=""><br>沙漠徹甲蟲</td>
<td align="center"><img src="../.github/icons/Crimson_Fatalis.png" width="72" alt=""><br>紅龍（4U）</td>
<td align="center"><img src="../.github/icons/Black_Diablos.png" width="72" alt=""><br>黑角龍</td>
<td align="center"><img src="../.github/icons/Blue_Yian_Kut-Ku.png" width="72" alt=""><br>青怪鳥</td>
<td align="center"><img src="../.github/icons/Red_Khezu.png" width="72" alt=""><br>赤電</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/Purple_Gypceros.png" width="72" alt=""><br>紫毒怪鳥</td>
<td align="center"><img src="../.github/icons/Pink_Rathian.png" width="72" alt=""><br>櫻火龍</td>
<td align="center"><img src="../.github/icons/Azure_Rathalos.png" width="72" alt=""><br>蒼火龍</td>
<td align="center"><img src="../.github/icons/Emerald_Congalala.png" width="72" alt=""><br>綠毛獸王</td>
<td align="center"><img src="../.github/icons/Berserk_Tetsucabra.png" width="72" alt=""><br>荒鬼蛙</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/Dahren_Mohran.png" width="72" alt=""><br>豪山龍</td>
<td align="center"><img src="../.github/icons/Rusted_Kushala_Daora.png" width="72" alt=""><br>鏽鋼龍</td>
<td align="center"><img src="../.github/icons/Ash_Kecha_Wacha.png" width="72" alt=""><br>白猿狐</td>
<td align="center"><img src="../.github/icons/Plum_Daimyo_Hermitaur.png" width="72" alt=""><br>紫大名蟹</td>
<td align="center"><img src="../.github/icons/Oroshi_Kirin.png" width="72" alt=""><br>霜麒麟</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/White_Monoblos.png" width="72" alt=""><br>白一角龍</td>
<td align="center"><img src="../.github/icons/Brute_Tigrex.png" width="72" alt=""><br>黑轟龍</td>
<td align="center"><img src="../.github/icons/Molten_Tigrex.png" width="72" alt=""><br>熔岩轟龍</td>
<td align="center"><img src="../.github/icons/Great_Jaggi.png" width="72" alt=""><br>狗龍王</td>
<td align="center"><img src="../.github/icons/Qurupeco.png" width="72" alt=""><br>彩鳥</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/Crimson_Qurupeco.png" width="72" alt=""><br>紅彩鳥</td>
<td align="center"><img src="../.github/icons/Frenzy.png" width="72" alt=""><br>狂龍魔物</td>
<td align="center"><img src="../.github/icons/Apex.png" width="72" alt=""><br>極限個體魔物</td>
</tr>
</table>

## 後續計畫

這份列表經常變動，最新內容請看[英文 README](../README.md#coming-next)。

想移植一隻魔物，不管在不在計畫之內？動手之前請先開一個 issue，免得兩位獵人剝取同一隻魔物。比起移植，更想狩獵牠？到 [Discord](https://discord.gg/9J4H4x8Fzc) 的 #monster-requests 許願吧。

## 參與貢獻

- **發現了 bug？** 請開一個 [issue](../../../issues)，寫明你的版本、發生了什麼事，並附上記錄檔。
- **修正問題或移植魔物**：先看 [CONTRIBUTING.md](../CONTRIBUTING.md)（環境設定、工作流程、規則），移植的話再看 [notes/porting-guide.md](../notes/porting-guide.md)。[ARCHITECTURE.md](../ARCHITECTURE.md) 說明儲存庫裡什麼東西放在哪裡，以及模組如何運作。
- **改進安裝程式**：只用 Rust，不需要遊戲檔案：[installer/README.md](../installer/README.md)。

建置可在 **Linux 與 Windows** 上進行，需要 Python 3.11+、LLVM（clang、lld）、ffmpeg、opus 與大約 30 GB 的磁碟空間；`tools/doctor.py` 會檢查你的電腦，告訴你還缺什麼。

## 致謝

- [@Rukasu1609](https://github.com/Rukasu1609)：移植了 24 隻魔物，從黑鎧龍到狗龍王
- [@jM5557](https://github.com/jM5557)：對 yuzu、Eden 及其他基於 yuzu 的模擬器的支援
- [Jeremiah V10](https://fanonmonsterhunter.fandom.com/wiki/User:Jeremiah_V10)：紅龍的圖示

詳細資訊請見 [CREDITS.md](../CREDITS.md)。

## 授權條款

GNU 通用公共授權條款 v3.0 或更新版本（GPL-3.0-or-later）：你可以依據該授權條款第 3 版，或自行選擇任何更新的版本，再散布與修改本專案。詳見 [LICENSE](../LICENSE)。遊戲資料與素材歸其擁有者所有，不在本授權條款的範圍內。
