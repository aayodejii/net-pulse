from django.db import models


class Device(models.Model):
    mac_address = models.CharField(max_length=17, unique=True, primary_key=True)
    ip_address = models.GenericIPAddressField()
    hostname = models.CharField(max_length=255, null=True, blank=True)
    first_seen = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-last_seen']

    def __str__(self):
        return f"{self.ip_address} ({self.mac_address})"


class TrafficLog(models.Model):
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='traffic_logs')
    timestamp = models.DateTimeField(auto_now_add=True)
    bytes_sent = models.BigIntegerField(default=0)
    bytes_received = models.BigIntegerField(default=0)
    packets_sent = models.IntegerField(default=0)
    packets_received = models.IntegerField(default=0)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['device', '-timestamp']),
        ]

    def __str__(self):
        return f"{self.device.ip_address} @ {self.timestamp}"

    @property
    def total_bytes(self):
        return self.bytes_sent + self.bytes_received

    @property
    def total_packets(self):
        return self.packets_sent + self.packets_received


class TrafficSnapshot(models.Model):
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='snapshots')
    timestamp = models.DateTimeField(auto_now_add=True)
    total_bytes_sent = models.BigIntegerField(default=0)
    total_bytes_received = models.BigIntegerField(default=0)
    current_rate_up = models.FloatField(default=0.0)
    current_rate_down = models.FloatField(default=0.0)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['device', '-timestamp']),
        ]

    def __str__(self):
        return f"{self.device.ip_address} snapshot @ {self.timestamp}"

    @property
    def total_bytes(self):
        return self.total_bytes_sent + self.total_bytes_received
