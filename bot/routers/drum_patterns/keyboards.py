from aiogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as IKM

from bot.type_defs.base_types import KbDataType, BTNDataType
from bot.utils.base_utils import get_data_pagination, chunked, get_pagination_kb, get_text

from panel.models import Device

from django.core.paginator import Paginator, Page


class DrumPatternsKb:
    def get_toms_menu_kb(self, data: tuple[Paginator, Page]) -> KbDataType:
        paginator, page = data
        buttons: list[IB] = [
            IB(text=tom.name, callback_data=f'styles_tom_page_1_{tom.id}')
            for tom in page.object_list
        ]
        return KbDataType(
            buttons=get_pagination_kb(
                chunked(buttons, 2),
                'toms',
                paginator,
                page
            ),
            back_to_main_menu=True
        )
    
    def get_styles_tom_menu_kb(self, data: tuple[Paginator, Page], toms_page: int, tom_id: int) -> KbDataType:
        paginator, page = data
        buttons: list[IB] = [
            IB(text=style_tom.name, callback_data=f'patterns_page_1_{style_tom.id}')
            for style_tom in page.object_list
        ]
        return KbDataType(
            buttons=get_pagination_kb(
                chunked(buttons, 2),
                'styles_tom',
                paginator,
                page,
                el_id=tom_id
            ),
            back_callback=f'toms_page_{toms_page}'
        )
    
    
    def get_patterns_menu_kb(self, data: tuple[Paginator, Page], styles_tom_page: int, tom_id: int) -> KbDataType:
        paginator, page = data
        buttons: list[IB] = [
            IB(text=pattern.name, callback_data=f'pattern_id_{pattern.id}')
            for pattern in page.object_list
        ]
        # Проверяем, что значения не None
        styles_tom_page = styles_tom_page or 1
        tom_id = tom_id or 0
        return KbDataType(
            buttons=get_pagination_kb(
                chunked(buttons, 2),
                'patterns',
                paginator,
                page
            ),
            back_callback=f'styles_tom_page_{styles_tom_page}_{tom_id}' if tom_id else f'styles_tom_page_{styles_tom_page}'
        )
    
    def get_pattern_preview_kb(self, link_download: str, example_link: str, is_subscribed: bool, language_code: str, back_callback: str, pattern_id: int = None) -> KbDataType:
        buttons = []
        
        # Кнопка для прослушивания примера
        if example_link:
            buttons.append([
                IB(
                    text=get_text('drum_patterns', 'listen_example', language_code, kb=True),
                    url=example_link
                )
            ])
        
        # Кнопка для скачивания семплов
        if link_download:
            if is_subscribed:
                buttons.append([
                    IB(
                        text=get_text('drum_patterns', 'download_samples', language_code, kb=True),
                        url=link_download
                    )
                ])
            else:
                buttons.append([
                    IB(
                        text=get_text('drum_patterns', 'download_samples_locked', language_code, kb=True),
                        callback_data='subscribe'
                    )
                ])
        
        return KbDataType(
            buttons=buttons,
            back_callback=back_callback
        )