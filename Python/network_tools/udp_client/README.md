# udp_client

A small command-line UDP client. It sends one datagram to a host and port and prints the first datagram that comes back.

It is a learning project: a minimal client written to practise UDP sockets and command-line conventions in Python.

## Features

- One datagram out, one datagram in: no connection, no handshake.
- The response goes to stdout, status and error messages go to stderr, so the output can be piped or saved without noise.
- Meaningful exit codes for use in scripts.
- Separate messages for a closed port, a missing response and a DNS failure.
- Works on Windows and Linux.

## Getting started

You need Python 3.10 or newer. There is nothing to install: the program uses only the standard library.

```
python udp_client.py --help
```

On Linux, use `python3` if `python` is not available.

To try the client without a real service, start [`udp_server`](../udp_server) from this repository in a second terminal. It listens on `127.0.0.1:9999` by default.

## Usage

```
udp_client.py [-h] [-t TIMEOUT] -d DATA [-v] host port
```

| Argument | Meaning |
|---|---|
| `host` | Target hostname or IP address |
| `port` | Target UDP port, 1-65535 |
| `-t`, `--timeout` | Seconds to wait for the response. Default: 5 |
| `-d`, `--data` | Data to send. Required |
| `-v`, `--verbose` | Print progress messages to stderr |

`--data` is required because UDP has no handshake: without data the client would send nothing to the network at all.

## Examples

The examples use bash. PowerShell differences are listed below.

Send a datagram and show the progress:

```bash
python3 udp_client.py 127.0.0.1 9999 -d hello -v
```

```
[+] Sent 5 bytes to 127.0.0.1:9999
[+] Received 39 bytes from 127.0.0.1:9999
Your message was successfully received.
```

Send a datagram that ends with a line break:

```bash
python3 udp_client.py 127.0.0.1 9999 -d $'hello\r\n'
```

Wait only two seconds for the response:

```bash
python3 udp_client.py 127.0.0.1 9999 -d hello -t 2
```

Save only the response and hide the status messages:

```bash
python3 udp_client.py 127.0.0.1 9999 -d hello > response.bin 2>/dev/null
```

Use the exit code in a script:

```bash
python3 udp_client.py 127.0.0.1 9999 -d ping -t 2 > /dev/null 2>&1 && echo "service answers"
```

### PowerShell

| | bash | PowerShell |
|---|---|---|
| Line break inside the data | `$'...\r\n'` | `` "...`r`n" `` |
| Hide stderr | `2>/dev/null` | `2>$null` |
| Exit code of the last command | `echo $?` | `echo $LASTEXITCODE` |

```powershell
python udp_client.py 127.0.0.1 9999 -d "hello`r`n" -v
```

The program sends the `--data` string exactly as it receives it from the shell, encoded as UTF-8. It does not add a line break and does not interpret `\r\n` itself.

## Output and exit codes

| Stream | Content |
|---|---|
| stdout | The raw bytes of the received datagram, nothing else |
| stderr | Progress (`[+]`), warnings (`[!]`) and errors (`[-]`) |

| Exit code | Meaning |
|---|---|
| `0` | A response was received and printed |
| `1` | No response within the timeout, closed port, DNS failure or another network error |
| `2` | Wrong command-line arguments |
| `130` | Interrupted with Ctrl+C |

### Closed port or no response

UDP has no handshake, so the client cannot always tell a closed port from a silent service.

| Situation | Windows | Linux |
|---|---|---|
| Nothing listens on the port and the host answers with ICMP "port unreachable" | `[-] Port ... is closed` | `[-] No response ...` after the timeout |
| The service does not answer, a packet is lost or a firewall drops it | `[-] No response ...` after the timeout | `[-] No response ...` after the timeout |

Windows passes the ICMP error to the socket, and the next read fails at once. Linux does not report it to a UDP socket that was not connected with `connect()`, so the client waits until the timeout.

A missing response therefore does not prove that the port is closed, and it does not prove that the datagram arrived.

## How it works

1. Create a UDP socket and set the timeout.
2. Encode the `--data` string and send it as one datagram with `sendto()`. The kernel picks the source port.
3. Wait for one datagram with `recvfrom()`. It returns the data and the address of the sender.
4. Write the data to stdout.

There is no read loop: one `recvfrom()` call returns exactly one whole datagram, and UDP has no end-of-stream marker to wait for.

## Limitations

- IPv4 only.
- One datagram each way: a second response datagram is not read, and nothing is sent again if a packet is lost.
- The data comes only from the command line and is sent as UTF-8 text; stdin is not read, so binary payloads (DNS, NTP, SNMP) cannot be sent.
- The first datagram that arrives at the client's port is accepted, whoever sent it. With `-v` the sender's address is shown.

## Security notes

- UDP is not encrypted: everything is sent in clear text.
- A UDP source address is easy to forge, so the address shown with `-v` is not proof of who answered.
- Send datagrams only to systems that you own or are allowed to test.

## Project structure

```
udp_client/
├── udp_client.py
├── requirements.txt
└── README.md
```
