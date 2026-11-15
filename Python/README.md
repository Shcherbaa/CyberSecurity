# Python

Python tools I build for offensive security and day-to-day automation. Writing my own tooling is how I learn a technique properly, not just how to run it.

Every project has its own folder with a README that covers its purpose, usage and example output.

## Projects

| Project | Description | Key skills |
|---|---|---|
| [pdf_to_md](pdf_to_md/) | Converts PDFs or whole folders of PDFs to Markdown, with automatic OCR for scanned pages | PyMuPDF, Tesseract OCR, pathlib, click |
| [regex_trainer](regex_trainer/) | Interactive command-line trainer for regular expressions, with synthetic exercises that include secret detection | re, pathlib, error handling |
| [python_essentials](python_essentials/) | Runnable cheat-sheet of 35 Python topics for security work, from comprehensions to sockets, SQLite and browser automation | argparse, subprocess, socket, sqlite3, struct, requests |
| [network_tools](network_tools/) | Three small command-line network tools: a TCP client with optional TLS, a UDP client and a UDP test server, with separate error messages and script-friendly exit codes | socket, ssl (SNI, certificate validation), argparse, error handling |

## Responsible use

Offensive tools in this section are intended for learning and authorised testing only: my own lab, CTF platforms, or systems I have written permission to test.

## Requirements

Python 3.10+ (tested on 3.14). Each project lists its dependencies in its own `requirements.txt`.
