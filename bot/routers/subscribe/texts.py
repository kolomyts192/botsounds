from bot.utils.base_utils import get_text
from django.utils import timezone


class SubscribeTexts:
    _language_code: str
    
    def __init__(self, language_code: str):
        self._language_code = language_code
    
    def get_subscribe_info_text(self) -> str:
        return get_text('subscribe', 'subscribe_info', self._language_code)
    
    def get_enter_email_text(self) -> str:
        return get_text('subscribe', 'enter_email', self._language_code)
    
    def get_enter_email_with_saved_text(self, email: str) -> str:
        return get_text('subscribe', 'enter_email_with_saved', self._language_code, {"email": email})
    
    def get_invalid_email_text(self) -> str:
        return get_text('subscribe', 'invalid_email', self._language_code)
    
    def get_payment_created_text(self) -> str:
        return get_text('subscribe', 'payment_created', self._language_code)
    
    def get_checking_payment_text(self) -> str:
        return get_text('subscribe', 'checking_payment', self._language_code)
    
    def get_payment_success_text(self) -> str:
        return get_text('subscribe', 'payment_success', self._language_code)
    
    def get_payment_pending_text(self) -> str:
        return get_text('subscribe', 'payment_pending', self._language_code)
    
    def get_payment_canceled_text(self) -> str:
        return get_text('subscribe', 'payment_canceled', self._language_code)
    
    def get_payment_failed_text(self) -> str:
        return get_text('subscribe', 'payment_failed', self._language_code)
    
    def get_subscription_active_text(self, end_date) -> str:
        if end_date:
            date_str = end_date.strftime("%d.%m.%Y %H:%M")
        else:
            date_str = "N/A"
        return get_text('subscribe', 'subscription_active', self._language_code, {"end_date": date_str})
    
    def get_no_subscription_text(self) -> str:
        return get_text('subscribe', 'no_subscription', self._language_code)
    
    def get_trial_expired_text(self) -> str:
        return get_text('subscribe', 'trial_expired', self._language_code)
    
    def get_trial_available_text(self) -> str:
        return get_text('subscribe', 'trial_available', self._language_code)

