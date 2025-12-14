# Bot Assistente Telegram - Handlers Package
# Inicialização do pacote de handlers

from handlers.commands import (
    start_command,
    help_command,
    weather_command,
    clothing_command,
    tarot_command,
    medicine_history_command,
    config_command,
)

from handlers.callbacks import (
    medicine_confirmation_callback,
    config_callback,
    process_briefing_time,
    process_medicine_time,
    process_medicine_limit_time,
    process_work_time,
    cancel_config,
    WAITING_BRIEFING_TIME,
    WAITING_MEDICINE_TIME,
    WAITING_MEDICINE_LIMIT_TIME,
    WAITING_WORK_TIME,
)

from handlers.messages import (
    handle_text_message,
    error_handler,
)

__all__ = [
    # Commands
    'start_command',
    'help_command',
    'weather_command',
    'clothing_command',
    'tarot_command',
    'medicine_history_command',
    'config_command',
    # Callbacks
    'medicine_confirmation_callback',
    'config_callback',
    'process_briefing_time',
    'process_medicine_time',
    'process_medicine_limit_time',
    'process_work_time',
    'cancel_config',
    'WAITING_BRIEFING_TIME',
    'WAITING_MEDICINE_TIME',
    'WAITING_MEDICINE_LIMIT_TIME',
    'WAITING_WORK_TIME',
    # Messages
    'handle_text_message',
    'error_handler',
]
