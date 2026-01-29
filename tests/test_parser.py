import unittest
from scapy.all import IP, TCP, UDP, Ether
from app.parser import get_protocol_name

class TestPcapParser(unittest.TestCase):

    def test_get_protocol_name_tcp(self):
        """Ensure TCP packets are identified correctly"""
        packet = Ether() / IP() / TCP()
        self.assertEqual(get_protocol_name(packet), "tcp")

    def test_get_protocol_name_udp(self):
        """Ensure UDP packets are identified correctly"""
        packet = Ether() / IP() / UDP()
        self.assertEqual(get_protocol_name(packet), "udp")

    def test_get_protocol_name_icmp(self):
        """Ensure ICMP packets are identified correctly"""
        from scapy.all import ICMP
        packet = Ether() / IP() / ICMP()
        self.assertEqual(get_protocol_name(packet), "icmp")

    def test_non_ip_packet(self):
        """Ensure ARP or other L2 packets return 'other'"""
        from scapy.all import ARP
        packet = Ether() / ARP()
        self.assertEqual(get_protocol_name(packet), "other")

    # Note: Testing the full 'parse_pcap' generator usually requires 
    # mocking the PcapReader or having a small fixture pcap file.

if __name__ == "__main__":
    unittest.main()