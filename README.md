# Wayfinder for Path of Exile 2

**Compare gear upgrades against your Path of Building character before spending currency.** Wayfinder runs locally on Windows x64. The interface supports English and 简体中文. You can use your own build, with or without a guide.

[Windows downloads](https://github.com/Saintoe/Wayfinder/releases) · [中文说明](#中文说明)

## Choose your edition

| Edition | How you collect offers | PoB integration |
| --- | --- | --- |
| [Connected 0.2.0 beta 6](https://github.com/Saintoe/Wayfinder/releases/download/v0.2.0-beta.6/Wayfinder-Connected-0.2.0-beta.6-win-x64.zip) | Copy one search plan to PoB, price slots in sequence and return one batch | Includes portable English PoB 2 v0.28.0 with the three Wayfinder buttons |
| [Community 0.1.0 beta](https://github.com/Saintoe/Wayfinder/releases/download/v0.2.0-beta.1/Wayfinder-Community-0.1.0-beta.1-win-x64.zip) | Open Instant Buyout searches and paste English item text | Works with an unmodified installation |

Only Community requires a separate installation of [Path of Building Community for PoE 2](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/releases). Download a **Windows ZIP from Releases**. Source archives omit Python and portable PoB. Each Windows ZIP has a separate SHA-256 checksum.

## Connected visual guides

[English PDF](https://github.com/Saintoe/Wayfinder/releases/download/v0.2.0-beta.6/Wayfinder-Connected-beta6-Guide.pdf) · [简体中文 PDF](https://github.com/Saintoe/Wayfinder/releases/download/v0.2.0-beta.6/Wayfinder-Connected-beta6-Guide-zh.pdf) · [Offline bilingual HTML](https://github.com/Saintoe/Wayfinder/releases/download/v0.2.0-beta.6/Wayfinder-Connected-beta6-Guide.html)

Open **? → Full visual guide** in Connected. Choose individual slots, compare candidates even when a full setup fails, or use **Build around this** to require a listing at its stated price. Check any suggested passive and rune changes before buying.

## First comparison

1. If upgrading, click **Quit Wayfinder** at the bottom of the old page and close PoB. Extract the full Windows ZIP to a fresh writable folder such as C:\Games\Wayfinder. Double-click **Start Wayfinder.cmd**.
2. In Connected click **Open bundled PoB**. If another installation is selected, choose **Use bundled PoB** first. **Change installation** is available even after loading a character. For Community open your installed PoB.
3. In PoB import **Passive Tree and Jewels** and **Items and Skills**. Verify your configuration and save the character with Ctrl+S.
4. Return to Wayfinder. Connected automatically lists new saves. Check the character name, then choose **Connect to saved build**. For a custom folder choose **Browse XML**. Set your league, remaining currency, damage skills, minimum defenses and any equipment to keep.
5. In Connected, click **Choose gear**, select slots and click **Copy searches to PoB**. Allocated empty jewel sockets search all jewel bases unless you set a filter. In PoB, open **Items → Trade for these items**, choose the same league and **Instant buyout**, then click **Fill from Wayfinder → Price All → Copy results for Wayfinder**. Return to Wayfinder and click **Paste & optimize**.
6. In Community, add offers manually and click **Compare in PoB**. Stash-only comparisons are available in both editions.
7. Review skill DPS, effective HP, mana sustain, resistances and attribute changes. Export a separate PoB copy to check the result. Verify prices, fees and availability before buying manually. Use **Sold** to try alternatives and **Owned** to lock purchases, then update the remaining budget.

[Connected guide](Wayfinder%20Connected/Read%20me.txt) · [Community guide](Wayfinder%20Public/Read%20me.txt) · [Run from source](DEVELOPMENT.md)

## Already have PoB?

You can keep both copies. Back up your XML files from Documents → Path of Building (PoE2) → Builds or your old portable Builds folder. Copy them to the new PoB\Builds folder if needed. Verify your saves before optionally removing an old installed copy under Windows Settings → Apps → Installed apps. Keep old portable folders as backups. Share only the original ZIP.

## Before you use the beta

- The bundled [PoB 2 v0.28.0](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/releases/tag/v0.28.0) includes its original LICENSE.md. Only Classes/TradeQuery.lua is changed. After upstream updates use **Recheck**. If unsupported, extract a fresh Connected ZIP.
- For an external stock 0.27.0 or 0.28.0 panel, close PoB before choosing **Enable Price All**. Connected checks the exact file before applying a patch. It backs up the original under `%LOCALAPPDATA%\WayfinderConnected`. To undo, close PoB and use **Restore original PoB panel** on the start screen. Existing patches use their original installer for removal. Updated and unrecognized panels are left untouched.
- PoB handles sign-in, searches and rate limits. Wayfinder does not purchase gear. The local app processes your build on this PC. Clipboard transfers can include prices and seller names. Avoid sharing raw build files, clipboard contents or personal account details in issues.
- Plans rank a limited set of imported offers using your saved PoB configuration. Verify triggered skills, minions, swaps, utility effects and sockets in game. Some PoB results omit gold fees. A gold cap excludes unpriced fees.
- Testing included local PoB calculations and simulated trade results. Live market behavior and compatibility with every build remain unverified.

## 中文说明

互联版 Beta 6 在右上角 **? → 完整图文指南** 提供中英双语教程。可选择要升级的部位。如果整套方案未达标，可在单件候选中检查属性缺口，或按标价指定一件物品重新配装。

Wayfinder 是《流放之路 2》的本地配装工具，支持 Windows x64。互联版已内置英文 PoB 2，社区版需另行安装。请从 [Releases](https://github.com/Saintoe/Wayfinder/releases) 下载对应的 Windows 压缩包，完整解压后双击 **Start Wayfinder.cmd**，点击右上角语言按钮切换简体中文。游戏数据及物品信息使用英文。

- 升级前请在旧版页面底部点击“退出 Wayfinder”。关闭旧 PoB。互联版点击“打开内置 PoB”。如果之前选择了其他版本，先点“使用内置 PoB”。打开构筑后仍可点“更改安装位置”。
- **互联版 Connected** 内置便携版 PoB 2 v0.28.0，已配置三个交易按钮，无需卸载旧版。请先备份 XML，按需复制到新包 PoB\Builds 目录，确认存档正常再考虑卸载旧版。只分享原始压缩包。
- **社区版 Community** 保留原版 PoB，手动添加报价。两版都支持仓库物品比较。
- 在 PoB 导入角色、天赋和装备并保存。互联版会自动刷新存档。确认角色后点击“连接角色存档”，自定义目录使用“选择 XML”。填写赛季、预算、技能和防御目标。
- 互联版点击“选择装备”，勾选部位后点击“复制搜索到 PoB”。在 PoB 的 **Items → Trade for these items** 选择对应赛季和 **Instant buyout**，依次点击 **Fill from Wayfinder → Price All → Copy results for Wayfinder**。返回 Wayfinder 点击“粘贴并优化”。
- 方案基于有限的候选物品和存档设置。购买前请核对物品、价格及金币手续费。请勿公开个人存档、剪贴板内容或账号信息。

## Attribution

This product isn't affiliated with or endorsed by Grinding Gear Games in any way. The included PoB Lua components carry their [upstream license](Wayfinder%20Connected/app/PoB-LICENSE.md). The Windows packages include Python 3.14.11 and its license.
