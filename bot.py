#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bot Assistente Telegram - Arquivo Principal
Assistente pessoal matinal com clima, roupa, remédios e tarot.

Autor: Assistente IA
Versão: 1.0.0
"""

import asyncio
import sys
from pathlib import Path

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    filters,
)

# Adiciona o diretório do projeto ao path
sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from database import db
from scheduler import BotScheduler, bot_scheduler
from utils import setup_logging, bot_logger

from handlers import (
    # Comandos
    start_command,
    help_command,
    weather_command,
    clothing_command,
    tarot_command,
    medicine_history_command,
    config_command,
    # Callbacks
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
    # Messages
    handle_text_message,
    error_handler,
)


async def post_init(application: Application) -> None:
    """
    Callback executado após a inicialização do bot.
    Configura o banco de dados e inicia o scheduler.
    """
    bot_logger.info("Inicializando componentes do bot...")
    
    # Conecta ao banco de dados
    await db.connect()
    bot_logger.info("Banco de dados conectado")
    
    # Cria configuração inicial se não existir
    if Config.CHAT_ID:
        await db.create_or_update_config(Config.CHAT_ID)
    
    # Inicia o scheduler
    global bot_scheduler
    scheduler = BotScheduler(application.bot)
    await scheduler.start()
    
    # Armazena referência no application
    application.bot_data['scheduler'] = scheduler
    
    bot_logger.info("Bot inicializado com sucesso!")


async def post_shutdown(application: Application) -> None:
    """
    Callback executado antes do shutdown do bot.
    Fecha conexões e para o scheduler.
    """
    bot_logger.info("Encerrando bot...")
    
    # Para o scheduler
    scheduler = application.bot_data.get('scheduler')
    if scheduler:
        await scheduler.stop()
    
    # Fecha conexão com o banco
    await db.close()
    
    bot_logger.info("Bot encerrado com sucesso!")


def setup_handlers(application: Application) -> None:
    """
    Configura todos os handlers do bot.
    
    Args:
        application: Instância do Application
    """
    # Handler de conversa para configuração
    config_handler = ConversationHandler(
        entry_points=[CommandHandler("config", config_command)],
        states={
            WAITING_BRIEFING_TIME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_briefing_time)
            ],
            WAITING_MEDICINE_TIME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_medicine_time)
            ],
            WAITING_MEDICINE_LIMIT_TIME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_medicine_limit_time)
            ],
            WAITING_WORK_TIME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_work_time)
            ],
        },
        fallbacks=[
            CommandHandler("cancel", cancel_config),
            CallbackQueryHandler(config_callback, pattern="^config_"),
        ],
        per_message=False,
    )
    
    # Comandos
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("ajuda", help_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("clima", weather_command))
    application.add_handler(CommandHandler("roupa", clothing_command))
    application.add_handler(CommandHandler("tarot", tarot_command))
    application.add_handler(CommandHandler("remedios", medicine_history_command))
    
    # Handler de configuração (ConversationHandler)
    application.add_handler(config_handler)
    
    # Callbacks
    application.add_handler(
        CallbackQueryHandler(medicine_confirmation_callback, pattern="^medicine_confirm$")
    )
    application.add_handler(
        CallbackQueryHandler(config_callback, pattern="^config_")
    )
    
    # Mensagens de texto (fallback)
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_message)
    )
    
    # Handler de erros
    application.add_error_handler(error_handler)


def main() -> None:
    """
    Função principal do bot.
    Configura e inicia o bot.
    """
    # Configura logging
    setup_logging()
    bot_logger.info("=" * 50)
    bot_logger.info("Iniciando Bot Assistente Telegram")
    bot_logger.info("=" * 50)
    
    # Valida configurações
    errors = Config.validate()
    if errors:
        for error in errors:
            bot_logger.error(f"Erro de configuração: {error}")
        print("\n❌ Configuração inválida! Verifique o arquivo .env")
        print("Erros encontrados:")
        for error in errors:
            print(f"  - {error}")
        sys.exit(1)
    
    bot_logger.info("Configurações validadas")
    
    # Cria a aplicação
    application = (
        Application.builder()
        .token(Config.TELEGRAM_BOT_TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )
    
    # Configura handlers
    setup_handlers(application)
    bot_logger.info("Handlers configurados")
    
    # Inicia o bot
    bot_logger.info("Iniciando polling...")
    print("\n✅ Bot iniciado! Pressione Ctrl+C para parar.\n")
    
    application.run_polling(
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=True
    )


if __name__ == "__main__":
    main()
