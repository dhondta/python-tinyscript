"""Network interfaces information, based on the operating system's own functions (replaces 'netifaces').

"""
import socket
import sys


__all__ = ["gateways", "interfaces"]


def _format_ip(packed, name=None):
    """ Format a packed IP address ; the interface name is added to IPv6 link-local addresses. """
    if len(packed) == 4:
        return socket.inet_ntop(socket.AF_INET, packed)
    link_local = packed[0] == 0xfe and packed[1] & 0xc0 == 0x80
    if link_local and sys.platform == "darwin":  # macOS embeds the interface index in the address
        packed = packed[:2] + b"\0\0" + packed[4:]
    return socket.inet_ntop(socket.AF_INET6, packed) + (f"%{name}" if link_local and name else "")


_format_mac = lambda raw: ":".join(f"{b:02x}" for b in raw)


def _read_sockaddr(address, name=None):
    """ Read the IP or MAC address from a pointer to a socket address structure ; None if this is another type. """
    from ctypes import string_at
    if not address:
        return
    bsd = sys.platform not in ["linux", "win32"]
    # the first 2 bytes are the family or, on BSD systems (including macOS), the length then the family
    family = string_at(address, 2)[1] if bsd else int.from_bytes(string_at(address, 2), sys.byteorder)
    if family == socket.AF_INET:
        return _format_ip(string_at(address + 4, 4))
    if family == socket.AF_INET6:
        return _format_ip(string_at(address + 8, 16), name)
    if sys.platform == "linux" and family == socket.AF_PACKET:
        length = string_at(address + 11, 1)[0]
        return _format_mac(string_at(address + 12, length)) or None
    if bsd and family == 18:  # AF_LINK ; the MAC address follows the name of the interface
        name_length, length = string_at(address + 5, 2)
        return _format_mac(string_at(address + 8 + name_length, length)) or None


def _read_netmask(netmask, address):
    """ Read a netmask from a pointer to a socket address structure, given the pointer to the related address. """
    from ctypes import string_at
    if not netmask or not address:
        return
    # on BSD systems, the family can be missing from the netmask and its trailing null bytes can be left out
    bsd = sys.platform not in ["linux", "win32"]
    family = string_at(address, 2)[1] if bsd else int.from_bytes(string_at(address, 2), sys.byteorder)
    if family not in [socket.AF_INET, socket.AF_INET6]:
        return
    start, size = (4, 4) if family == socket.AF_INET else (8, 16)
    length = min(string_at(netmask, 1)[0], start + size) if bsd else start + size
    return _format_netmask(string_at(netmask, length)[start:].ljust(size, b"\0"))


def _format_netmask(packed):
    """ Format a packed netmask ; the prefix length is added for IPv6. """
    return _format_ip(packed) + (f"/{bin(int.from_bytes(packed, 'big')).count('1')}" if len(packed) == 16 else "")


def _interfaces_unix(related=False):
    import ctypes
    class ifaddrs(ctypes.Structure):
        pass
    ifaddrs._fields_ = [('next', ctypes.POINTER(ifaddrs)), ('name', ctypes.c_char_p), ('flags', ctypes.c_uint),
                        ('address', ctypes.c_void_p), ('netmask', ctypes.c_void_p), ('broadcast', ctypes.c_void_p),
                        ('data', ctypes.c_void_p)]
    libc = ctypes.CDLL(None, use_errno=True)
    libc.getifaddrs.argtypes, libc.freeifaddrs.argtypes = [ctypes.POINTER(ctypes.POINTER(ifaddrs))], \
                                                          [ctypes.POINTER(ifaddrs)]
    libc.freeifaddrs.restype = None
    result, first = {}, ctypes.POINTER(ifaddrs)()
    if libc.getifaddrs(ctypes.byref(first)) != 0:
        raise OSError(ctypes.get_errno(), "Could not get the network interfaces")
    try:
        item = first
        while item:
            name = item.contents.name.decode()
            addresses = [_read_sockaddr(item.contents.address, name)]
            if related:
                addresses += [_read_netmask(item.contents.netmask, item.contents.address),
                              _read_sockaddr(item.contents.broadcast, name)]
            result.setdefault(name, []).extend(a for a in addresses if a)
            item = item.contents.next
    finally:
        libc.freeifaddrs(first)
    return result


def _adapters_windows():
    """ Get the list of (name, addresses, netmasks and broadcast addresses, gateways) with GetAdaptersAddresses. """
    import ctypes
    from ipaddress import ip_network
    from ctypes import c_char_p, c_int, c_ubyte, c_uint32, c_void_p, POINTER
    class SocketAddress(ctypes.Structure):  # SOCKET_ADDRESS
        _fields_ = [('sockaddr', c_void_p), ('length', c_int)]
    class Gateway(ctypes.Structure):  # IP_ADAPTER_GATEWAY_ADDRESS
        pass
    Gateway._fields_ = [('length', c_uint32), ('flags', c_uint32), ('next', POINTER(Gateway)),
                        ('address', SocketAddress)]
    class Unicast(ctypes.Structure):  # IP_ADAPTER_UNICAST_ADDRESS
        pass
    Unicast._fields_ = [('length', c_uint32), ('flags', c_uint32), ('next', POINTER(Unicast)),
                        ('address', SocketAddress), ('prefix_origin', c_int), ('suffix_origin', c_int),
                        ('dad_state', c_int), ('valid_lifetime', c_uint32), ('preferred_lifetime', c_uint32),
                        ('lease_lifetime', c_uint32), ('prefix_length', c_ubyte)]
    class Adapter(ctypes.Structure):  # IP_ADAPTER_ADDRESSES, up to the gateways
        pass
    Adapter._fields_ = [('length', c_uint32), ('index', c_uint32), ('next', POINTER(Adapter)), ('name', c_char_p),
                        ('unicast', POINTER(Unicast)), ('anycast', c_void_p), ('multicast', c_void_p),
                        ('dns_server', c_void_p), ('dns_suffix', c_void_p), ('description', c_void_p),
                        ('friendly_name', c_void_p), ('mac', c_ubyte * 8), ('mac_length', c_uint32),
                        ('flags', c_uint32), ('mtu', c_uint32), ('type', c_uint32), ('status', c_uint32),
                        ('ipv6_index', c_uint32), ('zones', c_uint32 * 16), ('prefix', c_void_p),
                        ('transmit_speed', ctypes.c_uint64), ('receive_speed', ctypes.c_uint64),
                        ('wins_server', c_void_p), ('gateways', POINTER(Gateway))]
    function = ctypes.windll.iphlpapi.GetAdaptersAddresses
    function.argtypes = [c_uint32, c_uint32, c_void_p, c_void_p, POINTER(c_uint32)]
    function.restype = c_uint32
    size = c_uint32(16384)
    for _ in range(5):  # the required size can change between two calls
        buffer = ctypes.create_string_buffer(size.value)
        # 0 = IPv4 and IPv6 ; 0x8e = skip anycast, multicast and DNS servers, include gateways
        code = function(0, 0x8e, None, buffer, ctypes.byref(size))
        if code != 111:  # ERROR_BUFFER_OVERFLOW
            break
    if code == 232:  # ERROR_NO_DATA
        return []
    if code != 0:
        raise OSError(code, "Could not get the network interfaces")
    def _addresses(item):
        while item:
            address = _read_sockaddr(item.contents.address.sockaddr)
            if address:
                yield address, item.contents
            item = item.contents.next
    def _related(address, prefix):
        network = ip_network(f"{address}/{prefix}", strict=False)
        return [_format_netmask(network.netmask.packed)] + \
               ([str(network.broadcast_address)] if network.version == 4 else [])
    result, item = [], ctypes.cast(buffer, POINTER(Adapter))
    while item:
        a = item.contents
        mac = _format_mac(a.mac[:a.mac_length])
        unicast = [(address, item.prefix_length) for address, item in _addresses(a.unicast)]
        result.append((a.name.decode(), ([mac] if mac else []) + [address for address, _ in unicast],
                       [r for address, prefix in unicast for r in _related(address, prefix)],
                       [address for address, _ in _addresses(a.gateways)]))
        item = a.next
    return result


def _routes_linux():
    """ Yield the IP version, gateway, whether this is a default route and metric of the routes with a gateway. """
    try:
        with open("/proc/net/route") as f:
            for line in f.readlines()[1:]:
                _, dst, gateway, flags, _, _, metric, mask = line.split()[:8]
                if int(flags, 16) & 2:  # RTF_GATEWAY
                    yield 4, _format_ip(int(gateway, 16).to_bytes(4, sys.byteorder)), int(mask, 16) == 0, int(metric)
    except OSError:
        pass
    try:
        with open("/proc/net/ipv6_route") as f:
            for line in f:
                _, prefix, _, _, gateway, metric, _, _, flags, _ = line.split()
                if int(flags, 16) & 2:
                    yield 6, _format_ip(bytes.fromhex(gateway)), int(prefix, 16) == 0, int(metric, 16)
    except OSError:
        pass


def _routes_bsd():
    from subprocess import run
    for version, family in [(4, "inet"), (6, "inet6")]:
        output = run(["netstat", "-rn", "-f", family], capture_output=True, text=True).stdout
        for n, line in enumerate(output.splitlines()):
            columns = line.split()
            # e.g.: default            192.168.1.1        UGScg                 en0
            if len(columns) >= 4 and "G" in columns[2]:
                gateway = columns[1].split("%")[0]
                try:
                    socket.inet_pton([socket.AF_INET6, socket.AF_INET][version == 4], gateway)
                except OSError:
                    continue
                yield version, gateway, columns[0] == "default", n


def gateways(default=False):
    """ Get the list of gateway addresses.
    
    :param default: only get the default gateways (at most one for IPv4 and one for IPv6)
    """
    if sys.platform == "win32":
        routes = [([4, 6][":" in g], g, True, 0) for *_, gws in _adapters_windows() for g in gws]
    else:
        routes = list(_routes_linux() if sys.platform == "linux" else _routes_bsd())
    if default:
        best = {}
        for version, gateway, _, _ in sorted((r for r in routes if r[2]), key=lambda r: (r[0], r[3])):
            best.setdefault(version, gateway)
        return list(best.values())
    return list(dict.fromkeys(r[1] for r in routes))


def interfaces(related=False):
    """ Get the network interfaces, as a dictionary with the list of MAC, IPv4 and IPv6 addresses per interface.
    
    :param related: also include the netmasks and the broadcast (or peer) addresses
    """
    if sys.platform == "win32":
        return {name: addresses + (others if related else []) for name, addresses, others, _ in _adapters_windows()}
    return _interfaces_unix(related)
