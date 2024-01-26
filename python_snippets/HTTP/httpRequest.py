
from json import loads
from json import dumps
from json.decoder import JSONDecodeError
from ssl import CERT_NONE
from urllib3 import PoolManager
from urllib3 import exceptions
from urllib3 import disable_warnings

from robot.api import logger
from robot.libraries.BuiltIn import BuiltIn


class HttpRequest(PoolManager):

    def __init__(self, config: dict, mapping: dict, profile: dict, loop_errors=-1):
        disable_warnings(exceptions.InsecureRequestWarning)
        self.__token = None
        self.__loop_errors = loop_errors
        self.url = "https://%s:%s" % (config["ipAddress"], config["portHttp"])
        self.config = config
        self.profile = profile
        self.mapping = mapping
        super().__init__(cert_reqs=CERT_NONE)

    def _request(self, method: str, function: str, new_body=None):
        """
        Wrapper around PoolManager.request()
        :param method: Can take the values "GET", "POST" and "PUT"
        :param function: As defined in collection*.json (examples: 'login', 'updatePassword', etc)
        :param new_body: Needed to modify the body default values
        :return: Request answer
        """
        resp = None
        encoded_data = ""
        method = method.upper()
        header = dict(self.mapping["httpHeaders"])
        url = self.url + self.mapping[function]["uri"]

        if new_body is None:
            new_body = {}

        if method not in self.mapping[function]["methods"]:
            BuiltIn().fatal_error(f"'{method}' method not associated with this function.")
        elif method != "GET":
            if isinstance(new_body, dict):
                encoded_data = dumps(new_body).encode('utf-8')
            else:
                encoded_data = new_body.encode('utf-8')

        try:
            resp = self.request(method, url, body=encoded_data, headers=header)
        except Exception as e:
            print(e)
            self.__loop_errors += 1
            if self.__loop_errors == 10:
                BuiltIn().fatal_error("'%s/' not responding" % self.url)
            else:
                self._request(method, function, new_body)
        self.__loop_errors = 0
        return resp

    def login(self):
        self.__token = None
        result = self._request("POST", "login", self.profile)
        if result.status == 200:
            self.__token = "Bearer " + loads(result.data.decode("utf-8"))["token"]
        return 0

    @staticmethod
    def _response_status(response):
        resp = None
        if response is not None:
            if response.status == 200:
                try:
                    resp = loads(response.data)
                except JSONDecodeError:
                    resp = response.data.decode("utf-8")
            else:
                resp = "Request status = %d: %s" % (response.status, response.reason)
        return resp

    def http_request(self, method: str, function: str, new_body=None):
        """
        Launch a login before a request
        :param method: Can take the values "GET", "POST" and "PUT"
        :param function: As defined in collection*.json (examples: 'login', 'updatePassword', etc)
        :param new_body: Needed to modify the body default values
        :return: Request answer
        """
        self.login()
        response = self._request(method, function, new_body)
        return self._response_status(response)

    def get_full_status(self) -> dict:
        """
        Return all 'GET' requests in collection*
        """
        status = {}
        for function in self.mapping.keys():
            if "methods" in self.mapping[function] and \
                    "GET" in self.mapping[function]["methods"] and \
                    function != "getSecurityLogs":
                status[function] = self.http_request("GET", function)
        return status

    def load_config(self, conditions: dict) -> dict:
        """
        Launch 'PUT' method for each bodies defined in spec
        :param conditions:
        """
        status = {}
        for function in conditions.keys():
            if 'PUT' in self.mapping[function]["methods"]:
                status[function] = self.http_request("PUT", function, conditions[function])
            else:
                logger.error(f"'{function}' doesn't have a method 'PUT' in collection.")
        return status

    def __del__(self):
        print("Destructor of '%s' called." % self)
