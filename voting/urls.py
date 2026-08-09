from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r'votes', views.VoteViewSet, basename='vote')
router.register(r'categories', views.CategoryVotingViewSet, basename='category-voting')

urlpatterns = [
    path('', include(router.urls)),
]
