from bot.type_defs.base_types import KbDataType, BTNDataType


class HelpKb:
    def get_faq_kb(self) -> KbDataType:
        """Клавиатура для FAQ с кнопкой создания тикета"""
        return KbDataType(
            buttons=[
                [
                    BTNDataType(
                        catalog='help',
                        key='create_ticket',
                        callback='create_ticket'
                    )
                ]
            ],
            back_to_main_menu=True
        )
    
    def get_help_menu_kb(self) -> KbDataType:
        return KbDataType(back_to_main_menu=True)