from django.contrib import admin
from panel.models import SubscriptionPlan


class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = ('months', 'days', 'price', 'is_active', 'order')
    list_filter = ('is_active',)
    search_fields = ('description_ru', 'description_en')
    list_editable = ('is_active', 'order', 'price')
    list_per_page = 30
    fieldsets = (
        ('📋 Основная информация', {
            'fields': ('months', 'days', 'price', 'order', 'is_active')
        }),
        ('📝 Описания', {
            'fields': ('description_ru', 'description_en')
        }),
        ('🔘 Текст кнопки', {
            'fields': ('button_text_ru', 'button_text_en'),
            'description': 'Если не указан, будет использован автоматический формат: "3м. — 1799₽"'
        }),
    )
    ordering = ['order', 'months']

