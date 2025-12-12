from django.db.models import (
    Model,
    CharField,
    IntegerField,
    DecimalField,
    BooleanField,
    PositiveIntegerField
)


class SubscriptionPlan(Model):
    """модель для планов подписки"""
    months = PositiveIntegerField(
        unique=True,
        help_text="Количество месяцев подписки"
    )
    days = PositiveIntegerField(
        help_text="Количество дней подписки"
    )
    price = DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Цена в рублях"
    )
    description_ru = CharField(
        max_length=255,
        help_text="Описание на русском"
    )
    description_en = CharField(
        max_length=255,
        help_text="Описание на английском"
    )
    button_text_ru = CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Текст кнопки на русском (если не указан, будет использован формат: '3м. — 1799₽')"
    )
    button_text_en = CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Текст кнопки на английском (если не указан, будет использован формат: '3м. — 1799₽')"
    )
    is_active = BooleanField(
        default=True,
        help_text="Активен ли план"
    )
    order = PositiveIntegerField(
        default=0,
        help_text="Порядок отображения (меньше = выше)"
    )

    class Meta:
        db_table = 'subscription_plans'
        ordering = ['order', 'months']
        verbose_name = 'plan subscription'
        verbose_name_plural = 'plans subscription'

    def __str__(self):
        return f"{self.months} месяцев - {self.price} руб."

