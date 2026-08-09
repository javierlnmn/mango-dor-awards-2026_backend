from django.contrib import admin

from .models import Vote


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ('user', 'nominee', 'category', 'points')
    search_fields = ('user', 'nominee', 'category', 'points')
    list_filter = ('user', 'nominee', 'category', 'points')
