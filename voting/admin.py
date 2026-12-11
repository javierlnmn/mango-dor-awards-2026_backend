from django.contrib import admin

from .models import Vote


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ('user', 'nominee', 'category', 'points')
    search_fields = ('user__username', 'nominee__name', 'category__name')
    list_filter = ('user', 'nominee', 'category', 'points')
