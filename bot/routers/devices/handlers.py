from aiogram import Router, F
from aiogram.types import CallbackQuery, Message, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.type_defs.base_types import MessageDataType, KbDataType, MediaContentForMsgDataType
from bot.utils.message_manager import MessageManager
from bot.utils.base_utils import get_data_pagination, update_state_arg, logger, build_keyboard
from bot.utils.gemini_utils import ask_deepseek, build_device_context, extract_text_from_pdf
from bot.utils.trial_utils import check_trial_access, mark_trial_used, check_all_trials_used
from bot.config import bot

from panel.models import Device, ModelDevice, HotKey


router = Router()


class AIStates(StatesGroup):
    waiting_for_question = State()


class HotKeysSearchStates(StatesGroup):
    waiting_for_search = State()


@router.callback_query(F.data == 'devices')
async def devices(event: CallbackQuery, mn: MessageManager, state: FSMContext, user, page: int = 1):
    from django.utils import timezone
    is_subscribed = False
    if user.is_subscribed and user.subscription_end_date:
        is_subscribed = user.subscription_end_date > timezone.now()
    
    if not is_subscribed and await check_all_trials_used(user):
        from bot.routers.subscribe.texts import SubscribeTexts
        subscribe_texts = SubscribeTexts(mn.language_code)
        await mn.edit_message(
            MessageDataType(
                subscribe_texts.get_trial_expired_text(),
                KbDataType(back_to_main_menu=True)
            )
        )
        return
    
    devices_page = await update_state_arg(state, 'devices_page', page)
    
    queryset: Device = [obj async for obj in Device.objects.all().order_by('order', 'id')]
    data = get_data_pagination(queryset, page, 6)
    
    await mn.edit_message(
        MessageDataType(
            mn.devices_texts.get_devices_text(),
            mn.devices_menu_kb.get_devices_menu_kb(data)
        )
    )


@router.callback_query(F.data.startswith('devices_page_'))
async def devices_page_redirect(event: CallbackQuery, mn: MessageManager, state: FSMContext, user):
    page = int(event.data.split('_')[-1])
    await update_state_arg(state, 'devices_page', page)
    return await devices(event, mn, state, user, page)


async def models_device(event: CallbackQuery, mn: MessageManager, state: FSMContext, user, page: int = 1):
    device_id = int(event.data.split('_')[-1])

    await update_state_arg(state, 'device_id', device_id)
    await update_state_arg(state, 'models_device_page', page)
    
    device = await Device.objects.aget(id=device_id)
    queryset: ModelDevice = [obj async for obj in ModelDevice.objects.filter(device_id=device_id).order_by('order', 'id')]
    data = get_data_pagination(queryset, page, 8)
    
    await mn.edit_message(
        MessageDataType(
            mn.devices_texts.get_models_device_text(device.name),
            mn.devices_menu_kb.get_models_device_menu_kb(
                data,
                (await state.get_data()).get('devices_page'),
                device_id=device_id
            )
        )
    )


@router.callback_query(F.data.startswith('models_device_page_'))
async def models_device_page_redirect(event: CallbackQuery, mn: MessageManager, state: FSMContext, user):
    page = int(event.data.split('_')[-2])
    await update_state_arg(state, 'models_device_page', page)
    return await models_device(event, mn, state, user, page)



async def hot_keys(event: CallbackQuery, mn: MessageManager, state: FSMContext, user):
    state_data = await state.get_data()
    if hasattr(event, 'data') and event.data and not event.data.startswith('temp_'):
        try:
            model_device_id = int(event.data.split('_')[-1])
        except:
            model_device_id = state_data.get('model_device_id')
    else:
        model_device_id = state_data.get('model_device_id')
    
    if not model_device_id:
        logger.error("model_device_id not found")
        return
    
    await update_state_arg(state, 'model_device_id', model_device_id)
    
    model_device = await ModelDevice.objects.select_related('device').aget(id=model_device_id)
    device = model_device.device
    
    queryset: HotKey = [obj async for obj in HotKey.objects.filter(model_device_id=model_device_id).order_by('order', 'id')]
    
    state_data = await state.get_data()
    await mn.edit_message(
        MessageDataType(
            mn.devices_texts.get_hot_keys_text(device.name, model_device.name),
            mn.devices_menu_kb.get_hot_keys_menu_kb(
                queryset,
                state_data.get('models_device_page'),
                state_data.get('device_id'),
                mn.language_code,
                model_device_id
            )
        )
    )


@router.callback_query(F.data.startswith('hot_keys_'))
async def hot_keys_redirect(event: CallbackQuery, mn: MessageManager, state: FSMContext, user):
    model_device_id = int(event.data.split('_')[-1])
    await update_state_arg(state, 'model_device_id', model_device_id)
    # Очищаем состояние поиска, если оно было активно
    await state.set_state(None)
    await state.update_data(search_model_device_id=None)
    return await hot_keys(event, mn, state, user)


@router.callback_query(F.data.startswith('hot_key_id_'))
async def hot_key_preview(event: CallbackQuery, mn: MessageManager, state: FSMContext, user):
    hot_key_id = int(event.data.split('_')[-1])
    
    has_access, is_subscribed = await check_trial_access(user, 'hotkey')
    
    if not has_access:
        from bot.routers.subscribe.texts import SubscribeTexts
        subscribe_texts = SubscribeTexts(mn.language_code)
        await mn.edit_message(
            MessageDataType(
                subscribe_texts.get_trial_expired_text(),
                KbDataType(back_to_main_menu=True)
            )
        )
        return
    
    queryset: HotKey = await HotKey.objects \
                            .select_related('model_device__device', 'category') \
                            .prefetch_related('tags') \
                            .aget(id=hot_key_id)

    if not is_subscribed:
        await mark_trial_used(user, 'hotkey')

    model_device = queryset.model_device
    device = model_device.device
    data = await state.get_data()
    model_device_id = data.get('model_device_id')
    if not model_device_id:
        model_device_id = queryset.model_device_id
    await mn.edit_message(
        MessageDataType(
            mn.devices_texts.get_hot_key_preview_text(queryset, device.name, model_device.name),
            KbDataType(back_callback=f'hot_keys_{model_device_id}'),
            MediaContentForMsgDataType(photo_path=queryset.photo_path.path)
        )
    )


@router.callback_query(F.data.startswith('ask_ai_'))
async def start_ai_chat(event: CallbackQuery, mn: MessageManager, state: FSMContext, user):
    """нначало ИИ чата"""
    has_access, is_subscribed = await check_trial_access(user, 'ai_chat')
    
    if not has_access:
        from bot.routers.subscribe.texts import SubscribeTexts
        subscribe_texts = SubscribeTexts(mn.language_code)
        await mn.edit_message(
            MessageDataType(
                subscribe_texts.get_trial_expired_text(),
                KbDataType(back_to_main_menu=True)
            )
        )
        return
    
    model_device_id = int(event.data.split('_')[-1])
    
    model_device = await ModelDevice.objects.select_related('device').aget(id=model_device_id)
    device = model_device.device
    
    # Проверяем, есть ли загруженный PDF файл
    if not model_device.device_context_pdf:
        # Если PDF не загружен, возвращаем заглушку
        await mn.edit_message(
            MessageDataType(
                mn.devices_texts.get_ai_chat_no_instructions_text(),
                KbDataType(back_to_main_menu=True)
            )
        )
        return
    
    # Извлекаем текст из PDF
    from asgiref.sync import sync_to_async
    from django.conf import settings
    import os
    
    pdf_path = os.path.join(settings.MEDIA_ROOT, model_device.device_context_pdf.name)
    
    @sync_to_async
    def get_pdf_text():
        return extract_text_from_pdf(pdf_path)
    
    device_context = await get_pdf_text()
    
    # Если не удалось извлечь текст из PDF, возвращаем заглушку
    if not device_context:
        logger.warning(f"Failed to extract text from PDF: {pdf_path}")
        await mn.edit_message(
            MessageDataType(
                mn.devices_texts.get_ai_chat_no_instructions_text(),
                KbDataType(back_to_main_menu=True)
            )
        )
        return
    
    if not is_subscribed:
        await mark_trial_used(user, 'ai_chat')
    
    await state.update_data(
        ai_model_device_id=model_device_id,
        ai_device_context=device_context
    )
    await state.set_state(AIStates.waiting_for_question)
    
    await mn.edit_message(
        MessageDataType(
            mn.devices_texts.get_ai_chat_start_text(device.name, model_device.name),
            mn.devices_menu_kb.get_ai_chat_kb(mn.language_code)
        )
    )


@router.message(AIStates.waiting_for_question)
async def process_ai_question(event: Message, mn: MessageManager, state: FSMContext):
    """обработка вопроса пользователя"""
    question = event.text.strip()
    
    if not question:
        return
    
    state_data = await state.get_data()
    model_device_id = state_data.get('ai_model_device_id')
    device_context = state_data.get('ai_device_context')
    
    if not model_device_id or not device_context:
        logger.error("AI chat state data missing")
        await state.clear()
        return
    
    thinking_msg = await bot.send_message(
        chat_id=event.chat.id,
        text=mn.devices_texts.get_ai_chat_thinking_text(),
        reply_markup=build_keyboard(
            mn.devices_menu_kb.get_ai_chat_kb(mn.language_code),
            mn.language_code
        )
    )
    
    answer = await ask_deepseek(question, device_context, mn.language_code)
    
    if answer:
        try:
            await bot.edit_message_text(
                chat_id=event.chat.id,
                message_id=thinking_msg.message_id,
                text=answer,
                reply_markup=build_keyboard(
                    mn.devices_menu_kb.get_ai_chat_kb(mn.language_code),
                    mn.language_code
                )
            )
        except Exception as e:
            logger.error(f"Error editing message: {e}")
            await mn.send_message(
                MessageDataType(
                    answer,
                    mn.devices_menu_kb.get_ai_chat_kb(mn.language_code)
                )
            )
    else:
        try:
            await bot.edit_message_text(
                chat_id=event.chat.id,
                message_id=thinking_msg.message_id,
                text=mn.devices_texts.get_ai_chat_error_text(),
                reply_markup=build_keyboard(
                    mn.devices_menu_kb.get_ai_chat_kb(mn.language_code),
                    mn.language_code
                )
            )
        except Exception as e:
            logger.error(f"Error editing message: {e}")
            await mn.send_message(
                MessageDataType(
                    mn.devices_texts.get_ai_chat_error_text(),
                    mn.devices_menu_kb.get_ai_chat_kb(mn.language_code)
                )
            )


@router.callback_query(F.data == 'stop_ai')
async def stop_ai_chat(event: CallbackQuery, mn: MessageManager, state: FSMContext, user):
    """остановка ИИ чата и возврат к hot_keys"""
    state_data = await state.get_data()
    model_device_id = state_data.get('model_device_id')
    
    await state.set_state(None)
    await state.update_data(
        ai_model_device_id=None,
        ai_device_context=None
    )
    
    if model_device_id:
        await hot_keys(event, mn, state, user)
    else:
        from bot.routers.main.handlers import start
        await start(event, mn, state, user)


@router.callback_query(F.data.startswith('search_hot_keys_'))
async def start_hot_keys_search(event: CallbackQuery, mn: MessageManager, state: FSMContext, user):
    """начало поиска горячих клавиш"""
    model_device_id = int(event.data.split('_')[-1])
    
    model_device = await ModelDevice.objects.select_related('device').aget(id=model_device_id)
    device = model_device.device
    
    await update_state_arg(state, 'search_model_device_id', model_device_id)
    await state.set_state(HotKeysSearchStates.waiting_for_search)
    
    await mn.edit_message(
        MessageDataType(
            mn.devices_texts.get_hot_keys_search_text(device.name, model_device.name),
            KbDataType(back_callback=f'hot_keys_{model_device_id}')
        )
    )


@router.message(HotKeysSearchStates.waiting_for_search)
async def process_hot_keys_search(event: Message, mn: MessageManager, state: FSMContext, user):
    """обработка поиска горячих клавиш"""
    search_query = event.text.strip()
    
    if not search_query:
        return
    
    state_data = await state.get_data()
    model_device_id = state_data.get('search_model_device_id')
    
    if not model_device_id:
        logger.error("search_model_device_id not found")
        await state.clear()
        return
    
    # Поиск по name, name_id, combination и tags
    from django.db.models import Q
    
    # Если запрос начинается с #, ищем по тегам
    if search_query.startswith('#'):
        tag_name = search_query[1:].strip()
        hotkeys = [
            obj async for obj in HotKey.objects.filter(
                model_device_id=model_device_id,
                tags__name__icontains=tag_name
            ).select_related('model_device__device', 'category').prefetch_related('tags').distinct().order_by('order', 'id')
        ]
    else:
        # Поиск по name, name_id, combination
        hotkeys = [
            obj async for obj in HotKey.objects.filter(
                Q(model_device_id=model_device_id) &
                (
                    Q(name__icontains=search_query) |
                    Q(name_id__icontains=search_query) |
                    Q(combination__icontains=search_query)
                )
            ).select_related('model_device__device', 'category').prefetch_related('tags').order_by('order', 'id')
        ]
    
    # Отправляем результаты
    model_device = await ModelDevice.objects.select_related('device').aget(id=model_device_id)
    device = model_device.device
    
    # Создаем клавиатуру с кнопкой "Назад"
    back_keyboard = build_keyboard(
        KbDataType(back_callback=f'hot_keys_{model_device_id}'),
        mn.language_code
    )
    
    if not hotkeys:
        await bot.send_message(
            chat_id=event.chat.id,
            text=mn.devices_texts.get_hot_keys_search_no_results_text(),
            reply_markup=back_keyboard
        )
        return
    
    for hotkey in hotkeys:
        has_access, is_subscribed = await check_trial_access(user, 'hotkey')
        
        if not has_access:
            from bot.routers.subscribe.texts import SubscribeTexts
            subscribe_texts = SubscribeTexts(mn.language_code)
            await bot.send_message(
                chat_id=event.chat.id,
                text=subscribe_texts.get_trial_expired_text()
            )
            await state.clear()
            return
        
        if not is_subscribed:
            await mark_trial_used(user, 'hotkey')
        
        photo_file = None
        if hotkey.photo_path:
            photo_file = FSInputFile(hotkey.photo_path.path)
        
        caption = mn.devices_texts.get_hot_key_preview_text(hotkey, device.name, model_device.name)
        
        if photo_file:
            await bot.send_photo(
                chat_id=event.chat.id,
                photo=photo_file,
                caption=caption,
                parse_mode='HTML',
                reply_markup=back_keyboard
            )
        else:
            await bot.send_message(
                chat_id=event.chat.id,
                text=caption,
                parse_mode='HTML',
                reply_markup=back_keyboard
            )