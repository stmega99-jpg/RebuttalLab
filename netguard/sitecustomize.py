"""r3 (P0): the test runner's network guard, kept in the repository.

run_tests.py puts this folder first on PYTHONPATH, so Python imports it at start-up and every
socket connection, send or name lookup raises OSError("network disabled"). The tests use
synthetic data and mocks only; a test that reaches for the network fails instead of passing on a
live answer. This file is not imported by the tool itself."""
import socket

MESSAGE = "network disabled"


def _deny(*args, **kwargs):
    raise OSError(MESSAGE)


class _GuardedSocket(socket.socket):
    def connect(self, *args, **kwargs):
        _deny()

    def connect_ex(self, *args, **kwargs):
        _deny()

    def sendto(self, *args, **kwargs):
        _deny()


socket.socket = _GuardedSocket
socket.create_connection = _deny
socket.getaddrinfo = _deny
socket.gethostbyname = _deny
socket.gethostbyname_ex = _deny
