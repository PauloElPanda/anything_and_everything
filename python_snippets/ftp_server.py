
from multiprocessing import Process
from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import FTPServer


def ftp_server(host: str, port: int, path_to_folder: str):

    authorizer = DummyAuthorizer()
    # authorizer.add_user("user", "12345", path_to_download, perm="elradfmwMT")
    authorizer.add_user("charger", "147852", path_to_folder, perm="elradfmwMT")

    handler = FTPHandler
    handler.authorizer = authorizer

    server = FTPServer((host, port), handler)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass

    return 0


def start_ftp_server(host: str, port: int, path_to_file: str):
    server_process = Process(target=ftp_server, args=(host, port, path_to_file,))
    server_process.start()
    return server_process


def stop_ftp_server(server_process):
    if server_process.is_alive():
        server_process.terminate()
    return 0

