<div align="center">

<img src="../assets/logo.png" alt="FL Tune Support" width="140">

# FL Tune Support: FL Studio MCP Tool

**Un servidor MCP para FL Studio. Deja que Claude, ChatGPT y otras IA produzcan y mezclen contigo.**

Pide lo que quieras con tus palabras. La IA lee el mezclador, hace el cambio en FL Studio, comprueba que funcionó y puede deshacerlo.

[![GitHub stars](https://img.shields.io/github/stars/Noirmiles/FL-Studio-MCP-Tool?style=flat-square&logo=github)](https://github.com/Noirmiles/FL-Studio-MCP-Tool)
[![MIT](https://img.shields.io/github/license/Noirmiles/FL-Studio-MCP-Tool?style=flat-square&color=f4c430)](../../LICENSE)
![Windows 11](../assets/windows.svg)

<sub>[English](../../README.md) · **Español** · [Português (Brasil)](README_pt-BR.md) · [Français](README_fr.md) · [Deutsch](README_de.md) · [日本語](README_ja.md) · [简体中文](README_zh.md)</sub>

<a href="../setup.md"><img alt="Empezar" src="https://img.shields.io/badge/Empezar-ff9d3c?style=for-the-badge" height="40"></a>

</div>

<sub>Traducción hecha con IA. La versión en inglés es la oficial. ¿Ves un error? Envía una corrección.</sub>

## Qué hace FL Studio MCP

MCP es la forma estándar en que las aplicaciones de IA usan otros programas. Este servidor las conecta al mezclador de FL Studio, con valores exactos y sin clics.

- Lee volumen, paneo, mute, solo, plugins, envíos y ajustes de plugins
- Busca entre tus plugins por función y añade efectos e instrumentos
- Cambia esos valores y los vuelve a leer para confirmarlos
- Mide sonoridad, equilibrio de frecuencias, transitorios y amplitud estéreo
- Escribe melodías y acordes en el piano roll, y programa baterías
- Configura sidechain con Fruity Limiter
- Lee la playlist, coloca y quita clips y hace sitio para una intro
- Recorta, divide, mueve y repite clips, también de audio
- Elimina efectos y canales, o clona canales
- Deshace sus propios cambios
- Busca en las notas de mezcla incluidas (en inglés)

## Software necesario

- Windows (probado en Windows 11) o un Mac. macOS es nuevo y aún no se ha probado con FL Studio
- [FL Studio](https://www.image-line.com/fl-studio-download/) (probado en 2026 y 21.2.3)
- uv (gratis): en PowerShell, `winget install --id=astral-sh.uv -e`. Después abre una ventana nueva de PowerShell
- [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) (gratis)
- Una aplicación de IA compatible con servidores MCP locales: [ChatGPT](https://chatgpt.com/download), [Claude](https://claude.com/download), [Claude Code](https://code.claude.com/docs/en/setup) u otro LLM

## Primeros pasos

La [guía paso a paso](../setup.md) (en inglés) tiene imágenes. En resumen:

1. Instala el software anterior y abre FL Studio una vez.
2. En loopMIDI, escribe `FLTune-Midi` y pulsa **+**. Deja loopMIDI abierto.
3. Abre PowerShell y ejecuta estos dos comandos, uno por uno:

   ```powershell
   uv tool install fl-studio-mcp-tool
   ```

   ```powershell
   uvx fl-studio-mcp-tool setup
   ```

4. Reinicia FL Studio, abre **Options > MIDI settings**, selecciona la entrada `FLTune-Midi`, activa **Enable** y elige **FLTune Support** en **Controller type**. FL Studio 21 necesita [un paso más](../setup.md#extra-step-for-fl-studio-21).
5. Conecta tu IA. Para Claude Code, ejecuta:

   ```powershell
   claude mcp add --scope user fltune -- uvx fl-studio-mcp-tool
   ```

Después pregunta: *"¿Está conectado FL Studio?"*

**Guarda tu proyecto antes de dejar que una IA lo cambie.**

## Importa tu investigación

Tu IA también puede buscar en tus propias notas de mezcla. Abre **FL Tune Support**, pulsa **Your research** y luego **Import a folder...**. Lee archivos `.md`, `.txt`, `.csv`, `.html` y `.docx`. Tus notas se quedan en tu PC; solo las partes que encuentra una búsqueda van a tu aplicación de IA. ¿Aún no tienes notas? **Copy template for AI** copia una [plantilla](../research-template.md) que cualquier IA puede rellenar. Tu IA elige primero los plugins que recomiendan tus notas.

<img src="../assets/show-research.jpg" alt="La IA añade una reverb a la voz con los valores de tus notas" width="800">

## Límites

- No puede separar en stems una canción terminada.
- Hz, dB, ms y % funcionan en los plugins que muestran un número.
- Solo se ha probado con Claude Code. ChatGPT en el navegador aún no puede conectarse. ChatGPT de escritorio y otras aplicaciones deberían funcionar, pero aún no se han probado.
- El análisis graba todo lo que suena en la salida predeterminada de Windows durante 4 a 16 segundos, lo mide en tu PC y borra la grabación.

[Aviso legal](../../DISCLAIMER.md) (en inglés) · [Licencia MIT](../../LICENSE). Proyecto independiente, sin relación con Image-Line.
