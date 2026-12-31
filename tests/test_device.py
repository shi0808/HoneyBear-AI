import unittest
from device.prepare import private_address


class DeviceTest(unittest.TestCase):
    def test_private_ipv4_only(self):
        for ip in ("10.0.0.2", "172.16.1.2", "192.168.1.2"):
            self.assertEqual(private_address(ip), ip)
        for ip in ("", "localhost", "127.0.0.1", "0.0.0.0", "203.0.113.3", "10.1.2.3/?"):
            with self.assertRaises(ValueError):
                private_address(ip)
