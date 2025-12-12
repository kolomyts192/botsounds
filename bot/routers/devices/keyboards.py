from aiogram.types import InlineKeyboardButton as IB, InlineKeyboardMarkup as IKM

from bot.type_defs.base_types import KbDataType, BTNDataType
from bot.utils.base_utils import get_data_pagination, chunked, get_pagination_kb, get_text

from panel.models import Device

from django.core.paginator import Paginator, Page


class DevicesKb:
    def get_devices_menu_kb(self, data: tuple[Paginator, Page]) -> KbDataType:
        paginator, page = data
        buttons: list[IB] = [
            IB(text=device.name, callback_data=f'models_device_page_1_{device.id}')
            for device in page.object_list
        ]
        return KbDataType(
            buttons=get_pagination_kb(
                chunked(buttons, 2),
                'devices',
                paginator,
                page
            ),
            back_to_main_menu=True
        )
    
    def get_models_device_menu_kb(self, data: tuple[Paginator, Page], devices_page: int, device_id: int) -> KbDataType:
        paginator, page = data
        buttons: list[IB] = [
            IB(text=device_model.name, callback_data=f'hot_keys_{device_model.id}')
            for device_model in page.object_list
        ]
        return KbDataType(
            buttons=get_pagination_kb(
                chunked(buttons, 2),
                'models_device',
                paginator,
                page,
                el_id=device_id
            ),
            back_callback=f'devices_page_{devices_page}'
        )
    
    def get_hot_keys_menu_kb(self, queryset: list, models_device_page: int, device_id: int, language_code: str, model_device_id: int = None) -> KbDataType:
        if not model_device_id and queryset:
            model_device_id = queryset[0].model_device_id
        
        buttons_list = []
        
        if model_device_id:
            buttons_list.append([
                BTNDataType(
                    catalog='devices',
                    key='hot_keys',
                    callback=f'search_hot_keys_{model_device_id}'
                )
            ])
            buttons_list.append([
                BTNDataType(
                    catalog='devices',
                    key='ask_ai',
                    callback=f'ask_ai_{model_device_id}'
                )
            ])
        
        return KbDataType(
            buttons=buttons_list,
            back_callback=f'models_device_page_{models_device_page}_{device_id}'
        )
    
    def get_ai_chat_kb(self, language_code: str) -> KbDataType:
        return KbDataType(
            buttons=[
                [
                    BTNDataType(
                        catalog='devices',
                        key='stop_ai',
                        callback='stop_ai'
                    )
                ]
            ]
        )