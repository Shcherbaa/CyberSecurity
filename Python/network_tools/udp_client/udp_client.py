#!/usr/bin/env python3
"""Simple UDP client.

Sends one datagram to a host and prints the first datagram that comes back.
The response goes to stdout, all status messages go to stderr.

Exit codes: 0 - a response was received, 1 - no response or network error,
2 - wrong arguments, 130 - interrupted with Ctrl+C.
"""
import argparse
import socket
import sys

# Maximum size of a datagram that recvfrom() accepts. The length field of the UDP header
# is 2 bytes, so a datagram is never larger than 65535 bytes
BUFFER_SIZE = 65535


def parse_args():
    """Describe the command-line interface and return the parsed arguments."""
    # Create a parser. 'description' is shown in the --help output
    parser = argparse.ArgumentParser(
        description="Simple UDP client: sends one datagram and prints the response. "
                    "The response goes to stdout, status messages go to stderr."
    )

    # Positional arguments: required, identified by their position
    parser.add_argument("host", help="target hostname or IP address")
    parser.add_argument("port", type=int, help="target UDP port (1-65535)")

    # Options: identified by name, the order does not matter
    # '%(default)s' is a placeholder: argparse replaces it with the value of 'default='
    parser.add_argument("-t", "--timeout", type=float, default=5,
                        help="seconds to wait for the response (default: %(default)s)")
    # Required: UDP has no handshake, so without data nothing is sent to the network at all
    parser.add_argument("-d", "--data", required=True, help="data to send (required)")
    parser.add_argument("-v", "--verbose", action="store_true", help="print progress messages to stderr")

    # Read sys.argv and return a 'Namespace' object: arguments become its attributes
    args = parser.parse_args()

    # Checks that argparse cannot do itself.
    # 'parser.error()' prints usage and the message to stderr and exits with code 2
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    if args.timeout <= 0:
        parser.error("timeout must be greater than 0")

    return args


def main():
    """Send one datagram, wait for one response, print it. Return an exit code."""
    # 'cli_args' stores the arguments: cli_args.host, cli_args.port, ...
    cli_args = parse_args()

    # The outer 'try' covers every stage, so Ctrl+C is handled the same way everywhere
    try:
        # AF_INET - IPv4, SOCK_DGRAM - UDP. 'with' closes the socket on any exit from the block.
        # There is no connect(): UDP has no handshake and the kernel keeps no connection state
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            # Without a timeout, recvfrom() could wait forever: UDP does not report a lost datagram
            sock.settimeout(cli_args.timeout)

            try:
                # Stage 1: send one datagram
                # A socket works with bytes, but the argument is a 'str': encode it first
                message_to_send = cli_args.data.encode()
                # One sendto() call = one datagram. The address is a tuple (host, port) and is
                # passed with every call. The kernel picks the source port on the first send
                sock.sendto(message_to_send, (cli_args.host, cli_args.port))
                if cli_args.verbose:
                    print(f"[+] Sent {len(message_to_send)} bytes to {cli_args.host}:{cli_args.port}",
                          file=sys.stderr)

                # Stage 2: wait for one datagram
                # recvfrom() returns a tuple: the data and the address of the sender, (ip, port).
                # One call takes exactly one whole datagram, so no read loop is needed
                data, address = sock.recvfrom(BUFFER_SIZE)
                if cli_args.verbose:
                    print(f"[+] Received {len(data)} bytes from {address[0]}:{address[1]}", file=sys.stderr)

                # Stage 3: print the response
                # The response is the result of the program: write the raw bytes to stdout.
                # No flush() here: the program ends right after this line, and Python flushes
                # the buffer on exit
                sys.stdout.buffer.write(data)
            # No datagram came back within the timeout. UDP gives no reason: the service may be
            # silent, the datagram or the response may be lost, or a firewall may drop the packets
            except TimeoutError:
                print(f"[-] No response from {cli_args.host}:{cli_args.port} within {cli_args.timeout} s: "
                      "the datagram was sent, the reason is unknown", file=sys.stderr)
                return 1
            # The host answered with ICMP "port unreachable": nothing listens on the port.
            # Windows reports it as ConnectionResetError (WinError 10054) in recvfrom().
            # Linux does not pass it to an unconnected UDP socket: there the result is a timeout
            except ConnectionResetError:
                print(f"[-] Port {cli_args.port} on {cli_args.host} is closed (ICMP port unreachable)",
                      file=sys.stderr)
                return 1
            # DNS could not turn the name into an address: nothing was sent
            except socket.gaierror as e:
                print(f"[-] Could not resolve hostname '{cli_args.host}': {e}", file=sys.stderr)
                return 1
            # Any other network error. It goes last: the three above are subclasses of OSError
            except OSError as e:
                print(f"[-] Network error: {e}", file=sys.stderr)
                return 1
    # Ctrl+C: the kernel sends SIGINT, Python turns it into KeyboardInterrupt
    except KeyboardInterrupt:
        print("\n[!] Interrupted by user", file=sys.stderr)
        # 130 = 128 + signal number 2 (SIGINT), the usual code for "interrupted"
        return 130

    # 0 - success: a response was received and printed
    return 0


# True only when the file is run directly, not when it is imported as a module
if __name__ == "__main__":
    # Run main() and use its return value as the exit code of the process
    sys.exit(main())
