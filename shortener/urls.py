from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('stats/', views.stats, name='stats'),
    path('<str:short_code>/', views.redirect_to_original, name='redirect_to_original'),
    path('stats/<str:short_code>/', views.url_detail, name='url_detail'),
    path('api/shorten/', views.api_shorten_url, name='api_shorten_url'),
]