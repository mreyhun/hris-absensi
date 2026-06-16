from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', RedirectView.as_view(pattern_name='login'), name='home'),
    path('', include('accounts.urls')),
    path('', include('core.urls')),
    path('', include('employees.urls')),
    path('', include('attendance.urls')),
    path('', include('leaves.urls')),
]
