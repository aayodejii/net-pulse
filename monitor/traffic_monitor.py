import os
import logging
import subprocess
from collections import defaultdict
from threading import Thread, Event, Lock
from datetime import datetime
from scapy.all import sniff, IP, Ether, conf

conf.verb = 0

logger = logging.getLogger(__name__)


class TrafficMonitor:
    def __init__(self, interface=None, target_macs=None, target_ips=None):
        self.interface = interface
        self.monitoring = False
        self.stop_event = Event()
        self.monitor_thread = None

        self.traffic_stats = defaultdict(lambda: {
            'ip': None,
            'mac': None,
            'bytes_sent': 0,
            'bytes_received': 0,
            'packets_sent': 0,
            'packets_received': 0,
            'last_update': datetime.now()
        })
        self.stats_lock = Lock()

        self.local_ip = None
        self.local_mac = None
        self.target_macs = set(target_macs) if target_macs else set()
        self.target_ips = set(target_ips) if target_ips else set()
        self.ip_to_mac = {}
        self.callback = None

    def enable_ip_forwarding(self):
        try:
            if os.name == 'posix':
                subprocess.run(['sysctl', '-w', 'net.ipv4.ip_forward=1'],
                             check=True, capture_output=True)
                subprocess.run(['iptables', '-P', 'FORWARD', 'ACCEPT'],
                             check=False, capture_output=True)
                logger.info("IP forwarding enabled")
                return True
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to enable IP forwarding: {e}")
            return False

    def disable_ip_forwarding(self):
        try:
            if os.name == 'posix':
                subprocess.run(['sysctl', '-w', 'net.ipv4.ip_forward=0'],
                             check=True, capture_output=True)
                logger.info("IP forwarding disabled")
                return True
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to disable IP forwarding: {e}")
            return False

    def get_local_ip(self):
        import socket
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            return local_ip
        except Exception:
            return None

    def add_target_mac(self, mac_address):
        self.target_macs.add(mac_address.lower())

    def process_packet(self, packet):
        if not (Ether in packet and IP in packet):
            return

        src_mac = packet[Ether].src.lower()
        dst_mac = packet[Ether].dst.lower()
        src_ip = packet[IP].src
        dst_ip = packet[IP].dst
        packet_size = len(packet)

        if src_mac == self.local_mac or dst_mac == self.local_mac:
            return

        with self.stats_lock:
            if src_ip in self.target_ips:
                if src_ip not in self.ip_to_mac:
                    self.ip_to_mac[src_ip] = src_mac

                self.traffic_stats[src_ip]['ip'] = src_ip
                self.traffic_stats[src_ip]['mac'] = self.ip_to_mac[src_ip]
                self.traffic_stats[src_ip]['bytes_sent'] += packet_size
                self.traffic_stats[src_ip]['packets_sent'] += 1
                self.traffic_stats[src_ip]['last_update'] = datetime.now()

            if dst_ip in self.target_ips:
                if dst_ip not in self.ip_to_mac:
                    self.ip_to_mac[dst_ip] = dst_mac

                self.traffic_stats[dst_ip]['ip'] = dst_ip
                self.traffic_stats[dst_ip]['mac'] = self.ip_to_mac[dst_ip]
                self.traffic_stats[dst_ip]['bytes_received'] += packet_size
                self.traffic_stats[dst_ip]['packets_received'] += 1
                self.traffic_stats[dst_ip]['last_update'] = datetime.now()

    def _monitoring_loop(self):
        logger.info(f"Starting traffic monitoring on {self.interface}")

        try:
            sniff(iface=self.interface, prn=self.process_packet,
                  store=False, stop_filter=lambda x: self.stop_event.is_set())
        except Exception as e:
            logger.error(f"Error in monitoring loop: {e}")

        logger.info("Traffic monitoring stopped")

    def start_monitoring(self, callback=None):
        if self.monitoring:
            logger.warning("Monitoring already running")
            return False

        self.local_ip = self.get_local_ip()
        self.callback = callback

        if not self.enable_ip_forwarding():
            return False

        self.stop_event.clear()
        self.monitoring = True

        self.monitor_thread = Thread(target=self._monitoring_loop)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()

        logger.info("Traffic monitoring started")
        return True

    def stop_monitoring(self):
        if not self.monitoring:
            logger.warning("Monitoring not running")
            return False

        logger.info("Stopping traffic monitoring...")
        self.stop_event.set()

        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)

        self.disable_ip_forwarding()
        self.monitoring = False

        logger.info("Traffic monitoring stopped")
        return True

    def get_stats(self, ip_address=None):
        with self.stats_lock:
            if ip_address:
                return dict(self.traffic_stats.get(ip_address, {}))
            return {ip: dict(stats) for ip, stats in self.traffic_stats.items()}

    def reset_stats(self, ip_address=None):
        with self.stats_lock:
            if ip_address:
                if ip_address in self.traffic_stats:
                    del self.traffic_stats[ip_address]
            else:
                self.traffic_stats.clear()

    def is_monitoring(self):
        return self.monitoring
