
from django import forms
from django.core.exceptions import ValidationError

from .models import Asset, AssetCategory, Location


class AssetForm(forms.ModelForm):
    class Meta:
        model = Asset
        fields = (
            "asset_tag",
            "category",
            "location",
            "asset_status",
        )

        widgets = {
            "asset_tag": forms.TextInput(
                attrs={
                    "placeholder": "e.g. HTA-LAP-003",
                    "autocomplete": "off",
                }
            ),
        }

        labels = {
            "asset_tag": "Asset Tag",
            "category": "Asset Category",
            "location": "Hotel Location",
            "asset_status": "Operational Status",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["category"].queryset = (
            AssetCategory.objects.order_by("category_name")
        )
        self.fields["category"].empty_label = (
            "- Select asset category -"
        )

        self.fields["location"].queryset = (
            Location.objects.order_by("location_code")
        )
        self.fields["location"].empty_label = (
            "- Select hotel location -"
        )

        # Require an explicit status selection for new assets.
        if not self.instance.pk:
            status_field = self.fields["asset_status"]

            status_field.choices = [
                ("", "- Select operational status -"),
                *[
                    choice
                    for choice in status_field.choices
                    if choice[0] != ""
                ],
            ]

            status_field.initial = ""

    def clean_asset_tag(self):
        asset_tag = self.cleaned_data["asset_tag"].strip().upper()

        existing_assets = Asset.objects.filter(
            asset_tag__iexact=asset_tag
        )

        if self.instance.pk:
            existing_assets = existing_assets.exclude(
                pk=self.instance.pk
            )

        if existing_assets.exists():
            raise ValidationError(
                "An asset with this asset tag already exists."
            )

        return asset_tag
