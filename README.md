# 1.10 引擎层文本回跳

**纯 AI 代码，无人工审查。** 适用于指定中文版的《星空的记忆 HD》、《星空的记忆 Eternal Heart HD》、《五彩斑斓的世界 HD》、《五彩斑斓的曙光 HD》和《映入红瞳的世界 HD》。

在游戏自带的历史窗口左键点台词正文可回到该句，点人物头像或喇叭图标可重播原声。按 **F7** 可浏览本次游玩保留的快照，每页 32 条。旧的固定 64 条上限已取消，实际保留数量取决于台词之间的状态变化和内存预算。

## 兼容范围

安装器按游戏 EXE 文件名选择适配器。中文 HCB 的整文件哈希不匹配时，会核对代码段边界、作品及系统调用元数据、对话与历史窗口代码区。布局匹配的译文修订可通过安装和启动校验。引擎 EXE、日文 HCB 和汉化加载组件仍须匹配已知版本。

1. **会移动挂接位置的汉化仍需单独适配。**
2. **《星辰恋曲的白色永恒》HD 和 FHD（含 Finale）尚未适配 1.10 引擎版。请自行完成适配并构建，或等待后续适配。**

## 安装、启动与卸载

[下载单文件管理器 FVP-Text-Jump.cmd](https://github.com/NovaJack-debug/fvp-text-jump/releases/download/1.10/FVP-Text-Jump.cmd)。管理器自带运行时，直接使用原目录的游戏资源。

1. 退出游戏。将 CMD 放在游戏 EXE 旁，双击后选 **1 自动安装**。也可以从其他位置运行 CMD，选 **2 手动安装** 并输入游戏目录。
2. 继续用游戏目录里的 `_StartGameZH.bat` 进入游戏。游玩期间保留控制台，退出游戏后再关闭。
3. 卸载时关闭游戏和控制台，运行管理器选 **3 手动卸载**。管理器按备份恢复原文件，保留普通存档和 `.rwbench/history.sqlite3`。
4. 从旧 ZIP 副本版迁移时，请选择原始汉化游戏目录安装。旧副本的存档和回跳数据库可继续保存在旧目录。Release 中的 ZIP 供需要旧副本安装方式的用户使用。

## 普通存档关联历史

推进几句，在普通槽位手动存档。下次启动后读入这个存档，再打开历史窗口或按 F7，即可访问保存时仍保留的回跳点。最后一次保存之后的台词随会话结束释放。旧版创建的存档仍可读取，首次用新版重新写入后才有关联历史。

每个游戏副本的 000–799 号普通存档共享 256 MiB 磁盘预算。超过预算会淘汰最早保存的一份回跳历史，普通存档仍可读取。

## 验证范围

跨进程自动测试覆盖历史恢复、行绑定、两个槽位共享数据、覆盖、摘要不匹配和删除回收。《五彩斑斓的曙光 HD》和《映入红瞳的世界 HD》已验证中文加载器启动和 DLL 加载。两作剧情回跳落点，以及五作在游戏内手动存档、重启、读档后的回跳仍待逐作实测。

[技术文档与适配表](https://github.com/NovaJack-debug/fvp-text-jump/blob/1.10/docs/engine-rewind.md) · [正式版下载](https://github.com/NovaJack-debug/fvp-text-jump/releases/tag/1.10)

本仓库的 `main` 维护引擎 DLL 和快照服务。旧版 HCB 管理器、各作脚本差分和字节码文档在 [hcb 分支](https://github.com/NovaJack-debug/fvp-text-jump/tree/hcb)，玩家可继续下载 [1.06 稳定版](https://github.com/NovaJack-debug/fvp-text-jump/releases/tag/1.06)。

## 从源码构建

使用 Zig 0.14.1 及解压的 Windows x86 Python 3.12.10 嵌入式运行时，在仓库根目录运行以下命令。

```powershell
python engine-rewind/build_release.py <zig.exe路径> <嵌入式Python目录> fvp-engine-rewind-1.10.zip
py -3.12 engine-rewind/build_player.py fvp-engine-rewind-1.10.zip FVP-Text-Jump.cmd
```

欢迎针对引擎版本向 main 提交 PR，HCB 修改请以 hcb 为目标分支。反馈点击问题时请附上作品、汉化版本、操作步骤，以及通过正文还是 F7 回跳。补丁代码采用 MIT 许可证。

## 致谢

- [vn-tools/fvp-tools](https://github.com/vn-tools/fvp-tools)，FVP 工具与 HCB 格式参考。
- [xmoezzz/rfvp](https://github.com/xmoezzz/rfvp)，FVP 引擎行为与脚本机制参考。
- [xmoezzz/FVPLoader](https://github.com/xmoezzz/FVPLoader)，中文启动入口与汉化加载方式参考。

## 友情链接

- [樱花萌放高清化及体验优化补丁](https://github.com/NovaJack-debug/Sakura-1440p-patch)

[返回 FVP 补丁项目导航](https://github.com/NovaJack-debug/FVP-Project-Hub)
