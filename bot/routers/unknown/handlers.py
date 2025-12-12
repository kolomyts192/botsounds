from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from bot.type_defs.base_types import MessageDataType, KbDataType
from bot.utils.message_manager import MessageManager
from bot.utils.base_utils import get_text


router = Router()


@router.message(F.text.startswith('/'))
async def unknown_command_handler(event: Message, mn: MessageManager, state: FSMContext):
    """Обработчик неизвестных команд"""
    # Проверяем, что это не известная команда
    known_commands = ['/start', '/help', '/choose_language', '/plans', '/status']
    command = event.text.split()[0] if event.text else ""
    
    if command in known_commands:
        return  # Известная команда, пропускаем
    
    # Проверяем, что не находимся в активном состоянии
    current_state = await state.get_state()
    if current_state:
        return  # Сообщение должно обрабатываться обработчиком состояния
    
    await state.clear()
    
    message = get_text('utils', 'unknown_command', mn.language_code)
    
    await mn.send_message(
        MessageDataType(
            message,
            KbDataType(back_to_main_menu=True)
        )
    )


@router.message()
async def unknown_message_handler(event: Message, mn: MessageManager, state: FSMContext):
    """Обработчик всех неизвестных сообщений - должен быть последним"""
    # Проверяем, что не находимся в активном состоянии
    current_state = await state.get_state()
    if current_state:
        return  # Сообщение должно обрабатываться обработчиком состояния
    
    await state.clear()
    
    message = get_text('utils', 'unknown_command', mn.language_code)
    
    await mn.send_message(
        MessageDataType(
            message,
            KbDataType(back_to_main_menu=True)
        )
    )

