from django.contrib import admin
from .models import ShortenedURL, URLClick

@admin.register(ShortenedURL)
class ShortenedURLAdmin(admin.ModelAdmin):
    list_display = ('short_code', 'original_url', 'created_at', 'expires_at', 'click_count')
    list_filter = ('created_at', 'expires_at')
    search_fields = ('short_code', 'original_url')
    readonly_fields = ('created_at',)

@admin.register(URLClick)
class URLClickAdmin(admin.ModelAdmin):
    list_display = ('shortened_url', 'clicked_at', 'ip_address')
    list_filter = ('clicked_at',)
    search_fields = ('shortened_url__short_code', 'ip_address')
    readonly_fields = ('clicked_at',)