from django.urls import path, include
from rest_framework.routers import DefaultRouter
from monitor import views

router = DefaultRouter()
router.register(r'devices', views.DeviceViewSet)
router.register(r'traffic-logs', views.TrafficLogViewSet)
router.register(r'traffic-snapshots', views.TrafficSnapshotViewSet)

urlpatterns = [
    path('api/', include(router.urls)),
    path('', views.dashboard, name='dashboard'),
]
