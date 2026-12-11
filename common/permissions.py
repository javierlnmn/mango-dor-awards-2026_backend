from rest_framework.permissions import BasePermission

from .models import SiteParameters


class WinnersRevealDatePassedPermission(BasePermission):
    message = 'Reveal date has not passed yet.'

    def has_permission(self, request, view):
        return SiteParameters.load().is_winners_reveal_datetime_passed


class WinnersRevealDateNotPassedPermission(BasePermission):
    message = 'Reveal date has passed.'

    def has_permission(self, request, view):
        return not SiteParameters.load().is_winners_reveal_datetime_passed
