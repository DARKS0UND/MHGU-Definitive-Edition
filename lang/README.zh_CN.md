<h1 align="center" style="text-align: center"><img src="../.github/banner.png" width="640" alt="MHGU Definitive Edition"></h1>
<p align="center" style="text-align: center"><b>Monster Hunter Generations Ultimate，我们都应得的周年纪念作</b></p>
<p align="center" style="text-align: center"><a href="../README.md">English</a> · <a href="README.fr.md">Français</a> · <a href="README.de.md">Deutsch</a> · <a href="README.es.md">Español</a> · <a href="README.it.md">Italiano</a> · <b>简体中文</b> · <a href="README.zh_TW.md">繁體中文</a> · <a href="README.ko.md">한국어</a></p>
<p align="center" style="text-align: center"><a href="../../../releases/latest"><img src="https://img.shields.io/github/v/release/Scrimas/MHGU-Definitive-Edition?label=release" alt="Release"></a> <a href="../../../releases"><img src="https://img.shields.io/github/downloads/Scrimas/MHGU-Definitive-Edition/total" alt="Downloads"></a> <a href="https://discord.gg/9J4H4x8Fzc"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fdiscord.com%2Fapi%2Fv10%2Finvites%2F9J4H4x8Fzc&query=%24.guild.name&label=Discord&logo=discord&logoColor=white&color=5865f2" alt="Discord"></a> <a href="../LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-blue" alt="License: GPL-3.0-or-later"></a> <img src="https://img.shields.io/badge/MHGU-Switch%20v1.4-c0392b" alt="MHGU v1.4"> <img src="https://img.shields.io/badge/runs%20on-Ryujinx%20%7C%20yuzu%20%7C%20Eden%20%7C%20MHGU%20PC%20Recomp%20%7C%20Switch-555" alt="Runs on Ryujinx, yuzu, Eden, MHGU PC Recomp, Switch"></p>
<p align="center" style="text-align: center"><a href="../../../releases/latest"><b>下载</b></a> · <a href="#安装">安装</a> · <a href="#怪物">怪物</a> · <a href="#后续计划">后续计划</a> · <a href="../COMPATIBILITY.md">兼容性</a> · <a href="#discord">Discord</a> · <a href="#参与贡献">参与贡献</a></p>

> 本文是[英文 README](../README.md) 的翻译：两者不一致时，以英文版为准。文中链接的文档均为英文。哪句话读着别扭？欢迎提交 PR 修正。

有没有觉得 MHGU 作为周年纪念作还不够热闹？这个模组就是来弥补这一点的：它把 MH4U 和 MH3U 里大家喜爱却被遗忘的怪物带了回来，而且不是简单换皮。每只怪物都用自己的招式战斗，并带回自己的场地、音乐、任务、装备和猎人笔记。

## 安装

**简单的方法**：从[最新版本](../../../releases/latest)下载 *MHGU Definitive Edition Installer*（Windows 用 `.exe`，Linux 用 `.AppImage`；PC 选 `x86_64`，ARM 设备选 `arm64`，例如 Snapdragon 上的 Windows 或 Linux 掌机），然后运行。勾选要安装模组的位置（Ryujinx、yuzu / Eden 及其分支、MHGU PC Recomp、Atmosphère SD 卡、任意文件夹），剩下的就交给它：下载模组、保持更新、卸载模组，并且在改动任何存档之前先做好备份。

<details>
<summary><b>手动的方法</b></summary>

1. 从[最新版本](../../../releases/latest)下载 `...-<version>-all-in-one.zip`。以后的版本如果一个 zip 装不下，会分成几个部分（`...-all-in-one.part1.zip`、`.part2.zip`……）：请全部下载。
2. 打开游戏的模组文件夹：
   - Ryujinx：右键点击 MHGU > *Open Mods Directory*
   - yuzu / Eden：右键点击 MHGU > *Open Mod Data Location*
3. 是在更新？请先删除旧的 `MHGU Definitive Edition` 文件夹：旧版本残留的文件会让新版本出问题。
4. 把 zip 解压到那里（分成几个部分时，逐个解压）。最后会得到一个 `MHGU Definitive Edition` 文件夹。

</details>

> [!WARNING]
> - **卸载模组之前，请先卸下模组的防具和武器**，否则游戏会崩溃。
> - **联机**：集会所里的所有人都需要使用相同的版本。
> - **MHGU PC Recomp**：需要 0.22.4 或更高版本。更早的版本无法加载整个模组，其中一部分会在没有任何提示的情况下失效。

还在用别的模组？[COMPATIBILITY.md](../COMPATIBILITY.md) 列出了哪些会冲突，哪些已确认可用。

## Discord

两次发布之间，模组的大本营就在 [Discord 服务器](https://discord.gg/9J4H4x8Fzc)：

- **消息**：公告、常见问题、安装指南和怪物列表
- **帮助**：卡住了去 #install-help，出问题了去 #bug-reports
- **狩猎**：去 #hunt-lfg 找队友，在语音频道一起狩猎，在 #clips-showcase 分享你最精彩的狩猎（还有最搞笑的猫车）
- **点子**：想要的下一只怪物，去 #monster-requests 告诉我们
- **Et pour mes Français :** un salon rien que pour vous mes chéris

## 怪物

<table>
<tr>
<td align="center"><img src="../.github/icons/Gogmazios.png" width="72" alt=""><br>巨戟龙</td>
<td align="center"><img src="../.github/icons/Dalamadur.png" width="72" alt=""><br>蛇王龙</td>
<td align="center"><img src="../.github/icons/Shah_Dalamadur.png" width="72" alt=""><br>蛇帝龙</td>
<td align="center"><img src="../.github/icons/Tigerstripe_Zamtrios.png" width="72" alt=""><br>变形虎鲨</td>
<td align="center"><img src="../.github/icons/Stygian_Zinogre.png" width="72" alt=""><br>狱狼龙</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/Black_Gravios.png" width="72" alt=""><br>黑铠龙</td>
<td align="center"><img src="../.github/icons/Monoblos.png" width="72" alt=""><br>一角龙</td>
<td align="center"><img src="../.github/icons/Tidal_Najarala.png" width="72" alt=""><br>水蛇龙</td>
<td align="center"><img src="../.github/icons/Shrouded_Nerscylla.png" width="72" alt=""><br>骸蜘蛛</td>
<td align="center"><img src="../.github/icons/Desert_Seltas_Queen.png" width="72" alt=""><br>沙漠重甲虫</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/Desert_Seltas.png" width="72" alt=""><br>沙漠穿甲虫</td>
<td align="center"><img src="../.github/icons/Crimson_Fatalis.png" width="72" alt=""><br>红龙（4U）</td>
<td align="center"><img src="../.github/icons/Black_Diablos.png" width="72" alt=""><br>黑角龙</td>
<td align="center"><img src="../.github/icons/Blue_Yian_Kut-Ku.png" width="72" alt=""><br>青怪鸟</td>
<td align="center"><img src="../.github/icons/Red_Khezu.png" width="72" alt=""><br>赤电</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/Purple_Gypceros.png" width="72" alt=""><br>紫毒怪鸟</td>
<td align="center"><img src="../.github/icons/Pink_Rathian.png" width="72" alt=""><br>樱火龙</td>
<td align="center"><img src="../.github/icons/Azure_Rathalos.png" width="72" alt=""><br>苍火龙</td>
<td align="center"><img src="../.github/icons/Emerald_Congalala.png" width="72" alt=""><br>绿毛兽王</td>
<td align="center"><img src="../.github/icons/Berserk_Tetsucabra.png" width="72" alt=""><br>荒鬼蛙</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/Dahren_Mohran.png" width="72" alt=""><br>豪山龙</td>
<td align="center"><img src="../.github/icons/Rusted_Kushala_Daora.png" width="72" alt=""><br>锈钢龙</td>
<td align="center"><img src="../.github/icons/Ash_Kecha_Wacha.png" width="72" alt=""><br>白猿狐</td>
<td align="center"><img src="../.github/icons/Plum_Daimyo_Hermitaur.png" width="72" alt=""><br>紫盾蟹</td>
<td align="center"><img src="../.github/icons/Oroshi_Kirin.png" width="72" alt=""><br>霜麒麟</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/White_Monoblos.png" width="72" alt=""><br>白一角龙</td>
<td align="center"><img src="../.github/icons/Brute_Tigrex.png" width="72" alt=""><br>黑轰龙</td>
<td align="center"><img src="../.github/icons/Molten_Tigrex.png" width="72" alt=""><br>熔岩轰龙</td>
<td align="center"><img src="../.github/icons/Great_Jaggi.png" width="72" alt=""><br>狗龙王</td>
<td align="center"><img src="../.github/icons/Qurupeco.png" width="72" alt=""><br>彩鸟</td>
</tr>
<tr>
<td align="center"><img src="../.github/icons/Crimson_Qurupeco.png" width="72" alt=""><br>红彩鸟</td>
<td align="center"><img src="../.github/icons/Frenzy.png" width="72" alt=""><br>狂龙怪物</td>
<td align="center"><img src="../.github/icons/Apex.png" width="72" alt=""><br>极限个体怪物</td>
</tr>
</table>

## 后续计划

这份列表经常变动，最新内容请看[英文 README](../README.md#coming-next)。

想移植一只怪物，不管在不在计划之内？动手之前请先开一个 issue，免得两位猎人剥取同一只怪物。比起移植，更想狩猎它？到 [Discord](https://discord.gg/9J4H4x8Fzc) 的 #monster-requests 许愿吧。

## 参与贡献

- **发现了 bug？** 请开一个 [issue](../../../issues)，写明你的版本、发生了什么，并附上日志。
- **修复问题或移植怪物**：先看 [CONTRIBUTING.md](../CONTRIBUTING.md)（环境搭建、工作流程、规则），移植的话再看 [notes/porting-guide.md](../notes/porting-guide.md)。[ARCHITECTURE.md](../ARCHITECTURE.md) 说明仓库里什么东西放在哪里，以及模组如何运作。
- **改进安装程序**：只用 Rust，不需要游戏文件：[installer/README.md](../installer/README.md)。

构建可在 **Linux 和 Windows** 上进行，需要 Python 3.11+、LLVM（clang、lld）、ffmpeg、opus 和大约 30 GB 的磁盘空间；`tools/doctor.py` 会检查你的电脑，告诉你还缺什么。

## 致谢

- [@Rukasu1609](https://github.com/Rukasu1609)：移植了 24 只怪物，从黑铠龙到狗龙王
- [@jM5557](https://github.com/jM5557)：对 yuzu、Eden 及其他基于 yuzu 的模拟器的支持
- [Jeremiah V10](https://fanonmonsterhunter.fandom.com/wiki/User:Jeremiah_V10)：红龙的图标

详细信息见 [CREDITS.md](../CREDITS.md)。

## 许可证

GNU 通用公共许可证 v3.0 或更高版本（GPL-3.0-or-later）：你可以依据该许可证第 3 版，或自行选择任何更高版本，再分发和修改本项目。详见 [LICENSE](../LICENSE)。游戏数据和素材归其所有者所有，不在本许可证的范围内。
