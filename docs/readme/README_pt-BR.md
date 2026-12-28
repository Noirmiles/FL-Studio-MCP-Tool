<div align="center">

<img src="../assets/logo.png" alt="FL Tune Support" width="140">

# FL Tune Support: FL Studio MCP Tool

**Um servidor MCP para o FL Studio. Deixe o Claude, o ChatGPT e outras IAs produzirem e mixarem com você.**

Peça com suas próprias palavras. A IA lê o mixer, faz a mudança no FL Studio, confere se funcionou e pode desfazer.

[![GitHub stars](https://img.shields.io/github/stars/Noirmiles/FL-Studio-MCP-Tool?style=flat-square&logo=github)](https://github.com/Noirmiles/FL-Studio-MCP-Tool)
[![MIT](https://img.shields.io/github/license/Noirmiles/FL-Studio-MCP-Tool?style=flat-square&color=f4c430)](../../LICENSE)
![Windows 11](../assets/windows.svg)

<sub>[English](../../README.md) · [Español](README_es.md) · **Português (Brasil)** · [Français](README_fr.md) · [Deutsch](README_de.md) · [日本語](README_ja.md) · [简体中文](README_zh.md)</sub>

<a href="../setup.md"><img alt="Começar" src="https://img.shields.io/badge/Come%C3%A7ar-ff9d3c?style=for-the-badge" height="40"></a>

</div>

<sub>Tradução feita com IA. A versão em inglês é a oficial. Encontrou um erro? Envie uma correção.</sub>

## O que o FL Studio MCP faz

MCP é a forma padrão de os aplicativos de IA usarem outros programas. Este servidor os conecta ao mixer do FL Studio, com valores exatos e sem cliques.

- Lê volume, pan, mute, solo, plugins, envios e ajustes de plugins
- Procura nos seus plugins pela função e adiciona efeitos e instrumentos
- Altera esses valores e os lê de novo para confirmar
- Mede loudness, equilíbrio de frequências, transientes e largura estéreo
- Escreve melodias e acordes no piano roll e programa baterias
- Configura sidechain com o Fruity Limiter
- Lê a playlist, coloca e remove clipes e abre espaço para uma intro
- Apara, divide, move e repete clipes, inclusive de áudio
- Exclui efeitos e canais, ou clona canais
- Desfaz as próprias mudanças
- Pesquisa nas notas de mixagem incluídas (em inglês)

## Programas necessários

- Windows (testado no Windows 11) ou um Mac. O macOS é novo e ainda não foi testado com o FL Studio
- [FL Studio](https://www.image-line.com/fl-studio-download/) (testado no 2026 e no 21.2.3)
- uv (grátis): no PowerShell, `winget install --id=astral-sh.uv -e`. Depois abra uma nova janela do PowerShell
- [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) (grátis)
- Um aplicativo de IA compatível com servidores MCP locais: [ChatGPT](https://chatgpt.com/download), [Claude](https://claude.com/download), [Claude Code](https://code.claude.com/docs/en/setup) ou outro LLM

## Primeiros passos

O [guia passo a passo](../setup.md) (em inglês) tem imagens. Em resumo:

1. Instale os programas acima e abra o FL Studio uma vez.
2. No loopMIDI, digite `FLTune-Midi` e clique em **+**. Deixe o loopMIDI aberto.
3. Abra o PowerShell e execute estes dois comandos, um de cada vez:

   ```powershell
   uv tool install fl-studio-mcp-tool
   ```

   ```powershell
   uvx fl-studio-mcp-tool setup
   ```

4. Reinicie o FL Studio, abra **Options > MIDI settings**, selecione a entrada `FLTune-Midi`, ative **Enable** e escolha **FLTune Support** em **Controller type**. O FL Studio 21 precisa de [mais um passo](../setup.md#extra-step-for-fl-studio-21).
5. Conecte sua IA. Para o Claude Code, execute:

   ```powershell
   claude mcp add --scope user fltune -- uvx fl-studio-mcp-tool
   ```

Depois pergunte: *"O FL Studio está conectado?"*

**Salve seu projeto antes de deixar uma IA alterá-lo.**

## Importe sua pesquisa

Sua IA também pode pesquisar nas suas próprias notas de mixagem. Abra o **FL Tune Support**, clique em **Your research** e depois em **Import a folder...**. Ele lê arquivos `.md`, `.txt`, `.csv`, `.html` e `.docx`. Suas notas ficam no seu PC; só as partes encontradas em uma pesquisa vão para o seu aplicativo de IA. Ainda não tem notas? **Copy template for AI** copia um [modelo](../research-template.md) que qualquer IA pode preencher. Sua IA escolhe primeiro os plugins recomendados pelas suas notas.

<img src="../assets/show-research.jpg" alt="A IA adiciona um reverb à voz com os valores das suas notas" width="800">

## Limites

- Não separa uma música pronta em stems.
- Hz, dB, ms e % funcionam nos plugins que mostram um número.
- Só foi testado com o Claude Code. O ChatGPT no navegador ainda não consegue se conectar. O ChatGPT para desktop e outros aplicativos devem funcionar, mas ainda não foram testados.
- A análise grava tudo o que toca na saída padrão do Windows por 4 a 16 segundos, mede no seu PC e apaga a gravação.

[Aviso legal](../../DISCLAIMER.md) (em inglês) · [Licença MIT](../../LICENSE). Projeto independente, sem vínculo com a Image-Line.
