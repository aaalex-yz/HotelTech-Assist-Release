
from django import forms

from accounts.permissions import Roles
from accounts.models import User
from inventory.models import Asset
from .models import SupportRequest, RequestActivity


class SupportRequestForm(forms.ModelForm):
    class Meta:
        model = SupportRequest
        fields = (
            "location",
            "asset",
            "priority",
            "description",
        )

        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 4}
            ),
        }

    def clean(self):
        cleaned_data = super().clean()

        asset = cleaned_data.get("asset")
        location = cleaned_data.get("location")

        if asset and location:
            if asset.location_id != location.id:
                self.add_error(
                    "asset",
                    "The selected asset does not belong to this location.",
                )

        return cleaned_data


class AssignTechnicianForm(forms.Form):
    technician = forms.ModelChoiceField(
        queryset=User.objects.none(),
        required=False,
        empty_label="Unassigned",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["technician"].queryset = (
            User.objects.filter(
                role__role_name=Roles.TECHNICIAN,
                is_active=True,
            ).order_by("username")
        )



class StatusUpdateForm(forms.Form):
    status = forms.ChoiceField(
        choices=SupportRequest.Status.choices,
        label="New status",
    )

    details = forms.CharField(
        label="Update notes",
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    def __init__(self, *args, allowed_statuses=None, **kwargs):
        super().__init__(*args, **kwargs)

        if allowed_statuses is not None:
            self.fields["status"].choices = [
                (status, label)
                for status, label in SupportRequest.Status.choices
                if status in allowed_statuses
            ]



class ActivityForm(forms.ModelForm):
    class Meta:
        model = RequestActivity
        fields = ("details",)

        widgets = {
            "details": forms.Textarea(
                attrs={"rows": 3}
            ),
        }
