# Bot Assistente Telegram - Handlers de Comandos
# Implementação dos comandos do bot

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from config import Config
from database import db
from weather import get_all_cities_weather, format_weather_brief, format_hourly_weather_message, WeatherAPI
from tarot import tarot_deck, format_tarot_message, format_tarot_brief
from utils import (
    bot_logger,
    format_date,
    format_weekday,
    is_high_traffic_day,
    get_clothing_recommendation,
    get_afternoon_temperature,
    get_greeting,
)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handler do comando /start.
    Envia mensagem de boas-vindas e cria configuração inicial.
    """
    user = update.effective_user
    chat_id = str(update.effective_chat.id)
    
    bot_logger.command("start", user.id, user.username)
    
    # Cria configuração inicial para o usuário
    await db.create_or_update_config(chat_id)
    
    welcome_message = f"""
🤖 *Olá, {user.first_name}!*

Eu sou seu assistente pessoal matinal. Vou te ajudar todos os dias com:

☀️ *Previsão do Tempo*
Atualização horária de São Paulo e Rio de Janeiro

👔 *Recomendação de Roupa*
Baseada no clima e no dia da semana

💊 *Lembrete de Medicamento*
Notificação diária com confirmação

🔮 *Carta de Tarot do Dia*
Uma mensagem especial para guiar seu dia

━━━━━━━━━━━━━━━━━━━━

📋 *Comandos Disponíveis:*
/clima - Ver clima atual
/roupa - Recomendação de roupa
/tarot - Sortear carta de tarot
/remedios - Histórico do mês
/config - Configurar horários
/ajuda - Lista de comandos

━━━━━━━━━━━━━━━━━━━━

💡 *Dica:* Configure seu horário de briefing matinal com /config

Seu Chat ID é: `{chat_id}`
"""
    
    await update.message.reply_text(
        welcome_message,
        parse_mode=ParseMode.MARKDOWN
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handler do comando /ajuda.
    Lista todos os comandos disponíveis.
    """
    user = update.effective_user
    bot_logger.command("ajuda", user.id, user.username)
    
    help_text = """
📚 *Lista de Comandos*

🌤️ *Clima e Roupa*
/clima - Ver clima atual de SP e RJ
/roupa - Recomendação de roupa para agora

🔮 *Tarot*
/tarot - Sortear uma carta de tarot

💊 *Saúde*
/remedios - Ver histórico de medicamentos do mês

⚙️ *Configurações*
/config - Menu de configurações
/start - Reiniciar bot e ver instruções

❓ *Ajuda*
/ajuda - Esta mensagem

━━━━━━━━━━━━━━━━━━━━

💡 *Sobre o Briefing Matinal:*
Todos os dias no horário configurado, você recebe:
• Previsão do tempo completa
• Sugestão de roupa
• Lembrete de medicamento
• Carta de tarot do dia
"""
    
    await update.message.reply_text(
        help_text,
        parse_mode=ParseMode.MARKDOWN
    )


async def weather_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handler do comando /clima.
    Mostra o clima atual de São Paulo e Rio de Janeiro.
    """
    user = update.effective_user
    bot_logger.command("clima", user.id, user.username)
    
    await update.message.reply_text("🔄 Buscando dados do clima...")
    
    try:
        sp_data, rj_data = await get_all_cities_weather()
        message = format_hourly_weather_message(sp_data, rj_data)
        
        # Salva no histórico
        for city_data in [sp_data, rj_data]:
            atual = city_data['atual']
            await db.save_weather(
                cidade=city_data['cidade'],
                temperatura=atual['temperatura'],
                sensacao_termica=atual['sensacao_termica'],
                condicao=atual['condicao'],
                umidade=atual['umidade'],
                chance_chuva=atual['chance_chuva']
            )
        
        await update.message.reply_text(message, parse_mode=ParseMode.MARKDOWN)
        
    except Exception as e:
        bot_logger.error(f"Erro ao buscar clima: {e}", exc_info=True)
        await update.message.reply_text(
            "❌ Não foi possível obter os dados do clima. "
            "Por favor, tente novamente em alguns minutos."
        )


async def clothing_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handler do comando /roupa.
    Gera recomendação de roupa baseada no clima atual.
    """
    user = update.effective_user
    chat_id = str(update.effective_chat.id)
    bot_logger.command("roupa", user.id, user.username)
    
    await update.message.reply_text("🔄 Analisando clima para recomendação...")
    
    try:
        # Obtém configuração do usuário para cidade
        config = await db.get_config(chat_id)
        cidade_key = config.get('cidade_roupa', Config.CIDADE_ROUPA) if config else Config.CIDADE_ROUPA
        
        # Obtém dados do clima
        api = WeatherAPI()
        try:
            weather_data = await api.get_complete_weather(cidade_key)
        finally:
            await api.close()
        
        atual = weather_data['atual']
        previsao = weather_data.get('previsao', [])
        
        # Obtém temperatura da tarde
        temp_tarde = get_afternoon_temperature(previsao)
        
        # Verifica dia de trânsito intenso
        traffic_day = is_high_traffic_day()
        
        # Gera recomendação
        recomendacao = get_clothing_recommendation(
            temperatura=atual['temperatura'],
            temp_tarde=temp_tarde,
            chance_chuva=atual['chance_chuva'],
            is_traffic_day=traffic_day
        )
        
        cidade_nome = weather_data['cidade']
        message = f"""
👔 *Recomendação de Roupa*
📍 Baseado no clima de {cidade_nome}

🌡️ *Agora:* {atual['temperatura']}°C ({atual['condicao']})
"""
        
        if temp_tarde:
            message += f"🌡️ *Tarde:* ~{temp_tarde:.0f}°C\n"
        
        message += f"🌧️ *Chance de chuva:* {atual['chance_chuva']}%\n"
        message += f"\n━━━━━━━━━━━━━━━━━━━━\n\n{recomendacao}"
        
        await update.message.reply_text(message, parse_mode=ParseMode.MARKDOWN)
        
    except Exception as e:
        bot_logger.error(f"Erro ao gerar recomendação de roupa: {e}", exc_info=True)
        await update.message.reply_text(
            "❌ Não foi possível gerar a recomendação. "
            "Por favor, tente novamente."
        )


async def tarot_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handler do comando /tarot.
    Sorteia uma carta de tarot.
    """
    user = update.effective_user
    bot_logger.command("tarot", user.id, user.username)
    
    try:
        # Obtém cartas recentes para evitar repetição
        recent_cards = await db.get_recent_tarot_cards(Config.TAROT_HISTORY_DAYS)
        
        # Sorteia uma carta
        card = tarot_deck.get_random_card(exclude_cards=recent_cards)
        
        # Salva no histórico
        await db.save_tarot_card(card['nome'], card['significado'])
        
        # Formata e envia mensagem
        message = format_tarot_message(card)
        
        await update.message.reply_text(message, parse_mode=ParseMode.MARKDOWN)
        
    except Exception as e:
        bot_logger.error(f"Erro ao sortear tarot: {e}", exc_info=True)
        await update.message.reply_text(
            "❌ Não foi possível sortear a carta. "
            "Por favor, tente novamente."
        )


async def medicine_history_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handler do comando /remedios.
    Mostra o histórico de medicamentos do mês.
    """
    user = update.effective_user
    bot_logger.command("remedios", user.id, user.username)
    
    try:
        # Obtém histórico do mês atual
        history = await db.get_medicine_history()
        
        if not history:
            await update.message.reply_text(
                "📊 *Histórico de Medicamentos*\n\n"
                "Nenhum registro encontrado para este mês.",
                parse_mode=ParseMode.MARKDOWN
            )
            return
        
        # Conta confirmados e não confirmados
        confirmados = sum(1 for h in history if h['confirmado'])
        total = len(history)
        
        # Monta mensagem
        message = f"""
📊 *Histórico de Medicamentos*
📅 {format_date()}

✅ Confirmados: {confirmados} dias
📋 Total de registros: {total} dias

━━━━━━━━━━━━━━━━━━━━

"""
        
        # Lista os últimos 10 registros
        for record in history[-10:]:
            data = record['data']
            confirmado = record['confirmado']
            horario = record.get('horario_confirmacao', '')
            
            if confirmado:
                horario_str = ""
                if horario:
                    try:
                        dt = datetime.fromisoformat(horario) if isinstance(horario, str) else horario
                        horario_str = f" às {dt.strftime('%H:%M')}"
                    except:
                        pass
                message += f"✅ {data}{horario_str}\n"
            else:
                message += f"❌ {data}\n"
        
        if len(history) > 10:
            message += f"\n_...e mais {len(history) - 10} registros_"
        
        await update.message.reply_text(message, parse_mode=ParseMode.MARKDOWN)
        
    except Exception as e:
        bot_logger.error(f"Erro ao buscar histórico de remédios: {e}", exc_info=True)
        await update.message.reply_text(
            "❌ Não foi possível obter o histórico. "
            "Por favor, tente novamente."
        )


async def config_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handler do comando /config.
    Mostra menu de configurações.
    """
    user = update.effective_user
    chat_id = str(update.effective_chat.id)
    bot_logger.command("config", user.id, user.username)
    
    try:
        # Obtém configuração atual
        config = await db.get_config(chat_id)
        
        if not config:
            await db.create_or_update_config(chat_id)
            config = await db.get_config(chat_id)
        
        # Monta mensagem com configuração atual
        message = f"""
⚙️ *Configurações Atuais*

📅 *Horário do Briefing:* {config['horario_briefing']}
💊 *Primeiro Lembrete Remédio:* {config['horario_remedio']}
⏰ *Limite Lembrete Remédio:* {config['horario_limite_remedio']}
🚗 *Horário Saída Trabalho:* {config['horario_saida_trabalho']}
📍 *Cidade para Roupa:* {config['cidade_roupa'].replace('_', ' ').title()}

━━━━━━━━━━━━━━━━━━━━

Escolha o que deseja configurar:
"""
        
        # Cria teclado inline
        keyboard = [
            [
                InlineKeyboardButton("📅 Briefing", callback_data="config_briefing"),
                InlineKeyboardButton("💊 Remédio", callback_data="config_remedio"),
            ],
            [
                InlineKeyboardButton("⏰ Limite Remédio", callback_data="config_limite_remedio"),
                InlineKeyboardButton("🚗 Saída", callback_data="config_saida"),
            ],
            [
                InlineKeyboardButton("📍 Cidade SP", callback_data="config_cidade_sp"),
                InlineKeyboardButton("📍 Cidade RJ", callback_data="config_cidade_rj"),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            message,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=reply_markup
        )
        
    except Exception as e:
        bot_logger.error(f"Erro ao mostrar configurações: {e}", exc_info=True)
        await update.message.reply_text(
            "❌ Não foi possível carregar as configurações. "
            "Por favor, tente novamente."
        )


# Importa datetime para o histórico
from datetime import datetime
