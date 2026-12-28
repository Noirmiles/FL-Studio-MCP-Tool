<div align="center">

<img src="../assets/logo.png" alt="FL Tune Support" width="140">

# FL Tune Support: FL Studio MCP Tool

**Ein MCP-Server für FL Studio. Lass Claude, ChatGPT und andere KI-Tools mit dir produzieren und mischen.**

Frag einfach in deinen Worten. Die KI liest den Mixer, macht die Änderung in FL Studio, prüft das Ergebnis und kann es rückgängig machen.

[![GitHub stars](https://img.shields.io/github/stars/Noirmiles/FL-Studio-MCP-Tool?style=flat-square&logo=github)](https://github.com/Noirmiles/FL-Studio-MCP-Tool)
[![MIT](https://img.shields.io/github/license/Noirmiles/FL-Studio-MCP-Tool?style=flat-square&color=f4c430)](../../LICENSE)
![Windows 11](../assets/windows.svg)

<sub>[English](../../README.md) · [Español](README_es.md) · [Português (Brasil)](README_pt-BR.md) · [Français](README_fr.md) · **Deutsch** · [日本語](README_ja.md) · [简体中文](README_zh.md)</sub>

<a href="../setup.md"><img alt="Loslegen" src="https://img.shields.io/badge/Loslegen-ff9d3c?style=for-the-badge" height="40"></a>

</div>

<sub>Mit KI übersetzt. Maßgeblich ist die englische Version. Fehler gefunden? Schick eine Korrektur.</sub>

## Was FL Studio MCP macht

MCP ist der Standard, mit dem KI-Apps andere Programme nutzen. Dieser Server verbindet sie mit dem Mixer von FL Studio, mit exakten Werten und ohne Mausklicks.

- Liest Lautstärke, Panorama, Mute, Solo, Plugins, Sends und Plugin-Einstellungen
- Sucht in deinen Plugins nach Aufgabe und fügt Effekte und Instrumente hinzu
- Ändert diese Werte und liest sie zur Kontrolle erneut
- Misst Lautheit, Frequenzbalance, Transienten und Stereobreite
- Schreibt Melodien und Akkorde in die Piano Roll und programmiert Drums
- Richtet Sidechains mit Fruity Limiter ein
- Liest die Playlist, platziert und entfernt Clips und schafft Platz für ein Intro
- Kürzt, teilt, verschiebt und wiederholt Clips, auch Audio
- Löscht Effekte und Kanäle oder klont Kanäle
- Macht eigene Änderungen rückgängig
- Durchsucht die enthaltenen Mixing-Notizen (auf Englisch)

## Benötigte Software

- Windows (getestet unter Windows 11) oder ein Mac. macOS ist neu und wurde noch nicht mit FL Studio getestet
- [FL Studio](https://www.image-line.com/fl-studio-download/) (getestet mit 2026 und 21.2.3)
- uv (kostenlos): in PowerShell `winget install --id=astral-sh.uv -e`. Öffne danach ein neues PowerShell-Fenster
- [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) (kostenlos)
- Eine KI-App, die lokale MCP-Server unterstützt: [ChatGPT](https://chatgpt.com/download), [Claude](https://claude.com/download), [Claude Code](https://code.claude.com/docs/en/setup) oder ein anderes LLM

## Erste Schritte

Die [Schritt-für-Schritt-Anleitung](../setup.md) (auf Englisch) enthält Bilder. Kurz gesagt:

1. Installiere die Software oben und öffne FL Studio einmal.
2. Gib in loopMIDI `FLTune-Midi` ein und klicke auf **+**. Lass loopMIDI geöffnet.
3. Öffne PowerShell und führe diese zwei Befehle nacheinander aus:

   ```powershell
   uv tool install fl-studio-mcp-tool
   ```

   ```powershell
   uvx fl-studio-mcp-tool setup
   ```

4. Starte FL Studio neu, öffne **Options > MIDI settings**, wähle den Eingang `FLTune-Midi`, schalte **Enable** ein und wähle bei **Controller type** den Eintrag **FLTune Support**. FL Studio 21 braucht [einen weiteren Schritt](../setup.md#extra-step-for-fl-studio-21).
5. Verbinde deine KI. Für Claude Code führe aus:

   ```powershell
   claude mcp add --scope user fltune -- uvx fl-studio-mcp-tool
   ```

Frag dann: *„Ist FL Studio verbunden?“*

**Speichere dein Projekt, bevor eine KI es ändert.**

## Eigene Recherche importieren

Deine KI kann auch deine eigenen Mixing-Notizen durchsuchen. Öffne **FL Tune Support**, klicke auf **Your research** und dann auf **Import a folder...**. Gelesen werden `.md`-, `.txt`-, `.csv`-, `.html`- und `.docx`-Dateien. Deine Notizen bleiben auf deinem PC; nur die Abschnitte, die eine Suche findet, gehen an deine KI-App. Noch keine Notizen? Mit **Copy template for AI** kopierst du eine [Vorlage](../research-template.md), die jede KI ausfüllen kann. Plugins, die deine Notizen empfehlen, wählt deine KI zuerst.

<img src="../assets/show-research.jpg" alt="Die KI fügt der Stimme einen Hall mit den Werten aus deinen Notizen hinzu" width="800">

## Grenzen

- Es kann einen fertigen Song nicht in Stems trennen.
- Hz, dB, ms und % funktionieren bei Plugins, die eine Zahl anzeigen.
- Bisher nur mit Claude Code getestet. ChatGPT im Browser kann sich noch nicht verbinden. Die ChatGPT-Desktop-App und andere Apps sollten funktionieren, sind aber noch nicht getestet.
- Die Analyse nimmt 4 bis 16 Sekunden lang alles auf, was über die Windows-Standardausgabe läuft, misst es auf deinem PC und löscht die Aufnahme.

[Haftungsausschluss](../../DISCLAIMER.md) (auf Englisch) · [MIT-Lizenz](../../LICENSE). Unabhängiges Projekt ohne Verbindung zu Image-Line.
