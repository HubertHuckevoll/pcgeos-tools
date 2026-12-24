import json
import ssl
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

origin, cert_file, key_file = sys.argv[1:]
origin = origin.rstrip('/')
public = Path(__file__).resolve().parent / 'public'
versions = {'release': ('600', '202'), 'beta': ('600BETA1', '202'),
            'latest': ('BLD1765', 'BLD573')}


class StagingHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        request = urlsplit(self.path)
        if request.path.startswith('/zips/'):
            return super().do_GET()

        query = parse_qs(request.query)
        channel = query.get('channel', [''])[0]
        if channel not in versions:
            return self.send_error(400, 'Unknown channel')

        if request.path != '/pcgeos/update/latest':
            return self.send_error(404)
        language = query.get('language', ['EN'])[0].upper()
        platform = query.get('platform', [''])[0]
        if language not in ('EN', 'DE') or platform != 'pm32':
            return self.send_error(400, 'Unsupported fixture')
        tag, box = versions[channel]
        filename = f'{tag}-{language}-{platform}.zip'
        if not all((public / 'zips' / name).is_file() for name in (filename, box + '.zip')):
            return self.send_error(404, 'Fixture ZIP missing')
        response = dict(versionTag=tag, language=language.lower(), platform=platform,
                        url=f'{origin}/zips/{filename}', buildNo=1765 if tag == 'BLD1765' else 1722,
                        versionTagBasebox=box, urlBasebox=f'{origin}/zips/{box}.zip',
                        buildNoBasebox=573 if box == 'BLD573' else 202)
        body = json.dumps(response).encode('ascii')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


handler = partial(StagingHandler, directory=public)
with ThreadingHTTPServer(('127.0.0.1', urlsplit(origin).port), handler) as server:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert_file, key_file)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    server.serve_forever()
