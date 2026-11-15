#!/usr/bin/env python3
"""Simple UDP server for testing UDP clients.

Listens on an address and port, prints every datagram it receives and answers
the sender with a fixed acknowledgement. Received datagrams are logged to
stdout, status and error messages go to stderr.

Exit codes: 0 - stopped after the first datagram (--once), 1 - could not bind,
2 - wrong arguments, 130 - interrupted with Ctrl+C.
"""
import argparse
import socket
import sys

# Maximum size of a datagram that recvfrom() accepts. The length field of the UDP header
# is 2 bytes, so a datagram is never larger than 65535 bytes
BUFFER_SIZE = 65535
# The same answer goes to every sender. Bytes, because a socket sends bytes, not text
REPLY = b"Your message was successfully received."


def parse_args():
    """Describe the command-line interface and return the parsed arguments."""
    # Create a parser. 'description' is shown in the --help output
    parser = argparse.ArgumentParser(
        description="Simple UDP server for testing: prints every datagram it receives "
                    "and answers the sender with a fixed acknowledgement."
    )

    # Every argument is an option with a default, so the server starts without any arguments.
    # The address selects the interface: 127.0.0.1 - this machine only, 0.0.0.0 - all interfaces
    parser.add_argument("-i", "--interface", default="127.0.0.1",
                        help="IP address of the interface to listen on (default: %(default)s)")
    parser.add_argument("-p", "--port", type=int, default=9999,
                        help="UDP port to listen on (default: %(default)s)")
    # The longest delay between pressing Ctrl+C and the exit, see settimeout() in main()
    parser.add_argument("-t", "--timeout", type=float, default=1.5,
                        help="seconds between checks for Ctrl+C (default: %(default)s)")
    # 'store_true': the option takes no value, its presence sets args.once to True
    parser.add_argument("--once", action="store_true", help="exit after the first datagram")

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
    """Bind the socket, then receive and acknowledge datagrams in a loop. Return an exit code."""
    # 'cli_args' stores the arguments: cli_args.interface, cli_args.port, ...
    cli_args = parse_args()

    # The outer 'try' covers the whole server, so Ctrl+C is handled the same way everywhere
    try:
        # AF_INET - IPv4, SOCK_DGRAM - UDP. 'with' closes the socket on any exit from the block
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            # On Windows Ctrl+C does not wake a blocked recvfrom(). With a timeout the call
            # returns regularly, and Python gets a chance to raise KeyboardInterrupt
            sock.settimeout(cli_args.timeout)

            # Stage 1: reserve the address and the port
            try:
                # bind() asks the kernel to deliver every datagram for this address and port
                # to this socket. The address is one argument: a tuple (ip, port)
                sock.bind((cli_args.interface, cli_args.port))
            # The port is already taken, the address does not belong to this machine,
            # or a port below 1024 is requested without root on Linux
            except OSError as e:
                print(f"[-] Could not bind to {cli_args.interface}:{cli_args.port}: {e}", file=sys.stderr)
                return 1

            # Stage 2: serve datagrams until Ctrl+C (or until the first one with --once)
            while True:
                try:
                    # Sleep until a datagram arrives or the timeout expires.
                    # recvfrom() returns a tuple: the data and the address of the sender, (ip, port)
                    data, address = sock.recvfrom(BUFFER_SIZE)
                    # decode() returns a new 'str', 'data' itself is not changed.
                    # errors="replace": bytes that are not valid UTF-8 become a placeholder
                    # character instead of raising UnicodeDecodeError
                    decoded_data = data.decode(errors="replace")
                    # A log line for a person, not data for another program: print() is enough,
                    # and on a terminal it shows the line at once
                    print(f"[+] Received {len(data)} bytes from {address[0]}:{address[1]}: {decoded_data}")
                    # Answer the sender: 'address' is already the (ip, port) tuple that sendto() needs
                    sock.sendto(REPLY, address)
                    # --once: leave the loop, execution continues at 'return 0'
                    if cli_args.once:
                        break
                # Nobody wrote within the timeout. Not an error: go back to waiting
                except TimeoutError:
                    continue
                # Windows only. An earlier reply went to a port that was already closed (the client
                # exited before the reply arrived), and the client's host answered with ICMP
                # "port unreachable". sendto() had already returned, so Windows keeps the error on
                # the socket and raises it from the next recvfrom() as WinError 10054.
                # The name comes from TCP (a connection reset by RST), but UDP has no connection,
                # and the error does not say which client it was. The socket still works: go back
                # to waiting. Linux does not report this ICMP error to an unconnected UDP socket
                except ConnectionResetError:
                    continue
    # Ctrl+C: the kernel sends SIGINT, Python turns it into KeyboardInterrupt.
    # It is not caught inside the loop, so it also ends 'while True'
    except KeyboardInterrupt:
        print("\n[!] Interrupted by user", file=sys.stderr)
        # 130 = 128 + signal number 2 (SIGINT), the usual code for "interrupted"
        return 130

    # 0 - success. Reached only with --once: without it the loop ends only with Ctrl+C
    return 0


# True only when the file is run directly, not when it is imported as a module
if __name__ == "__main__":
    # Run main() and use its return value as the exit code of the process
    sys.exit(main())
