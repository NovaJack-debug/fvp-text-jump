# pre-1.10 引擎层文本回跳

**纯 AI 代码，无人工审查。** 适用于指定中文版的《星空的记忆 HD》《星空的记忆 Eternal Heart HD》和《五彩斑斓的世界 HD》。

在游戏自带的历史窗口左键点台词正文可回到该句，点人物头像或喇叭图标可重播原声。按 **F7** 可浏览本次游玩保留的快照，每页 32 条。旧的固定 64 条上限已取消，实际保留数量取决于台词之间的状态变化和内存预算。

本仓库的 `main` 维护引擎 DLL 和快照服务。旧版 HCB 管理器、各作脚本差分和字节码文档在 [hcb 分支](https://github.com/NovaJack-debug/fvp-text-jump/tree/hcb)，玩家可继续下载 [1.06 稳定版](https://github.com/NovaJack-debug/fvp-text-jump/releases/tag/1.06)。

## 安装或更新

1. 下载预发行附件，完整解压到游戏目录之外的新文件夹，预留一份游戏副本的空间。升级旧测试版时也使用新文件夹。
2. 双击 `Install.cmd`，选择已能通过 `_StartGameZH.bat` 显示中文的原游戏目录。安装器校验文件并创建独立副本。
3. 双击安装完成时显示的副本内 `_StartGameZH.bat`。游玩期间保持控制台开启，退出游戏后关闭控制台。
4. 回跳历史保存在本次运行的内存里。卸载前如需保留普通存档，请先备份副本中的存档，再删除补丁解压目录。

## 本次修复

快进时，旧版等待 100 毫秒才请求快照，有些台词还在历史窗口里，却没有可恢复的状态。新版在写入台词时请求快照，由引擎在下一次脚本让出执行时序列化。正文点击在游戏确认所选行时处理，鼠标停在同一行也能触发回跳。《星空的记忆 HD》已获玩家复测确认。EH 和《五彩斑斓的世界 HD》已适配，最新点击修复仍待两作分别复测。

[技术文档与适配表](docs/engine-rewind.md) · [引擎补丁源码](engine-rewind/) · [更新日志](CHANGELOG.md)

## 从源码构建

使用 Zig 0.14.1 及解压的 Windows x86 Python 3.12.10 嵌入式运行时，在仓库根目录运行以下命令。

```powershell
python engine-rewind/build_release.py <zig.exe路径> <嵌入式Python目录> fvp-engine-rewind-pre-1.10.zip
```

欢迎针对引擎版本向 main 提交 PR，HCB 修改请以 hcb 为目标分支。反馈点击问题时请附上作品、汉化版本、操作步骤，以及通过正文还是 F7 回跳。补丁代码采用 MIT 许可证。

## 致谢

- [vn-tools/fvp-tools](https://github.com/vn-tools/fvp-tools)，FVP 工具与 HCB 格式参考。
- [xmoezzz/rfvp](https://github.com/xmoezzz/rfvp)，FVP 引擎行为与脚本机制参考。
- [xmoezzz/FVPLoader](https://github.com/xmoezzz/FVPLoader)，中文启动入口与汉化加载方式参考。

## 友情链接

- [樱花萌放高清化及体验优化补丁](https://github.com/NovaJack-debug/Sakura-1440p-patch)
