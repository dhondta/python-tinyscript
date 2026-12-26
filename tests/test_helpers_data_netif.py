"""Network interfaces information tests.

"""
import ctypes
import socket
import struct
from types import SimpleNamespace

from tinyscript.helpers.data.types import is_defgw, is_gw, is_ifaddr, is_ip, is_mac, is_netif, netif

from io import StringIO
from unittest import skipIf

from utils import *


ROUTE = """Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\t\tMTU\tWindow\tIRTT
wlan0\t00000000\tFE01A8C0\t0003\t0\t0\t600\t00000000\t0\t0\t0
eth0\t00000000\t0101A8C0\t0003\t0\t0\t100\t00000000\t0\t0\t0
eth0\t0000000A\t0201A8C0\t0003\t0\t0\t100\t000000FF\t0\t0\t0
eth0\t0001A8C0\t00000000\t0001\t0\t0\t100\t00FFFFFF\t0\t0\t0
"""
ROUTE6 = f"{'0'*32} 00 {'0'*32} 00 fe80{'0'*27}1 00000064 00000001 00000000 00000003 eth0\n" \
         f"{'0'*32} 00 {'0'*32} 00 {'0'*32} ffffffff 00000001 00000000 00200200 lo\n"
NETSTAT = """Routing tables

Internet:
Destination        Gateway            Flags               Netif Expire
default            192.168.1.1        UGScg                 en0
10/8               192.168.1.2        UGSc                  en0
127                127.0.0.1          UCS                   lo0
192.168.1.1        a4:2b:b0:0:0:1     UHLWIir               en0   1175
"""
NETSTAT6 = """Internet6:
Destination                             Gateway                         Flags               Netif Expire
default                                 fe80::1%en0                     UGcg                  en0
"""


class TestHelpersDataNetif(TestCase):
    def test_interfaces(self):
        names = [name for _, name in socket.if_nameindex()]
        for name, addresses in netif.interfaces().items():
            if not WINDOWS:  # the names are GUIDs on Windows, while socket gives others
                self.assertIn(name.split(":")[0], names)
            self.assertTrue(all(isinstance(a, str) for a in addresses))
        self.assertIsInstance(netif.gateways(), list)
        self.assertLessEqual(len(netif.gateways(default=True)), 2)
    
    def test_real_addresses(self):
        addresses = [a for l in netif.interfaces().values() for a in l]
        related = [a for l in netif.interfaces(related=True).values() for a in l]
        self.assertIn("127.0.0.1", addresses)
        self.assertNotIn("255.0.0.0", addresses)
        self.assertIn("255.0.0.0", related)
        self.assertLessEqual(set(addresses), set(related))
        self.assertTrue(is_ifaddr("127.0.0.1"))
        self.assertTrue(is_ifaddr("255.0.0.0"))
        self.assertFalse(is_ifaddr("192.0.2.1"))
        self.assertTrue(all(is_netif(name) for name in netif.interfaces()))
    
    def test_real_addresses_with_psutil(self):
        try:
            import psutil
        except ImportError:
            self.skipTest("psutil is not installed")
        ips, masks, macs = set(), set(), set()
        for infos in psutil.net_if_addrs().values():
            for info in infos:
                if info.family == psutil.AF_LINK:
                    macs.add(info.address.replace("-", ":").lower())
                else:
                    ips.add(info.address.split("%")[0])
                    if info.family == socket.AF_INET and info.netmask:
                        masks.add(info.netmask)
        addresses = {a.split("%")[0] for l in netif.interfaces().values() for a in l}
        self.assertEqual({a for a in addresses if is_ip(a)}, ips)
        self.assertLessEqual({a for a in addresses if is_mac(a) and not is_ip(a)}, macs)
        self.assertLessEqual(masks, {a for l in netif.interfaces(related=True).values() for a in l})
    
    def test_real_default_gateway(self):
        # both Linux (net-tools), macOS and Windows have this command
        from subprocess import run
        try:
            output = run(["netstat", "-rn"], capture_output=True, text=True).stdout
        except OSError:
            self.skipTest("netstat is not installed")
        routes = [line.split() for line in output.splitlines()]
        expected = {c for r in routes if r and r[0] in ["default", "0.0.0.0"] for c in r[1:]
                    if c.count(".") == 3 and c != "0.0.0.0"}
        gateways = [g for g in netif.gateways(default=True) if "." in g]
        self.assertEqual(len(gateways), int(len(expected) > 0))
        for gateway in gateways:
            self.assertIn(gateway, expected)
            self.assertTrue(is_gw(gateway))
            self.assertTrue(is_defgw(gateway))
    
    def test_address_formatting(self):
        self.assertEqual(netif._format_ip(b"\x7f\0\0\x01"), "127.0.0.1")
        ll = b"\xfe\x80\0\x04" + b"\0" * 11 + b"\x01"
        with mock_patch("sys.platform", "linux"):
            self.assertEqual(netif._format_ip(ll, "eth0"), "fe80:4::1%eth0")
        with mock_patch("sys.platform", "darwin"):
            self.assertEqual(netif._format_ip(ll, "en0"), "fe80::1%en0")
            mac = ctypes.create_string_buffer(bytes([20, 18, 1, 0, 6, 3, 6, 0]) + b"en0\x02\0\0\0\0\x01")
            self.assertEqual(netif._read_sockaddr(ctypes.addressof(mac)), "02:00:00:00:00:01")
            ip = ctypes.create_string_buffer(bytes([16, socket.AF_INET, 0, 0, 10, 0, 0, 1]))
            self.assertEqual(netif._read_sockaddr(ctypes.addressof(ip)), "10.0.0.1")
            # the trailing null bytes and the family of a netmask can be missing
            mask = ctypes.create_string_buffer(bytes([6, 0, 0, 0, 255, 255]) + b"\x07" * 10)
            self.assertEqual(netif._read_netmask(ctypes.addressof(mask), ctypes.addressof(ip)), "255.255.0.0")
            self.assertIsNone(netif._read_netmask(ctypes.addressof(mask), ctypes.addressof(mac)))
        self.assertEqual(netif._format_netmask(b"\xff" * 8 + b"\0" * 8), "ffff:ffff:ffff:ffff::/64")
        self.assertIsNone(netif._read_sockaddr(None))
        self.assertIsNone(netif._read_netmask(None, None))
    
    def test_linux_gateways(self):
        def _open(path, *args):
            return StringIO({'/proc/net/route': ROUTE, '/proc/net/ipv6_route': ROUTE6}[path])
        with mock_patch("sys.platform", "linux"), mock_patch("sys.byteorder", "little"), \
             mock_patch("tinyscript.helpers.data.types.netif.open", _open, create=True):
            self.assertEqual(netif.gateways(), ["192.168.1.254", "192.168.1.1", "192.168.1.2", "fe80::1"])
            self.assertEqual(netif.gateways(default=True), ["192.168.1.1", "fe80::1"])
        with mock_patch("sys.platform", "linux"), \
             mock_patch("tinyscript.helpers.data.types.netif.open", side_effect=OSError, create=True):
            self.assertEqual(netif.gateways(), [])
    
    def test_macos_gateways(self):
        run = lambda cmd, **kw: SimpleNamespace(stdout=NETSTAT6 if cmd[-1] == "inet6" else NETSTAT)
        with mock_patch("sys.platform", "darwin"), mock_patch("subprocess.run", run):
            self.assertEqual(netif.gateways(), ["192.168.1.1", "192.168.1.2", "fe80::1"])
            self.assertEqual(netif.gateways(default=True), ["192.168.1.1", "fe80::1"])
    
    @skipIf(ctypes.sizeof(ctypes.c_void_p) != 8, "structures are built with 64-bit offsets")
    def test_windows_adapters(self):
        # build the structures as documented for GetAdaptersAddresses on 64-bit Windows
        keep = []
        def _buffer(data):
            keep.append(ctypes.create_string_buffer(data, len(data)))
            return ctypes.addressof(keep[-1])
        def _address(sockaddr, following=0, prefix=0):
            return _buffer(struct.pack("<IIQQi4x6IB7x", 64, 0, following, _buffer(sockaddr), len(sockaddr),
                                       1, 1, 4, 0, 0, 0, prefix))
        ipv4 = lambda *ip: struct.pack("<HH4B8x", 2, 0, *ip)
        ipv6 = struct.pack("<HHI16sI", int(socket.AF_INET6), 0, 0, b"\xfe\x80" + b"\0" * 13 + b"\x01", 4)
        def _adapter(name, unicast, gateways, mac, following=0):
            data = bytearray(448)
            struct.pack_into("<IIQQQ", data, 0, 448, 1, following, _buffer(name + b"\0"), unicast)
            struct.pack_into("<8sI", data, 80, mac, len(mac))
            struct.pack_into("<Q", data, 208, gateways)
            return bytes(data)
        second = _adapter(b"{LOOPBACK}", _address(ipv4(127, 0, 0, 1), 0, 8), 0, b"")
        first = _adapter(b"{ETHERNET}", _address(ipv4(10, 0, 0, 5), _address(ipv6, 0, 64), 24),
                         _address(ipv4(10, 0, 0, 1)), b"\x02\0\0\0\0\x01", _buffer(second))
        calls = []
        def _get(family, flags, reserved, buffer, size):
            calls.append(size._obj.value)
            if len(calls) == 1:
                size._obj.value = 20000
                return 111
            ctypes.memmove(buffer, first, len(first))
            return 0
        dll = SimpleNamespace(iphlpapi=SimpleNamespace(GetAdaptersAddresses=_get))
        with mock_patch("sys.platform", "win32"), mock_patch("ctypes.windll", dll, create=True):
            self.assertEqual(netif.interfaces(), {'{ETHERNET}': ["02:00:00:00:00:01", "10.0.0.5", "fe80::1"],
                                                  '{LOOPBACK}': ["127.0.0.1"]})
            self.assertEqual(calls[:2], [16384, 20000])
            self.assertEqual(netif.interfaces(related=True)['{ETHERNET}'][3:],
                             ["255.255.255.0", "10.0.0.255", "ffff:ffff:ffff:ffff::/64"])
            self.assertEqual(netif.gateways(default=True), ["10.0.0.1"])
