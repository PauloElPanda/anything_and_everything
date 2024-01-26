
from http.server import HTTPServer
from http.server import CGIHTTPRequestHandler


def run_http_server():
    port = 8000
    server_address = ("", port)

    handler = CGIHTTPRequestHandler
    handler.cgi_directories = ["/"]
    print("Serveur actif sur le port: " + str(port))

    httpd = HTTPServer(server_address, handler)
    httpd.serve_forever()
