from django import forms
from .models import LinkedInProfile


class LinkedInConnectionForm(forms.ModelForm):
    class Meta:
        model = LinkedInProfile
        fields = ['is_active']
        widgets = {
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'})
        }






