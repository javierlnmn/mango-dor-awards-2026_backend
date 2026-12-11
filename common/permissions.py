from rest_framework.permissions import BasePermission

from categories.models import CategoryVotingStatus

from .models import SiteParameters


class VotingUnlockedPermission(BasePermission):
    message = 'Voting is not unlocked yet.'

    def has_permission(self, request, view):
        return SiteParameters.load().is_voting_unlocked


class CategoryRevealedPermission(BasePermission):
    message = 'Category results have not been revealed yet.'

    def has_object_permission(self, request, view, obj):
        return obj.voting_status == CategoryVotingStatus.REVEALED
