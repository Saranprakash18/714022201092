from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponseRedirect, HttpResponseBadRequest
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from django.core.exceptions import ValidationError
import logging

from .models import ShortenedURL, URLClick
from .forms import URLShortenForm

logger = logging.getLogger('shortener')

def index(request):
    form = URLShortenForm()
    shortened_urls = ShortenedURL.objects.all().order_by('-created_at')[:5]
    
    if request.method == 'POST':
        form = URLShortenForm(request.POST)
        if form.is_valid():
            original_url = form.cleaned_data['original_url']
            validity_minutes = form.cleaned_data['validity_minutes']
            custom_shortcode = form.cleaned_data['custom_shortcode']
            
            expires_at = None
            if validity_minutes:
                expires_at = timezone.now() + timezone.timedelta(minutes=validity_minutes)
            
            try:
                shortened_url = ShortenedURL(
                    original_url=original_url,
                    expires_at=expires_at
                )
                
                if custom_shortcode:
                    shortened_url.short_code = custom_shortcode
                    
                shortened_url.save()
                
                logger.info(f"URL shortened: {original_url} -> {shortened_url.short_code}")
                return redirect('index')
            except ValidationError as e:
                form.add_error(None, e.message)
            except Exception as e:
                logger.error(f"Error shortening URL: {str(e)}")
                form.add_error(None, "An error occurred while shortening the URL")
    
    return render(request, 'index.html', {
        'form': form,
        'shortened_urls': shortened_urls
    })

def redirect_to_original(request, short_code):
    shortened_url = get_object_or_404(ShortenedURL, short_code=short_code)
    
    if shortened_url.is_expired():
        return render(request, 'error.html', {
            'error': 'This shortened URL has expired'
        })
    
    # Log the click
    ip_address = get_client_ip(request)
    user_agent = request.META.get('HTTP_USER_AGENT', '')
    http_referer = request.META.get('HTTP_REFERER', '')
    
    URLClick.objects.create(
        shortened_url=shortened_url,
        ip_address=ip_address,
        user_agent=user_agent,
        http_referer=http_referer
    )
    
    shortened_url.click_count += 1
    shortened_url.save()
    
    logger.info(f"Redirect: {short_code} -> {shortened_url.original_url} from IP: {ip_address}")
    return HttpResponseRedirect(shortened_url.original_url)

def stats(request):
    shortened_urls = ShortenedURL.objects.all().order_by('-created_at')
    
    # Pagination
    paginator = Paginator(shortened_urls, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'stats.html', {
        'page_obj': page_obj
    })

def url_detail(request, short_code):
    shortened_url = get_object_or_404(ShortenedURL, short_code=short_code)
    clicks = shortened_url.clicks.all().order_by('-clicked_at')
    
    # Pagination for clicks
    paginator = Paginator(clicks, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'url_detail.html', {
        'shortened_url': shortened_url,
        'page_obj': page_obj
    })

@csrf_exempt
def api_shorten_url(request):
    if request.method == 'POST':
        original_url = request.POST.get('url')
        validity_minutes = request.POST.get('validity_minutes')
        custom_shortcode = request.POST.get('custom_shortcode')
        
        if not original_url:
            return JsonResponse({'error': 'URL is required'}, status=400)
        
        # Validate URL
        try:
            from django.core import validators
            if not validators.url(original_url):
                return JsonResponse({'error': 'Invalid URL format'}, status=400)
        except ImportError:
            # Fallback validation if validators package is not available
            from django.core.validators import URLValidator
            from django.core.exceptions import ValidationError
            validate = URLValidator()
            try:
                validate(original_url)
            except ValidationError:
                return JsonResponse({'error': 'Invalid URL format'}, status=400)
        
        expires_at = None
        if validity_minutes:
            try:
                validity_minutes = int(validity_minutes)
                if validity_minutes <= 0:
                    return JsonResponse({'error': 'Validity period must be positive'}, status=400)
                expires_at = timezone.now() + timezone.timedelta(minutes=validity_minutes)
            except ValueError:
                return JsonResponse({'error': 'Invalid validity period'}, status=400)
        
        # Check if custom shortcode is available
        if custom_shortcode:
            if ShortenedURL.objects.filter(short_code=custom_shortcode).exists():
                return JsonResponse({'error': 'Shortcode already exists'}, status=400)
            
            # Validate shortcode format
            allowed_chars = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_')
            if not all(c in allowed_chars for c in custom_shortcode):
                return JsonResponse({'error': 'Shortcode can only contain letters, numbers, hyphens, and underscores'}, status=400)
        
        try:
            shortened_url = ShortenedURL(original_url=original_url, expires_at=expires_at)
            
            if custom_shortcode:
                shortened_url.short_code = custom_shortcode
            
            shortened_url.save()
            
            return JsonResponse({
                'short_code': shortened_url.short_code,
                'short_url': request.build_absolute_uri(f'/{shortened_url.short_code}'),
                'expires_at': shortened_url.expires_at.isoformat() if shortened_url.expires_at else None
            })
        except Exception as e:
            logger.error(f"API Error: {str(e)}")
            return JsonResponse({'error': 'Internal server error'}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip