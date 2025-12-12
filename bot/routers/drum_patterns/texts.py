from bot.utils.base_utils import get_text

from panel.models import Pattern


class DrumPatternsTexts:
    _language_code: str
    
    def __init__(self, language_code: str):
        self._language_code = language_code
    
    
    def get_toms_text(self) -> str:
        return get_text('drum_patterns', 'drum_patterns', self._language_code)
    
    
    def get_styles_tom_text(self, tom_name: str = '', tom_description: str = '') -> str:
        description_text = f"\n\n{tom_description}" if tom_description else ""
        return get_text('drum_patterns', 'styles_tom', self._language_code, {'tom_name': tom_name, 'tom_description': description_text})
    
    
    def get_patterns_text(self, tom_name: str = '', style_name: str = '', style_description: str = '') -> str:
        description_text = f"\n\n{style_description}" if style_description else ""
        return get_text('drum_patterns', 'patterns', self._language_code, {'tom_name': tom_name, 'style_name': style_name, 'style_description': description_text})
    
    
    def get_pattern_preview_text(self, queryset: Pattern, tom_name: str = '', style_name: str = '') -> str:
        description = queryset.description_ru if self._language_code == 'ru' else queryset.description_en
        return get_text(
            'drum_patterns',
            'pattern_preview',
            self._language_code,
            {
                'name' : queryset.name,
                'step_sequence' : queryset.step_sequence,
                'window_sequence' : f'<pre><code>{queryset.window_sequence}</code></pre>',
                'decription' : description or '',
                'tom_name' : tom_name,
                'style_name' : style_name,
            }
        )