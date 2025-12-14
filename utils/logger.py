# Bot Assistente Telegram - Utilitários de Logging
# Configuração de logging com rotação de arquivos

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

from config import Config


# Cache dos loggers criados
_loggers: dict = {}


def setup_logging() -> None:
    """
    Configura o sistema de logging global.
    Deve ser chamado uma vez na inicialização do bot.
    """
    # Obtém o nível de log
    log_level = getattr(logging, Config.LOG_LEVEL.upper(), logging.INFO)
    
    # Formato do log
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"
    
    formatter = logging.Formatter(log_format, date_format)
    
    # Handler para console
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    
    # Handler para arquivo com rotação
    log_file = Path(Config.LOG_FILE)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)
    
    # Configura o logger root
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Remove handlers existentes
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    
    # Reduz verbosidade de bibliotecas externas
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('httpcore').setLevel(logging.WARNING)
    logging.getLogger('telegram').setLevel(logging.WARNING)
    logging.getLogger('apscheduler').setLevel(logging.WARNING)
    logging.getLogger('aiosqlite').setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """
    Obtém um logger configurado para o módulo.
    
    Args:
        name: Nome do módulo (geralmente __name__)
        
    Returns:
        Logger configurado
    """
    if name not in _loggers:
        logger = logging.getLogger(name)
        _loggers[name] = logger
    
    return _loggers[name]


class BotLogger:
    """
    Logger especializado para o bot com métodos de conveniência.
    """
    
    def __init__(self, name: str = "bot"):
        self.logger = get_logger(name)
    
    def info(self, message: str, **kwargs) -> None:
        """Log de informação."""
        self.logger.info(message, **kwargs)
    
    def debug(self, message: str, **kwargs) -> None:
        """Log de debug."""
        self.logger.debug(message, **kwargs)
    
    def warning(self, message: str, **kwargs) -> None:
        """Log de aviso."""
        self.logger.warning(message, **kwargs)
    
    def error(self, message: str, exc_info: bool = False, **kwargs) -> None:
        """Log de erro."""
        self.logger.error(message, exc_info=exc_info, **kwargs)
    
    def critical(self, message: str, exc_info: bool = True, **kwargs) -> None:
        """Log crítico."""
        self.logger.critical(message, exc_info=exc_info, **kwargs)
    
    def command(self, command: str, user_id: int, username: str = None) -> None:
        """Log de comando recebido."""
        user_info = f"@{username}" if username else str(user_id)
        self.logger.info(f"Comando /{command} recebido de {user_info}")
    
    def scheduled_task(self, task_name: str, status: str = "executando") -> None:
        """Log de tarefa agendada."""
        self.logger.info(f"Tarefa agendada '{task_name}': {status}")
    
    def api_call(self, api_name: str, endpoint: str, status: str = "iniciando") -> None:
        """Log de chamada à API."""
        self.logger.debug(f"API {api_name} - {endpoint}: {status}")
    
    def database(self, operation: str, table: str, status: str = "executando") -> None:
        """Log de operação de banco de dados."""
        self.logger.debug(f"DB {operation} em {table}: {status}")


# Logger global do bot
bot_logger = BotLogger()
