from django.contrib import admin

from .models import Asset, AssetCategory, Location


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ("id", "location_code")
    search_fields = ("location_code",)


@admin.register(AssetCategory)
class AssetCategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "category_name")
    search_fields = ("category_name",)


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ("id", "asset_tag", "category", "location", "asset_status")
    list_filter = ("asset_status", "category", "location")
    search_fields = ("asset_tag",)
