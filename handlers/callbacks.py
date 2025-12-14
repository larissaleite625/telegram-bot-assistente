# Bot Assistente Telegram - Handlers de Callbacks
# Implementação dos handlers de botões e callbacks

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from telegram.constants import ParseMode

from config import Config
from database import db
from utils import bot_logger, get_motivational_message

# Estados da conversa para configuração
WAITING_BRIEFING_TIME = 1
WAITING_MEDICINE_TIME = 2
WAITING_MEDICINE_LIMIT_TIME = 3
WAITING_WORK_TIME = 4


async def medicine_confirmation_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handler do callback de confirmação de medicamento.
    Registra que o usuário tomou o remédio.
    """
    query = update.callback_query
    await query.answer()
    
    user = query.from_user
    bot_logger.info(f"Medicamento confirmado por {user.username or user.id}")
    
    try:
        # Registra no banco de dados
        await db.confirm_medicine()
        
        # Mensagem de confirmação
        motivational = get_motivational_message()
        
        await query.edit_message_text(
            f"✅ *Medicamento registrado!*\n\n{motivational}",
            parse_mode=ParseMode.MARKDOWN
        )
        
    except Exception as e:
        bot_logger.error(f"Erro ao confirmar medicamento: {e}", exc_info=True)
        await query.edit_message_text(
            "❌ Erro ao registrar. Por favor, tente novamente com /start"
        )


async def config_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Handler dos callbacks de configuração.
    Processa a seleção do menu de configuração.
    """
    query = update.callback_query
    await query.answer()
    
    callback_data = query.data
    chat_id = str(update.effective_chat.id)
    
    bot_logger.info(f"Config callback: {callback_data}")
    
    # Configura cidade
    if callback_data == "config_cidade_sp":
        await db.create_or_update_config(chat_id, cidade_roupa="sao_paulo")
        await query.edit_message_text(
            "✅ Cidade alterada para *São Paulo*\n\n"
            "As recomendações de roupa serão baseadas no clima de SP.",
            parse_mode=ParseMode.MARKDOWN
        )
        return ConversationHandler.END
    
    elif callback_data == "config_cidade_rj":
        await db.create_or_update_config(chat_id, cidade_roupa="rio_de_janeiro")
        await query.edit_message_text(
            "✅ Cidade alterada para *Rio de Janeiro*\n\n"
            "As recomendações de roupa serão baseadas no clima do RJ.",
            parse_mode=ParseMode.MARKDOWN
        )
        return ConversationHandler.END
    
    # Solicita horário
    elif callback_data == "config_briefing":
        await query.edit_message_text(
            "📅 *Configurar Horário do Briefing*\n\n"
            "Digite o novo horário no formato HH:MM\n"
            "Exemplo: 07:00",
            parse_mode=ParseMode.MARKDOWN
        )
        return WAITING_BRIEFING_TIME
    
    elif callback_data == "config_remedio":
        await query.edit_message_text(
            "💊 *Configurar Primeiro Lembrete de Remédio*\n\n"
            "Digite o novo horário no formato HH:MM\n"
            "Exemplo: 07:30\n\n"
            "_Os lembretes serão enviados a cada hora até você confirmar ou até o horário limite._",
            parse_mode=ParseMode.MARKDOWN
        )
        return WAITING_MEDICINE_TIME
    
    elif callback_data == "config_limite_remedio":
        await query.edit_message_text(
            "⏰ *Configurar Limite do Lembrete de Remédio*\n\n"
            "Digite o horário limite no formato HH:MM\n"
            "Exemplo: 09:30\n\n"
            "_Após este horário, os lembretes param de ser enviados._",
            parse_mode=ParseMode.MARKDOWN
        )
        return WAITING_MEDICINE_LIMIT_TIME
    
    elif callback_data == "config_saida":
        await query.edit_message_text(
            "🚗 *Configurar Horário de Saída para o Trabalho*\n\n"
            "Digite o novo horário no formato HH:MM\n"
            "Exemplo: 08:00",
            parse_mode=ParseMode.MARKDOWN
        )
        return WAITING_WORK_TIME
    
    return ConversationHandler.END


async def process_briefing_time(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Processa o horário de briefing informado."""
    return await _process_time_input(
        update, context,
        field="horario_briefing",
        success_msg="✅ Horário do briefing atualizado para *{time}*",
        error_msg="❌ Formato inválido. Use HH:MM (ex: 07:00)"
    )


async def process_medicine_time(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Processa o horário de remédio informado."""
    return await _process_time_input(
        update, context,
        field="horario_remedio",
        success_msg="✅ Primeiro lembrete de remédio atualizado para *{time}*\n\n"
                   "_Os lembretes serão repetidos a cada hora até confirmação ou horário limite._",
        error_msg="❌ Formato inválido. Use HH:MM (ex: 07:30)"
    )


async def process_medicine_limit_time(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Processa o horário limite de remédio informado."""
    return await _process_time_input(
        update, context,
        field="horario_limite_remedio",
        success_msg="✅ Limite de lembrete de remédio atualizado para *{time}*",
        error_msg="❌ Formato inválido. Use HH:MM (ex: 09:30)"
    )


async def process_work_time(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Processa o horário de saída informado."""
    return await _process_time_input(
        update, context,
        field="horario_saida_trabalho",
        success_msg="✅ Horário de saída para o trabalho atualizado para *{time}*",
        error_msg="❌ Formato inválido. Use HH:MM (ex: 08:00)"
    )


async def _process_time_input(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    field: str,
    success_msg: str,
    error_msg: str
) -> int:
    """
    Processa entrada de horário genérica.
    
    Args:
        update: Update do Telegram
        context: Contexto do bot
        field: Nome do campo no banco de dados
        success_msg: Mensagem de sucesso (use {time} para o horário)
        error_msg: Mensagem de erro
    """
    from utils.helpers import parse_time, time_to_str
    
    text = update.message.text.strip()
    chat_id = str(update.effective_chat.id)
    
    # Valida o formato do horário
    parsed_time = parse_time(text)
    
    if parsed_time is None:
        await update.message.reply_text(error_msg, parse_mode=ParseMode.MARKDOWN)
        return ConversationHandler.END
    
    # Salva no banco de dados
    try:
        time_str = time_to_str(parsed_time)
        kwargs = {field: time_str}
        await db.create_or_update_config(chat_id, **kwargs)
        
        await update.message.reply_text(
            success_msg.format(time=time_str),
            parse_mode=ParseMode.MARKDOWN
        )
        
    except Exception as e:
        bot_logger.error(f"Erro ao salvar configuração: {e}", exc_info=True)
        await update.message.reply_text(
            "❌ Erro ao salvar configuração. Por favor, tente novamente."
        )
    
    return ConversationHandler.END


async def cancel_config(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancela a configuração em andamento."""
    await update.message.reply_text(
        "❌ Configuração cancelada.",
        parse_mode=ParseMode.MARKDOWN
    )
    return ConversationHandler.END
