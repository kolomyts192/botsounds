from django.utils import timezone
from panel.models import User
from asgiref.sync import sync_to_async
from bot.utils.base_utils import logger


async def check_trial_access(user: User, trial_type: str) -> tuple[bool, bool]:
    """
    проверяет доступ к пробному периоду
    
    param user: Пользователь
    param trial_type: Тип пробного запроса ('drum_pattern', 'hotkey', 'ai_chat')
    return: (has_access, is_subscribed) - есть ли доступ и есть ли подписка
    """
    is_subscribed = False
    if user.is_subscribed and user.subscription_end_date:
        is_subscribed = user.subscription_end_date > timezone.now()
    
    if is_subscribed:
        return True, True
    
    trial_field_map = {
        'drum_pattern': 'trial_drum_patterns_used',
        'hotkey': 'trial_hotkey_used',
        'ai_chat': 'trial_ai_chat_used'
    }
    
    if trial_type not in trial_field_map:
        logger.error(f"Unknown trial type: {trial_type}")
        return False, False
    
    trial_field = trial_field_map[trial_type]
    
    if getattr(user, trial_field, False):
        return False, False
    
    return True, False


@sync_to_async
def mark_trial_used(user: User, trial_type: str) -> None:
    """
    отмечает пробный запрос как использованный
    
    param user: Пользователь
    param trial_type: Тип пробного запроса ('drum_pattern', 'hotkey', 'ai_chat')
    """
    trial_field_map = {
        'drum_pattern': 'trial_drum_patterns_used',
        'hotkey': 'trial_hotkey_used',
        'ai_chat': 'trial_ai_chat_used'
    }
    
    if trial_type not in trial_field_map:
        logger.error(f"Unknown trial type: {trial_type}")
        return
    
    trial_field = trial_field_map[trial_type]
    setattr(user, trial_field, True)
    
    if (user.trial_drum_patterns_used and 
        user.trial_hotkey_used and 
        user.trial_ai_chat_used):
        user.trial_used = True
    
    user.save(update_fields=[trial_field, 'trial_used'])
    logger.info(f"Trial {trial_type} marked as used for user {user.tg_id}")


async def check_all_trials_used(user: User) -> bool:
    """
    проверяет использованы ли все пробные запросы
    
    param user: Пользователь
    return: True если все пробные запросы использованы
    """
    return user.trial_used or (
        user.trial_drum_patterns_used and 
        user.trial_hotkey_used and 
        user.trial_ai_chat_used
    )

