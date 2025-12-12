from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import admin_views

app_name = 'panel'

urlpatterns = [
    path('admin/broadcast/', admin_views.broadcast_view, name='broadcast'),
    path('admin/edit_texts/', admin_views.edit_texts_view, name='edit_texts')
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)