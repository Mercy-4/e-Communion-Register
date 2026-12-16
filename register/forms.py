from django import forms
from django.contrib.auth.models import User
from .models import District, MemberProfile, AuthorizedElder



class MemberRegistrationForm(forms.ModelForm):
    first_name = forms.CharField(
        max_length=50,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Mercy'})
    )
    last_name = forms.CharField(
        max_length=50,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Kinyunye'})
    )
    username = forms.CharField(
        max_length=50,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Choose a login username', 'autocomplete': 'off'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Create a strong password', 'autocomplete': 'new-password'}),
    )
    district = forms.ModelChoiceField(
        queryset=District.objects.all(),
        empty_label="-- Select Your PCEA District --",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    phone_number = forms.CharField(
        max_length=15,
        help_text="Format: 2547XXXXXXXX or 07XXXXXXXX",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0712345678'})
    )
    card_number = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Old physical card number (Optional)'})
    )
    role = forms.ChoiceField(
        choices=MemberProfile.ROLE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'password']

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get('role')
        phone = cleaned_data.get('phone_number', '').strip()
        district = cleaned_data.get('district')

        if role == 'elder':
            # Normalize by taking the last 9 digits so 07..., +2547..., and 2547... all match
            phone_suffix = phone[-9:] if len(phone) >= 9 else phone
            is_authorized = AuthorizedElder.objects.filter(
                district=district,
                phone_number__endswith=phone_suffix
            ).exists()

            if not is_authorized:
                raise forms.ValidationError(
                    "Access Denied: Your phone number is not pre-authorized as a District Elder "
                    "for the selected district. Please register as a Confirmed Member or contact the Parish Admin."
                )

        return cleaned_data
