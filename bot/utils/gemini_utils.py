import aiohttp
import json
from typing import Optional
import os
import asyncio

from bot.config import Config
from bot.utils.base_utils import logger


async def ask_deepseek(question: str, device_context: str, language_code: str = "ru") -> Optional[str]:
    """
    param question: Вопрос пользователя
    param device_context: Контекст устройства (информация о горячих клавишах)
    param language_code: Язык ответа
    return: Ответ от DeepSeek или None при ошибке
    """
    if not Config.deepseek.API_KEY:
        logger.error("DEEPSEEK_API_KEY not configured")
        return None
    
    system_prompt = f"""Ты помощник по работе с устройством. Используй следующую информацию о горячих клавишах и функциях устройства:

{device_context}

Отвечай на вопросы пользователя, основываясь на этой информации. НЕ ИСПОЛЬЗУЙ MARKDOWN В ОТВЕТАХ, ТАКЖЕ НЕ ИСПОЛЬЗУЙ "*", "#", "**" и т.д. . Отвечай кратко и по делу. Язык ответа: {"русский" if language_code == "ru" else "english"}."""

    # DeepSeek API endpoint (совместим с OpenAI API)
    url = "https://api.deepseek.com/chat/completions"
    
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": question
            }
        ],
        "temperature": 0.7,
        "max_tokens": 1000,
        "stream": False
    }
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {Config.deepseek.API_KEY}"
    }
    
    proxy = Config.deepseek.PROXY if Config.deepseek.PROXY else None
    if proxy and not proxy.startswith(('http://', 'https://')):
        proxy = f'http://{proxy}'
    
    max_retries = 3
    base_delay = 2  # секунды
    
    for attempt in range(max_retries):
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    json=payload,
                    headers=headers,
                    proxy=proxy,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        # DeepSeek API формат ответа (совместим с OpenAI)
                        if 'choices' in data and len(data['choices']) > 0:
                            message = data['choices'][0].get('message', {})
                            if message and 'content' in message:
                                return message['content']
                        logger.error(f"Unexpected DeepSeek response format: {data}")
                        return None
                    elif response.status == 429:
                        # Resource exhausted - повторяем попытку с задержкой
                        if attempt < max_retries - 1:
                            delay = base_delay * (2 ** attempt)  # экспоненциальная задержка: 2, 4, 8 секунд
                            logger.warning(f"DeepSeek API rate limit (429), retrying in {delay}s (attempt {attempt + 1}/{max_retries})")
                            await asyncio.sleep(delay)
                            continue
                        else:
                            error_text = await response.text()
                            logger.error(f"DeepSeek API error 429 after {max_retries} attempts: {error_text}")
                            return None
                    else:
                        error_text = await response.text()
                        logger.error(f"DeepSeek API error {response.status}: {error_text}")
                        return None
                        
        except asyncio.TimeoutError:
            if attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)
                logger.warning(f"DeepSeek API timeout, retrying in {delay}s (attempt {attempt + 1}/{max_retries})")
                await asyncio.sleep(delay)
                continue
            else:
                logger.error(f"DeepSeek API timeout after {max_retries} attempts")
                return None
        except Exception as e:
            if attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)
                logger.warning(f"DeepSeek API error: {e}, retrying in {delay}s (attempt {attempt + 1}/{max_retries})")
                await asyncio.sleep(delay)
                continue
            else:
                logger.error(f"Error calling DeepSeek API after {max_retries} attempts: {e}")
                return None
    
    return None


async def build_device_context(model_device_id: int, hotkeys: list, language_code: str = "ru") -> str:
    """
    param model_device_id: ID модели устройства
    param hotkeys: Список горячих клавиш
    param language_code: Код языка (ru/en)
    return: Текстовый контекст
    """
    from asgiref.sync import sync_to_async
    
    context_parts = []
    
    for hotkey in hotkeys:
        parts = []
        if hotkey.name:
            parts.append(f"Название: {hotkey.name}")
        if hotkey.name_id:
            parts.append(f"ID: {hotkey.name_id}")
        if hotkey.combination:
            parts.append(f"Комбинация клавиш: {hotkey.combination}")
        if hotkey.mode:
            parts.append(f"Режим: {hotkey.mode}")
        
        description = hotkey.description_ru if language_code == 'ru' else hotkey.description_en
        if description:
            parts.append(f"Описание: {description}")
        
        info = hotkey.info_ru if language_code == 'ru' else hotkey.info_en
        if info:
            parts.append(f"Дополнительная информация: {info}")
        
        # Используем sync_to_async для доступа к свойствам с синхронными запросами
        try:
            tag_names = await sync_to_async(lambda: hotkey.tag_names)()
            if tag_names:
                parts.append(f"Теги: {', '.join(tag_names)}")
        except Exception:
            pass
        
        try:
            category_name = await sync_to_async(lambda: hotkey.category_name)()
            if category_name:
                parts.append(f"Категория: {category_name}")
        except Exception:
            pass
        
        if parts:
            context_parts.append("\n".join(parts))
    
    return "\n\n---\n\n".join(context_parts) if context_parts else "Информация о горячих клавишах отсутствует."


def extract_text_from_pdf(pdf_path: str) -> Optional[str]:
    """
    Извлекает текст из PDF файла
    param pdf_path: Путь к PDF файлу
    return: Текст из PDF или None при ошибке
    """
    try:
        import PyPDF2
        
        if not os.path.exists(pdf_path):
            logger.error(f"PDF file not found: {pdf_path}")
            return None
        
        text_parts = []
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)
        
        return "\n\n".join(text_parts) if text_parts else None
        
    except ImportError:
        logger.error("PyPDF2 library not installed. Install it with: pip install PyPDF2")
        return None
    except Exception as e:
        logger.error(f"Error extracting text from PDF: {e}")
        return None

