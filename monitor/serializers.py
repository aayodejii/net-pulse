from rest_framework import serializers
from monitor.models import Device, TrafficLog, TrafficSnapshot


class DeviceSerializer(serializers.ModelSerializer):
    total_sent = serializers.SerializerMethodField()
    total_received = serializers.SerializerMethodField()

    class Meta:
        model = Device
        fields = [
            'mac_address',
            'ip_address',
            'hostname',
            'first_seen',
            'last_seen',
            'is_active',
            'total_sent',
            'total_received'
        ]

    def get_total_sent(self, obj):
        latest = obj.snapshots.first()
        return latest.total_bytes_sent if latest else 0

    def get_total_received(self, obj):
        latest = obj.snapshots.first()
        return latest.total_bytes_received if latest else 0


class TrafficLogSerializer(serializers.ModelSerializer):
    device_ip = serializers.CharField(source='device.ip_address', read_only=True)
    device_mac = serializers.CharField(source='device.mac_address', read_only=True)

    class Meta:
        model = TrafficLog
        fields = [
            'id',
            'device',
            'device_ip',
            'device_mac',
            'timestamp',
            'bytes_sent',
            'bytes_received',
            'packets_sent',
            'packets_received',
            'total_bytes',
            'total_packets'
        ]
        read_only_fields = ['total_bytes', 'total_packets']


class TrafficSnapshotSerializer(serializers.ModelSerializer):
    device_ip = serializers.CharField(source='device.ip_address', read_only=True)
    device_mac = serializers.CharField(source='device.mac_address', read_only=True)

    class Meta:
        model = TrafficSnapshot
        fields = [
            'id',
            'device',
            'device_ip',
            'device_mac',
            'timestamp',
            'total_bytes_sent',
            'total_bytes_received',
            'current_rate_up',
            'current_rate_down',
            'total_bytes'
        ]
        read_only_fields = ['total_bytes']
