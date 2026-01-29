from scapy.all import PcapReader, IP, TCP, UDP, ICMP

def get_protocol_name(pkt):
    if TCP in pkt: return "tcp"
    if UDP in pkt: return "udp"
    if ICMP in pkt: return "icmp"
    return "other"

def parse_pcap(file_path):
    """
    Generator that yields processed packet dictionaries.
    Using a generator allows us to process massive files without memory issues.
    """
    try:
        # PcapReader reads packets one by one from disk (streaming)
        with PcapReader(file_path) as pcap_reader:
            for pkt in pcap_reader:
                
                # Basic extraction
                timestamp = float(pkt.time)
                length = len(pkt)
                protocol = get_protocol_name(pkt)
                
                doc = {
                    "timestamp": timestamp,
                    "packet_length": length,
                    "l4_protocol": protocol,
                    "src_ip": None,
                    "dst_ip": None,
                    "src_port": None,
                    "dst_port": None
                }

                # IP Layer extraction
                if IP in pkt:
                    doc["src_ip"] = pkt[IP].src
                    doc["dst_ip"] = pkt[IP].dst
                
                # Port extraction (TCP/UDP)
                if TCP in pkt:
                    doc["src_port"] = pkt[TCP].sport
                    doc["dst_port"] = pkt[TCP].dport
                elif UDP in pkt:
                    doc["src_port"] = pkt[UDP].sport
                    doc["dst_port"] = pkt[UDP].dport

                yield doc
                
    except FileNotFoundError:
        print(f"Error: File {file_path} not found.")
        return
    except Exception as e:
        print(f"Error reading PCAP: {e}")
        return