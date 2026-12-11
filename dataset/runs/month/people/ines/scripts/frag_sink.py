#!/usr/bin/env python3
"""Threaded HTTP sink: browser POSTs JSON chunks here; each body is appended as a line.

Single-threaded HTTPServer deadlocks: Chrome opens a speculative keep-alive
connection and the handler blocks in readline, so every later POST waits forever.
ThreadingHTTPServer + Connection: close after each response fixes it.
Usage: frag_sink.py [port] [outfile]
"""
import os, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
OUT = sys.argv[2] if len(sys.argv) > 2 else '/home/bia/files/state/fragrance/sephora_dump.jsonl'

class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def _cors(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.send_header('Content-Length', '0')
        self.end_headers()

    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0) or 0)
        body = self.rfile.read(n).decode('utf-8', 'replace') if n else ''
        if body.strip():
            os.makedirs(os.path.dirname(OUT), exist_ok=True)
            with open(OUT, 'a') as f:
                f.write(body.strip() + '\n')
        self.send_response(200)
        self._cors()
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', '2')
        self.send_header('Connection', 'close')
        self.end_headers()
        self.wfile.write(b'ok')

    def log_message(self, *a):
        pass

if __name__ == '__main__':
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
