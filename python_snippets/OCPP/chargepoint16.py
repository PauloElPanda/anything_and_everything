
import logging
from time import sleep
from datetime import datetime

from ocpp.routing import on
from ocpp.v16 import ChargePoint as Cp
from ocpp.v16.enums import *
from ocpp.v16 import call_result, call


class ChargePoint16(Cp):

    def __init__(self, cp_id, connection, response_timeout=30):

        # Instance variables

        # BootNotification
        self.interval = 10

        # Authorize
        self.authorize_mode = 0
        self.auth_badges_list = [
            0x749A5617,
            0xF6086326
        ]

        # RemoteStartTransaction
        self.transaction_id = 1
        self.onStartTransactionStatus = RemoteStartStopStatus.accepted

        # Messages from Dummys
        self.message = None

        # For Stress Tests
        self.answer = True
        self.delay_answer = -1
        self.wrong_answer = None
        self.action_impacted = None

        super().__init__(cp_id, connection, response_timeout)

    def _manage_answer(self):

        def check_action_impacted():
            if self.action_impacted is None:
                raise AttributeError("'action_impacted' missing.")

        if not self.answer:
            self.answer = True
            check_action_impacted()
            return True
        if self.delay_answer != -1 and self.delay_answer > 1:
            delay = self.delay_answer
            self.delay_answer = -1
            check_action_impacted()
            sleep(delay)
            return False
        if self.wrong_answer is not None:
            to_answer = self.wrong_answer
            self.wrong_answer = None
            check_action_impacted()
            current_time = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S') + "Z"
            match to_answer:
                case "Authorize":
                    return call_result.AuthorizePayload(id_tag_info={"status": AuthorizationStatus.accepted})
                case "BootNotification":
                    return call_result.BootNotificationPayload(
                        current_time=current_time,
                        interval=self.interval,
                        status=RegistrationStatus.accepted
                        )
                case "Heartbeat":
                    return call_result.HeartbeatPayload(current_time=current_time)
                case "StartTransaction":
                    return call_result.StartTransactionPayload(
                            id_tag_info={"status": RemoteStartStopStatus.accepted},
                            transaction_id=self.transaction_id
                    )
                case "StopTransaction":
                    return call_result.StopTransactionPayload()
                case "MeterValues":
                    return call_result.MeterValuesPayload()
                case "StatusNotification":
                    return call_result.StatusNotificationPayload()
                case "DataTransfer":
                    return call_result.DataTransferPayload(status=DataTransferStatus.accepted)
                case "DiagnosticsStatusNotification":
                    return call_result.DiagnosticsStatusNotificationPayload()
                case "FirmwareStatusNotification":
                    return call_result.FirmwareStatusNotificationPayload()
                case "SecurityEventNotification":
                    return call_result.SecurityEventNotificationPayload()
                case _:
                    return False
        return False

    @staticmethod
    def _print_unknown_kwargs(method_name: str, param_list: list, **kwargs):
        if kwargs:
            for key in kwargs.keys():
                if key not in param_list:
                    print(f"{method_name} received unknown argument: {key}")
        return 0

    @staticmethod
    def create_log(fpath: str):
        logging.basicConfig(format='%(asctime)s %(levelname)-8s %(message)s',
                            level=logging.INFO,
                            datefmt='%Y-%m-%d %H:%M:%S',
                            filename=fpath)
        return 0

    @on(Action.Authorize)
    def on_authorize(self, id_tag, **kwargs):
        self._print_unknown_kwargs("Authorize", [], **kwargs)
        ret_status = AuthorizationStatus.accepted if id_tag in self.auth_badges_list else AuthorizationStatus.invalid
        answer = self._manage_answer()
        if answer and self.action_impacted == "Authorize":
            return answer
        return call_result.AuthorizePayload(
            id_tag_info={
                "status": ret_status if self.authorize_mode == 1 else AuthorizationStatus.accepted
            }
        )

    @on(Action.BootNotification)
    def on_boot_notification(self, **kwargs):
        params_list = ["charge_point_serial_number", "charge_point_vendor", "meter_type", "meter_serial_number",
                       "charge_point_model", "iccid", "charge_box_serial_number", "firmware_version", "imsi"]
        self._print_unknown_kwargs("BootNotification", params_list, **kwargs)
        answer = self._manage_answer()
        if answer and self.action_impacted == "BootNotification":
            return answer
        return call_result.BootNotificationPayload(
            current_time=datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S') + "Z",  # datetime.utcnow().isoformat(),
            interval=self.interval,
            status=RegistrationStatus.accepted
            # status=RegistrationStatus.rejected
        )

    @on(Action.Heartbeat)
    def on_heartbeat(self, **kwargs):
        self._print_unknown_kwargs("Heartbeat", [], **kwargs)
        answer = self._manage_answer()
        if answer and self.action_impacted == "Heartbeat":
            return answer
        return call_result.HeartbeatPayload(
            current_time=datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S') + "Z"
        )

    @on(Action.StartTransaction)
    def on_start_transaction(self, **kwargs):
        params_list = ["connector_id", "meter_start", "id_tag", "timestamp"]
        self._print_unknown_kwargs("StartTransaction", params_list, **kwargs)
        answer = self._manage_answer()
        if answer and self.action_impacted == "StartTransaction":
            return answer
        return call_result.StartTransactionPayload(
            id_tag_info={
                "status": self.onStartTransactionStatus
            },
            transaction_id=self.transaction_id
        )

    @on(Action.StopTransaction)
    def on_stop_transaction(self, **kwargs):
        params_list = ["meter_stop", "timestamp", "id_tag", "transaction_data", "reason", "transaction_id"]
        self._print_unknown_kwargs("StopTransaction", params_list, **kwargs)
        answer = self._manage_answer()
        if answer and self.action_impacted == "StopTransaction":
            return answer
        return call_result.StopTransactionPayload()

    @on(Action.MeterValues)
    def on_meter_value(self, **kwargs):
        params_list = ["meter_value", "connector_id", "transaction_id"]
        self._print_unknown_kwargs("MeterValues", params_list, **kwargs)
        answer = self._manage_answer()
        if answer and self.action_impacted == "MeterValues":
            return answer
        return call_result.MeterValuesPayload()

    @on(Action.StatusNotification)
    def on_status_notification(self, **kwargs):
        params_list = ["info", "vendor_id", "vendor_error_code", "connector_id", "error_code", "status", "timestamp"]
        self._print_unknown_kwargs("StatusNotification", params_list, **kwargs)
        answer = self._manage_answer()
        if answer and self.action_impacted == "StatusNotification":
            return answer
        return call_result.StatusNotificationPayload()

    @on(Action.DataTransfer)
    def on_data_transfer(self, vendor_id: str, data: str, **kwargs):
        self.message = data    # Needed for CentralSystem.trigger_charger_message()
        self._print_unknown_kwargs("DataTransfer", ["message_id"], **kwargs)
        answer = self._manage_answer()
        if answer and self.action_impacted == "DataTransfer":
            return answer
        return call_result.DataTransferPayload(
            status=DataTransferStatus.accepted
        )

    @on(Action.DiagnosticsStatusNotification)
    def on_diagnostic_status_notification(self, **kwargs):
        self._print_unknown_kwargs("DiagnosticsStatusNotification", ["status"], **kwargs)
        answer = self._manage_answer()
        if answer and self.action_impacted == "DiagnosticsStatusNotification":
            return answer
        return call_result.DiagnosticsStatusNotificationPayload()

    @on(Action.FirmwareStatusNotification)
    def on_firmware_status_notification(self, **kwargs):
        self._print_unknown_kwargs("FirmwareStatusNotification", ["status"], **kwargs)
        answer = self._manage_answer()
        if answer and self.action_impacted == "FirmwareStatusNotification":
            return answer
        return call_result.FirmwareStatusNotificationPayload()

    @on(Action.SecurityEventNotification)
    def on_security_event_notification(self, **kwargs):
        self._print_unknown_kwargs("SecurityEventNotification", ["type", "timestamp"], **kwargs)
        answer = self._manage_answer()
        if answer and self.action_impacted == "SecurityEventNotification":
            return answer
        return call_result.SecurityEventNotificationPayload()

    # ----------------------------------------------------------------------------------------------------------------------

    async def set_server_attribute(self, **kwargs):
        """
        Set any attribute value of object
        :param kwargs: dictionary: keys = attribute names to change, values = new attributes values
        :return:
        """
        for key in kwargs:
            setattr(self, key, kwargs[key])
        return 0

    async def remote_start_transaction(self, id_tag: str, connector_id=None, charging_profile=None):
        request = call.RemoteStartTransactionPayload(
            id_tag=id_tag,
            connector_id=connector_id,
            charging_profile=charging_profile
        )
        response = await self.call(request)
        if response.status == RemoteStartStopStatus.accepted:
            print("Transaction Started")
        return response

    async def remote_stop_transaction(self, transaction_id: int = 1):
        request = call.RemoteStopTransactionPayload(
            transaction_id=transaction_id
        )
        response = await self.call(request)

        if response.status == RemoteStartStopStatus.accepted:
            print("Stopping transaction")
        return response

    async def change_configuration(self, key: str, value: str):
        response = await self.call(call.ChangeConfigurationPayload(key=key, value=value))
        return response

    async def get_configuration(self, key=None):
        request = call.GetConfigurationPayload(key=key)
        response = await self.call(request)
        return response

    async def set_charging_profile(self, connector_id: int, cs_charging_profile: dict):

        current_date = datetime.utcnow()
        current_date_str = current_date.strftime('%Y-%m-%dT%H:%M:%S') + "Z"
        end_date_str = current_date.replace(month=current_date.month + 1).strftime('%Y-%m-%dT%H:%M:%S') + "Z"

        charging_profile = cs_charging_profile
        charging_profile["validFrom"] = current_date_str
        charging_profile["validTo"] = end_date_str

        request = call.SetChargingProfilePayload(connector_id, charging_profile)
        response = await self.call(request)
        return response

    async def change_availability(self, connector_id, type):
        request = call.ChangeAvailabilityPayload(connector_id, type)
        response = await self.call(request)
        return response

    async def get_diagnostics(self, location: str, retries=None, retry_interval=None, start_time=None, stop_time=None):
        request = call.GetDiagnosticsPayload(location, retries, retry_interval, start_time, stop_time)
        response = await self.call(request)
        return response

    async def update_firmware(self, location: str, retrieve_date=None, retries=None, retry_interval=None):
        if retrieve_date is None:
            retrieve_date = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S') + "Z"
        request = call.UpdateFirmwarePayload(location, retrieve_date, retries, retry_interval)
        response = await self.call(request)
        return response

    async def clear_cache(self):
        request = call.ClearCachePayload()
        response = await self.call(request)
        return response

    async def clear_charging_profile(self, profile_id=None, connector_id=None,
                                     charging_profile_purpose=None, stack_level=None):
        request = call.ClearChargingProfilePayload(profile_id, connector_id, charging_profile_purpose, stack_level)
        response = await self.call(request)
        return response

    async def get_composite_schedule(self, connector_id, duration, scheduling_unit=None):
        request = call.GetCompositeSchedulePayload(connector_id, duration, scheduling_unit)
        response = await self.call(request)
        return response

    async def get_local_list_version(self):
        request = call.GetLocalListVersionPayload()
        response = await self.call(request)
        return response

    async def send_local_list(self, list_version, update_type, local_authorization_list):
        request = call.SendLocalListPayload(list_version, update_type, local_authorization_list)
        response = await self.call(request)
        return response

    async def trigger_message(self, requested_message: MessageTrigger, connector_id: int = None):
        request = call.TriggerMessagePayload(requested_message, connector_id)
        response = await self.call(request)
        return response

    async def send_reservation(self, connector_id: int, id_tag: str, reservation_id: int):
        current_date = datetime.utcnow()
        end_date_str = current_date.replace(month=current_date.month + 1).strftime('%Y-%m-%dT%H:%M:%S') + "Z"
        request = call.ReserveNowPayload(
            connector_id=connector_id,
            expiry_date=end_date_str,
            id_tag=id_tag,
            reservation_id=reservation_id
        )
        response = await self.call(request)
        return response

    async def cancel_reservation(self, reservation_id):
        request = call.CancelReservationPayload(
            reservation_id=reservation_id
        )
        response = await self.call(request)
        return response

    async def send_data_transfer(self, vendor_id="", message_id=None, data=None):
        request = call.DataTransferPayload(vendor_id, message_id, data)
        response = await self.call(request)
        return response

    async def unlock_connector(self, connector_id):
        request = call.UnlockConnectorPayload(
            connector_id=connector_id
        )
        response = await self.call(request)
        if response.status == RemoteStartStopStatus.accepted:
            print("Connector unlocked")
        return response

    async def reset(self, reset_type):
        request = call.ResetPayload(
            type=reset_type
        )
        response = await self.call(request)
        if response.status == RemoteStartStopStatus.accepted:
            print("Reset accepted")
        return response

    def __del__(self):
        logging.info("Destructor of '%s' called." % self)
