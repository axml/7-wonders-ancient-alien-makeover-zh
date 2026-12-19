# 7 Wonders: Ancient Alien Makeover 简体中文汉化补丁

《7 Wonders: Ancient Alien Makeover》（《七大奇迹：远古外星人大改造》，MumboJumbo 开发）的非官方简体中文汉化补丁，同时记录了 HotSource 引擎的汉化方法与踩坑修复，供爱好者研究。

> 本仓库**不包含**任何游戏原始文件、贴图、原版字体或完整源码，仅提供中文译文、字体合成脚本与 3 处极小原地补丁。请先在 Steam 购买正版游戏。
> 译文由 AI 辅助翻译并经实机测试验证，欢迎提 Issue / PR 润色校对。

## 小白下载（推荐）

1. 到 [Releases 页面](https://github.com/axml/7-wonders-ancient-alien-makeover-zh/releases/latest) 下载 `7Wonders-Alien-zh-v1.0.zip` 并解压。
2. 双击运行 `7Wonders外星人汉化安装.exe`：
   - 会自动查找 Steam 默认安装目录（找不到时按提示粘贴路径即可）；
   - 自动备份 `Contents.dat` 为 `Contents.dat.bak_zh`；
   - 自动从你的正版 `Contents.dat` 读取原版字库，结合系统微软雅黑实时合成 6 套中文字体图集（约 5 秒）；
   - 自动写入 `Localization\Chinese\` 并修补 3 处 Lua 脚本。
3. 启动游戏即可。
4. 如需还原：在命令行运行 `7Wonders外星人汉化安装.exe --restore`，或在 Steam 中「验证游戏文件完整性」并删除游戏目录下的 `Localization` 文件夹。

## 从源码运行

```bash
pip install pillow
python install.py "C:\Program Files (x86)\Steam\steamapps\common\7 Wonders Ancient Alien Makeover"
```

还原：

```bash
python install.py "<游戏目录>" --restore
```

## 游戏引擎结构与汉化原理

这款游戏采用 MumboJumbo 自研的 **HotSource 引擎**（C++ + Lua + OpenGL），全部资源打包在 `Contents.dat` 中。

### 1. `Contents.dat` 封包格式
- 前 24 字节为文件头：`<IIQQ`（Magic `0xECEDDECE`、Version `1`、TOC 偏移、保留字段）。
- TOC 位于文件末尾：`count (uint32)` + `count` 条 24 字节索引 `<QQII`（`offset`, `size`, `flag`, `name_offset`）+ `names_len (uint32)` + 以 `\0` 分隔的路径字符串池。
- 封包内文本与 Lua 脚本均未压缩。

### 2. 原生多语言挂载机制（无需重打包 `Contents.dat`）
`QuestEngine2/Localization.lua` 会在启动时扫描游戏根目录下的 `Localization/` 子目录；若存在唯一子目录（如 `Localization/Chinese/`），引擎会自动挂载该目录覆盖 `Dictionary.txt` 与 `Fonts/*`，无需重打包 257MB 的 `Contents.dat`。

### 3. 位图字库（`Hot::Font`）与自动换行
- 全部 576 条文本位于 UTF-8（含 BOM）格式的 `Dictionary.txt`，字库为 6 套位图字体（`BremenFull`、`BremenGold`、`KozukaGothic`、`LithosFX`、`LithosFull`、`LithosGold`，各含 `.fnt` + `.png`）。
- `.fnt` 是纯文本格式，包含 `Characters [...]` 与 `Pairs [...]` 两个数组，原生支持 16 位 Unicode `CharCode`（注意新字形必须插在 `Characters` 末尾，不能插进 `Pairs`）。
- 合成时保留原版图集在 `(0, 0)`，将所需汉字与中文标点按统一基线绘制在下方，并分别还原白字、金色渐变描边阴影、银石质感，图集尺寸全部控制在 `4096×4096` 以内。
- **自动换行修复**：HotSource 引擎仅按 ASCII 空格（`0x20`）断行，纯中文长段落会向右溢出。解决方法是将 6 套字库中空格（`CharCode 32`）的步进宽度缩为 1 像素，并在 `translation/Dictionary.txt` 的汉字之间插入空格（避开 `%s`、`<b>` 等标签及中文标点避头尾），从而让全游戏所有文本框自动按真实宽度精准换行。

### 4. 3 处原地 Lua 补丁（不改变 `Contents.dat` 大小与索引表）
由于部分 Lua 脚本在挂载语言包前已加载，安装器会对 `Contents.dat` 内以下 3 处做等长原地替换（仅修改百余字节）：
1. `7WEngine/ToolTipText.lua`：原版用 `SplitString(text, '[%a%d%.-_\' ]+')` 拆分悬浮提示，只匹配 ASCII 字符，鼠标移到纯中文选项上会导致 `size` 为 `nil` 崩溃；改为 `'[^\r\n]+'      `。
2. `QuestEngine2/Localization.lua`：切换语言时将未定义的 `LanguageChangedUserHandler()` 改为调用 `ReloadLocalizeConstants()`，使地球界面奇迹名、地点、村庄建筑、成就与额外奖励同步刷新为中文。
3. `Shell/Options.lua`：修补第 228 行遗漏 `Localize()` 的硬编码退出确认弹窗（`'Exit to the Main Menu?'` / `'Are you sure?'` → `'返回主菜单？'` / `'确定吗？'`）。

## 已知说明
- 主菜单标题图 `7 WONDERS` 属于艺术字贴图，未做重绘。
- 独立 exe 无数字签名，杀毒软件若误报请放行，或直接阅读并运行 `install.py`。

版权归原作者 MumboJumbo 所有，本补丁仅供学习交流。
