# 修改声明与许可证

这是非官方补丁集，与网易云音乐、MeloX 上游及原作者没有隶属或背书关系。

- 原项目为 [MeloX-Third/MeloX-Linux](https://github.com/MeloX-Third/MeloX-Linux/tree/a9879162592bb86398d440a6956e0e64a78e51b2)，上游代码及原有声明归各自权利人所有。
- 修改者为 1aStlY，在 Codex 协助下于 2026-12-23 整理和修改。修改内容按 GNU General Public License version 3（GPL-3.0-only）提供。完整条款见随附 [LICENSE](LICENSE)。保留原有版权、署名和免责声明，在适用法律允许的范围内不提供担保。
- 本补丁仓库只分发源代码差异、构建安装脚本、预设和说明。补丁及安装脚本不包含原版字体、图标、解码器、JVM、录音、用户账号或任何实际登录凭据。
- 在本地构建的程序使用上游资源和第三方运行库。补丁的许可不额外授予第三方资源、商标、音乐作品或服务的使用权。若公开分发二进制文件，应先核实各组件的许可与对应源码提供方式，包括 [FFmpeg 的说明](https://www.ffmpeg.org/legal.html)。使用音乐服务时需遵守服务条款和内容授权范围。

## 改动顺序

1. `0001-netease-qr` 给桌面和紧凑模式加入独立 WebKitGTK 官网授权窗口，处理需要额外验证的提示。
2. `0002-comfort` 增加界面缩放、超宽屏播放器布局和相关测试。
3. `0003-window` 在 Linux 使用实底双行悬浮歌词，支持移动、调宽、长句省略和单独关闭。
4. `0004-native-frame` 在 Linux 使用系统窗口边框，避免最大化状态和应用按钮不同步。
5. `0005-remember-login` 增加自愿开启的系统密钥环登录记忆、关闭清除与重启恢复测试。仅针对本应用中验证后的网易云主账号。

[补丁源代码及构建说明](https://github.com/1aStlY/MeloX-Linux-Patches) · [上游许可证](https://github.com/MeloX-Third/MeloX-Linux/blob/a9879162592bb86398d440a6956e0e64a78e51b2/LICENSE)
