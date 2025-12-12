from django.db.models import (
    Model,
    TextField,
    DateTimeField,
    ForeignKey,
    BooleanField,
    BigIntegerField,
    CASCADE
)
from django.utils import timezone
from panel.models.users import User


class Ticket(Model):
    user = ForeignKey(
        User,
        on_delete=CASCADE,
        related_name='tickets',
        db_index=True
    )
    message = TextField(
        help_text="Сообщение пользователя"
    )
    response = TextField(
        null=True,
        blank=True,
        help_text="Ответ владельца"
    )
    owner_message_id = BigIntegerField(
        null=True,
        blank=True,
        db_index=True,
        help_text="ID сообщения, отправленного владельцу"
    )
    is_closed = BooleanField(
        default=False,
        db_index=True,
        help_text="Закрыт ли тикет"
    )
    created_at = DateTimeField(
        auto_now_add=True,
        db_index=True
    )
    updated_at = DateTimeField(
        auto_now=True
    )
    closed_at = DateTimeField(
        null=True,
        blank=True,
        help_text="Дата закрытия тикета"
    )

    def __str__(self) -> str:
        return f'Ticket #{self.id} from {self.user.tg_id}'

    class Meta:
        db_table = 'tickets'
        ordering = ['-created_at']

