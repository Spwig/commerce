"""
URL configuration for address autocomplete
"""

from django.urls import path
from django.views.decorators.cache import never_cache

from .views import (
    AutocompleteView,
    EnhanceAddressView,
    NormalizeView,
    ReverseGeocodeView,
    ServiceHealthView,
    ValidateView,
)

app_name = "address_autocomplete"

# Answers depend on the visitor (country, location), and an error must not stay in a CDN's cache
urlpatterns = [
    # Main autocomplete endpoint
    path("autocomplete/", never_cache(AutocompleteView.as_view()), name="autocomplete"),
    # Address normalization
    path("normalize/", never_cache(NormalizeView.as_view()), name="normalize"),
    # Address validation
    path("validate/", never_cache(ValidateView.as_view()), name="validate"),
    # Address enhancement (requires login)
    path("enhance/", never_cache(EnhanceAddressView.as_view()), name="enhance"),
    # Reverse geocoding
    path("reverse/", never_cache(ReverseGeocodeView.as_view()), name="reverse"),
    # Service health check
    path("health/", never_cache(ServiceHealthView.as_view()), name="health"),
]
