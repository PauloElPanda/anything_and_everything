
from pyModbusTCP.utils import get_2comp
from pyModbusTCP.utils import get_list_2comp
from pyModbusTCP.client import ModbusClient

from robot.api import logger


class ModbusClientTCP(ModbusClient):

    def __init__(self, ip_address, port, unit_id, timeout=30.0):
        self._timeout = timeout
        super().__init__(host=ip_address,
                         port=port,
                         unit_id=unit_id,
                         timeout=self._timeout,
                         auto_open=True,
                         auto_close=False)

    def read_register(self, address):
        value = -1
        try:
            if isinstance(address, list):
                value = self.read_holding_registers(address[0], len(address))
            elif isinstance(address, int):
                value = self.read_holding_registers(address)
            else:
                logger.error(f"Type of '{address}' not recognized.")
        except Exception as e:
            print(e)
        return value

    def write_register(self, address: int | list, values: int | list):
        value = -1
        try:
            if isinstance(address, list):
                if len(address) == len(values):
                    new_values = []
                    for value in values:
                        value = get_2comp(value) if isinstance(value, int) else value
                        new_values.append(value)
                    value = self.write_multiple_registers(address[0], get_list_2comp(new_values))
                else:
                    logger.error(f"Number of registers addresses = '{len(address)}' "
                                 f"must be equal to number of values = '{len(values)}'")
            elif isinstance(address, int):
                value = self.write_single_register(address, get_2comp(values))
            else:
                logger.error(f"Type of '{address}' not recognized.")
        except Exception as e:
            print(e)
        return value
