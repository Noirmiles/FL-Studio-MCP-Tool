<div align="center">

<img src="../assets/logo.png" alt="FL Tune Support" width="140">

# FL Tune Support: FL Studio MCP Tool

**FL Studio 用の MCP サーバー。Claude、ChatGPT などの AI と一緒に制作やミックスができます。**

普段の言葉で頼むだけ。AI がミキサーを読み取り、FL Studio で変更し、結果を確認します。元に戻すこともできます。

[![GitHub stars](https://img.shields.io/github/stars/Noirmiles/FL-Studio-MCP-Tool?style=flat-square&logo=github)](https://github.com/Noirmiles/FL-Studio-MCP-Tool)
[![MIT](https://img.shields.io/github/license/Noirmiles/FL-Studio-MCP-Tool?style=flat-square&color=f4c430)](../../LICENSE)
![Windows 11](../assets/windows.svg)

<sub>[English](../../README.md) · [Español](README_es.md) · [Português (Brasil)](README_pt-BR.md) · [Français](README_fr.md) · [Deutsch](README_de.md) · **日本語** · [简体中文](README_zh.md)</sub>

<a href="../setup.md"><img alt="はじめる" src="https://img.shields.io/badge/%E3%81%AF%E3%81%98%E3%82%81%E3%82%8B-ff9d3c?style=for-the-badge" height="40"></a>

</div>

<sub>AI による翻訳です。正式な内容は英語版をご覧ください。誤りがあれば修正をお送りください。</sub>

## FL Studio MCP でできること

MCP は、AI アプリが他のソフトを使うための標準的な仕組みです。このサーバーは AI アプリを FL Studio のミキサーにつなぎ、マウス操作なしで正確な値を設定します。

- 音量、パン、ミュート、ソロ、プラグイン、センド、プラグイン設定の読み取り
- 用途から手持ちのプラグインを検索し、エフェクトや音源を追加
- 値の変更と、読み直しによる確認
- ラウドネス、周波数バランス、トランジェント、ステレオ幅の測定
- ピアノロールにメロディーやコードを書き込み、ドラムを打ち込む
- Fruity Limiter によるサイドチェインの設定
- プレイリストの読み取り、クリップの配置と削除、イントロ用の小節の挿入
- クリップ（オーディオも含む）のトリム、分割、移動、ループ
- エフェクトやチャンネルの削除、チャンネルの複製
- 自分が行った変更の取り消し
- 付属のミックスノート（英語）の検索

## 必要なソフトウェア

- Windows（Windows 11 で動作確認済み）または Mac。macOS 対応は新しく、FL Studio との動作はまだ確認していません
- [FL Studio](https://www.image-line.com/fl-studio-download/) （2026 と 21.2.3 で動作確認済み）
- uv（無料）：PowerShell で `winget install --id=astral-sh.uv -e` を実行し、新しい PowerShell ウィンドウを開きます
- [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) （無料）
- ローカル MCP サーバーに対応した AI アプリ： [ChatGPT](https://chatgpt.com/download), [Claude](https://claude.com/download), [Claude Code](https://code.claude.com/docs/en/setup)、または他の LLM

## はじめかた

[手順ガイド](../setup.md)（英語）には画像があります。簡単にまとめると：

1. 上記のソフトをインストールし、FL Studio を一度起動します。
2. loopMIDI で `FLTune-Midi` と入力し、**+** をクリックします。loopMIDI は起動したままにします。
3. PowerShell を開き、次の 2 つのコマンドを順番に実行します：

   ```powershell
   uv tool install fl-studio-mcp-tool
   ```

   ```powershell
   uvx fl-studio-mcp-tool setup
   ```

4. FL Studio を再起動し、**Options > MIDI settings** を開きます。入力の `FLTune-Midi` を選び、**Enable** をオンにして、**Controller type** を **FLTune Support** にします。FL Studio 21 では[追加の手順](../setup.md#extra-step-for-fl-studio-21)が必要です。
5. AI を接続します。Claude Code の場合は、次を実行します：

   ```powershell
   claude mcp add --scope user fltune -- uvx fl-studio-mcp-tool
   ```

最後に *「FL Studio は接続されていますか？」* と聞いてみてください。

**AI に変更させる前に、プロジェクトを保存してください。**

## 自分のリサーチを取り込む

AI は、あなた自身のミックスノートも検索できます。**FL Tune Support** を開き、**Your research**、続けて **Import a folder...** をクリックします。`.md`、`.txt`、`.csv`、`.html`、`.docx` ファイルに対応しています。ノートは PC に残り、検索で見つかった部分だけが AI アプリに送られます。 ノートがまだない場合は、**Copy template for AI** でどの AI でも記入できる[テンプレート](../research-template.md)をコピーできます。AI は、ノートで勧められているプラグインを最初に選びます。

<img src="../assets/show-research.jpg" alt="AI がノートの値を使ってボーカルにリバーブを追加" width="800">

## 制限

- 完成した曲のステム分離はできません。
- Hz、dB、ms、% は、数値を表示するプラグインで使えます。
- 動作確認済みの AI アプリは Claude Code だけです。ブラウザー版の ChatGPT はまだ接続できません。デスクトップ版 ChatGPT などのアプリも動作するはずですが、まだ確認していません。
- 音声分析は、Windows の既定の出力で鳴っているすべての音を 4〜16 秒録音し、PC 上で測定してから録音を削除します。

[免責事項](../../DISCLAIMER.md)（英語） · [MIT ライセンス](../../LICENSE)。Image-Line とは関係のない独立したプロジェクトです。
