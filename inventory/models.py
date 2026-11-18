from django.db import models


class Location(models.Model):
    location_code = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.location_code


class AssetCategory(models.Model):
    category_name = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name_plural = "Asset categories"

    def __str__(self):
        return self.category_name


class Asset(models.Model):
    class AssetStatus(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        INACTIVE = "INACTIVE", "Inactive"
        UNDER_MAINTENANCE = "MAINTENANCE", "Under maintenance"
        RETIRED = "RETIRED", "Retired"

    asset_tag = models.CharField(max_length=50, unique=True)

    location = models.ForeignKey(
        Location,
        on_delete=models.PROTECT,
        related_name="assets",
    )

    category = models.ForeignKey(
        AssetCategory,
        on_delete=models.PROTECT,
        related_name="assets",
    )

    asset_status = models.CharField(
        max_length=20,
        choices=AssetStatus.choices,
        default=AssetStatus.ACTIVE,
    )

    def __str__(self):
        return self.asset_tag