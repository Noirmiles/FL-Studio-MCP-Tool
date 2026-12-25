<div align="center">

<img src="../assets/logo.png" alt="FL Tune Support" width="140">

# FL Tune Support: FL Studio MCP Tool

**Un serveur MCP pour FL Studio. Laissez Claude, ChatGPT et d'autres IA produire et mixer avec vous.**

Demandez avec vos propres mots. L'IA lit la table de mixage, fait le changement dans FL Studio, vérifie le résultat et peut l'annuler.

[![GitHub stars](https://img.shields.io/github/stars/Noirmiles/FL-Studio-MCP-Tool?style=flat-square&logo=github)](https://github.com/Noirmiles/FL-Studio-MCP-Tool)
[![MIT](https://img.shields.io/github/license/Noirmiles/FL-Studio-MCP-Tool?style=flat-square&color=f4c430)](../../LICENSE)
![Windows 11](../assets/windows.svg)

<sub>[English](../../README.md) · [Español](README_es.md) · [Português (Brasil)](README_pt-BR.md) · **Français** · [Deutsch](README_de.md) · [日本語](README_ja.md) · [简体中文](README_zh.md)</sub>

<a href="../setup.md"><img alt="Commencer" src="https://img.shields.io/badge/Commencer-ff9d3c?style=for-the-badge" height="40"></a>

</div>

<sub>Traduction réalisée par IA. La version anglaise fait foi. Une erreur ? Proposez une correction.</sub>

## Ce que fait FL Studio MCP

MCP est le moyen standard pour les applications d'IA d'utiliser d'autres programmes. Ce serveur les relie à la table de mixage de FL Studio, avec des valeurs exactes et sans clics.

- Lit le volume, le panoramique, le mute, le solo, les plugins, les envois et les réglages des plugins
- Cherche dans vos plugins selon leur usage et ajoute des effets et des instruments
- Modifie ces valeurs, puis les relit pour confirmer
- Mesure le niveau sonore, l'équilibre des fréquences, les transitoires et la largeur stéréo
- Écrit des mélodies et des accords dans le piano roll, et programme des batteries
- Règle un sidechain avec Fruity Limiter
- Lit la playlist, place et retire des clips et fait de la place pour une intro
- Raccourcit, découpe, déplace et répète les clips, audio compris
- Supprime des effets et des canaux, ou clone des canaux
- Annule ses propres changements
- Cherche dans les notes de mixage fournies (en anglais)

## Logiciels nécessaires

- Windows (testé sous Windows 11)
- [FL Studio](https://www.image-line.com/fl-studio-download/) (testé avec 2026 et 21.2.3)
- [Python](https://www.python.org/downloads/latest/python3.13/) 3.11, 3.12 ou 3.13. Cochez **Add python.exe to PATH** à l'installation
- [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) (gratuit)
- Une application d'IA qui accepte les serveurs MCP locaux : [ChatGPT](https://chatgpt.com/download), [Claude](https://claude.com/download), [Claude Code](https://code.claude.com/docs/en/setup) ou un autre LLM

## Premiers pas

Le [guide pas à pas](../setup.md) (en anglais) contient des images. En bref :

1. Installez les logiciels ci-dessus et ouvrez FL Studio une fois.
2. Dans loopMIDI, tapez `FLTune-Midi` et cliquez sur **+**. Laissez loopMIDI ouvert.
3. [Téléchargez le projet](https://github.com/Noirmiles/FL-Studio-MCP-Tool/archive/refs/heads/main.zip), décompressez-le dans un dossier permanent, ouvrez PowerShell dans son dossier `bridge` et lancez :

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

4. Redémarrez FL Studio, ouvrez **Options > MIDI settings**, sélectionnez l'entrée `FLTune-Midi`, activez **Enable** et choisissez **FLTune Support** dans **Controller type**. FL Studio 21 demande [une étape de plus](../setup.md#extra-step-for-fl-studio-21).
5. Connectez votre IA. Pour Claude Code, lancez ceci dans le même dossier `bridge` :

   ```powershell
   claude mcp add --scope user fltune -- "$PWD\.venv\Scripts\fltune-mcp.exe"
   ```

Demandez ensuite : *« FL Studio est-il connecté ? »*

**Enregistrez votre projet avant de laisser une IA le modifier.**

## Limites

- Il ne peut pas enregistrer ni séparer un morceau terminé en stems.
- Hz, dB, ms et % fonctionnent avec les plugins qui affichent un nombre.
- Testé uniquement avec Claude Code. ChatGPT dans un navigateur ne peut pas encore se connecter. L'application de bureau ChatGPT et les autres devraient fonctionner, mais n'ont pas encore été testées.
- L'analyse enregistre tout ce qui passe par la sortie Windows par défaut pendant 4 à 16 secondes, le mesure sur votre PC et supprime l'enregistrement.

[Avertissement](../../DISCLAIMER.md) (en anglais) · [Licence MIT](../../LICENSE). Projet indépendant, sans lien avec Image-Line.
