from django.contrib import admin

from .models import SiteParameters


@admin.register(SiteParameters)
class SiteParametersAdmin(admin.ModelAdmin):
    list_display = ('voting_unlock_datetime',)
    search_fields = ('voting_unlock_datetime',)
    list_filter = ('voting_unlock_datetime',)
