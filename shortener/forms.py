from django import forms
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError
from .models import ShortenedURL

class URLShortenForm(forms.Form):
    original_url = forms.URLField(
        label="Original URL",
        widget=forms.URLInput(attrs={
            'class': 'form-control',
            'placeholder': 'https://example.com/very/long/url'
        })
    )
    
    validity_minutes = forms.IntegerField(
        required=False,
        min_value=1,
        max_value=525600,  # 1 year in minutes
        label="Validity Period (minutes, optional)",
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Leave empty for no expiration'
        })
    )
    
    custom_shortcode = forms.CharField(
        required=False,
        max_length=20,
        min_length=4,
        label="Custom Shortcode (optional)",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'my-custom-link'
        })
    )
    
    def clean_original_url(self):
        url = self.cleaned_data.get('original_url')
        if url:
            # Use Django's built-in URL validator
            validator = URLValidator()
            try:
                validator(url)
            except ValidationError:
                raise forms.ValidationError("Please enter a valid URL")
        return url
    
    def clean_custom_shortcode(self):
        shortcode = self.cleaned_data.get('custom_shortcode')
        if shortcode:
            # Check if shortcode contains only allowed characters
            allowed_chars = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_')
            if not all(c in allowed_chars for c in shortcode):
                raise forms.ValidationError("Shortcode can only contain letters, numbers, hyphens, and underscores")
            
            # Check if shortcode is already in use
            if ShortenedURL.objects.filter(short_code=shortcode).exists():
                raise forms.ValidationError("This shortcode is already in use")
        return shortcode