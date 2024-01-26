# https://github.com/mobilityhouse/ocpp/issues/86
# https://docs.python.org/3/library/asyncio-task.html#shielding-from-cancellation

import logging
import asyncio
from async_timeout import timeout
from re import sub
from re import search
from re import findall
from json import loads
from time import sleep

from Py_Lib.Ocpp.chargepoint16 import ChargePoint16
from Py_Lib.Utils.utility import convert_date_to_int


class CentralSystem:

    def __init__(self, port: int = 12001, log_path: str = None):
        # CSMS
        self.port = port
        self.handler = None
        self._chargers = {}
        self._log_path = log_path
        # CSMS' Logs
        self.index_timestamp = 0
        self.index_charger_id = self.index_timestamp + 1
        self.index_status = self.index_charger_id + 1
        self.index_msg = self.index_status + 1

    def _check_if_cp_id_exists(self, charger_id):
        if self._chargers:
            for cp in self._chargers:
                if cp.id == charger_id:
                    return True
        return False

    async def on_connect(self, websocket, path):
        """
        For every new charge point that connects,
        create a ChargePoint instance and start listening for messages.
        """
        print(">> Opening socket ...")
        requested_protocols = None
        try:
            requested_protocols = websocket.request_headers['Sec-WebSocket-Protocol']
        except KeyError:
            print("Client hasn't requested any subprotocol. Closing Connection")

        if not websocket.subprotocol:
            # In the websockets lib if no subprotocols are supported by the
            # client and the server, it proceeds without a subprotocol,
            # so we have to manually close the connection.
            print("Protocols Mismatched | Expected Subprotocols: %s,"
                  " but client supports '%s' | Closing connection" %
                  (websocket.available_subprotocols, requested_protocols))
            return await websocket.close()

        charge_point_id = path.strip('/')

        cp = ChargePoint16(charge_point_id, websocket)
        print(f"Charger {cp.id} connected.")

        # If this handler returns the connection will be destroyed. Therefore, we need some
        # synchronization mechanism that blocks until CPO wants to close the connection.
        # An `asyncio.Queue` is used for that.
        queue = self.register_charger(cp)

        if not self.handler:
            self.handler = asyncio.create_task(self.check_csms_message())

        await queue.get()

    def register_charger(self, cp: ChargePoint16) -> asyncio.Queue:
        """
        Register a new ChargePoint at the CSMS. The function returns a
        queue. The CSMS will put a message on the queue if the CSMS wants to
        close the connection.
        """

        if self._check_if_cp_id_exists(cp.id):
            self.disconnect_charger(cp.id)

        queue = asyncio.Queue(maxsize=1)

        # Store a reference to the task, so we can cancel it later if needed.
        task = asyncio.create_task(self.start_charger(cp, queue))
        self._chargers[cp] = task

        return queue

    async def start_charger(self, cp, queue):
        """
        Start listening for message of charger.
        """
        try:
            cp.create_log(self._log_path)
            logging.info(f"Charger {cp.id} connected.")
            await cp.start()
        except Exception as e:
            logging.warning(f"Charger {cp.id} disconnected: {e}")
        finally:
            print(f"Charger {cp.id} disconnected.")
            # Cancel task if still running
            if not self._chargers[cp].cancelled():
                self._chargers[cp].cancel()
            # Make sure to remove reference to charger after it disconnected
            self._chargers.pop(cp)
            # This will unblock the `on_connect()` handler and the connection will be destroyed.
            await queue.put(True)

    async def wait_for_charger_to_connect(self, charger_id: str, connection_timeout: int = 60):
        while connection_timeout > 0:
            if self._check_if_cp_id_exists(charger_id):
                return 0
            connection_timeout -= 1
            await asyncio.sleep(1)
        logging.error("Timeout reached, EVSE '%s' not responding." % charger_id)

    async def trigger_charger_message(self, charger_id: str, message: str, **kwargs):
        logging.debug("List of CP: %s", str(self._chargers))
        await self.wait_for_charger_to_connect(charger_id)
        for cp in self._chargers:
            if cp.id == charger_id:
                method = getattr(cp, message, None)
                try:
                    async with timeout(10):
                        return await method(**kwargs)
                except asyncio.TimeoutError:
                    logging.error("Timeout reached, EVSE '%s' not responding." % charger_id)

    async def check_csms_message(self):
        while True:
            for cp in self._chargers:
                if cp.message is not None and cp.id.find("DUMMY") != -1:
                    data = loads(cp.message)
                    result = await self.trigger_charger_message(**data)
                    print(result)
                    cp.message = None
                    self.disconnect_charger(cp.id)
            await asyncio.sleep(3)

    def disconnect_charger(self, cp_id: str):
        logging.debug(f"Trying to disconnect charger {cp_id}.")
        for cp, task in self._chargers.items():
            if cp.id == cp_id:
                self._chargers[cp].cancel()
                logging.debug(f"Charger {cp_id} successfully disconnected.")
                return 0
        logging.info(f"Charger {cp_id} not connected.")

    def parse_logs(self):

        logs = []
        pattern_send = r'INFO\s{5}(.*?): (send) (\[[\S\s]*?\]$)'
        pattern_receive = r'INFO\s{5}(.*?): (receive message) (\[[\S\s]*?\]$)'
        pattern_connected = r'INFO\s{5}Charger (.*?) connected.'
        pattern_disconnected = r'WARNING\s{2}Charger (.*?) disconnected: (.*?$)'
        pattern_timestamp = r'[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}'
        file = open(self._log_path, "r", encoding='utf8')
        txt_formatted = file.read().replace('\n', '')
        timestamps_list = findall(pattern_timestamp, txt_formatted)
        txt = sub(pattern_timestamp, "\n", txt_formatted)
        file.close()

        def append_result():
            logs.append([timestamp, result.group(1), result.group(2), loads(result.group(3))])

        lines_list = txt.splitlines()[1:]
        if len(timestamps_list) != len(lines_list):
            raise Exception("Issue with OCPP logs parser.")
        else:
            for line, timestamp in zip(lines_list, timestamps_list):
                if line.find(": receive message [") != -1:
                    result = search(pattern_receive, line)
                    append_result()
                elif line.find(": send [") != -1:
                    result = search(pattern_send, line)
                    append_result()
                elif line.find(" connected.") != -1:
                    result = search(pattern_connected, line)
                    logs.append([timestamp, result.group(1), "connected"])
                elif line.find(" disconnected: ") != -1:
                    result = search(pattern_disconnected, line)
                    logs.append([timestamp, result.group(1), "disconnected", result.group(2)])

        return logs

    @staticmethod
    def _extract_payload(ele_list):
        for ele in ele_list:
            if isinstance(ele, dict):
                return ele

    def check_logs_for_charger_connections(self, charger_id: str) -> list:
        logs = self.parse_logs()
        return [log for log in logs
                if log[self.index_charger_id] == charger_id and log[self.index_status].find("connect") != -1]

    def check_logs_for_status(self, charger_id: str, message: str):
        """
        Extract payload from last 'message' sent from Supervision (status["send"])
        and check answer from charger (status["received"])
        """
        status = dict()
        status["send"] = {}
        status["received"] = {}
        request_id = None
        logs = self.parse_logs()

        # TODO: Check logs based of timestamp instead of getting the last message

        for log in reversed(logs):
            if (len(log) == self.index_msg + 1) and isinstance(log[self.index_msg], list):
                if log[self.index_charger_id] == charger_id and log[self.index_msg][2] == message:
                    request_id = log[self.index_msg][1]
                    break

        if request_id is not None:
            for log in logs:
                send_true = True if log[self.index_status].find("send") != -1 else False
                received_true = True if log[self.index_status].find("receive message") != -1 else False
                if send_true or received_true:
                    if log[self.index_msg][1] == request_id:
                        if send_true:
                            status["send"] = self._extract_payload(log[self.index_msg])
                        elif received_true:
                            status["received"] = self._extract_payload(log[self.index_msg])

        return status

    def check_logs_for_heartbeat_interval(self, charger_id: str, nb_heartbeat: int, interval: int):

        i_count = 0
        heartbeats_list = []

        logs = self.parse_logs()
        for log in reversed(logs):
            if i_count < nb_heartbeat:
                if log[self.index_charger_id] == charger_id and \
                        log[self.index_msg][2] == "Heartbeat" and \
                        log[self.index_status].find("receive message") != -1:
                    heartbeats_list.append(log[self.index_timestamp])
                    i_count += 1
            else:
                break

        previous_date = -1
        for timestamp in heartbeats_list:
            date_int = convert_date_to_int(timestamp)
            if previous_date != -1:
                date_diff = previous_date - date_int
                if interval - 2 <= date_diff <= interval + 2:
                    pass
                else:
                    return False
            previous_date = date_int

        return True

    def based_on_logs_wait_for_message(self, charger_id: str, message: str,
                                       status_expected=None, message_retry: int = 5):
        t = message_retry
        while t > 0:
            logs = self.parse_logs()
            for log in reversed(logs):
                if (len(log) == self.index_msg + 1) and isinstance(log[self.index_msg], list):
                    if log[self.index_charger_id] == charger_id and log[self.index_msg][2] == message:
                        if status_expected is not None:
                            status = self._extract_payload(log[self.index_msg])
                            if status == status_expected:
                                return True
                        else:
                            return True
            t -= 1
            sleep(30)
        return False

    def based_on_logs_check_lost_connection_with_csms(self, charger_id: str):
        i_count = 0
        while i_count < 120:
            if self.check_logs_for_charger_connections(charger_id)[-1][2] == "disconnected":
                return f"EVSE '{charger_id}' took {i_count}s to be disconnected."
            sleep(1)
            i_count += 1
        raise TimeoutError(f"EVSE '{charger_id}' didn't disconnect.")

    def based_on_logs_wait_for_charger_to_connect(self, charger_id: str, connection_timeout: int = 120):
        t = connection_timeout
        while t > 0:
            if t < connection_timeout - 10 and \
                    self.check_logs_for_charger_connections(charger_id)[-1][2] != "disconnected":
                return f"EVSE '{charger_id}' took {connection_timeout - t}s to reconnect."
            t -= 1
            sleep(1)
        raise TimeoutError(f"EVSE '{charger_id}' not responding.")

    def __del__(self):
        print("Destructor of '%s' called." % self)
