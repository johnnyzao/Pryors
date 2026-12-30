"""python serve.py: serves output/ on 8987 and saves what bake.js posts beside this file."""
import http.server, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a): super().__init__(*a, directory=str(HERE.parents[1]))
    def end_headers(s): s.send_header('Cache-Control', 'no-store'); super().end_headers()
    def log_message(s, *a): pass
    def do_POST(s):
        name = s.path.rsplit('/', 1)[-1]
        assert re.fullmatch(r'\w+\.png', name)
        (HERE / name).write_bytes(s.rfile.read(int(s.headers['Content-Length'])))
        s.send_response(204); s.end_headers()
http.server.ThreadingHTTPServer(('127.0.0.1', 8987), H).serve_forever()
