<div align="center">

<img src="../assets/logo.png" alt="FL Tune Support" width="140">

# FL Tune Support: FL Studio MCP Tool

**FL Studio 的 MCP 服务器。让 Claude、ChatGPT 和其他 AI 工具与你一起制作和混音。**

用平常的话提出要求即可。AI 会读取混音台，在 FL Studio 中修改，检查结果，并且可以撤销。

[![GitHub stars](https://img.shields.io/github/stars/Noirmiles/FL-Studio-MCP-Tool?style=flat-square&logo=github)](https://github.com/Noirmiles/FL-Studio-MCP-Tool)
[![MIT](https://img.shields.io/github/license/Noirmiles/FL-Studio-MCP-Tool?style=flat-square&color=f4c430)](../../LICENSE)
![Windows 11](../assets/windows.svg)

<sub>[English](../../README.md) · [Español](README_es.md) · [Português (Brasil)](README_pt-BR.md) · [Français](README_fr.md) · [Deutsch](README_de.md) · [日本語](README_ja.md) · **简体中文**</sub>

<a href="../setup.md"><img alt="开始使用" src="https://img.shields.io/badge/%E5%BC%80%E5%A7%8B%E4%BD%BF%E7%94%A8-ff9d3c?style=for-the-badge" height="40"></a>

</div>

<sub>本页由 AI 翻译，以英文版为准。发现错误？欢迎提交修改。</sub>

## FL Studio MCP 能做什么

MCP 是 AI 应用使用其他程序的标准方式。本服务器把 AI 应用连接到 FL Studio 混音台，数值精确，无需点击鼠标。

- 读取音量、声像、静音、独奏、插件、发送和插件参数
- 按用途搜索你的插件，并添加效果器和乐器
- 修改这些数值，并重新读取以确认
- 测量响度、频率平衡、瞬态和立体声宽度
- 在钢琴卷帘中写旋律与和弦，并编写鼓点
- 用 Fruity Limiter 设置侧链
- 读取播放列表，放置和移除片段，并为前奏腾出小节
- 修剪、切分、移动和循环片段，包括音频片段
- 删除效果器和通道，或克隆通道
- 撤销它自己做的修改
- 搜索自带的混音笔记（英文）

## 所需软件

- Windows（已在 Windows 11 上测试）或 Mac。macOS 支持是新增的，尚未与 FL Studio 一起测试
- [FL Studio](https://www.image-line.com/fl-studio-download/) （已在 2026 和 21.2.3 上测试）
- uv（免费）：在 PowerShell 中运行 `winget install --id=astral-sh.uv -e`，然后打开一个新的 PowerShell 窗口
- [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) （免费）
- 支持本地 MCP 服务器的 AI 应用：[ChatGPT](https://chatgpt.com/download), [Claude](https://claude.com/download), [Claude Code](https://code.claude.com/docs/en/setup)，或其他 LLM

## 快速开始

[分步指南](../setup.md)（英文）配有图片。简要步骤：

1. 安装上述软件，并打开一次 FL Studio。
2. 在 loopMIDI 中输入 `FLTune-Midi`，点击 **+**。让 loopMIDI 保持运行。
3. 打开 PowerShell，依次运行这两条命令：

   ```powershell
   uv tool install fl-studio-mcp-tool
   ```

   ```powershell
   uvx fl-studio-mcp-tool setup
   ```

4. 重启 FL Studio，打开 **Options > MIDI settings**，选择输入 `FLTune-Midi`，打开 **Enable**，并将 **Controller type** 设为 **FLTune Support**。FL Studio 21 还需要[一个额外步骤](../setup.md#extra-step-for-fl-studio-21)。
5. 连接你的 AI。如果使用 Claude Code，请运行：

   ```powershell
   claude mcp add --scope user fltune -- uvx fl-studio-mcp-tool
   ```

然后问它：*“FL Studio 连接上了吗？”*

**让 AI 修改之前，请先保存工程。**

## 导入你自己的资料

AI 也可以搜索你自己的混音笔记。打开 **FL Tune Support**，点击 **Your research**，再点击 **Import a folder...**。支持 `.md`、`.txt`、`.csv`、`.html` 和 `.docx` 文件。笔记保留在你的电脑上，只有搜索到的部分会发送给你的 AI 应用。还没有笔记？点击 **Copy template for AI** 可复制一份任何 AI 都能填写的[模板](../research-template.md)。AI 会优先选择你的笔记推荐的插件。

<img src="../assets/show-research.jpg" alt="AI 按照你笔记中的数值为人声添加混响" width="800">

## 限制

- 不能把成品歌曲分离成音轨（stems）。
- Hz、dB、ms 和 % 适用于会显示数值的插件。
- 目前只在 Claude Code 中测试过。浏览器中的 ChatGPT 还无法连接。ChatGPT 桌面版和其他应用应该可以使用，但尚未测试。
- 音频分析会录制 Windows 默认输出中播放的所有声音，时长 4 到 16 秒，在你的电脑上测量后删除录音。

[免责声明](../../DISCLAIMER.md)（英文） · [MIT 许可证](../../LICENSE)。本项目为独立项目，与 Image-Line 无关。
