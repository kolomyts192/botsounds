import os

from typing import Type

from dotenv import load_dotenv

from bot.type_defs.base_types import (
    ConfigType,
    DatabaseType,
    TgBotType,
    RedisType,
    ChatsType,
    YookassaType,
    DeepSeekType
)
from bot.base_enums import (
    EnvEnum,
    RunTypeEnum,
    ParseModeEnum
)

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties


load_dotenv()


def get_setting(key: str, return_type: type = str, default: str | int = None) -> str | int:
    """
    Получает настройку из БД, если не найдена - из .env
    param key: Ключ настройки
    param return_type: Тип возвращаемого значения
    param default: Значение по умолчанию
    return: Значение настройки
    """
    # Сначала пытаемся получить из БД
    try:
        from panel.models import Settings
        setting = Settings.objects.get(key=key)
        if setting.value:
            value = setting.value
            if isinstance(return_type, type) and return_type != str:
                return return_type(value)
            return value
    except Exception:
        # Если Django не инициализирован, БД недоступна или настройка не найдена - используем .env
        pass
    
    # Fallback на .env
    value = os.getenv(key, default)
    if value is None or value == '':
        if default is not None:
            return default
        # Не выбрасываем ошибку, если default не указан, возвращаем пустую строку
        return '' if return_type == str else 0
    if isinstance(return_type, type) and return_type != str:
        return return_type(value)
    return value


def get_env(env_str: EnvEnum | str, return_type: type = str, default: str | int = None) -> int | str:
    """получение данных из .env (для параметров, которые не перенесены в БД)"""
    var_name = env_str.value if hasattr(env_str, 'value') else env_str
    value = os.getenv(var_name, default)
    if value is None:
        raise ValueError(f"env variable {var_name} is not set")
    if isinstance(return_type, str):
        return value
    return return_type(value)


Config: ConfigType = ConfigType(
    tg_bot=TgBotType(
        TOKEN=get_setting('TOKEN_TG_BOT', default=''),
        PARSE_MODE=ParseModeEnum.HTML.value,
        RUN_TYPE=RunTypeEnum.POLLING.value,
        WEBHOOK_URL=get_env(EnvEnum.WEBHOOK_URL),
        PAGE_SIZE=6
    ),
    database=DatabaseType(
        DB_HOST=get_env(EnvEnum.DB_HOST),
        DB_NAME=get_env(EnvEnum.DB_NAME),
        DB_PASSWORD=get_env(EnvEnum.DB_PASSWORD),
        DB_PORT=get_env(EnvEnum.DB_PORT, int),
        DB_USER=get_env(EnvEnum.DB_USER)
    ),
    redis=RedisType(
        REDIS_HOST=get_env(EnvEnum.REDIS_HOST),
        REDIS_PORT=get_env(EnvEnum.REDIS_PORT, int)
    ),
    chats=ChatsType(
        MODERATOR=get_env(EnvEnum.MODERATOR_CHAT_ID, int)
    ),
    yookassa=YookassaType(
        ACCOUNT_ID=get_setting('YOOKASSA_ACCOUNT_ID', default=''),
        SECRET_KEY=get_setting('YOOKASSA_SECRET_KEY', default='')
    ),
    deepseek=DeepSeekType(
        API_KEY=get_setting('DEEPSEEK_API_KEY', default=''),
        PROXY=os.getenv(EnvEnum.DEEPSEEK_PROXY.value, '')
    ),
)

bot: Bot = Bot(
    token=Config.tg_bot.TOKEN,
    default=DefaultBotProperties(
        parse_mode=Config.tg_bot.PARSE_MODE,
        link_preview_is_disabled=True
    )
)
