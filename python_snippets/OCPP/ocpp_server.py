
import ssl
import asyncio
import websockets
from functools import partial
from multiprocessing import Process

from robot.api import logger

from Py_Lib.Ocpp.CentralSystem import CentralSystem


async def create_websocket_server(cpo: CentralSystem, tls: dict):
    """
    :Comment: Shell command to create a self-signed TLS certificate and private key:
    $ openssl req -new -newkey rsa:4096 -x509 -sha256 -days 365 -nodes -out cert.crt -keyout private.key
    :param cpo:
    :param tls:
    Example:
    tls = {
        "enabled": True,
        "cert_path": Path to "cert.crt",
        "privkey_path": Path to "private.key"
    }
    """
    if tls and tls["enabled"]:
        ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ssl_context.load_cert_chain(certfile=tls["cert_path"], keyfile=tls["privkey_path"], password='')
    else:
        ssl_context = None
    handler = partial(cpo.on_connect)
    server = await websockets.serve(handler, None, cpo.port, subprotocols=['ocpp1.6'], ssl=ssl_context)
    return server


async def websocket_server(cpo, tls):
    server = await create_websocket_server(cpo, tls)
    await server.wait_closed()
    return 0


def run_websocket_server(cpo, tls):
    asyncio.run(websocket_server(cpo, tls))
    return 0


def start_server(cpo, tls=None):
    server_process = Process(target=run_websocket_server, args=(cpo, tls,))
    server_process.start()
    return server_process


def stop_server(server_process):
    if server_process.is_alive():
        server_process.terminate()
    return 0
