import re
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.filters.command import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.type_defs.base_types import MessageDataType, KbDataType
from bot.utils.message_manager import MessageManager
from bot.utils.payment_utils import create_payment, check_payment
from bot.utils.base_utils import logger
from panel.models import User, SubscriptionPlan
from asgiref.sync import sync_to_async


router = Router()


class SubscribeStates(StatesGroup):
    waiting_for_email = State()


def is_valid_email(email: str) -> bool:
    """проверка валидности email"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


@router.callback_query(F.data == 'subscribe')
@router.message(Command(commands=['plans']))
async def subscribe_handler(event: CallbackQuery | Message, mn: MessageManager, state: FSMContext):
    """обработчик кнопки подписки и команды /plans"""
    await state.clear()
    msg_send_type = {Message: mn.send_message, CallbackQuery: mn.edit_message}
    await msg_send_type[type(event)](
        MessageDataType(
            mn.subscribe_texts.get_subscribe_info_text(),
            await mn.subscribe_menu_kb.get_subscribe_plans_kb(mn.language_code)
        )
    )


@router.message(Command(commands=['status']))
async def subscription_status_handler(event: Message, mn: MessageManager, state: FSMContext, user: User):
    """обработчик команды /status - показывает статус подписки"""
    await state.clear()
    from django.utils import timezone
    
    is_subscribed = False
    if user.is_subscribed and user.subscription_end_date:
        is_subscribed = user.subscription_end_date > timezone.now()
    
    if is_subscribed:
        text = mn.subscribe_texts.get_subscription_active_text(user.subscription_end_date)
    else:
        text = mn.subscribe_texts.get_no_subscription_text()
    
    await mn.send_message(
        MessageDataType(
            text,
            KbDataType(back_to_main_menu=True)
        )
    )


@router.callback_query(F.data.startswith('subscribe_') and F.data.endswith('_months'))
async def choose_subscription_plan(event: CallbackQuery, mn: MessageManager, state: FSMContext, user: User):
    """обработчик выбора подписки"""
    # Извлекаем количество месяцев из callback: subscribe_3_months -> 3
    try:
        months = int(event.data.split('_')[-2])
    except (ValueError, IndexError):
        logger.error(f"Invalid subscription callback: {event.data}")
        return
    
    # Проверяем что план существует и активен
    try:
        plan = await SubscriptionPlan.objects.aget(months=months, is_active=True)
    except SubscriptionPlan.DoesNotExist:
        logger.error(f"Subscription plan not found: months={months}")
        await mn.edit_message(
            MessageDataType(
                mn.subscribe_texts.get_payment_failed_text(),
                KbDataType(back_to_main_menu=True)
            )
        )
        return
    
    await state.update_data(months=months)
    await state.set_state(SubscribeStates.waiting_for_email)
    
    if user.email:
        await mn.edit_message(
            MessageDataType(
                mn.subscribe_texts.get_enter_email_with_saved_text(user.email),
                mn.subscribe_menu_kb.get_email_kb(mn.language_code, has_saved_email=True)
            )
        )
    else:
        await mn.edit_message(
            MessageDataType(
                mn.subscribe_texts.get_enter_email_text(),
                mn.subscribe_menu_kb.get_email_kb(mn.language_code, has_saved_email=False)
            )
        )


@router.callback_query(F.data == 'use_saved_email')
async def use_saved_email_handler(event: CallbackQuery, mn: MessageManager, state: FSMContext, user: User):
    """использовать сохраненный email"""
    if not user.email:
        return
    
    await process_payment_with_email(user.email, event, mn, state, user)


@router.callback_query(F.data == 'change_email')
async def change_email_handler(event: CallbackQuery, mn: MessageManager, state: FSMContext):
    """изменить email"""
    await mn.edit_message(
        MessageDataType(
            mn.subscribe_texts.get_enter_email_text(),
            mn.subscribe_menu_kb.get_email_kb(mn.language_code, has_saved_email=False)
        )
    )


@router.message(SubscribeStates.waiting_for_email)
async def process_email(event: Message, mn: MessageManager, state: FSMContext, user: User):
    """обработка введенного email"""
    email = event.text.strip()
    
    if not is_valid_email(email):
        await mn.send_message(
            MessageDataType(
                mn.subscribe_texts.get_invalid_email_text(),
                KbDataType(back_to_main_menu=True)
            )
        )
        return
    
    @sync_to_async
    def save_email():
        user.email = email
        user.save(update_fields=['email'])
    
    await save_email()
    
    await process_payment_with_email(email, event, mn, state, user)


async def process_payment_with_email(email: str, event: Message | CallbackQuery, mn: MessageManager, state: FSMContext, user: User):
    """создание платежа с указанным email"""
    state_data = await state.get_data()
    months = state_data.get('months')
    
    if not months:
        logger.error(f"Invalid months in state: {months}")
        await state.clear()
        return
    
    try:
        plan = await SubscriptionPlan.objects.aget(months=months, is_active=True)
    except SubscriptionPlan.DoesNotExist:
        logger.error(f"Subscription plan not found: months={months}")
        await state.clear()
        msg_send_type = {Message: mn.send_message, CallbackQuery: mn.edit_message}
        await msg_send_type[type(event)](
            MessageDataType(
                mn.subscribe_texts.get_payment_failed_text(),
                KbDataType(back_to_main_menu=True)
            )
        )
        return
    
    confirmation_url, payment_id = await create_payment(
        chat_id=user.tg_id,
        months=months,
        email=email,
        language_code=mn.language_code
    )
    
    if not confirmation_url or not payment_id:
        msg_send_type = {Message: mn.send_message, CallbackQuery: mn.edit_message}
        await msg_send_type[type(event)](
            MessageDataType(
                mn.subscribe_texts.get_payment_failed_text(),
                KbDataType(back_to_main_menu=True)
            )
        )
        await state.clear()
        return
    
    await state.update_data(payment_id=payment_id)
    
    msg_send_type = {Message: mn.send_message, CallbackQuery: mn.edit_message}
    await msg_send_type[type(event)](
        MessageDataType(
            mn.subscribe_texts.get_payment_created_text(),
            mn.subscribe_menu_kb.get_payment_kb(confirmation_url, payment_id, mn.language_code)
        )
    )


@router.callback_query(F.data.startswith('check_payment_'))
async def check_payment_handler(event: CallbackQuery, mn: MessageManager, state: FSMContext):
    """проверка статуса платежа"""
    payment_id = event.data.replace('check_payment_', '')
    
    await event.answer(mn.subscribe_texts.get_checking_payment_text(), show_alert=False)
    
    status_code, chat_id = await check_payment(payment_id)
    
    if status_code == 1:  # Успешно
        await mn.edit_message(
            MessageDataType(
                mn.subscribe_texts.get_payment_success_text(),
                KbDataType(back_to_main_menu=True)
            )
        )
        await state.clear()
    elif status_code == 2:  # В обработке
        await event.answer(mn.subscribe_texts.get_payment_pending_text(), show_alert=True)
    elif status_code == 3:  # Отменен
        await mn.edit_message(
            MessageDataType(
                mn.subscribe_texts.get_payment_canceled_text(),
                KbDataType(back_to_main_menu=True)
            )
        )
        await state.clear()
    elif status_code == 4:  # Ожидает зачисления
        await event.answer(mn.subscribe_texts.get_payment_pending_text(), show_alert=True)
    else:  # Ошибка
        await mn.edit_message(
            MessageDataType(
                mn.subscribe_texts.get_payment_failed_text(),
                KbDataType(back_to_main_menu=True)
            )
        )
        await state.clear()

