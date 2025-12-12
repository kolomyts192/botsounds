from django.contrib import admin
from django import forms
from django.http import HttpResponse

import csv

from panel.models import User

from bot.utils.base_utils import get_languages

class UserAdminForm(forms.ModelForm):
    language_code = forms.ChoiceField(
        choices=[],
        required=False,
        widget=forms.Select(attrs={'class': 'vTextField'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        languages = get_languages()
        self.fields['language_code'].choices = [
            (lang, lang.upper()) for lang in languages
        ]

    class Meta:
        model = User
        fields = '__all__'

class UserAdmin(admin.ModelAdmin):
    list_display = ('id', 'tg_id', 'name', 'role', 'language_code', 'date_joined', 'is_subscribed', 'subscription_days', 'subscription_end_date', 'email', 'trial_ai_chat_used', 'trial_drum_patterns_used', 'trial_hotkey_used', 'trial_used')
    list_filter = ('role', 'language_code', 'date_joined', 'is_subscribed', 'trial_used')
    search_fields = ('tg_id', 'name', 'email')
    list_editable = ('role', 'language_code', 'is_subscribed')
    list_per_page = 30
    fieldsets = (
        ('ℹ️ Основная информация', {'fields': ('tg_id', 'name', 'email')}),
        ('⚙️ Настройки', {'fields': ('role', 'language_code')}),
        ('💳 Подписка', {'fields': ('is_subscribed', 'subscription_days', 'subscription_end_date')}),
        ('🎁 Пробный период', {'fields': ('trial_used', 'trial_ai_chat_used', 'trial_drum_patterns_used', 'trial_hotkey_used')}),
    )
    readonly_fields = ('date_joined', 'subscription_days')
    
    def save_model(self, request, obj, form, change):
        """Автоматически обновляет subscription_days и is_subscribed при сохранении"""
        obj.update_subscription_status()
        super().save_model(request, obj, form, change)
    actions = ['export_as_csv', 'send_msg_users', 'add_subscription_30_days', 'add_subscription_90_days', 'add_subscription_365_days', 'remove_subscription']

    def export_as_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="users.csv"'
        writer = csv.writer(response)
        writer.writerow([
            'ID', 'Telegram ID', 'Имя', 'Роль', 'Язык', 'Дата регистрации',
            'Подписка активна', 'Дней подписки', 'Дата окончания подписки',
            'Email', 'ИИ чат использован', 'Драм паттерн использован',
            'Горячая клавиша использован', 'Пробный период использован'
        ])
        for user in queryset:
            writer.writerow([
                user.id,
                user.tg_id,
                user.name or '',
                user.get_role_display(),
                user.language_code or '',
                user.date_joined.strftime('%Y-%m-%d %H:%M:%S') if user.date_joined else '',
                'Да' if user.is_subscribed else 'Нет',
                user.subscription_days,
                user.subscription_end_date.strftime('%Y-%m-%d %H:%M:%S') if user.subscription_end_date else '',
                user.email or '',
                'Да' if user.trial_ai_chat_used else 'Нет',
                'Да' if user.trial_drum_patterns_used else 'Нет',
                'Да' if user.trial_hotkey_used else 'Нет',
                'Да' if user.trial_used else 'Нет'
            ])
        return response

    export_as_csv.short_description = "Выгрузить таблицу в CSV"

    def send_msg_users(self, request, queryset):
        user_ids = queryset.values_list('tg_id', flat=True)
        from django.urls import reverse
        from django.http import HttpResponseRedirect
        url = reverse('panel:broadcast') + '?' + '&'.join([f'user_id={uid}' for uid in user_ids])
        return HttpResponseRedirect(url)

    send_msg_users.short_description = "Запустить рассылку"
    
    def add_subscription_30_days(self, request, queryset):
        """Добавляет 30 дней подписки"""
        from django.utils import timezone
        from datetime import timedelta
        
        updated = 0
        for user in queryset:
            now = timezone.now()
            if user.subscription_end_date and user.subscription_end_date > now:
                # Если подписка активна, продлеваем от текущей даты окончания
                user.subscription_end_date = user.subscription_end_date + timedelta(days=30)
            else:
                # Если подписка не активна, начинаем с текущей даты
                user.subscription_end_date = now + timedelta(days=30)
            user.update_subscription_status()
            user.save()
            updated += 1
        
        self.message_user(request, f"Добавлено 30 дней подписки для {updated} пользователей.")
    add_subscription_30_days.short_description = "Добавить 30 дней подписки"
    
    def add_subscription_90_days(self, request, queryset):
        """Добавляет 90 дней подписки"""
        from django.utils import timezone
        from datetime import timedelta
        
        updated = 0
        for user in queryset:
            now = timezone.now()
            if user.subscription_end_date and user.subscription_end_date > now:
                user.subscription_end_date = user.subscription_end_date + timedelta(days=90)
            else:
                user.subscription_end_date = now + timedelta(days=90)
            user.update_subscription_status()
            user.save()
            updated += 1
        
        self.message_user(request, f"Добавлено 90 дней подписки для {updated} пользователей.")
    add_subscription_90_days.short_description = "Добавить 90 дней подписки"
    
    def add_subscription_365_days(self, request, queryset):
        """Добавляет 365 дней подписки"""
        from django.utils import timezone
        from datetime import timedelta
        
        updated = 0
        for user in queryset:
            now = timezone.now()
            if user.subscription_end_date and user.subscription_end_date > now:
                user.subscription_end_date = user.subscription_end_date + timedelta(days=365)
            else:
                user.subscription_end_date = now + timedelta(days=365)
            user.update_subscription_status()
            user.save()
            updated += 1
        
        self.message_user(request, f"Добавлено 365 дней подписки для {updated} пользователей.")
    add_subscription_365_days.short_description = "Добавить 365 дней подписки"
    
    def remove_subscription(self, request, queryset):
        """Удаляет подписку"""
        updated = 0
        for user in queryset:
            user.subscription_end_date = None
            user.update_subscription_status()
            user.save()
            updated += 1
        
        self.message_user(request, f"Подписка удалена для {updated} пользователей.")
    remove_subscription.short_description = "Удалить подписку"
    
    change_list_template = 'admin/panel/user/changelist.html'