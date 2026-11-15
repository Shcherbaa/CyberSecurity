# network_tools

Three small command-line network tools in Python: a TCP client with optional TLS, a UDP client and a UDP server to test it with.

They are learning projects, written to practise the socket API, TLS and command-line conventions in Python. Each tool is a single self-contained script that uses only the standard library.

## Tools

| Tool | Protocol | What it does |
|---|---|---|
| [`tcp_client`](tcp_client) | TCP, optional TLS | Connects to a host, optionally sends data and prints everything the server answers. Validates certificates by default; `-k` accepts self-signed ones |
| [`udp_client`](udp_client) | UDP | Sends one datagram and prints the first datagram that comes back. Reports a closed port when the host answers with ICMP "port unreachable" |
| [`udp_server`](udp_server) | UDP | A test server: logs every datagram it receives and answers the sender with a fixed acknowledgement |

Each folder has its own README with all options, examples, exit codes and limitations.

## Requirements

Python 3.10 or newer. There is nothing to install: no third-party packages are used.

## Quick start

Talk to a web server over TLS:

```bash
python3 tcp_client/tcp_client.py example.com 443 --tls -v -d $'HEAD / HTTP/1.0\r\nHost: example.com\r\n\r\n'
```

Try the UDP pair in two terminals:

```bash
# terminal 1
python3 udp_server/udp_server.py

# terminal 2
python3 udp_client/udp_client.py 127.0.0.1 9999 -d hello -v
```

On Windows, use `python` instead of `python3`. In PowerShell a line break inside the data is written as `` "...`r`n" ``.

## Common conventions

All three tools follow the same rules, so they behave predictably in scripts:

- **Data and messages are separated.** The useful output (the server response or the datagram log) goes to stdout. Status and error messages go to stderr, so `> file` or `2>/dev/null` gives clean data.
- **Message prefixes:** `[+]` progress, `[!]` warning, `[~]` notice, `[-]` error. Progress messages appear only with `-v` where the tool has it.
- **Exit codes:** `0` success, `1` network or TLS error, `2` wrong command-line arguments, `130` interrupted with Ctrl+C.
- **Timeouts everywhere.** No call waits forever. The UDP server uses its timeout to notice Ctrl+C on Windows, where a blocked `recvfrom()` does not react to it.
- **Separate error messages.** A closed port, a timeout, a DNS failure and a TLS failure are reported separately, not as one generic error.

## What the code covers

- TCP: `connect()`, `sendall()`, reading with `recv()` in a loop until the server closes the connection or goes silent.
- TLS on top of TCP: `ssl.create_default_context()`, SNI, certificate and hostname validation, and who owns and closes the TLS socket after `wrap_socket()`.
- UDP: `sendto()` and `recvfrom()` without a connection, `bind()` on the server side, one datagram per call.
- Error handling: mapping operating-system errors (`ConnectionRefusedError`, `TimeoutError`, `socket.gaierror`, `ssl.SSLError`, `ConnectionResetError`) to clear messages and exit codes.
- Platform differences between Windows and Linux: how ICMP "port unreachable" reaches a UDP socket, and how Ctrl+C interrupts a blocked call.
- Command-line conventions: `argparse` with extra value checks, stdout and stderr, exit codes, `sys.exit(main())`.

The source files are commented on almost every line, because they double as study notes.

## Project structure

```
network_tools/
├── tcp_client/
│   ├── tcp_client.py
│   ├── requirements.txt
│   └── README.md
├── udp_client/
│   ├── udp_client.py
│   ├── requirements.txt
│   └── README.md
├── udp_server/
│   ├── udp_server.py
│   ├── requirements.txt
│   └── README.md
└── README.md
```

## Legal use

Use these tools only against systems that you own or are explicitly allowed to test.
