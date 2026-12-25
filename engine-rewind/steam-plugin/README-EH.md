# FVP Text Jump · Steam 星空的记忆 Eternal Heart 联调版

仅供 [Madao-1639 的 EH 宿主 bf79c89](https://github.com/Madao-1639/HoshiMemo_EH_Translation_Patch/blob/bf79c89f837890f9567113a416248775f5a1315e/doc/06-plugin-host.md) 联调。宿主 0.2.0-beta.1，插件 0.1.0-beta.1，x86 HoshiPlugin ABI 1。此包不含游戏、汉化或宿主。尚待完整宿主实机验证。EH 汉化 0.1.1、英文原版、本篇和七作通用管理器均不适用。

## 安装前核对

退出游戏，先备份存档。必须使用普通中文脚本，文件名前没有点。进程 ANSI 代码页须为 936。插件按宿主传入的实际脚本路径和以下 SHA-256 校验，不会改写游戏文件或替换脚本。

| 文件 | SHA-256 |
| --- | --- |
| HoshimemoEH_HD.exe | fd3a2e03eb4069acf26b67c09ab41e2a3c62682c10b7e591670a502ca7d2631f |
| HoshimemoEH_HD.hcb | 86aa7e7d30b083114d88cf5599677384065b32711bb6bc92870d1c6374cb680e |

将压缩包内的整个 `plugin` 目录合入 EH 游戏目录，保留其他插件。不要混用本篇 DLL 和服务。通过 Steam 启动后，在游戏目录的 `hoshi_plugin.log` 确认出现 `Ready: Chinese backlog`。遇到 E04–E08 请核对 EXE、宿主选中的 HCB 和插件完整性。E10 请核对中文环境，E11、E12 请确认 VM 注册完成且宿主在 PostInit 前已恢复渲染调用。E13、E15 请检查原生服务能否启动和脚本布局是否匹配。

## 联调清单

1. 在单脚本目录验证正常加载。若同时存在多个 HCB，核对宿主记录的实际选择。选到其他文件时插件应拒绝接管。旧回跳脚本应报 E06。
2. 推进几句并滚动历史窗口，直接移入头像或喇叭，确认只重播该行语音。点击正文应回到对应句。按 F7 验证快照、分页和取消。
3. 在空槽保存，退出并重启后读取，确认关联历史可用。检查其他插件共存和卸载后原有存档可读。请只反馈版本和日志错误行。

游戏存档位于文档目录的 `FAVORITE\Hoshizora no Memoria Eternal Heart HD\save`。独立回跳历史位于 `%LOCALAPPDATA%\FVP-Text-Jump\Steam-2138000\zh-CN\86aa7e7d\history.sqlite3`。退出游戏后移走 `plugin/FVP-Text-Jump.plugin.dll` 和 `plugin/FVP-Text-Jump/` 即可卸载，保留存档与历史。
