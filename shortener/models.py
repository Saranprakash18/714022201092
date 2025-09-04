from django.db import models
from django.utils import timezone
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError
import random
import string

class ShortenedURL(models.Model):
    original_url = models.URLField(max_length=2000)
    short_code = models.CharField(max_length=20, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    click_count = models.PositiveIntegerField(default=0)
    
    def clean(self):
        # Validate URL format using Django's validator
        validator = URLValidator()
        try:
            validator(self.original_url)
        except ValidationError:
            raise ValidationError({'original_url': 'Please enter a valid URL'})
        
        # Validate short code format if provided
        if self.short_code and not self._state.adding:
            allowed_chars = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_')
            if not all(c in allowed_chars for c in self.short_code):
                raise ValidationError({'short_code': 'Shortcode can only contain letters, numbers, hyphens, and underscores'})
    
    def save(self, *args, **kwargs):
        # Generate short code if not provided
        if not self.short_code:
            self.short_code = self.generate_short_code()
        
        # Validate before saving
        self.clean()
        
        super().save(*args, **kwargs)
    
    def generate_short_code(self):
        """Generate a unique short code using random characters"""
        length = 8
        max_attempts = 50
        
        for _ in range(max_attempts):
            # Generate a random code with letters and numbers
            code = ''.join(random.choices(string.ascii_letters + string.digits, k=length))
            
            # Check if this code is already in use
            if not ShortenedURL.objects.filter(short_code=code).exists():
                return code
        
        # If we couldn't find a unique code after max attempts, try a longer code
        length = 10
        while True:
            code = ''.join(random.choices(string.ascii_letters + string.digits, k=length))
            if not ShortenedURL.objects.filter(short_code=code).exists():
                return code
    
    def is_expired(self):
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False
    
    def get_short_url(self, request):
        """Return the full short URL"""
        return f"{request.scheme}://{request.get_host()}/{self.short_code}"
    
    def __str__(self):
        return f"{self.short_code} -> {self.original_url}"

class URLClick(models.Model):
    shortened_url = models.ForeignKey(ShortenedURL, on_delete=models.CASCADE, related_name='clicks')
    clicked_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True, null=True)
    http_referer = models.URLField(blank=True, null=True)
    
    class Meta:
        ordering = ['-clicked_at']
        indexes = [
            models.Index(fields=['shortened_url', 'clicked_at']),
            models.Index(fields=['ip_address']),
        ]
    
    def __str__(self):
        return f"Click on {self.shortened_url.short_code} at {self.clicked_at}"