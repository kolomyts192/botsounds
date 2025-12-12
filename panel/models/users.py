from django.db.models import (
    Model,
    CharField,
    DateTimeField,
    BigIntegerField,
    BooleanField,
    IntegerField
)
from django.utils import timezone
from datetime import timedelta
from panel.enums import UserRoleEnum


class User(Model):
    tg_id = BigIntegerField(
        unique=True,
        db_index=True,
    )
    name = CharField(
        max_length=32,
        null=True,
        blank=True,
    )
    role = CharField(
        max_length=15,
        choices=UserRoleEnum,
        default=UserRoleEnum.USER, 
    )
    language_code = CharField(
        max_length=2,
        null=True,
        blank=True,
    )
    email = CharField(
        max_length=255,
        null=True,
        blank=True,
    )
    date_joined = DateTimeField(
        auto_now_add=True,
    )
    is_subscribed = BooleanField(
        default=False,
        db_index=True,
    )
    subscription_days = IntegerField(
        default=0,
        help_text="Оставшиеся дни подписки (обновляется автоматически)"
    )
    subscription_end_date = DateTimeField(
        null=True,
        blank=True,
    )
    trial_used = BooleanField(
        default=False,
        db_index=True,
        help_text="Использован ли пробный период"
    )
    trial_drum_patterns_used = BooleanField(
        default=False,
        help_text="Использован ли пробный запрос драм паттерна"
    )
    trial_hotkey_used = BooleanField(
        default=False,
        help_text="Использован ли пробный запрос горячей клавиши"
    )
    trial_ai_chat_used = BooleanField(
        default=False,
        help_text="Использован ли пробный ИИ чат"
    )

    def get_remaining_days(self) -> int:
        """Вычисляет оставшиеся дни подписки"""
        if not self.subscription_end_date:
            return 0
        now = timezone.now()
        if self.subscription_end_date <= now:
            return 0
        delta = self.subscription_end_date - now
        return max(0, delta.days)

    def update_subscription_status(self) -> bool:
        """
        Обновляет статус подписки на основе subscription_end_date
        Возвращает True если статус изменился
        """
        was_subscribed = self.is_subscribed
        if self.subscription_end_date:
            self.is_subscribed = self.subscription_end_date > timezone.now()
        else:
            self.is_subscribed = False
        
        # Обновляем оставшиеся дни
        self.subscription_days = self.get_remaining_days()
        
        return was_subscribed != self.is_subscribed

    def __str__(self) -> str:
        return f'ID_{self.tg_id}'

    class Meta:
        db_table = 'users'
        ordering = ['-date_joined']