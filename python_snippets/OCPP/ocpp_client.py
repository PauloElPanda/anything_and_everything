
import asyncio
from async_timeout import timeout
from json import dumps
from websockets import connect
from websockets.exceptions import ConnectionClosedOK

from robot.api import logger

from Py_Lib.Ocpp.chargepoint16 import ChargePoint16


class WebsocketClientOCPP16:

    def __init__(self):
        self.dummy_count = 0

    @staticmethod
    async def websocket_client(ip_address: str, port: str, charger_id: str, data: dict):
        async with timeout(120):
            async with connect(f"ws://{ip_address}:{port}/{charger_id}", subprotocols=['ocpp1.6']) as websocket:
                cp = ChargePoint16(charger_id, websocket)
                """
                "data_example": {
                    "charger_id": "CB1002",
                    "message": "remote_start_transaction",
                    "id_tag": "18237379292",
                    "connector_id": 1
                }
                """
                try:
                    await asyncio.gather(cp.start(), cp.send_data_transfer(data=dumps(data)), return_exceptions=True)
                except ConnectionClosedOK:
                    print(f"Charger '{charger_id}' disconnected.")
        return 0

    def trigger_charger_message(self, ip_address: str, port: str, data: dict):
        try:
            self.dummy_count += 1
            charger_id = "DUMMY" + str(self.dummy_count)
            asyncio.run(self.websocket_client(ip_address, port, charger_id, data))
        except asyncio.TimeoutError:
            logger.warn("TimeoutError raised. Websocket Client closed.")
        return 0
