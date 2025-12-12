from bot.utils.base_utils import get_text


class HelpTexts:
    _language_code: str
    
    def __init__(self, language_code: str):
        self._language_code = language_code
    
    def get_faq_text(self) -> str:
        return get_text('help', 'faq', self._language_code)
    
    def get_help_text(self) -> str:
        return get_text('help', 'help', self._language_code)
    
    def get_empty_message_text(self) -> str:
        return get_text('help', 'empty_message', self._language_code)
    
    def get_ticket_created_text(self) -> str:
        return get_text('help', 'ticket_created', self._language_code)
    
    def get_ticket_closed_text(self, ticket_id: int) -> str:
        text = get_text('help', 'ticket_closed', self._language_code)
        return text.format(ticket_id=ticket_id)