# Bot Assistente Telegram - Utils Package
# Inicialização do pacote de utilitários

from utils.logger import get_logger, setup_logging, bot_logger
from utils.helpers import (
    get_brazil_timezone,
    get_current_datetime,
    get_current_date,
    get_current_time,
    format_date,
    format_weekday,
    is_high_traffic_day,
    parse_time,
    time_to_str,
    get_clothing_recommendation,
    get_afternoon_temperature,
    get_greeting,
    get_motivational_message,
    escape_markdown,
    truncate_text,
)

__all__ = [
    # Logger
    'get_logger',
    'setup_logging',
    'bot_logger',
    # Helpers
    'get_brazil_timezone',
    'get_current_datetime',
    'get_current_date',
    'get_current_time',
    'format_date',
    'format_weekday',
    'is_high_traffic_day',
    'parse_time',
    'time_to_str',
    'get_clothing_recommendation',
    'get_afternoon_temperature',
    'get_greeting',
    'get_motivational_message',
    'escape_markdown',
    'truncate_text',
]
