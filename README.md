# Wayfinder for Path of Exile 2

**Compare gear upgrades against your Path of Building character before spending currency.** Wayfinder runs locally on Windows x64. The interface supports English and 简体中文. You can use your own build, with or without a guide.

[Windows downloads](https://github.com/Saintoe/Wayfinder/releases) · [中文说明](#中文说明)

## Choose your edition

| Edition | How you collect offers | PoB integration |
| --- | --- | --- |
| [Connected 0.2.0 beta 2](https://github.com/Saintoe/Wayfinder/releases/download/v0.2.0-beta.2/Wayfinder-Connected-0.2.0-beta.2-win-x64.zip) | Copy one search plan to PoB, price slots in sequence and return one batch | Optional change to the supported English PoB 2 v0.27.0 trade panel |
| [Community 0.1.0 beta](https://github.com/Saintoe/Wayfinder/releases/download/v0.2.0-beta.1/Wayfinder-Community-0.1.0-beta.1-win-x64.zip) | Open Instant Buyout searches and paste English item text | Works with an unmodified installation |

Both editions need [Path of Building Community for PoE 2](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/releases). Download a **Windows ZIP from Releases**. The source archives omit the embedded Python runtime. Each Windows ZIP has a separate SHA-256 checksum.

## First comparison

1. If upgrading, click **Quit Wayfinder** at the bottom of the old page. Extract the full ZIP into a fresh folder and double-click **Start Wayfinder.cmd**. In Connected, if prompted, open the folder containing `Path of Building-PoE2.exe` in File Explorer. Press **Ctrl+L**, then **Ctrl+C**. Paste the folder address in Wayfinder and click **Use this location**. You can also choose **Browse for .exe**.
2. For Connected, close PoB before choosing **Enable Price All**, then reopen it. If Wayfinder already shows **Price All ready**, skip this step.
3. In PoB import **Passive Tree and Jewels** and **Items and Skills**. Verify your configuration and save the character with Ctrl+S.
4. Open the same saved build in Wayfinder. Set your league, remaining currency, damage skills, minimum defenses and any equipment to keep.
5. In Connected, choose **Gear → Copy searches to PoB**. In PoB, open **Items → Trade for these items**, choose the same league and **Instant buyout**, then click **Fill from Wayfinder → Price All → Copy results for Wayfinder**. Return to Wayfinder and click **Paste & optimize**.
6. In Community, add offers manually and click **Compare in PoB**. Stash-only comparisons are available in both editions.
7. Review skill DPS, effective HP, mana sustain, resistances and attribute changes. Export a separate PoB copy to check the result. Verify prices, fees and availability before buying manually. Use **Sold** to try alternatives and **Owned** to lock purchases, then update the remaining budget.

[Connected guide](Wayfinder%20Connected/Read%20me.txt) · [Community guide](Wayfinder%20Public/Read%20me.txt) · [Run from source](DEVELOPMENT.md)

## Before you use the beta

- Connected checks the exact supported trade panel file before applying a patch. It backs up the original under `%LOCALAPPDATA%\WayfinderConnected`. To undo, close PoB and use **Restore original PoB panel** on the start screen. Existing patches use their original installer for removal. Updated and unrecognized panels are left untouched.
- PoB handles sign-in, searches and rate limits. Wayfinder does not purchase gear. The local app processes your build on this PC. Clipboard transfers can include prices and seller names. Avoid sharing raw build files, clipboard contents or personal account details in issues.
- Plans rank a limited set of imported offers using your saved PoB configuration. Verify triggered skills, minions, swaps, utility effects and sockets in game. Some PoB results omit gold fees. A gold cap excludes unpriced fees.
- Testing included local PoB calculations and simulated trade results. Live market behavior and compatibility with every build remain unverified.

## 中文说明

Wayfinder 是《流放之路 2》的本地配装工具，支持 Windows x64。两版均需要英文版 PoB 2。请从 [Releases](https://github.com/Saintoe/Wayfinder/releases) 下载对应的 Windows 压缩包，完整解压后双击 **Start Wayfinder.cmd**，点击右上角语言按钮切换简体中文。游戏数据及物品信息使用英文。

- 升级前请在旧版页面底部点击“退出 Wayfinder”。若互联版提示选择安装位置，打开包含 `Path of Building-PoE2.exe` 的文件夹，按 **Ctrl+L**、**Ctrl+C**，粘贴到页面并点击“使用此路径”。
- **互联版 Connected** 通过剪贴板批量传输搜索和报价。仅对兼容的 PoB 2 v0.27.0 交易面板提供可选修改，支持备份和还原。
- **社区版 Community** 保留原版 PoB，手动添加报价。两版都支持仓库物品比较。
- 在 PoB 导入角色、天赋和装备并保存。打开同一存档，填写赛季、预算、技能和防御目标。
- 互联版选择“装备 → 复制搜索到 PoB”。在 PoB 的 **Items → Trade for these items** 选择对应赛季和 **Instant buyout**，依次点击 **Fill from Wayfinder → Price All → Copy results for Wayfinder**。返回 Wayfinder 点击“粘贴并优化”。
- 方案基于有限的候选物品和存档设置。购买前请核对物品、价格及金币手续费。请勿公开个人存档、剪贴板内容或账号信息。

## Attribution

This product isn't affiliated with or endorsed by Grinding Gear Games in any way. The included PoB Lua components carry their [upstream license](Wayfinder%20Connected/app/PoB-LICENSE.md). The Windows packages include Python 3.14.11 and its license.
