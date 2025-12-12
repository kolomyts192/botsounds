from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.filters.command import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.type_defs.base_types import MessageDataType, KbDataType
from bot.utils.message_manager import MessageManager
from bot.utils.base_utils import logger

from panel.models import User, Ticket
from panel.enums import UserRoleEnum
from asgiref.sync import sync_to_async


router = Router()


class HelpStates(StatesGroup):
    waiting_for_message = State()


@router.callback_query(F.data == 'help')
@router.message(Command(commands=['help']))
async def help(event: Message | CallbackQuery, mn: MessageManager, state: FSMContext):
    """Показываем FAQ"""
    msg_send_type = {Message: mn.send_message, CallbackQuery: mn.edit_message}
    await msg_send_type[type(event)](
        MessageDataType(
            mn.help_texts.get_faq_text(),
            mn.help_menu_kb.get_faq_kb()
        )
    )


@router.callback_query(F.data == 'create_ticket')
async def start_create_ticket(event: CallbackQuery, mn: MessageManager, state: FSMContext):
    """Начинаем создание тикета"""
    await state.set_state(HelpStates.waiting_for_message)
    await mn.edit_message(
        MessageDataType(
            mn.help_texts.get_help_text(),
            KbDataType(back_to_main_menu=True)
        )
    )


@router.message(HelpStates.waiting_for_message)
async def process_help_message(event: Message, mn: MessageManager, state: FSMContext, user: User):
    """Обработка сообщения от пользователя для создания тикета"""
    message_text = event.text or event.caption or ""
    
    if not message_text.strip():
        await mn.send_message(
            MessageDataType(
                mn.help_texts.get_empty_message_text(),
                KbDataType(back_to_main_menu=True)
            )
        )
        return
    
    # Создаем тикет
    ticket = await create_ticket(user, message_text)
    
    # Отправляем подтверждение пользователю
    await mn.send_message(
        MessageDataType(
            mn.help_texts.get_ticket_created_text(),
            KbDataType(back_to_main_menu=True)
        )
    )
    
    # Отправляем тикет владельцу
    await send_ticket_to_owner(ticket)
    
    await state.clear()


@router.message(F.text & F.reply_to_message)
async def handle_owner_response(event: Message, mn: MessageManager, user: User, state: FSMContext):
    """Обработка ответа владельца на тикет"""
    # Проверяем, что пользователь - владелец
    if user.role != UserRoleEnum.OWNER:
        return
    
    # Проверяем, что не находимся в другом состоянии
    current_state = await state.get_state()
    if current_state:
        return
    
    # Ищем тикет по message_id или по тексту сообщения
    reply_message_id = event.reply_to_message.message_id
    reply_text = event.reply_to_message.text or ""
    ticket_data = await find_ticket_from_reply(reply_message_id, reply_text)
    
    if ticket_data and not ticket_data['is_closed']:
        response_text = event.text or event.caption or ""
        if not response_text.strip():
            return
        
        ticket_id = ticket_data['ticket_id']
        user_tg_id = ticket_data['user_tg_id']
        
        # Сохраняем ответ и закрываем тикет
        await close_ticket_with_response_by_id(ticket_id, response_text)
        
        # Отправляем ответ пользователю
        await send_response_to_user(ticket_id, user_tg_id, response_text)
        
        # Подтверждение владельцу
        await mn.send_message(
            MessageDataType(
                mn.help_texts.get_ticket_closed_text(ticket_id),
                KbDataType()
            )
        )


@sync_to_async
def create_ticket(user: User, message: str) -> Ticket:
    """Создает тикет в БД"""
    return Ticket.objects.create(
        user=user,
        message=message
    )


@sync_to_async
def find_ticket_from_reply(message_id: int, message_text: str) -> dict | None:
    """Находит тикет по message_id или по тексту сообщения, возвращает данные тикета"""
    # Сначала ищем по message_id (более надежно)
    ticket = Ticket.objects.select_related('user').filter(owner_message_id=message_id, is_closed=False).first()
    if ticket:
        return {
            'ticket_id': ticket.id,
            'user_tg_id': ticket.user.tg_id,
            'is_closed': ticket.is_closed
        }
    
    # Если не нашли, ищем по тексту (формат: "Тикет #123")
    try:
        if "Тикет #" in message_text or "Ticket #" in message_text:
            ticket_id = int(message_text.split("#")[1].split()[0])
            ticket = Ticket.objects.select_related('user').filter(id=ticket_id, is_closed=False).first()
            if ticket:
                return {
                    'ticket_id': ticket.id,
                    'user_tg_id': ticket.user.tg_id,
                    'is_closed': ticket.is_closed
                }
    except (ValueError, IndexError):
        pass
    return None


@sync_to_async
def close_ticket_with_response_by_id(ticket_id: int, response: str) -> None:
    """Закрывает тикет с ответом по ID"""
    from django.utils import timezone
    ticket = Ticket.objects.get(id=ticket_id)
    ticket.response = response
    ticket.is_closed = True
    ticket.closed_at = timezone.now()
    ticket.save(update_fields=['response', 'is_closed', 'closed_at'])


async def send_ticket_to_owner(ticket: Ticket) -> None:
    """Отправляет тикет владельцу"""
    from bot.config import bot
    from panel.models import User
    from asgiref.sync import sync_to_async
    
    # Находим владельца
    owner = await User.objects.filter(role=UserRoleEnum.OWNER).afirst()
    if not owner:
        logger.error("Owner not found")
        return
    
    # Формируем сообщение
    message = f"📩 Тикет #{ticket.id}\n\n"
    message += f"👤 Пользователь: {ticket.user.name or f'ID_{ticket.user.tg_id}'}\n"
    message += f"🆔 Telegram ID: {ticket.user.tg_id}\n"
    message += f"📅 Дата: {ticket.created_at.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    message += f"💬 Сообщение:\n{ticket.message}\n\n"
    message += "💡 Ответьте на это сообщение, чтобы закрыть тикет и отправить ответ пользователю."
    
    try:
        sent_message = await bot.send_message(
            chat_id=owner.tg_id,
            text=message
        )
        # Сохраняем message_id для последующего поиска
        await save_ticket_message_id(ticket, sent_message.message_id)
        logger.info(f"Ticket #{ticket.id} sent to owner")
    except Exception as e:
        logger.error(f"Error sending ticket to owner: {e}")


@sync_to_async
def save_ticket_message_id(ticket: Ticket, message_id: int) -> None:
    """Сохраняет message_id отправленного сообщения"""
    ticket.owner_message_id = message_id
    ticket.save(update_fields=['owner_message_id'])


async def send_response_to_user(ticket_id: int, user_tg_id: int, response: str) -> None:
    """Отправляет ответ пользователю"""
    from bot.config import bot
    
    message = f"✅ Ваш тикет #{ticket_id} закрыт\n\n"
    message += f"💬 Ответ:\n{response}"
    
    try:
        await bot.send_message(
            chat_id=user_tg_id,
            text=message
        )
        logger.info(f"Response sent to user {user_tg_id} for ticket #{ticket_id}")
    except Exception as e:
        logger.error(f"Error sending response to user: {e}")
