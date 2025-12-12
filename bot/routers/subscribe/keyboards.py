from aiogram.types import InlineKeyboardButton as IB

from bot.type_defs.base_types import KbDataType, BTNDataType
from bot.utils.base_utils import get_text
from panel.models import SubscriptionPlan
from asgiref.sync import sync_to_async


class SubscribeKb:
    async def get_subscribe_plans_kb(self, language_code: str) -> KbDataType:
        """генерирует клавиатуру с планами подписки из БД (2 кнопки в строку, последняя на всю ширину если нечетное количество)"""
        plans = await sync_to_async(list)(
            SubscriptionPlan.objects.filter(is_active=True).order_by('order', 'months')
        )
        
        buttons = []
        row = []
        
        for i, plan in enumerate(plans):
            # Используем кастомный текст, если он задан, иначе формат по умолчанию
            if language_code == 'ru':
                button_text = plan.button_text_ru if plan.button_text_ru else f"{plan.months}м. — {int(plan.price)}₽"
            else:
                button_text = plan.button_text_en if plan.button_text_en else f"{plan.months}м. — {int(plan.price)}₽"
            
            row.append(
                BTNDataType(
                    catalog='subscribe',
                    key=f'subscribe_{plan.months}_months',
                    callback=f'subscribe_{plan.months}_months',
                    text=button_text
                )
            )
            
            # Если 2 кнопки в ряду или это последняя кнопка и количество нечетное
            if len(row) >= 2:
                buttons.append(row)
                row = []
        
        # Если осталась одна кнопка (нечетное количество), добавляем её на всю ширину
        if row:
            buttons.append(row)
        
        return KbDataType(
            buttons=buttons,
            back_to_main_menu=True
        )
    
    def get_email_kb(self, language_code: str, has_saved_email: bool = False) -> KbDataType:
        buttons = []
        if has_saved_email:
            buttons.append([
                BTNDataType(
                    catalog='subscribe',
                    key='change_email',
                    callback='change_email'
                ),
                BTNDataType(
                    catalog='subscribe',
                    key='use_saved_email',
                    callback='use_saved_email'
                )
            ])
        return KbDataType(
            buttons=buttons,
            back_to_main_menu=True
        )
    
    def get_payment_kb(self, payment_url: str, payment_id: str, language_code: str) -> KbDataType:
        return KbDataType(
            buttons=[
                [
                    IB(
                        text=get_text('subscribe', 'pay', language_code, kb=True),
                        url=payment_url
                    ),
                    
                    BTNDataType(
                        catalog='subscribe',
                        key='check_payment',
                        callback=f'check_payment_{payment_id}'
                    )
                ]
            ],
            back_to_main_menu=True
        )

