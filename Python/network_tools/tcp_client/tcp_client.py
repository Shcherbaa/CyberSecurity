#!/usr/bin/env python3
"""Simple TCP client with optional TLS.

Connects to a host, optionally sends data and prints everything the server
answers. The response goes to stdout, all status messages go to stderr.

Exit codes: 0 - success, 1 - network or TLS error, 2 - wrong arguments,
130 - interrupted with Ctrl+C.
"""
import argparse
import socket
import ssl
import sys

# Maximum number of bytes one recv() call returns; a longer response is read in several calls
BUFFER_SIZE = 4096


def parse_args():
    """Describe the command-line interface and return the parsed arguments."""
    # Create a parser. 'description' is shown in the --help output
    parser = argparse.ArgumentParser(
        description="Simple TCP client with optional TLS. "
                    "The response goes to stdout, status messages go to stderr."
    )

    # Positional arguments: required, identified by their position
    parser.add_argument("host", help="target hostname or IP address")
    parser.add_argument("port", type=int, help="target port (1-65535)")

    # Options: identified by name, the order does not matter
    # '%(default)s' is a placeholder: argparse replaces it with the value of 'default='
    # in the --help output (here it prints "default: 5"). Change 'default' and the help follows
    parser.add_argument("-t", "--timeout", type=float, default=5,
                        help="seconds to wait for the connection and for each read (default: %(default)s)")
    parser.add_argument("-d", "--data", help="data to send right after connecting")
    parser.add_argument("--tls", action="store_true", help="wrap the connection in TLS")
    parser.add_argument("-k", "--insecure", action="store_true",
                        help="skip TLS certificate validation (for self-signed certificates); requires --tls")
    parser.add_argument("-v", "--verbose", action="store_true", help="print progress messages to stderr")

    # Read sys.argv and return a 'Namespace' object: arguments become its attributes
    args = parser.parse_args()

    # Checks that argparse cannot do itself.
    # 'parser.error()' prints usage and the message to stderr and exits with code 2
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    if args.timeout <= 0:
        parser.error("timeout must be greater than 0")
    if args.insecure and not args.tls:
        parser.error("-k/--insecure requires --tls (TLS is not enabled by default)")

    return args


def send_and_receive(data, sock, host, timeout):
    """Send the data (if any), copy the server's response to stdout. Return an exit code."""
    try:
        if data:
            # A socket works with bytes, but the argument is a 'str': encode it first
            encoded_message = data.encode()
            # send() may copy only a part of the data into the kernel buffer.
            # sendall() repeats until everything is sent
            sock.sendall(encoded_message)
        while True:
            # Read up to BUFFER_SIZE bytes that are already in the receive buffer
            received = sock.recv(BUFFER_SIZE)
            # b'' means the server closed the connection: leave the loop.
            # No exception is raised, so execution reaches 'return 0'
            if not received:
                break
            # The response is the result of the program: write the raw bytes to stdout
            sys.stdout.buffer.write(received)
            # Push the bytes out now, so they appear before any later stderr message
            sys.stdout.buffer.flush()
        return 0
    # The server stopped sending but kept the connection open.
    # Printed without -v on purpose: both endings return 0, and this message is
    # the only way to tell a timeout from a connection closed by the server
    except TimeoutError:
        print(f"[~] No more data from {host} within {timeout} s: "
              "the response may be incomplete", file=sys.stderr)
        return 0
    # The connection broke while sending or reading, for example the server sent RST
    except OSError as e:
        print(f"[-] Connection error: {e}", file=sys.stderr)
        return 1


def wrap_tls(insecure, verbose, host, sock):
    """Wrap a connected TCP socket in TLS and run the handshake.

    Return the TLS socket, or None if the handshake failed (the error is already printed).
    The caller owns the returned socket and must close it.
    """
    try:
        # The context holds the TLS settings. Certificate validation is enabled by default
        context = ssl.create_default_context()
        if insecure:
            # The order matters: ssl refuses to disable certificate validation
            # while hostname checking is still enabled
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            if verbose:
                print("[!] Certificate validation is disabled (-k/--insecure)", file=sys.stderr)
        # Wrap the connected socket: the handshake happens inside this call.
        # 'server_hostname' is sent to the server (SNI) and compared with the certificate.
        # The result is a new object that takes over the connection: 'sock' stays an empty
        # shell. If the handshake fails, ssl closes the new object itself and raises
        tls_sock = context.wrap_socket(sock, server_hostname=host)
        if verbose:
            # version() - protocol version, cipher() - tuple (cipher name, protocol version, key bits)
            print(f"[+] TLS handshake completed: {tls_sock.version()}, {tls_sock.cipher()[0]}", file=sys.stderr)
            # getpeercert() - dictionary with the certificate fields; empty when validation is disabled
            certificate = tls_sock.getpeercert()
            if certificate:
                print(f"[+] Server certificate: {certificate}", file=sys.stderr)
        # Success: hand the TLS socket to the caller
        return tls_sock
    # The certificate is self-signed, expired or issued for another name.
    # It goes first: it is a subclass of SSLError
    except ssl.SSLCertVerificationError as e:
        print(f"[-] Certificate of {host} is not trusted: {e}\n"
              "    Use -k/--insecure to skip validation", file=sys.stderr)
        # None means "no socket". Exit codes are the job of main(): it turns None into 1
        return None
    # The handshake failed, for example the server does not speak TLS on this port
    except ssl.SSLError as e:
        print(f"[-] TLS handshake with {host} failed: {e}", file=sys.stderr)
        return None
    # Any other network error during the handshake, including a timeout
    except OSError as e:
        print(f"[-] TLS handshake with {host} failed: {e}", file=sys.stderr)
        return None


def main():
    """Connect, optionally start TLS, send data, print the response. Return an exit code."""
    # 'cli_args' stores the arguments: cli_args.host, cli_args.port, ...
    cli_args = parse_args()

    # The outer 'try' covers every stage, so Ctrl+C is handled the same way everywhere
    try:
        # AF_INET - IPv4, SOCK_STREAM - TCP. 'with' closes the socket on any exit from the block.
        # With --tls the connection moves to a TLS socket, which is closed by its own 'with' below
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            # Without a timeout, connect() and recv() could wait forever
            sock.settimeout(cli_args.timeout)

            # Stage 1: TCP connection (SYN, SYN-ACK, ACK)
            try:
                # connect() returns nothing on success and raises an exception on failure
                sock.connect((cli_args.host, cli_args.port))
                if cli_args.verbose:
                    print(f"[+] TCP connection to {cli_args.host}:{cli_args.port} established", file=sys.stderr)
            # The server answered with RST: the host is up, nothing listens on the port
            except ConnectionRefusedError:
                print(f"[-] Connection refused: {cli_args.host} is up, but port {cli_args.port} is closed", file=sys.stderr)
                return 1
            # No answer at all within the timeout
            except TimeoutError:
                print(f"[-] Connection to {cli_args.host}:{cli_args.port} timed out: "
                      "the host is down or a firewall is dropping packets", file=sys.stderr)
                return 1
            # DNS could not turn the name into an address
            except socket.gaierror as e:
                print(f"[-] Could not resolve hostname '{cli_args.host}': {e}", file=sys.stderr)
                return 1
            # Any other network error. It goes last: the three above are subclasses of OSError
            except OSError as e:
                print(f"[-] Connection failed: {e}", file=sys.stderr)
                return 1

            # Stage 2 (only with --tls): TLS handshake on top of the TCP connection
            if cli_args.tls:
                tls_sock = wrap_tls(cli_args.insecure, cli_args.verbose, cli_args.host, sock)
                # None: the handshake failed, and wrap_tls() has already printed the reason
                if tls_sock is None:
                    return 1
                # The TLS socket owns the connection now, so it gets its own 'with':
                # it is closed right after the exchange, on any exit from the block
                with tls_sock:
                    # Stage 3 over TLS: send the data (if any) and read the response
                    return send_and_receive(cli_args.data, tls_sock, cli_args.host, cli_args.timeout)

            # Stage 3 without TLS: the plain TCP socket is used directly.
            # send_and_receive() returns the exit code (0 or 1), and main() passes it on
            return send_and_receive(cli_args.data, sock, cli_args.host, cli_args.timeout)

    # Ctrl+C: the kernel sends SIGINT, Python turns it into KeyboardInterrupt
    except KeyboardInterrupt:
        print("\n[!] Interrupted by user", file=sys.stderr)
        # 130 = 128 + signal number 2 (SIGINT), the usual code for "interrupted"
        return 130


# True only when the file is run directly, not when it is imported as a module
if __name__ == "__main__":
    # Run main() and use its return value as the exit code of the process
    sys.exit(main())
