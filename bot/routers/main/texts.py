from bot.utils.base_utils import get_text


class MainMenuTexts:
    _language_code: str
    
    def __init__(self, language_code: str):
        self._language_code = language_code
        
    
    def get_start_menu_text(self, is_subscribed: bool = False, remaining_days: int = 0) -> str:
        if self._language_code == 'ru':
            status_text = f"✅ активна" if is_subscribed else "❌ неактивна"
        else:
            status_text = f"✅ active" if is_subscribed else "❌ inactive"
        
        return get_text('start_menu', 'start_menu', self._language_code, {
            'subscription_status': status_text,
            'remaining_days': remaining_days
        })
    
    def get_choose_language_text(self) -> str:
        return get_text('start_menu', 'choose_language', self._language_code)