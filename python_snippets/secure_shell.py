
from os.path import join
from os.path import dirname
from os.path import basename
from paramiko import SSHClient
from paramiko import SFTPClient
from paramiko import AutoAddPolicy
from paramiko.ssh_exception import SSHException
from paramiko.ssh_exception import BadHostKeyException
from subprocess import Popen
from scp import SCPClient


class SSH:

    def __init__(self, host: str, username: str, password: str, port=None):
        self.ssh_client = None
        self.sftp = None
        self.src = ""
        self.dst = ""
        self.__init_connection(host, username, password, port)

    def __init_connection(self, host: str, username: str, password: str, port):
        if port is None:
            port = 22
        self.ssh_client = SSHClient()
        self.ssh_client.load_system_host_keys()
        self.ssh_client.set_missing_host_key_policy(AutoAddPolicy())
        try:
            self.ssh_client.connect(host,
                                    username=username,
                                    password=password,
                                    port=port,
                                    allow_agent=False,
                                    look_for_keys=False)
        except BadHostKeyException as bad_host_key:
            print(bad_host_key)
            bash_command = f"ssh-keygen -R {host}"
            process = Popen(bash_command)
            process.communicate()
            self.__init_connection(host, username, password, port)
        except SSHException as ssh_exc:
            print(ssh_exc)
            self.__init_connection(host, username, password, port)
        else:
            transport = self.ssh_client.get_transport()
            try:
                if not transport.active:
                    self.sftp = SCPClient(transport)
                else:
                    self.sftp = SFTPClient(transport)
            except Exception as exc:
                print(exc)
                self.sftp = SCPClient(transport)
        return 0

    def scp_from_remote_to_local(self, src, dst):
        """
        $scp from remote source to local
        src: source's path
        dst: local path
        """
        self.src = src
        self.dst = dst
        self.sftp.get(src, dst)
        return 0

    def scp_from_local_to_remote(self, src, dst):
        self.sftp.put(src, dst)
        self.src = ""
        self.dst = ""
        return 0

    def read_in_file(self) -> str:
        filename = basename(self.src)
        file = open(join(self.dst, filename), 'r')
        txt = file.read()
        file.close()
        return txt

    def write_in_file(self, txt: str):
        filename = basename(self.src)
        file = open(join(self.dst, filename), 'w')
        file.write(txt)
        file.close()
        return 0

    def update_file(self, src: str, dst: str, txt: str, append=False):
        self.scp_from_remote_to_local(src, dst)
        filename = basename(self.src)
        path_to_filename = dirname(self.src)
        if append:
            file_txt = self.read_in_file() + txt
        else:
            file_txt = txt
        self.write_in_file(file_txt)
        self.scp_from_local_to_remote(join(dst, filename), path_to_filename)
        return 0

    def close_connection(self):
        self.ssh_client.close()
        self.ssh_client = None

    def __del__(self):
        if self.ssh_client:
            self.close_connection()
        print("Destructor of '%s' called." % self)


