from django.contrib import admin
from .models import CorporateClient, Scheme

@admin.register(CorporateClient)
class CorporateClientAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'created_at')
    search_fields = ('name',)
    ordering = ('name',)

@admin.register(Scheme)
class SchemeAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'client')
    list_filter = ('client',)
    search_fields = ('name', 'client__name')
