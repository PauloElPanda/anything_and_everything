"""
Name : utility.py
Description : Miscellaneous functions and processes put here
Authors : Paul JEGAT
"""

from re import match
from re import split
from csv import Sniffer
from json import loads
from struct import pack
from pytz import timezone
from datetime import datetime
from unidecode import unidecode
from urllib.request import urlopen
from ssl import SSLContext


def strip_accents(text):
    try:
        text = unicode(text, 'utf-8')  # unicode is a default on python 3
    except NameError:
        pass
    return unidecode(text)


def split_date(date: str):
    split_txt = []
    if match(r'[0-9]+-[0-9]+-[0-9]+T', date):
        split_txt = split(r'[-T:+]', date)
    elif match(r'[0-9]+/[0-9]+/[0-9]+,', date):
        split_txt = split(r'[/,:]', date)
    elif match(r'[0-9]+-[0-9]+-[0-9]+ ', date):
        split_txt = split(r'[- :]', date)
    return [int(txt.strip()) for txt in split_txt]


def convert_date_to_int(date_str: str):
    """
    Return the number of seconds from the 1st of January 2020 to your date
    Number of days in an year (Gregorian calendar) = 365.2425 days => 31556952 seconds per year
    """
    nb_sec_year = 31556952
    date_list = split_date(date_str)
    return int(round((date_list[0] - 2020) * nb_sec_year +
                     (date_list[1] - 1) * nb_sec_year / 12 +
                     (date_list[2] - 1) * nb_sec_year / (12 * 30) +
                     (date_list[3] * 3600) +
                     (date_list[4] * 60) +
                     (date_list[5])))


def convert_lists_to_dict(lists, keys_position) -> dict:
    """
    Convert a list of lists to dictionary
    """
    # Take first element of list as keys
    if keys_position == "first_row":
        dictionary = {}
        for row in lists:
            dictionary[row[0]] = row[1:]
    # Take first list as keys
    elif keys_position == "first_line":
        if len(lists) == 2:
            dictionary = dict(zip(lists[0], lists[1]))
        else:
            position = 0
            dictionary = {}
            for key in lists[0]:
                dictionary[key] = []
                for row in lists[1:]:
                    dictionary[key].append(row[position])
                position += 1
    else:
        raise Exception("Wrong keys_position parameter in convert_lists_to_dict.")
    return dictionary


def convert_string_to_boolean(txt: str):
    """
    Return a boolean based on a string
    """
    if txt.lower() in ['true', 'yes', str(1), str(255)]:
        return True
    elif txt.lower() in ['false', 'no', str(0)]:
        return False
    return -1


def convert_csv_to_matrix(txt: str) -> list:
    matrix = []
    txt_lines = txt.split('\n')
    separator = Sniffer().sniff(txt_lines[0]).delimiter
    for line in txt_lines:
        matrix.append(line.split(str(separator)))
    return matrix


def convert_ini_to_dict(txt: str):
    key = ""
    dictionary = {}
    lines = txt.splitlines()
    for line in lines:
        if not line:
            pass
        else:
            line_formatted = line.strip()
            if match(r'\[.*?\]', line_formatted):
                key = line_formatted.strip('[]')
                dictionary[key] = {}
            else:
                values = line_formatted.split('=')
                if key != "":
                    dictionary[key][values[0]] = values[1]
                else:
                    dictionary[values[0]] = values[1]
    return dictionary


def format_url(ip_address: str, port="22", secured=False) -> str:
    if secured:
        return f"https://{ip_address}:{port}/"
    else:
        return f"http://{ip_address}/"


def fetch_dictionary_from_url(url):
    if url.find("https") == -1:
        url = url.replace('http', 'https')
    r = urlopen(url, context=SSLContext(), timeout=20)
    raw_data = r.read()
    encoding = r.info().get_content_charset('utf8')  # JSON default
    return loads(raw_data.decode(encoding))


def to_camel_case(text):
    s = text.lower().replace("-", " ").replace("_", " ")
    s = s.split()
    if len(text) == 0:
        return text
    return s[0] + ''.join(i.capitalize() for i in s[1:])


def return_websocket_url(ip_address, port):
    return f"ws://{ip_address}:{port}/"


def float32_to_int16x2(num: float) -> tuple:
    s = ''.join('{:0>8b}'.format(c) for c in pack('!f', num))
    MSB = int((s[:len(s) // 2]), 2)
    LSB = int((s[len(s) // 2:]), 2)
    return MSB, LSB


def float32_to_list_int16x2(num: float) -> list:
    MSB, LSB = float32_to_int16x2(num)
    return [MSB, LSB]


def extract_dictionary_from_json_file(path_to_json_file=None) -> dict:
    """
    Return a dictionary extracted from a json file
    """
    if path_to_json_file is None or path_to_json_file == "":
        return {}
    else:
        return loads(open(path_to_json_file, 'r', encoding='utf8').read())


def extract_str_from_file(path_to_file: str) -> str:
    file = open(path_to_file, 'r')
    txt = file.read()
    file.close()
    return txt


def extract_matrix_from_csv_file(path_to_csv_file: str) -> list:
    """
    Return a list of lists extracted from a csv file
    """
    return convert_csv_to_matrix(extract_str_from_file(path_to_csv_file))


def compare_two_dict(x: dict, y: dict):
    shared_items = {k: x[k] for k in x if k in y and x[k] == y[k]}
    if len(shared_items) == len(x):
        return True
    else:
        return False


def compare_keys_of_two_dict(x: dict, y: dict):
    for key in x.keys():
        i_count = 0
        for keyTwo in y.keys():
            if type(x[key]) == dict and type(y[keyTwo]) == dict:
                status = compare_keys_of_two_dict(x[key], y[keyTwo])
                if not status:
                    return status
            if key == keyTwo:
                break
            i_count += 1
            if i_count == len(y):
                return False
    return True


def compare_two_lists_of_dict(x_list: list, y_list: list):
    for x in x_list:
        i_count = 0
        for y in y_list:
            if compare_two_dict(x, y):
                break
            i_count += 1
            if i_count == len(y_list):
                return False
    return True


def compare_all_elements_of_lists(list1: list, list2: list) -> bool:
    """
    Return 'True' if all elements of list1 can be found in list2
    """
    return all(map(lambda v: v in list1, list2))


def get_utc_time(format_date=None):
    date = ""
    utc = timezone('UTC')
    now = utc.localize(datetime.utcnow())
    local_time = now.astimezone(utc)
    if format_date is None:
        date = local_time.strftime("%m/%d/%Y, %H:%M:%S")
    elif format_date == "day":
        date = local_time.strftime("%d/%m/%Y")
    return date


def get_time(format_date=None):
    date = ""
    if format_date is None:
        date = datetime.now().strftime("%m/%d/%Y, %H:%M:%S")
    elif format_date == "day":
        date = datetime.now().strftime("%d/%m/%Y")
    return date


def compare_date(date1: datetime, date2: datetime) -> bool:
    """
    Return 'True' if date1 >= date2
    """
    return date1 >= date2


def loop_in_dict(dictionary: dict, key_value: str, dict_list=None) -> list:
    """
    Loop in "big" dictionary to find the dictionaries with the corresponding key value
    dictionary: "Big" dictionary
    key_value: Specific key we are looking for
    dict_value: DO NOT USE
    """
    if dict_list is None:
        dict_list = []
    for key in dictionary.keys():
        if isinstance(dictionary[key], dict):
            dict_list = loop_in_dict(dictionary[key], key_value, dict_list)
        if key == key_value:
            dict_list.append(dictionary)
    return dict_list


def frange(start, stop=None, step=None):
    # if set start=0.0 and step = 1.0 if not specified
    start = float(start)
    if stop is None:
        stop = start + 0.0
        start = 0.0
    if step is None:
        step = 1.0

    # print("start = ", start, "stop = ", stop, "step = ", step)

    count = 0
    while True:
        temp = float(start + count * step)
        if step > 0 and temp >= stop:
            break
        elif step < 0 and temp <= stop:
            break
        yield temp
        count += 1
