# tcp_client

A small command-line TCP client with optional TLS. It connects to a host and port, optionally sends data and prints everything the server answers.

It is a learning project: a minimal `nc`-style client written to practise sockets, TLS and command-line conventions in Python.

## Features

- Plain TCP or TLS (`--tls`) on any port.
- Certificate validation is on by default; `-k` turns it off for self-signed certificates.
- The response goes to stdout, status and error messages go to stderr, so the output can be piped or saved without noise.
- Meaningful exit codes for use in scripts.
- Separate messages for a closed port, a timeout, a DNS failure and a TLS failure.
- Works on Linux, macOS and Windows.

## Getting started

You need Python 3.10 or newer. There is nothing to install: the program uses only the standard library.

```
python tcp_client.py --help
```

On Linux and macOS, use `python3` if `python` is not available.

## Usage

```
tcp_client.py [-h] [-t TIMEOUT] [-d DATA] [--tls] [-k] [-v] host port
```

| Argument | Meaning |
|---|---|
| `host` | Target hostname or IP address |
| `port` | Target port, 1-65535 |
| `-t`, `--timeout` | Seconds to wait for the connection and for each read. Default: 5 |
| `-d`, `--data` | Data to send right after connecting |
| `--tls` | Wrap the connection in TLS |
| `-k`, `--insecure` | Skip TLS certificate validation. Requires `--tls` |
| `-v`, `--verbose` | Print progress messages to stderr |

## Examples

The examples use bash. PowerShell differences are listed below.

Read a banner from a service that speaks first:

```bash
python3 tcp_client.py 127.0.0.1 22
```

Send an HTTP request over plain TCP:

```bash
python3 tcp_client.py 127.0.0.1 8000 -d $'GET / HTTP/1.0\r\n\r\n'
```

Send an HTTP request over TLS and show the progress:

```bash
python3 tcp_client.py example.com 443 --tls -v -d $'GET / HTTP/1.0\r\nHost: example.com\r\n\r\n'
```

```
[+] TCP connection to example.com:443 established
[+] TLS handshake completed: TLSv1.3, TLS_AES_256_GCM_SHA384
[+] Server certificate: {...}
HTTP/1.1 200 OK
Content-Type: text/html; charset=utf-8
...
```

Connect to a server with a self-signed certificate:

```bash
python3 tcp_client.py 10.10.10.5 8443 --tls -k -v
```

Save only the response and hide the status messages:

```bash
python3 tcp_client.py 127.0.0.1 8000 -d $'GET / HTTP/1.0\r\n\r\n' > response.txt 2>/dev/null
```

Use the exit code in a script:

```bash
python3 tcp_client.py 127.0.0.1 8000 -t 2 > /dev/null 2>&1 && echo "port answers"
```

### PowerShell

| | bash | PowerShell |
|---|---|---|
| Line break inside the data | `$'...\r\n'` | `` "...`r`n" `` |
| Hide stderr | `2>/dev/null` | `2>$null` |
| Exit code of the last command | `echo $?` | `echo $LASTEXITCODE` |

```powershell
python tcp_client.py 127.0.0.1 8000 -d "GET / HTTP/1.0`r`n`r`n"
```

The program sends the `--data` string exactly as it receives it from the shell. It does not add a line break and does not interpret `\r\n` itself.

## Output and exit codes

| Stream | Content |
|---|---|
| stdout | The raw bytes received from the server, nothing else |
| stderr | Progress (`[+]`), warnings (`[!]`), notices (`[~]`) and errors (`[-]`) |

| Exit code | Meaning |
|---|---|
| `0` | The connection worked. The server closed it, or stopped sending within the timeout |
| `1` | Network or TLS error: port closed, timeout while connecting, DNS failure, untrusted certificate, failed handshake, broken connection |
| `2` | Wrong command-line arguments |
| `130` | Interrupted with Ctrl+C |

Reading ends in one of two ways, both with code `0`:

- The server closes the connection. Nothing is printed.
- The server stops sending but keeps the connection open. After the timeout the program prints `[~] No more data ...` to stderr, because the response may be incomplete.

## How it works

The program has four functions: `parse_args()`, `main()`, `wrap_tls()` and `send_and_receive()`.

1. `parse_args()` reads the command line and checks the values that `argparse` cannot check itself (port range, timeout, `-k` without `--tls`).
2. `main()` creates a TCP socket, sets the timeout and connects. A closed port, a timeout and a DNS failure are reported separately.
3. With `--tls`, `wrap_tls()` creates a TLS context, wraps the connected socket and runs the handshake. The hostname is sent as SNI and checked against the certificate. The function returns the TLS socket, or `None` if the handshake failed.
4. `send_and_receive()` sends the `--data` bytes, if any, then reads in a loop and writes each chunk to stdout until the server closes the connection or the timeout expires. It returns the exit code, and `main()` passes it on.

Every socket is closed by a `with` block on every exit path: the TCP socket in `main()`, the TLS socket in its own block around the exchange. A failed handshake leaves nothing to close, because the `ssl` module closes the TLS socket itself.

## Limitations

- IPv4 only.
- One request, one response: there is no interactive mode and stdin is not read.
- No listening mode.
- On Windows, a site with a valid certificate can fail validation with `unable to get local issuer certificate`. Python uses the Windows certificate store, and Windows downloads some root certificates only on first use. Opening the site once with a system tool, for example `Invoke-WebRequest https://example.com`, adds the missing root.

## Security notes

- `-k` keeps the encryption but removes the identity check: the client accepts any certificate, including one from an attacker in the middle. Use it only for lab machines and internal services with self-signed certificates.
- Without `--tls`, everything is sent in clear text.
- Connect only to systems that you own or are allowed to test.

## Project structure

```
tcp_client/
├── tcp_client.py
├── requirements.txt
└── README.md
```
