# udp_server

A small command-line UDP server for testing UDP clients. It listens on an address and port, prints every datagram it receives and answers the sender with a fixed acknowledgement.

It is a learning project: a minimal server written to practise the server side of UDP sockets (`bind()`, `recvfrom()`, `sendto()`) in Python.

## Features

- Listens on one address and port; `127.0.0.1:9999` by default.
- Logs the size, the sender and the content of every datagram.
- Answers every sender, so a client can check that its datagram arrived.
- `--once` stops the server after the first datagram, which is convenient in scripts.
- Ctrl+C stops the server on Windows as well as on Linux.

## Getting started

You need Python 3.10 or newer. There is nothing to install: the program uses only the standard library.

```
python udp_server.py --help
```

On Linux, use `python3` if `python` is not available.

## Usage

```
udp_server.py [-h] [-i INTERFACE] [-p PORT] [-t TIMEOUT] [--once]
```

| Argument | Meaning |
|---|---|
| `-i`, `--interface` | IP address of the interface to listen on. Default: 127.0.0.1 |
| `-p`, `--port` | UDP port to listen on, 1-65535. Default: 9999 |
| `-t`, `--timeout` | Seconds between checks for Ctrl+C. Default: 1.5 |
| `--once` | Exit after the first datagram |

The interface is given as an IP address, not as a name:

| Address | Who can reach the server |
|---|---|
| `127.0.0.1` | Only programs on the same machine |
| The address of one interface, for example `192.168.56.1` | Only hosts that reach the machine through this interface |
| `0.0.0.0` | Everyone, through any interface |

## Examples

Start the server with the default settings:

```bash
python3 udp_server.py
```

In a second terminal, send a datagram with [`udp_client`](../udp_client):

```bash
python3 ../udp_client/udp_client.py 127.0.0.1 9999 -d hello
```

The server prints one line per datagram:

```
[+] Received 5 bytes from 127.0.0.1:60765: hello
```

The port after the address is the temporary source port that the kernel gave to the client.

Listen on another port and exit after the first datagram:

```bash
python3 udp_server.py -p 5005 --once
```

Listen on all interfaces:

```bash
python3 udp_server.py -i 0.0.0.0 -p 5005
```

Save the log to a file and keep the error messages on the screen:

```bash
python3 udp_server.py > datagrams.log
```

The same commands work in PowerShell with `python` instead of `python3`.

## Output and exit codes

| Stream | Content |
|---|---|
| stdout | One line for every received datagram |
| stderr | Warnings (`[!]`) and errors (`[-]`) |

| Exit code | Meaning |
|---|---|
| `0` | Stopped after the first datagram (`--once`) |
| `1` | Could not bind: the port is taken, the address does not belong to this machine, or the port needs more privileges |
| `2` | Wrong command-line arguments |
| `130` | Interrupted with Ctrl+C |

## How it works

1. Create a UDP socket and set the timeout.
2. `bind()` the socket to the address and port. From this moment the kernel puts every datagram for this address and port into the socket's receive buffer.
3. In a loop, wait for a datagram with `recvfrom()`. It returns the data and the address of the sender.
4. Print a log line and send the acknowledgement back to that address with `sendto()`.
5. Go back to step 3, or exit with `--once`.

### Why the server has a timeout

A server normally waits for a client as long as it takes. On Windows, however, Ctrl+C does not wake a blocked `recvfrom()`: the key press is noticed only when the call returns. With a timeout the call returns regularly, the server checks for Ctrl+C and goes back to waiting. The `--timeout` value is therefore the longest delay between Ctrl+C and the exit.

### Why the server ignores ConnectionResetError

If a client exits before the answer reaches it, the answer goes to a closed port, and the client's host replies with ICMP "port unreachable". `sendto()` has already returned by then, so Windows keeps the error on the socket and raises it from the next `recvfrom()` as `ConnectionResetError` (WinError 10054). The name comes from TCP, but UDP has no connection, and the socket itself still works. The server therefore skips the error and goes back to waiting. Linux does not report this ICMP error to a UDP socket that was not connected with `connect()`.

## Limitations

- IPv4 only.
- The answer is always the same text. It is not an echo server: the received data is not sent back.
- Datagrams are handled one at a time, in the order they arrive.
- Received data is shown as UTF-8 text; bytes that are not valid UTF-8 are replaced with a placeholder character.
- When stdout is redirected to a file, Python buffers the log lines, so they can appear in the file with a delay.

## Security notes

- The default address `127.0.0.1` keeps the server reachable only from the same machine. With `-i 0.0.0.0` it is visible to every network the machine is connected to.
- The server answers every sender without any authentication, and a UDP source address is easy to forge. Do not leave it running on a public interface.
- Nothing is encrypted: datagrams travel in clear text.
- Run it only on systems and networks that you own or are allowed to test.

## Project structure

```
udp_server/
├── udp_server.py
├── requirements.txt
└── README.md
```
