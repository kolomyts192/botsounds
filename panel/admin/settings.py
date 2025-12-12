from django.contrib import admin
from panel.models import Settings


@admin.register(Settings)
class SettingsAdmin(admin.ModelAdmin):
    list_display = ('key', 'value',)
    list_filter = ()
    search_fields = ('key',)
    list_editable = ('value',)
    list_per_page = 30
    fieldsets = (
        ('⚙️ Настройка', {
            'fields': ('key', 'value'),
            'description': 'Настройки бота. Ключи: TOKEN_TG_BOT, YOOKASSA_ACCOUNT_ID, YOOKASSA_SECRET_KEY, DEEPSEEK_API_KEY'
        }),
    )

