from django.shortcuts import render
from rest_framework import viewsets, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from datetime import timedelta
from monitor.models import Device, TrafficLog, TrafficSnapshot
from monitor.serializers import DeviceSerializer, TrafficLogSerializer, TrafficSnapshotSerializer


class DeviceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Device.objects.all()
    serializer_class = DeviceSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['ip_address', 'mac_address', 'hostname']
    ordering_fields = ['last_seen', 'first_seen']
    ordering = ['-last_seen']

    @action(detail=True, methods=['get'])
    def traffic_history(self, request, pk=None):
        device = self.get_object()
        hours = int(request.query_params.get('hours', 24))
        since = timezone.now() - timedelta(hours=hours)

        snapshots = device.snapshots.filter(timestamp__gte=since)
        serializer = TrafficSnapshotSerializer(snapshots, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def active(self, request):
        active_devices = Device.objects.filter(is_active=True)
        serializer = self.get_serializer(active_devices, many=True)
        return Response(serializer.data)


class TrafficLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = TrafficLog.objects.all()
    serializer_class = TrafficLogSerializer
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ['timestamp']
    ordering = ['-timestamp']

    def get_queryset(self):
        queryset = TrafficLog.objects.all()
        device_mac = self.request.query_params.get('device', None)
        if device_mac:
            queryset = queryset.filter(device__mac_address=device_mac)
        return queryset


class TrafficSnapshotViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = TrafficSnapshot.objects.all()
    serializer_class = TrafficSnapshotSerializer
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ['timestamp']
    ordering = ['-timestamp']

    def get_queryset(self):
        queryset = TrafficSnapshot.objects.all()
        device_mac = self.request.query_params.get('device', None)
        hours = self.request.query_params.get('hours', None)

        if device_mac:
            queryset = queryset.filter(device__mac_address=device_mac)

        if hours:
            since = timezone.now() - timedelta(hours=int(hours))
            queryset = queryset.filter(timestamp__gte=since)

        return queryset

    @action(detail=False, methods=['get'])
    def latest(self, request):
        latest_snapshots = []
        devices = Device.objects.filter(is_active=True)

        for device in devices:
            snapshot = device.snapshots.first()
            if snapshot:
                latest_snapshots.append(snapshot)

        serializer = self.get_serializer(latest_snapshots, many=True)
        return Response(serializer.data)


def dashboard(request):
    return render(request, 'monitor/dashboard.html')
