# Wayfinder for Path of Exile 2

**Compare gear upgrades against your Path of Building character before spending currency.** Wayfinder runs locally on Windows x64. The interface supports English and 简体中文. You can use your own build, with or without a guide.

## [Download Connected Lite · 12.7 MB · Windows x64](https://github.com/Saintoe/Wayfinder/releases/download/v0.2.0-beta.8/Wayfinder-Connected-Lite-0.2.0-beta.8-win-x64.zip)

**Recommended if you already have English PoB 2.** Lite reuses your installation, including the PoB folder from an older full Wayfinder download. Keep that folder in place.

**Don’t have PoB?** [Download Full · 546 MB · Windows x64](https://github.com/Saintoe/Wayfinder/releases/download/v0.2.0-beta.8/Wayfinder-Full-0.2.0-beta.8-win-x64.zip). It includes portable PoB 2 v0.28.0 with the three trade buttons ready to use.

Both downloads include the same planner and bilingual visual guide. Choose one Windows ZIP. GitHub’s source archives omit the runtime.

[中文说明](#中文说明) · [Beta 8 notes and checksums](https://github.com/Saintoe/Wayfinder/releases/tag/v0.2.0-beta.8) · [Community edition for manual imports](https://github.com/Saintoe/Wayfinder/releases/download/v0.2.0-beta.1/Wayfinder-Community-0.1.0-beta.1-win-x64.zip)

Open **? → Full visual guide** in Connected. Choose individual slots, compare candidates even when a full setup fails, or use **Build around this** to require a listing at its stated price. Check any suggested passive and rune changes before buying.

### What's new in Beta 8

- Wayfinder tests modifiers on a copy of your PoB build and uses the results to prioritize trade searches. Price All can run several searches per slot. Wait for it to finish before copying results.
- The default budget mode considers the full budget for each slot and looks for cheaper alternatives. The combined plan must fit your wallet.
- **DPS only** ranks eligible plans by the weighted percentage damage gain across your selected skills. Each selected skill must improve. Your minimums still apply.
- A batch can request up to 1,500 offers. Multi-slot comparisons sample up to 512 combinations. Results depend on the listings returned and your PoB settings. Check prices and availability before buying.

## First comparison

1. If upgrading, click **Quit Wayfinder** at the bottom of the old page and close PoB. Extract the full Windows ZIP to a fresh writable folder such as C:\Games\Wayfinder. Double-click **Start Wayfinder.cmd**.
2. In **Lite**, confirm your English PoB 2 folder or browse for **Path of Building-PoE2.exe**. With PoB closed, click **Enable Price All** or **Update Price All** if prompted. Reopen that same installation. In **Full**, click **Open bundled PoB**. In Full, if another installation is selected, choose **Use bundled PoB** first. **Change installation** is available even after loading a character. For Community open your installed PoB.
3. In PoB import **Passive Tree and Jewels** and **Items and Skills**. Verify your configuration and save the character with Ctrl+S.
4. Return to Wayfinder. Connected automatically lists new saves. Check the character name, then choose **Connect to saved build**. For a custom folder choose **Browse XML**. Set your league, remaining currency, damage skills, minimum defenses and any equipment to keep.
5. In Connected, click **Choose gear**, select slots and click **Copy searches to PoB**. Allocated empty jewel sockets search all jewel bases unless you set a filter. In PoB, open **Items → Trade for these items**, choose the same league and **Instant buyout**, then click **Fill from Wayfinder → Price All → Copy results for Wayfinder**. Return to Wayfinder and click **Paste & optimize**.
6. In Community, add offers manually and click **Compare in PoB**. Stash-only comparisons are available in both editions.
7. Review skill DPS, effective HP, mana sustain, resistances and attribute changes. Export a separate PoB copy to check the result. Verify prices, fees and availability before buying manually. Use **Sold** to try alternatives and **Owned** to lock purchases, then update the remaining budget.

[Full setup notes](Wayfinder%20Connected/Read%20me.txt) · [Community guide](Wayfinder%20Public/Read%20me.txt) · [Run from source](DEVELOPMENT.md)

## Upgrading from an older full download

Lite can use the PoB folder inside a previous Wayfinder installation. Leave that folder in place. Back up your character XML files before moving installations. If you want to leave your installed copy unchanged, choose Full and use its bundled PoB.

## Before you use the beta

- The bundled [PoB 2 v0.28.0](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/releases/tag/v0.28.0) includes its original LICENSE.md. Only Classes/TradeQuery.lua is changed. After upstream updates use **Recheck**. If unsupported, extract a fresh Full ZIP.
- For an external stock 0.27.0 or 0.28.0 panel, close PoB before choosing **Enable Price All**. Connected checks the exact file before applying a patch. It backs up the original under `%LOCALAPPDATA%\WayfinderConnected`. To undo, close PoB and use **Restore original PoB panel** on the start screen. For an older recognized Wayfinder panel, close PoB and choose **Update Price All**. Unknown panels stay unchanged.
- PoB handles sign-in, searches and rate limits. Wayfinder does not purchase gear. The local app processes your build on this PC. Clipboard transfers can include prices and seller names. Avoid sharing raw build files, clipboard contents or personal account details in issues.
- Plans rank a limited set of imported offers using your saved PoB configuration. Verify triggered skills, minions, swaps, utility effects and sockets in game. Some PoB results omit gold fees. A gold cap excludes unpriced fees.
- Testing included local PoB calculations and simulated trade results. Live market behavior and compatibility with every build remain unverified.

## 中文说明

**[推荐下载 Connected Lite 精简版 · 12.7 MB](https://github.com/Saintoe/Wayfinder/releases/download/v0.2.0-beta.8/Wayfinder-Connected-Lite-0.2.0-beta.8-win-x64.zip)**　已有英文 PoB 2 的玩家可直接使用现有安装，也可选择旧版完整包中的 PoB 文件夹。请保留该文件夹。

**[没有 PoB？下载 Full 完整版 · 546 MB](https://github.com/Saintoe/Wayfinder/releases/download/v0.2.0-beta.8/Wayfinder-Full-0.2.0-beta.8-win-x64.zip)**　内置便携版英文 PoB 2 v0.28.0 和三个交易按钮。两个版本均支持 Windows x64，提供相同的配装功能与中英双语图文指南。

### Beta 8 更新

- Wayfinder 在 PoB 构筑副本中测试词缀收益，并按结果调整搜索优先级。每个部位可搜索多轮，请等 **Price All** 全部完成再复制。
- 默认每个部位都可使用全部预算，同时补搜低价备选。整套方案的总价必须在预算内。
- **仅输出** 模式按所选技能的加权伤害提升百分比排序。每项所选技能都必须提升，其他最低要求仍然生效。
- 每批最多请求 1,500 条报价，多部位最多抽样比较 512 种组合。结果取决于实际报价和 PoB 设置，购买前请核对价格和库存。

- 退出旧版 Wayfinder 和 PoB，完整解压到新的可写目录，运行 **Start Wayfinder.cmd**。点击右上角语言按钮切换简体中文。游戏数据及物品信息使用英文。
- **精简版** 核对安装位置或选择 **Path of Building-PoE2.exe**。如有提示，请关闭 PoB，选择 **启用 Price All** 或 **更新 Price All**，再打开同一份 PoB。支持通过校验的 0.27.0 和 0.28.0 面板。修改前会备份原文件，可在首页还原。
- **完整版** 点击“打开内置 PoB”。如已选中其他安装，请先点“使用内置 PoB”。如果现有 PoB 面板不兼容或安装目录只读，推荐使用完整版。
- 点击右上角 **? → 完整图文指南** 查看操作步骤。
- **社区版 Community** 保留原版 PoB，手动添加报价。两版都支持仓库物品比较。
- 在 PoB 导入角色、天赋和装备并保存。互联版会自动刷新存档。确认角色后点击“连接角色存档”，自定义目录使用“选择 XML”。填写赛季、预算、技能和防御目标。
- 互联版点击“选择装备”，勾选部位后点击“复制搜索到 PoB”。在 PoB 的 **Items → Trade for these items** 选择对应赛季和 **Instant buyout**，依次点击 **Fill from Wayfinder → Price All → Copy results for Wayfinder**。返回 Wayfinder 点击“粘贴并优化”。
- 方案基于有限的候选物品和存档设置。购买前请核对物品、价格及金币手续费。请勿公开个人存档、剪贴板内容或账号信息。

## Attribution

This product isn't affiliated with or endorsed by Grinding Gear Games in any way. The included PoB Lua components carry their [upstream license](Wayfinder%20Connected/app/PoB-LICENSE.md). The Windows packages include Python 3.14.11 and its license.
