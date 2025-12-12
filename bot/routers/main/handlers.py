from aiogram import Router, F
from aiogram.filters.command import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from bot.type_defs.base_types import MessageDataType, KbDataType
from bot.utils.message_manager import MessageManager
from bot.utils.base_utils import get_text

from panel.models import User

from asgiref.sync import sync_to_async


router = Router()


@router.callback_query(F.data == 'back_to_main_menu')
@router.message(CommandStart())
async def start(event: Message | CallbackQuery, mn: MessageManager, state: FSMContext, user: User):
    await state.clear()
    from django.utils import timezone
    
    # Проверяем статус подписки
    is_subscribed = False
    remaining_days = 0
    if user.is_subscribed and user.subscription_end_date:
        is_subscribed = user.subscription_end_date > timezone.now()
        if is_subscribed:
            remaining_days = user.get_remaining_days()
    
    msg_send_type = {Message: mn.send_message, CallbackQuery: mn.edit_message}
    await msg_send_type[type(event)](
        MessageDataType(
            mn.main_menu_texts.get_start_menu_text(is_subscribed, remaining_days),
            mn.main_menu_kb.get_main_menu_kb()
        )
    )


@router.callback_query(F.data == 'choose_language')
@router.message(Command(commands=['choose_language']))
async def choose_language(event: Message | CallbackQuery, mn: MessageManager):
    msg_send_type = {Message: mn.send_message, CallbackQuery: mn.edit_message}
    await msg_send_type[type(event)](
        MessageDataType(
            mn.main_menu_texts.get_choose_language_text(),
            mn.main_menu_kb.get_choose_language_kb()
        )
    )


@router.callback_query(F.data.startswith('choose_language_'))
async def choose_language_query(event: CallbackQuery, state: FSMContext, user: User, mn: MessageManager):
    user.language_code = event.data.split('_')[-1]
    await sync_to_async(user.save)(update_fields=['language_code'])
    mn = MessageManager(
        event, 
        state, 
        user.language_code
    )
    return await start(event, mn, state, user)


