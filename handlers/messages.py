# Bot Assistente Telegram - Handlers de Mensagens
# Implementação de handlers para mensagens de texto

from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from utils import bot_logger


async def handle_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handler para mensagens de texto não reconhecidas.
    Fornece ajuda básica ao usuário.
    """
    user = update.effective_user
    text = update.message.text
    
    bot_logger.info(f"Mensagem de texto de {user.username or user.id}: {text[:50]}")
    
    # Responde com sugestão de comandos
    await update.message.reply_text(
        "🤔 Não entendi sua mensagem.\n\n"
        "Você pode usar os comandos:\n"
        "/clima - Ver clima atual\n"
        "/roupa - Recomendação de roupa\n"
        "/tarot - Carta do dia\n"
        "/ajuda - Todos os comandos",
        parse_mode=ParseMode.MARKDOWN
    )


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handler global de erros.
    Registra o erro e notifica o usuário.
    """
    bot_logger.error(f"Erro no update {update}: {context.error}", exc_info=True)
    
    # Tenta notificar o usuário
    try:
        if update and update.effective_chat:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="❌ Ocorreu um erro inesperado. Por favor, tente novamente."
            )
    except Exception as e:
        bot_logger.error(f"Erro ao enviar mensagem de erro: {e}")
