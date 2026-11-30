"""Lab Help: a local help queue with independent TCP and UDP listeners."""
import argparse
import json
import socket
import socketserver
import threading
import time
import webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from board import draw, SEATS, REASONS

HOST = "127.0.0.1"


class Room:
    def __init__(self):
        self.lock = threading.Lock()
        self.waiting = {}
        self.last_seen = {}
        self.events = deque(maxlen=5)
        self.next_ticket = 1

    def receive(self, packet, protocol, source, dest):
        item = json.loads(packet)
        if not isinstance(item, dict) or type(item.get("seat")) is not int or item["seat"] not in SEATS:
            raise ValueError("Invalid seat")
        seat = item["seat"]
        action = item.get("action")
        with self.lock:
            if protocol == "UDP" and action == "heartbeat":
                self.last_seen[seat] = time.monotonic()
                detail = "Presence heartbeat"
            elif protocol == "TCP" and action == "request" and item.get("reason") in REASONS:
                if seat not in self.waiting:
                    self.waiting[seat] = (self.next_ticket, item["reason"])
                    self.next_ticket += 1
                detail = "Help requested"
            elif protocol == "TCP" and action == "complete":
                # A delayed click must never remove a newer ticket for the same seat.
                if seat in self.waiting and self.waiting[seat][0] == item.get("ticket"):
                    del self.waiting[seat]
                detail = "Completion received"
            else:
                raise ValueError("Invalid operation")
            self.events.appendleft((time.strftime("%H:%M:%S"), protocol, seat, detail, source, dest))

    def snapshot(self):
        with self.lock:
            return dict(waiting=list(self.waiting.items()), online=[s for s,t in self.last_seen.items()
                        if time.monotonic()-t < 9], events=list(self.events))


class Tickets(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(3)
        try:
            line = self.rfile.readline(1025)
            if len(line)>1024 or not line.endswith(b"\n"):
                raise ValueError("Invalid record")
            self.server.room.receive(line, "TCP", self.client_address[1], self.server.server_address[1])
            self.wfile.write(b"OK\n")
        except (OSError, ValueError, TypeError):
            return


class Heartbeats(socketserver.BaseRequestHandler):
    def handle(self):
        try:
            self.server.room.receive(self.request[0], "UDP", self.client_address[1], self.server.server_address[1])
        except (ValueError, TypeError):
            pass


def transmit(app, frame):
    data = json.dumps(frame).encode()
    if frame["action"] == "heartbeat":
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.sendto(data, app.udp)
    else:
        with socket.create_connection(app.tcp, timeout=3) as sock:
            sock.sendall(data + b"\n")
            with sock.makefile("rb") as reader:
                if reader.readline(4) != b"OK\n":
                    raise ValueError("Request rejected")


class Page(BaseHTTPRequestHandler):
    def reply(self, data, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/":
            return self.reply(Path(__file__).with_name("index.html").read_bytes(), "text/html; charset=utf-8")
        if url.path == "/board.svg":
            query = parse_qs(url.query)
            try:
                seat = int(query.get("seat", ["7"])[0])
                reason = int(query.get("reason", ["0"])[0])
                if seat not in SEATS or reason not in range(len(REASONS)):
                    raise ValueError()
            except ValueError:
                return self.send_error(400)
            svg = draw(self.server.room.snapshot(), seat, reason, self.server.tcp[1], self.server.udp[1])
            return self.reply(svg.encode(), "image/svg+xml; charset=utf-8")
        self.send_error(404)

    def do_POST(self):
        if self.path != "/action":
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1024 or self.headers.get_content_type() != "application/json":
                raise ValueError()
            frame = json.loads(self.rfile.read(size))
            if not isinstance(frame, dict) or frame.get("action") not in ("demo","request","heartbeat","complete"):
                raise ValueError()
            if frame["action"] == "demo":
                for seat, reason in [(7, REASONS[0]), (12, REASONS[1])]:
                    transmit(self.server, dict(action="heartbeat",seat=seat))
                    transmit(self.server, dict(action="request",seat=seat,reason=reason))
            else:
                transmit(self.server, frame)
            self.reply(b"{}", "application/json")
        except (ValueError, TypeError, KeyError):
            self.send_error(400)
        except OSError:
            self.send_error(503)

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with socketserver.ThreadingTCPServer((HOST,0),Tickets) as tcp, socketserver.UDPServer((HOST,0),Heartbeats) as udp, ThreadingHTTPServer((HOST,0),Page) as http:
        http.room = tcp.room = udp.room = Room()
        http.tcp, http.udp = tcp.server_address, udp.server_address
        for server in (tcp, udp):
            threading.Thread(target=server.serve_forever, daemon=True).start()
        url = "http://%s:%s" % http.server_address
        print(url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            tcp.shutdown()
            udp.shutdown()


if __name__ == "__main__":
    main()
