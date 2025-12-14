# Bot Assistente Telegram - Agendador de Tarefas
# Configuração do APScheduler para tarefas automáticas

import asyncio
from datetime import datetime, time, timedelta
from typing import Optional, Callable, Awaitable
import pytz

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode

from config import Config
from database import db
from weather import get_all_cities_weather, format_weather_brief, format_hourly_weather_message, WeatherAPI
from tarot import tarot_deck, format_tarot_brief
from utils import (
    bot_logger,
    format_date,
    format_weekday,
    is_high_traffic_day,
    get_clothing_recommendation,
    get_afternoon_temperature,
    get_greeting,
    get_motivational_message,
    parse_time,
)


class BotScheduler:
    """
    Gerenciador de tarefas agendadas do bot.
    Utiliza APScheduler para agendamentos assíncronos.
    """
    
    def __init__(self, bot: Bot):
        """
        Inicializa o agendador.
        
        Args:
            bot: Instância do bot do Telegram
        """
        self.bot = bot
        self.scheduler = AsyncIOScheduler(timezone=Config.TIMEZONE)
        self._medicine_reminder_job_id = "medicine_reminder"
    
    async def start(self) -> None:
        """Inicia o agendador e configura as tarefas."""
        bot_logger.info("Iniciando agendador de tarefas...")
        
        # Obtém configuração do chat
        config = await db.get_config(Config.CHAT_ID)
        if not config:
            await db.create_or_update_config(Config.CHAT_ID)
            config = await db.get_config(Config.CHAT_ID)
        
        # Agenda o briefing matinal
        briefing_time = parse_time(config.get('horario_briefing', Config.DEFAULT_HORARIO_BRIEFING))
        if briefing_time:
            self.scheduler.add_job(
                self._send_morning_briefing,
                CronTrigger(hour=briefing_time.hour, minute=briefing_time.minute),
                id="morning_briefing",
                replace_existing=True
            )
            bot_logger.info(f"Briefing matinal agendado para {briefing_time.strftime('%H:%M')}")
        
        # Agenda lembrete de remédio (a cada hora entre horário inicial e limite)
        medicine_time = parse_time(config.get('horario_remedio', Config.DEFAULT_HORARIO_REMEDIO))
        if medicine_time:
            self.scheduler.add_job(
                self._send_medicine_reminder,
                CronTrigger(hour=medicine_time.hour, minute=medicine_time.minute),
                id=self._medicine_reminder_job_id,
                replace_existing=True
            )
            bot_logger.info(f"Lembrete de remédio agendado para {medicine_time.strftime('%H:%M')}")
        
        # Agenda atualização de clima a cada hora
        self.scheduler.add_job(
            self._send_weather_update,
            IntervalTrigger(minutes=Config.WEATHER_UPDATE_INTERVAL),
            id="weather_update",
            replace_existing=True
        )
        bot_logger.info(f"Atualização de clima agendada a cada {Config.WEATHER_UPDATE_INTERVAL} minutos")
        
        # Inicia o scheduler
        self.scheduler.start()
        bot_logger.info("Agendador iniciado com sucesso!")
    
    async def stop(self) -> None:
        """Para o agendador."""
        bot_logger.info("Parando agendador...")
        self.scheduler.shutdown(wait=False)
    
    async def _send_morning_briefing(self) -> None:
        """Envia o briefing matinal completo."""
        bot_logger.scheduled_task("morning_briefing", "iniciando")
        
        try:
            chat_id = Config.CHAT_ID
            config = await db.get_config(chat_id)
            cidade_key = config.get('cidade_roupa', Config.CIDADE_ROUPA) if config else Config.CIDADE_ROUPA
            
            # 1. Obtém dados do clima
            try:
                sp_data, rj_data = await get_all_cities_weather()
                climate_ok = True
            except Exception as e:
                bot_logger.error(f"Erro ao obter clima: {e}")
                climate_ok = False
                sp_data = rj_data = None
            
            # 2. Sorteia carta de tarot (se ainda não sorteou hoje)
            today_card = await db.get_today_tarot()
            if not today_card:
                recent_cards = await db.get_recent_tarot_cards(Config.TAROT_HISTORY_DAYS)
                card = tarot_deck.get_random_card(exclude_cards=recent_cards)
                await db.save_tarot_card(card['nome'], card['significado'])
            else:
                card = {'nome': today_card['carta_nome'], 'significado': today_card['carta_mensagem']}
            
            # 3. Monta mensagem
            greeting = get_greeting()
            date_str = format_date()
            weekday = format_weekday()
            
            message = f"{greeting}! Aqui está seu briefing de *{date_str}*\n\n"
            
            # Clima
            message += "🌡️ *CLIMA*\n"
            if climate_ok:
                message += f"{format_weather_brief(sp_data)}\n"
                message += f"{format_weather_brief(rj_data)}\n"
            else:
                message += "_Não foi possível obter dados do clima_\n"
            
            # Roupa
            message += "\n👔 *ROUPA SUGERIDA*\n"
            if climate_ok:
                # Usa a cidade configurada
                weather_for_clothes = sp_data if cidade_key == 'sao_paulo' else rj_data
                atual = weather_for_clothes['atual']
                previsao = weather_for_clothes.get('previsao', [])
                temp_tarde = get_afternoon_temperature(previsao)
                
                recomendacao = get_clothing_recommendation(
                    temperatura=atual['temperatura'],
                    temp_tarde=temp_tarde,
                    chance_chuva=atual['chance_chuva'],
                    is_traffic_day=is_high_traffic_day()
                )
                message += f"_Baseado em {weather_for_clothes['cidade']}_\n"
                message += f"{recomendacao}\n"
            else:
                message += "_Não foi possível gerar recomendação_\n"
            
            # Tarot
            message += f"\n🔮 *CARTA DO DIA*\n"
            message += f"{format_tarot_brief(card)}\n"
            
            message += "\nTenha um ótimo dia! ✨"
            
            # Envia mensagem
            await self.bot.send_message(
                chat_id=chat_id,
                text=message,
                parse_mode=ParseMode.MARKDOWN
            )
            
            bot_logger.scheduled_task("morning_briefing", "concluído")
            
            # Cria entrada de remédio para hoje
            await db.create_medicine_entry_if_not_exists()
            
        except Exception as e:
            bot_logger.error(f"Erro no briefing matinal: {e}", exc_info=True)
    
    async def _send_medicine_reminder(self) -> None:
        """Envia lembrete de medicamento."""
        bot_logger.scheduled_task("medicine_reminder", "verificando")
        
        try:
            chat_id = Config.CHAT_ID
            
            # Verifica se já tomou o remédio hoje
            if await db.check_medicine_taken_today():
                bot_logger.info("Remédio já confirmado hoje, pulando lembrete")
                return
            
            # Verifica se está dentro do horário limite
            config = await db.get_config(chat_id)
            limite_str = config.get('horario_limite_remedio', Config.DEFAULT_HORARIO_LIMITE_REMEDIO) if config else Config.DEFAULT_HORARIO_LIMITE_REMEDIO
            limite_time = parse_time(limite_str)
            
            tz = pytz.timezone(Config.TIMEZONE)
            now = datetime.now(tz).time()
            
            if limite_time and now > limite_time:
                bot_logger.info(f"Fora do horário de lembrete (limite: {limite_str})")
                return
            
            # Cria entrada se não existir
            await db.create_medicine_entry_if_not_exists()
            
            # Monta mensagem
            motivational = get_motivational_message()
            
            message = (
                "💊 *Lembrete de Medicamento*\n\n"
                "Não esqueça de tomar sua *Bupropiona*!\n\n"
                f"{motivational}"
            )
            
            # Botão de confirmação
            keyboard = [[
                InlineKeyboardButton("✅ Tomei", callback_data="medicine_confirm")
            ]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await self.bot.send_message(
                chat_id=chat_id,
                text=message,
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=reply_markup
            )
            
            bot_logger.scheduled_task("medicine_reminder", "enviado")
            
            # Agenda próximo lembrete em 1 hora (se ainda não tiver tomado)
            await self._schedule_next_medicine_reminder()
            
        except Exception as e:
            bot_logger.error(f"Erro no lembrete de remédio: {e}", exc_info=True)
    
    async def _schedule_next_medicine_reminder(self) -> None:
        """Agenda o próximo lembrete de remédio em 1 hora."""
        try:
            config = await db.get_config(Config.CHAT_ID)
            limite_str = config.get('horario_limite_remedio', Config.DEFAULT_HORARIO_LIMITE_REMEDIO) if config else Config.DEFAULT_HORARIO_LIMITE_REMEDIO
            limite_time = parse_time(limite_str)
            
            if not limite_time:
                return
            
            tz = pytz.timezone(Config.TIMEZONE)
            now = datetime.now(tz)
            next_reminder = now + timedelta(hours=1)
            
            # Só agenda se o próximo lembrete estiver antes do limite
            if next_reminder.time() <= limite_time:
                # Remove job anterior se existir
                job_id = f"{self._medicine_reminder_job_id}_next"
                try:
                    self.scheduler.remove_job(job_id)
                except:
                    pass
                
                self.scheduler.add_job(
                    self._send_medicine_reminder,
                    'date',
                    run_date=next_reminder,
                    id=job_id,
                    replace_existing=True
                )
                bot_logger.info(f"Próximo lembrete de remédio agendado para {next_reminder.strftime('%H:%M')}")
                
        except Exception as e:
            bot_logger.error(f"Erro ao agendar próximo lembrete: {e}")
    
    async def _send_weather_update(self) -> None:
        """Envia atualização horária do clima."""
        bot_logger.scheduled_task("weather_update", "iniciando")
        
        try:
            chat_id = Config.CHAT_ID
            
            # Obtém dados do clima
            sp_data, rj_data = await get_all_cities_weather()
            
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
            
            # Formata e envia mensagem
            message = format_hourly_weather_message(sp_data, rj_data)
            
            await self.bot.send_message(
                chat_id=chat_id,
                text=message,
                parse_mode=ParseMode.MARKDOWN
            )
            
            bot_logger.scheduled_task("weather_update", "concluído")
            
        except Exception as e:
            bot_logger.error(f"Erro na atualização de clima: {e}", exc_info=True)
    
    async def reload_schedules(self) -> None:
        """Recarrega os agendamentos com as configurações atuais."""
        bot_logger.info("Recarregando agendamentos...")
        
        # Para todos os jobs existentes
        for job in self.scheduler.get_jobs():
            if job.id not in ['weather_update']:  # Mantém atualização de clima
                self.scheduler.remove_job(job.id)
        
        # Reconfigura
        config = await db.get_config(Config.CHAT_ID)
        if not config:
            return
        
        # Reagenda briefing
        briefing_time = parse_time(config.get('horario_briefing', Config.DEFAULT_HORARIO_BRIEFING))
        if briefing_time:
            self.scheduler.add_job(
                self._send_morning_briefing,
                CronTrigger(hour=briefing_time.hour, minute=briefing_time.minute),
                id="morning_briefing",
                replace_existing=True
            )
        
        # Reagenda remédio
        medicine_time = parse_time(config.get('horario_remedio', Config.DEFAULT_HORARIO_REMEDIO))
        if medicine_time:
            self.scheduler.add_job(
                self._send_medicine_reminder,
                CronTrigger(hour=medicine_time.hour, minute=medicine_time.minute),
                id=self._medicine_reminder_job_id,
                replace_existing=True
            )
        
        bot_logger.info("Agendamentos recarregados!")


# Instância global do scheduler (inicializada no bot.py)
bot_scheduler: Optional[BotScheduler] = None
