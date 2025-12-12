from bot.utils.base_utils import get_text

from panel.models import HotKey


class DevicesTexts:
    _language_code: str
    
    def __init__(self, language_code: str):
        self._language_code = language_code
    
    
    def get_devices_text(self) -> str:
        return get_text('devices', 'devices', self._language_code)
    
    def get_models_device_text(self, device_name: str = '') -> str:
        return get_text('devices', 'device_models', self._language_code, {'device_name': device_name})
    
    def get_hot_keys_text(self, device_name: str = '', model_device_name: str = '') -> str:
        return get_text('devices', 'hot_keys', self._language_code, {'device_name': device_name, 'model_device_name': model_device_name})
    
    def get_hot_key_preview_text(self, queryset: HotKey, device_name: str = '', model_device_name: str = '') -> str:
        description = queryset.description_ru if self._language_code == 'ru' else queryset.description_en
        info = queryset.info_ru if self._language_code == 'ru' else queryset.info_en
        return get_text(
            'devices',
            'hot_key_preview',
            self._language_code,
            {
                'name' : queryset.name,
                'name_id' : queryset.name_id,
                'combination' : queryset.combination,
                'category' : queryset.category_name,
                'mode' : queryset.mode.title(),
                'decription' : description or '',
                'info' : info or '',
                'tags' : ' '.join(
                    [
                        f'#{tag}'
                        for tag in queryset.tag_names
                    ]
                ),
                'device_name' : device_name,
                'model_device_name' : model_device_name,
            }
        )
    
    def get_ai_chat_start_text(self, device_name: str = '', model_device_name: str = '') -> str:
        return get_text('devices', 'ai_chat_start', self._language_code, {'device_name': device_name, 'model_device_name': model_device_name})
    
    def get_ai_chat_thinking_text(self) -> str:
        return get_text('devices', 'ai_chat_thinking', self._language_code)
    
    def get_ai_chat_error_text(self) -> str:
        return get_text('devices', 'ai_chat_error', self._language_code)
    
    def get_hot_keys_search_text(self, device_name: str = '', model_device_name: str = '') -> str:
        return get_text('devices', 'hot_keys_search', self._language_code, {'device_name': device_name, 'model_device_name': model_device_name})
    
    def get_hot_keys_search_no_results_text(self) -> str:
        return get_text('devices', 'hot_keys_search_no_results', self._language_code)
    
    def get_ai_chat_no_instructions_text(self) -> str:
        return get_text('devices', 'ai_chat_no_instructions', self._language_code)