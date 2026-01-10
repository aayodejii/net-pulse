from django.contrib import admin
from monitor.models import Device, TrafficLog, TrafficSnapshot


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ['mac_address', 'ip_address', 'hostname', 'is_active', 'last_seen']
    list_filter = ['is_active', 'last_seen']
    search_fields = ['mac_address', 'ip_address', 'hostname']
    readonly_fields = ['first_seen', 'last_seen']


@admin.register(TrafficLog)
class TrafficLogAdmin(admin.ModelAdmin):
    list_display = ['device', 'timestamp', 'bytes_sent', 'bytes_received', 'total_bytes']
    list_filter = ['timestamp']
    search_fields = ['device__mac_address', 'device__ip_address']
    readonly_fields = ['timestamp']


@admin.register(TrafficSnapshot)
class TrafficSnapshotAdmin(admin.ModelAdmin):
    list_display = ['device', 'timestamp', 'total_bytes_sent', 'total_bytes_received', 'current_rate_up', 'current_rate_down']
    list_filter = ['timestamp']
    search_fields = ['device__mac_address', 'device__ip_address']
    readonly_fields = ['timestamp']
