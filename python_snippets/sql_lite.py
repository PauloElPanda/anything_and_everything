
from sqlite3 import connect
from sqlite3 import Error

from robot.api import logger


ITable = {
  "name": "",
  "columns": [""],
  "key": ""
}


class Database:

    def __init__(self, path_to_db):
        self._str = "sqlite3"
        self._path = path_to_db
        self._db = connect(path_to_db)

    def __execute_query(self, sql_request: str, params=None):
        if params is None:
            params = []
        logger.debug(f"SQL request: '{sql_request}'")
        logger.debug(f"Params : {params}")
        print(f"SQL request: '{sql_request}'")
        print(f"Params : {params}")
        try:
            self._db.cursor().execute(sql_request, params)
            self._db.commit()
        except Error as err:
            logger.error(f"SQL Query Execution Error: {err}")
        return 0

    def __read_query(self, sql_request: str) -> list:
        logger.debug(f"SQL request: '{sql_request}'")
        cursor = self._db.cursor()
        try:
            cursor.execute(sql_request)
            return cursor.fetchall()
        except Error as err:
            logger.error(f"SQL Query Execution Error: {err}")

    def clear_table(self, table: ITable):
        return self.__execute_query("DELETE FROM %s" % table["name"])

    def get_rows(self, table: ITable, condition: str = "") -> list:
        req = "SELECT * FROM %s" % table["name"]
        if condition != "":
            req += " WHERE " + condition
        return self.__read_query(req)

    def insert_row(self, table: ITable, row_to_insert: dict):
        valid_columns = [[], []]
        for key in row_to_insert.keys():
            if key in table["columns"]:
                valid_columns[0].append(key)
                valid_columns[1].append(row_to_insert[key])
        names = ", ".join(valid_columns[0])
        bindings = ", ".join(['?']*len(valid_columns[0]))
        values = valid_columns[1]
        self.__execute_query(f"INSERT INTO {table['name']} ({names}) VALUES ({bindings})", values)
        return 0

    def update_row(self, table: ITable, row_to_update: dict, new_values: dict):
        updated_columns = [[], []]
        row_key = list(row_to_update.keys())[0]
        for key in new_values:
            if key in table["columns"]:
                updated_columns[0].append(key)
                updated_columns[1].append(new_values[key])
        bindings = '=?, '.join(updated_columns[0]) + "=?"
        values = updated_columns[1]
        values.append(row_to_update[row_key])
        self.__execute_query(f"UPDATE {table['name']} SET {bindings} WHERE {row_key}=?", values)
        return 0

    def delete_rows(self, table: ITable, rows_key: str, value):
        self.__execute_query(f"DELETE FROM {table['name']} WHERE {rows_key}=?", [value])
        return 0

    def clear(self):
        tables = self.__read_query("SELECT name FROM sqlite_master WHERE type='table'")
        for table in tables:
            name = table[0]
            logger.info(f"Clearing table {name}")
            self.__execute_query(f"DELETE FROM {name}")
        return 0

    def __del__(self):
        self._db.close()
        print("Destructor of '%s' called." % self)
