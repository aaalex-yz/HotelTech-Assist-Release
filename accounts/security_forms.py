from django import forms

from .models import AccountSecurityEvent


class UnlockAccountForm(forms.Form):
    reason = forms.CharField(
        min_length=10,
        max_length=500,
        strip=True,
    )


class SecurityEventFilterForm(forms.Form):
    event_type = forms.ChoiceField(
        required=False,
        choices=[
            ("", "All event types"),
            *AccountSecurityEvent.EventType.choices,
        ],
    )

    username = forms.CharField(
        required=False,
        max_length=150,
    )

    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(
            attrs={"type": "date"},
        ),
    )

    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(
            attrs={"type": "date"},
        ),
    )

    def clean(self):
        cleaned_data = super().clean()

        date_from = cleaned_data.get("date_from")
        date_to = cleaned_data.get("date_to")

        if date_from and date_to and date_from > date_to:
            self.add_error(
                "date_to",
                "The end date must be on or after the start date.",
            )

        return cleaned_data
