from django.contrib import admin
from panel.models import Ticket


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'message_preview', 'is_closed', 'created_at', 'closed_at')
    list_filter = ('is_closed', 'created_at', 'closed_at')
    search_fields = ('user__tg_id', 'user__name', 'message', 'response')
    readonly_fields = ('created_at', 'updated_at', 'owner_message_id')
    fieldsets = (
        ('ℹ️ Основная информация', {'fields': ('user', 'created_at', 'updated_at', 'owner_message_id')}),
        ('💬 Сообщение', {'fields': ('message',)}),
        ('✅ Ответ', {'fields': ('response', 'is_closed', 'closed_at')}),
    )
    
    def message_preview(self, obj):
        """Краткий предпросмотр сообщения"""
        if len(obj.message) > 50:
            return obj.message[:50] + '...'
        return obj.message
    message_preview.short_description = 'Сообщение'

