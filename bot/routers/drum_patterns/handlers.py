from aiogram import Router, F

from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext

from bot.type_defs.base_types import MessageDataType, KbDataType, MediaContentForMsgDataType
from bot.utils.message_manager import MessageManager
from bot.utils.base_utils import get_data_pagination, update_state_arg, logger
from bot.utils.trial_utils import check_trial_access, mark_trial_used, check_all_trials_used

from panel.models import Tom, StyleTom, Pattern


router = Router()


@router.callback_query(F.data == 'drum_patterns')
async def toms(event: CallbackQuery, mn: MessageManager, state: FSMContext, user, page: int = 1):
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
    
    toms_page = await update_state_arg(state, 'toms_page', page)
    queryset: Tom = [obj async for obj in Tom.objects.all().order_by('order', 'id')]
    data = get_data_pagination(queryset, page, 6)
    
    await mn.edit_message(
        MessageDataType(
            mn.drum_patterns_texts.get_toms_text(),
            mn.drum_patterns_menu_kb.get_toms_menu_kb(data)
        )
    )


@router.callback_query(F.data.startswith('toms_page_'))
async def drum_patterns_page_redirect(event: CallbackQuery, mn: MessageManager, state: FSMContext, user):
    page = int(event.data.split('_')[-1])
    await update_state_arg(state, 'toms_page', page)
    return await toms(event, mn, state, user, page)


async def styles_tom(event: CallbackQuery, mn: MessageManager, state: FSMContext, user, page: int = 1, tom_id: int = None):
    # Если tom_id не передан, берем из callback_data или state
    if not tom_id:
        if hasattr(event, 'data') and event.data:
            # Если это callback от кнопки тома (styles_tom_page_1_{tom_id})
            parts = event.data.split('_')
            if len(parts) >= 4:
                tom_id = int(parts[-1])
            else:
                state_data = await state.get_data()
                tom_id = state_data.get('tom_id')
        else:
            state_data = await state.get_data()
            tom_id = state_data.get('tom_id')
    
    if not tom_id:
        logger.error(f"tom_id not found, event.data: {event.data if hasattr(event, 'data') else 'None'}")
        return

    await update_state_arg(state, 'tom_id', tom_id)
    await update_state_arg(state, 'styles_tom_page', page)
    
    tom = await Tom.objects.aget(id=tom_id)
    queryset: StyleTom = [obj async for obj in StyleTom.objects.filter(tom_id=tom_id).order_by('order', 'id')]
    data = get_data_pagination(queryset, page, 8)
    
    tom_description = tom.description_ru if mn.language_code == 'ru' else tom.description_en
    await mn.edit_message(
        MessageDataType(
            mn.drum_patterns_texts.get_styles_tom_text(tom.name, tom_description or ''),
            mn.drum_patterns_menu_kb.get_styles_tom_menu_kb(
                data,
                (await state.get_data()).get('toms_page'),
                tom_id=tom_id
            )
        )
    )


@router.callback_query(F.data.startswith('styles_tom_page_'))
async def styles_tom_page_redirect(event: CallbackQuery, mn: MessageManager, state: FSMContext, user):
    # Формат: styles_tom_page_{page}_{tom_id} или styles_tom_page_{page}
    parts = event.data.split('_')
    page = 1
    tom_id = None
    
    if len(parts) >= 4:
        try:
            page = int(parts[3])
        except (ValueError, IndexError):
            page = 1
        if len(parts) > 4:
            try:
                tom_id = int(parts[4])
            except (ValueError, IndexError):
                pass
    
    await update_state_arg(state, 'styles_tom_page', page)
    if tom_id:
        await update_state_arg(state, 'tom_id', tom_id)
    
    return await styles_tom(event, mn, state, user, page, tom_id)


async def patterns(event: CallbackQuery, mn: MessageManager, state: FSMContext, user, page: int = 1):
    # Если это callback от кнопки стиля (patterns_page_1_{style_tom_id}), берем style_tom_id из конца
    # Если это callback от пагинации (patterns_page_2), берем из state
    state_data = await state.get_data()
    style_tom_id = None
    
    if hasattr(event, 'data') and event.data:
        parts = event.data.split('_')
        # patterns_page_1_{style_tom_id} - выбор стиля
        # patterns_page_2 - пагинация
        if len(parts) >= 4 and parts[0] == 'patterns' and parts[1] == 'page':
            # Есть style_tom_id в конце (patterns_page_1_{style_tom_id})
            try:
                style_tom_id = int(parts[-1])
            except ValueError:
                # Если не число, значит это пагинация без style_tom_id
                style_tom_id = state_data.get('style_tom_id')
        elif len(parts) == 3 and parts[0] == 'patterns' and parts[1] == 'page':
            # patterns_page_2 - только пагинация, берем из state
            style_tom_id = state_data.get('style_tom_id')
    
    if not style_tom_id:
        logger.error(f"style_tom_id not found, event.data: {event.data if hasattr(event, 'data') else 'None'}, state_data: {state_data}")
        return
    
    await update_state_arg(state, 'style_tom_id', style_tom_id)
    await update_state_arg(state, 'patterns_page', page)
    
    style_tom = await StyleTom.objects.select_related('tom').aget(id=style_tom_id)
    tom = style_tom.tom
    
    queryset: Pattern = [obj async for obj in Pattern.objects.filter(style_tom_id=style_tom_id).order_by('order', 'id')]
    data = get_data_pagination(queryset, page, 8)
    
    state_data = await state.get_data()
    styles_tom_page = state_data.get('styles_tom_page', 1)
    tom_id = state_data.get('tom_id')
    
    # Если tom_id нет в state, берем из style_tom
    if not tom_id:
        tom_id = tom.id
    
    style_tom_description = style_tom.description_ru if mn.language_code == 'ru' else style_tom.description_en
    await mn.edit_message(
        MessageDataType(
            mn.drum_patterns_texts.get_patterns_text(tom.name, style_tom.name, style_tom_description or ''),
            mn.drum_patterns_menu_kb.get_patterns_menu_kb(
                data,
                styles_tom_page,
                tom_id
            )
        )
    )


@router.callback_query(F.data.startswith('patterns_page_'))
async def patterns_page_redirect(event: CallbackQuery, mn: MessageManager, state: FSMContext, user):
    # Формат: patterns_page_{page}_{style_tom_id} или patterns_page_{page}
    parts = event.data.split('_')
    page = 1
    style_tom_id = None
    
    if len(parts) >= 3:
        try:
            page = int(parts[2])
        except (ValueError, IndexError):
            page = 1
        if len(parts) > 3:
            try:
                style_tom_id = int(parts[3])
            except (ValueError, IndexError):
                pass
    
    await update_state_arg(state, 'patterns_page', page)
    if style_tom_id:
        await update_state_arg(state, 'style_tom_id', style_tom_id)
    
    return await patterns(event, mn, state, user, page)


@router.callback_query(F.data.startswith('pattern_id_'))
async def pattern_preview(event: CallbackQuery, mn: MessageManager, state: FSMContext, user):
    pattern_id = int(event.data.split('_')[-1])
    
    has_access, is_subscribed = await check_trial_access(user, 'drum_pattern')
    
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
    
    queryset: Pattern = await Pattern.objects.select_related('style_tom__tom').aget(id=pattern_id)
    style_tom = queryset.style_tom
    tom = style_tom.tom

    data = await state.get_data()
    patterns_page = data.get("patterns_page", 1)
    style_tom_id = data.get("style_tom_id")
    
    # Если style_tom_id нет в state, берем из queryset
    if not style_tom_id:
        style_tom_id = queryset.style_tom_id
    
    # Формируем back_callback
    if style_tom_id:
        back_callback = f'patterns_page_{patterns_page}_{style_tom_id}'
    else:
        back_callback = f'patterns_page_{patterns_page}'
    
    if not is_subscribed:
        await mark_trial_used(user, 'drum_pattern')
    
    from django.utils import timezone
    if user.is_subscribed and user.subscription_end_date:
        is_subscribed = user.subscription_end_date > timezone.now()
    else:
        is_subscribed = False
    
    # Подготавливаем медиа для отправки
    from bot.type_defs.base_types import MediaContentForMsgDataType
    if queryset.photo_path:
        media = MediaContentForMsgDataType(photo_path=queryset.photo_path.path)
    else:
        media = MediaContentForMsgDataType()
    
    await mn.edit_message(
        MessageDataType(
            mn.drum_patterns_texts.get_pattern_preview_text(queryset, tom.name, style_tom.name),
            mn.drum_patterns_menu_kb.get_pattern_preview_kb(
                queryset.link_download or '',
                queryset.example_link or '',
                is_subscribed,
                mn.language_code,
                back_callback,
                pattern_id
            ),
            media=media
        )
    )