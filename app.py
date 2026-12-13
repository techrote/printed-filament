"""Serve only on loopback. Start with: python app.py"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from urllib.parse import urlsplit
import argparse, json, logging
from coil import Coil, export

HOME = Path(__file__).resolve().parent / 'web'
CAD_LOCK = Lock()
FILES = {'/': ('index.html', 'text/html; charset=utf-8'),
         '/ui.js': ('ui.js', 'application/javascript; charset=utf-8'),
         '/style.css': ('style.css', 'text/css; charset=utf-8')}
LIMIT = 2048

class Handler(BaseHTTPRequestHandler):
    def result(self, status, data, mime='application/json; charset=utf-8', download=False):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        if download:self.send_header('Content-Disposition','attachment; filename="printed-filament-coil.step"')
        self.end_headers()
        try:self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):pass

    def error(self,status,message):
        self.result(status,json.dumps({'error':message}).encode())

    def local(self):
        host=self.headers.get('Host','')
        names={f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}
        origin=self.headers.get('Origin','')
        return host in names and (not origin or origin in {f'http://{n}' for n in names})

    def do_GET(self):
        if not self.local():return self.error(403,'Open the app on localhost.')
        name=FILES.get(urlsplit(self.path).path)
        if name is None:return self.error(404,'Not found')
        file,mime=name
        self.result(200,(HOME/file).read_bytes(),mime)

    def do_POST(self):
        if not self.local():return self.error(403,'Open the app on localhost.')
        if self.path!='/api/step':return self.error(404,'Not found')
        if self.headers.get_content_type()!='application/json':return self.error(415,'Expected JSON')
        try:size=int(self.headers.get('Content-Length','0'))
        except ValueError:return self.error(400,'Invalid content length')
        if not 0<size<=LIMIT:return self.error(413,'Request too large or empty')
        try:
            vals=json.loads(self.rfile.read(size))
            if type(vals) is not dict:raise ValueError('Expected an object')
            coil=Coil(**vals)
        except (ValueError,TypeError) as e:
            return self.error(400,str(e))
        if not CAD_LOCK.acquire(blocking=False):
            return self.error(409,'Another STEP export is in progress. Try again when it finishes.')
        try:
            with TemporaryDirectory(prefix='coil-') as d:
                dest=Path(d)/'coil.step'
                export(coil,dest)
                self.result(200,dest.read_bytes(),'model/step',download=True)
        except ValueError as e:self.error(422,str(e))
        except Exception:
            logging.exception('STEP generation failed')
            self.error(500,'STEP generation failed. Check the local terminal for details.')
        finally:CAD_LOCK.release()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port',type=int,default=8765)
    a=p.parse_args()
    with ThreadingHTTPServer(('127.0.0.1',a.port),Handler) as s:
        print(f'Printed Filament: http://127.0.0.1:{s.server_port}',flush=True)
        try:s.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()

