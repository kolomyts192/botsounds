from django.db.models import Model, CharField


class Settings(Model):
    """Модель для хранения настроек бота"""
    key = CharField(
        max_length=100,
        unique=True,
        help_text="Ключ настройки"
    )
    value = CharField(
        max_length=1000,
        blank=True,
        null=True,
        help_text="Значение настройки"
    )
    
    class Meta:
        db_table = 'settings'
        verbose_name = 'Настройка'
        verbose_name_plural = 'Настройки'
    
    def __str__(self) -> str:
        return f'{self.key} = {self.value or "(пусто)"}'

