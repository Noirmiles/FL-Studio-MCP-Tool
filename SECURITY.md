# Security

Please report security problems privately: on this repository's **Security**
tab, choose **Report a vulnerability**. Don't open a public issue.

Things worth knowing:

- The MCP server runs on your PC and talks to its client over standard
  input/output. It doesn't open a network port.
- Any program running as you can write to the FL Studio script's folder or to
  the MIDI port, and so can control the mixer.
