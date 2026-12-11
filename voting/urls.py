from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r'categories', views.CategoryVotingViewSet, basename='category-voting')

urlpatterns = [
    path('live/', views.LiveVotingView.as_view(), name='live-voting'),
    path('', include(router.urls)),
]
