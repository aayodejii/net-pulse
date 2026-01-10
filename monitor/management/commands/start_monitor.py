import sys
import time

from django.core.management.base import BaseCommand
from monitor.arp_spoofer import ARPSpoofer
from monitor.traffic_monitor import TrafficMonitor
from monitor.cleanup import CleanupManager
from monitor.models import Device, TrafficSnapshot
from django.utils import timezone
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync


class Command(BaseCommand):
    help = "Start network traffic monitoring with ARP spoofing"

    def add_arguments(self, parser):
        parser.add_argument(
            "--interface",
            type=str,
            required=True,
            help="Network interface to monitor (e.g., wlan0, eth0)",
        )
        parser.add_argument(
            "--gateway",
            type=str,
            required=True,
            help="Gateway IP address (e.g., 192.168.1.1)",
        )
        parser.add_argument(
            "--targets",
            type=str,
            nargs="+",
            required=True,
            help="Target IP addresses to monitor (space-separated)",
        )
        parser.add_argument(
            "--interval",
            type=int,
            default=5,
            help="Snapshot interval in seconds (default: 5)",
        )

    def handle(self, *args, **options):
        interface = options["interface"]
        gateway_ip = options["gateway"]
        target_ips = options["targets"]
        interval = options["interval"]

        self.stdout.write(self.style.SUCCESS("Starting NetPulse Monitor"))
        self.stdout.write(f"Interface: {interface}")
        self.stdout.write(f"Gateway: {gateway_ip}")
        self.stdout.write(f'Targets: {", ".join(target_ips)}')
        self.stdout.write(f"Snapshot interval: {interval}s")
        self.stdout.write("")

        cleanup_manager = CleanupManager()
        cleanup_manager.register_signal_handlers()

        spoofer = ARPSpoofer(interface=interface)
        cleanup_manager.register_cleanup(spoofer.stop_spoofing)

        try:
            self.stdout.write("[1/3] Starting ARP spoofing...")
            if not spoofer.start_spoofing(gateway_ip, target_ips):
                self.stdout.write(self.style.ERROR("Failed to start ARP spoofing"))
                sys.exit(1)
            self.stdout.write(
                self.style.SUCCESS(f"  OK Spoofing {len(spoofer.targets)} target(s)")
            )

            target_macs = []
            for ip in target_ips:
                if ip in spoofer.targets:
                    mac = spoofer.targets[ip]
                    target_macs.append(mac)
                    self.stdout.write(f"  {ip} -> {mac}")

            if not target_macs:
                self.stdout.write(self.style.ERROR("Failed to get MAC addresses"))
                spoofer.stop_spoofing()
                sys.exit(1)

            monitor = TrafficMonitor(
                interface=interface, target_macs=target_macs, target_ips=target_ips
            )
            cleanup_manager.register_cleanup(monitor.stop_monitoring)
            cleanup_manager.register_cleanup(monitor.disable_ip_forwarding)

            self.stdout.write("")
            self.stdout.write(
                "[2/3] Enabling IP forwarding and starting traffic monitoring..."
            )
            if not monitor.enable_ip_forwarding():
                self.stdout.write(self.style.ERROR("Failed to enable IP forwarding"))
                spoofer.stop_spoofing()
                sys.exit(1)
            self.stdout.write(self.style.SUCCESS("OK IP forwarding enabled"))

            if not monitor.start_monitoring():
                self.stdout.write(
                    self.style.ERROR("Failed to start traffic monitoring")
                )
                spoofer.stop_spoofing()
                sys.exit(1)
            self.stdout.write(self.style.SUCCESS("OK Monitoring active"))

            self.stdout.write("")
            self.stdout.write("[3/3] Collecting and saving traffic data...")
            self.stdout.write(self.style.WARNING("Press Ctrl+C to stop"))
            self.stdout.write("")

            channel_layer = get_channel_layer()

            try:
                while True:
                    time.sleep(interval)
                    stats = monitor.get_stats()

                    traffic_data = []

                    for ip, data in stats.items():
                        mac = data["mac"]

                        device, created = Device.objects.update_or_create(
                            mac_address=mac,
                            defaults={
                                "ip_address": ip,
                                "is_active": True,
                                "last_seen": timezone.now(),
                            },
                        )

                        TrafficSnapshot.objects.create(
                            device=device,
                            total_bytes_sent=data["bytes_sent"],
                            total_bytes_received=data["bytes_received"],
                            current_rate_up=0.0,
                            current_rate_down=0.0,
                        )

                        total_kb = (data["bytes_sent"] + data["bytes_received"]) / 1024
                        self.stdout.write(
                            f"{ip} ({mac}): "
                            f"Up {data['bytes_sent']/1024:.2f} KB "
                            f"Down {data['bytes_received']/1024:.2f} KB "
                            f"(Total: {total_kb:.2f} KB)"
                        )

                        traffic_data.append(
                            {
                                "ip": ip,
                                "mac": mac,
                                "bytes_sent": data["bytes_sent"],
                                "bytes_received": data["bytes_received"],
                                "packets_sent": data["packets_sent"],
                                "packets_received": data["packets_received"],
                            }
                        )

                    if channel_layer and traffic_data:
                        async_to_sync(channel_layer.group_send)(
                            "traffic",
                            {
                                "type": "traffic_update",
                                "data": {"devices": traffic_data},
                            },
                        )

                    self.stdout.write("")

            except KeyboardInterrupt:
                self.stdout.write("")
                self.stdout.write(self.style.WARNING("Stopping monitor..."))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error: {e}"))
            sys.exit(1)
        finally:
            self.stdout.write(self.style.SUCCESS("Monitor stopped successfully"))
