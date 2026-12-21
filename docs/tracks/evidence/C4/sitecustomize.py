"""C4: refuse every connection that leaves this machine, in this Python and any it starts.

Put this folder on PYTHONPATH. It is a guard inside Python, not a kernel one: compiled code that opens its own
sockets would get through. `unshare -n` would be stronger and was not permitted on the recording machine.
"""
import ipaddress
import os
import socket


def _local(address):
    if not isinstance(address, tuple):
        return True  # a Unix socket
    host = address[0]
    if host in ("localhost", ""):
        return True
    try:
        return ipaddress.ip_address(host.split("%")[0]).is_loopback
    except ValueError:
        return False


def _guard(name, at):
    real = getattr(socket.socket, name)

    def guarded(self, *args):
        if not _local(args[at]):
            if log := os.environ.get("NO_NETWORK_LOG"):
                with open(log, "a") as f:
                    f.write(f"{name} {args[at]}\n")
            raise OSError(f"network blocked: {args[at]}")
        return real(self, *args)
    setattr(socket.socket, name, guarded)


for _name, _at in (("connect", 0), ("connect_ex", 0), ("sendto", -1)):
    _guard(_name, _at)
_resolve = socket.getaddrinfo


def _no_lookup(host, *args, **kw):
    if host is not None and not _local((host if isinstance(host, str) else host.decode(), 0)):
        raise OSError(f"network blocked: lookup of {host}")
    return _resolve(host, *args, **kw)


socket.getaddrinfo = _no_lookup
