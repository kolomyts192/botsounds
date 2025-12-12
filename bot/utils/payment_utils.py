import uuid
from datetime import timedelta
from typing import Tuple, Optional

import yookassa
from yookassa import Payment, Configuration
from django.utils import timezone

from bot.config import Config
from bot.utils.base_utils import logger
from panel.models import User, SubscriptionPlan
from asgiref.sync import sync_to_async


if Config.yookassa.ACCOUNT_ID and Config.yookassa.SECRET_KEY:
    Configuration.account_id = Config.yookassa.ACCOUNT_ID
    Configuration.secret_key = Config.yookassa.SECRET_KEY


async def create_payment(chat_id: int, months: int, email: str, language_code: str = "ru") -> Tuple[Optional[str], Optional[str]]:
    """
    создает платеж в ЮКассе
    param chat_id: ID пользователя в Telegram
    param months: Количество месяцев подписки
    param email: Email пользователя для чека
    param language_code: Язык для описания
    return: (confirmation_url, payment_id) или (None, None) при ошибке
    """
    try:
        plan = await SubscriptionPlan.objects.aget(months=months, is_active=True)
    except SubscriptionPlan.DoesNotExist:
        logger.error(f"Subscription plan not found: months={months}")
        return None, None
    
    idempotency_key = str(uuid.uuid4())
    
    if language_code == "en":
        description = plan.description_en
    else:
        description = plan.description_ru
    
    try:
        price_str = f"{float(plan.price):.2f}"
        
        response = Payment.create({
            "amount": {
                "value": price_str,
                "currency": "RUB"
            },
            "capture": True,
            "confirmation": {
                "type": "redirect",
                "return_url": f"https://t.me/{Config.tg_bot.TOKEN.split(':')[0]}"  # url для возврата после оплаты
            },
            "metadata": {
                "chat_id": str(chat_id),
                "months": str(months),
                "days": str(plan.days)
            },
            "description": description,
            "receipt": {
                "customer": {
                    "email": email
                },
                "items": [
                    {
                        "description": description,
                        "quantity": "1.00",
                        "amount": {
                            "value": price_str,
                            "currency": "RUB"
                        },
                        "vat_code": "1",
                        "payment_mode": "full_prepayment",
                        "payment_subject": "service"
                    }
                ]
            }
        }, idempotency_key=idempotency_key)
        
        confirmation_url = response['confirmation']['confirmation_url']
        payment_id = response['id']
        
        logger.info(f"Payment created: payment_id={payment_id}, chat_id={chat_id}, months={months}")
        return confirmation_url, payment_id
        
    except Exception as e:
        logger.error(f"Error in create_payment: {e}")
        return None, None


async def check_payment(payment_id: str) -> Tuple[int, Optional[int]]:
    """
    проверяет статус платежа
    param payment_id: ID платежа в ЮКассе
    return: (status_code, chat_id)
        status_code: 1 - успешно, 2 - в обработке, 3 - отменен, 4 - ожидает зачисления, 0 - ошибка
    """
    try:
        payment = Payment.find_one(payment_id)
        chat_id = int(payment.metadata.get('chat_id', 0))
        
        if payment.status == 'succeeded':
            await update_subscription(chat_id, payment.metadata)
            return 1, chat_id
        elif payment.status == 'pending':
            return 2, chat_id
        elif payment.status == 'canceled':
            return 3, chat_id
        elif payment.status == 'waiting_for_capture':
            return 4, chat_id
        else:
            logger.warning(f"Unknown payment status: {payment.status}")
            return 0, chat_id
            
    except Exception as e:
        logger.error(f"Error in check_payment: {e}")
        return 0, None


@sync_to_async
def update_subscription(chat_id: int, metadata: dict) -> None:
    """
    обновляет подписку пользователя в БД
    
    param chat_id: ID пользователя в Telegram
    param metadata: Метаданные платежа (содержит days)
    """
    try:
        user = User.objects.filter(tg_id=chat_id).first()
        if not user:
            logger.error(f"User not found: chat_id={chat_id}")
            return
        
        days = int(metadata.get('days', 0))
        now = timezone.now()
        
        if user.is_subscribed and user.subscription_end_date:
            if user.subscription_end_date > now:
                # Продление активной подписки
                user.subscription_end_date = user.subscription_end_date + timedelta(days=days)
            else:
                # Подписка истекла, начинаем новую
                user.subscription_end_date = now + timedelta(days=days)
        else:
            # Новая подписка
            user.subscription_end_date = now + timedelta(days=days)
        
        # Вычисляем оставшиеся дни
        user.subscription_days = user.get_remaining_days()
        user.is_subscribed = True
        user.trial_used = False
        user.trial_drum_patterns_used = False
        user.trial_hotkey_used = False
        user.trial_ai_chat_used = False
        user.save(update_fields=[
            'is_subscribed', 
            'subscription_days', 
            'subscription_end_date',
            'trial_used',
            'trial_drum_patterns_used',
            'trial_hotkey_used',
            'trial_ai_chat_used'
        ])
        
        logger.info(f"Subscription updated: chat_id={chat_id}, days={days}, end_date={user.subscription_end_date}, remaining_days={user.subscription_days}")
        
    except Exception as e:
        logger.error(f"Error in update_subscription: {e}")

