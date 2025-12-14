# Bot Assistente Telegram - Funções Auxiliares
# Utilitários diversos para o bot

from datetime import datetime, date, time
from typing import Optional, Tuple
import pytz

from config import (
    Config, 
    DIAS_TRANSITO_INTENSO,
    TEMP_MUITO_FRIO,
    TEMP_FRIO,
    TEMP_AGRADAVEL,
    TEMP_QUENTE,
    TEMP_MUITO_QUENTE,
    RAIN_CHANCE_THRESHOLD
)


def get_brazil_timezone():
    """Retorna o objeto timezone do Brasil."""
    return pytz.timezone(Config.TIMEZONE)


def get_current_datetime() -> datetime:
    """Retorna a data/hora atual no fuso horário configurado."""
    tz = get_brazil_timezone()
    return datetime.now(tz)


def get_current_date() -> date:
    """Retorna a data atual no fuso horário configurado."""
    return get_current_datetime().date()


def get_current_time() -> time:
    """Retorna a hora atual no fuso horário configurado."""
    return get_current_datetime().time()


def format_date(dt: date = None) -> str:
    """
    Formata uma data para exibição.
    
    Args:
        dt: Data a formatar (padrão: hoje)
        
    Returns:
        Data formatada (ex: "14 de dezembro de 2024")
    """
    if dt is None:
        dt = get_current_date()
    
    meses = [
        '', 'janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho',
        'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'
    ]
    
    return f"{dt.day} de {meses[dt.month]} de {dt.year}"


def format_weekday(dt: date = None) -> str:
    """
    Retorna o nome do dia da semana.
    
    Args:
        dt: Data (padrão: hoje)
        
    Returns:
        Nome do dia da semana em português
    """
    if dt is None:
        dt = get_current_date()
    
    dias = [
        'segunda-feira', 'terça-feira', 'quarta-feira', 
        'quinta-feira', 'sexta-feira', 'sábado', 'domingo'
    ]
    
    return dias[dt.weekday()]


def is_high_traffic_day(dt: date = None) -> bool:
    """
    Verifica se é um dia de trânsito intenso.
    
    Args:
        dt: Data a verificar (padrão: hoje)
        
    Returns:
        True se for segunda, terça ou quarta
    """
    if dt is None:
        dt = get_current_date()
    
    return dt.weekday() in DIAS_TRANSITO_INTENSO


def parse_time(time_str: str) -> Optional[time]:
    """
    Converte string de horário para objeto time.
    
    Args:
        time_str: Horário no formato HH:MM
        
    Returns:
        Objeto time ou None se inválido
    """
    try:
        parts = time_str.strip().split(':')
        if len(parts) == 2:
            hour = int(parts[0])
            minute = int(parts[1])
            if 0 <= hour <= 23 and 0 <= minute <= 59:
                return time(hour, minute)
    except (ValueError, AttributeError):
        pass
    
    return None


def time_to_str(t: time) -> str:
    """
    Converte objeto time para string HH:MM.
    
    Args:
        t: Objeto time
        
    Returns:
        String no formato HH:MM
    """
    return t.strftime("%H:%M")


def is_time_between(check_time: time, start_time: time, end_time: time) -> bool:
    """
    Verifica se um horário está entre dois outros.
    
    Args:
        check_time: Horário a verificar
        start_time: Início do intervalo
        end_time: Fim do intervalo
        
    Returns:
        True se o horário está no intervalo
    """
    if start_time <= end_time:
        return start_time <= check_time <= end_time
    else:
        # Intervalo atravessa a meia-noite
        return check_time >= start_time or check_time <= end_time


def get_clothing_recommendation(
    temperatura: float,
    temp_tarde: float = None,
    chance_chuva: int = 0,
    is_traffic_day: bool = False
) -> str:
    """
    Gera recomendação de roupa baseada nas condições climáticas.
    
    Args:
        temperatura: Temperatura atual em °C
        temp_tarde: Temperatura prevista para a tarde (opcional)
        chance_chuva: Chance de chuva em %
        is_traffic_day: Se é dia de trânsito intenso
        
    Returns:
        Texto com a recomendação de roupa
    """
    recomendacoes = []
    
    # Alerta de trânsito
    if is_traffic_day:
        weekday = format_weekday()
        recomendacoes.append(
            f"Hoje é {weekday} - trânsito mais intenso, considere sair 15 minutos mais cedo."
        )
    
    # Análise de temperatura
    if temperatura < TEMP_MUITO_FRIO:
        recomendacoes.append(
            "🥶 Está bem frio! Use casaco pesado, cachecol e roupas quentes."
        )
    elif temperatura < TEMP_FRIO:
        recomendacoes.append(
            "❄️ Temperatura fria. Recomendo casaco ou blusa de frio e calça comprida."
        )
    elif temperatura < TEMP_AGRADAVEL:
        recomendacoes.append(
            "🌤️ Temperatura amena. Uma blusa leve ou camisa de manga é suficiente."
        )
    elif temperatura < TEMP_QUENTE:
        recomendacoes.append(
            "☀️ Temperatura agradável. Roupa leve e confortável."
        )
    elif temperatura < TEMP_MUITO_QUENTE:
        recomendacoes.append(
            "🔥 Está quente! Use roupas leves, cores claras e tecidos respiráveis."
        )
    else:
        recomendacoes.append(
            "🥵 Muito calor! Roupas bem leves, protetor solar e hidrate-se bastante."
        )
    
    # Variação de temperatura manhã/tarde
    if temp_tarde is not None:
        diferenca = temp_tarde - temperatura
        if abs(diferenca) >= 5:
            if diferenca > 0:
                recomendacoes.append(
                    f"📈 A temperatura deve subir para {temp_tarde:.0f}°C à tarde. "
                    "Leve uma muda mais leve ou vista camadas que possam ser removidas."
                )
            else:
                recomendacoes.append(
                    f"📉 A temperatura deve cair para {temp_tarde:.0f}°C à tarde. "
                    "Leve um agasalho para a volta."
                )
    
    # Chuva
    if chance_chuva >= RAIN_CHANCE_THRESHOLD:
        if chance_chuva >= 70:
            recomendacoes.append(
                "🌧️ Alta chance de chuva! Leve guarda-chuva e use sapato fechado impermeável."
            )
        else:
            recomendacoes.append(
                "🌦️ Possibilidade de chuva. Recomendo levar um guarda-chuva por precaução."
            )
    
    # Sugestão final para ar-condicionado
    if temperatura > TEMP_AGRADAVEL:
        recomendacoes.append(
            "💨 Considere levar um casaco leve para ambientes com ar-condicionado."
        )
    
    return "\n".join(recomendacoes)


def get_afternoon_temperature(forecasts: list) -> Optional[float]:
    """
    Obtém a temperatura prevista para a tarde dos dados de previsão.
    
    Args:
        forecasts: Lista de previsões do weather.py
        
    Returns:
        Temperatura da tarde ou None se não disponível
    """
    for forecast in forecasts:
        dt_str = forecast.get('datetime', '')
        try:
            # Formato: "2024-12-14 15:00:00"
            dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
            # Considera tarde entre 14h e 18h
            if 14 <= dt.hour <= 18:
                return forecast.get('temperatura')
        except (ValueError, TypeError):
            continue
    
    return None


def get_greeting() -> str:
    """
    Retorna uma saudação baseada na hora do dia.
    
    Returns:
        Saudação apropriada
    """
    hora = get_current_datetime().hour
    
    if hora < 12:
        return "☀️ Bom dia"
    elif hora < 18:
        return "🌤️ Boa tarde"
    else:
        return "🌙 Boa noite"


def get_motivational_message() -> str:
    """
    Retorna uma mensagem motivacional aleatória para o lembrete de remédio.
    
    Returns:
        Mensagem motivacional
    """
    import random
    
    messages = [
        "Você está cuidando de você, e isso é incrível! 💪",
        "Cada dia é uma nova oportunidade. Cuide de si! 🌟",
        "Lembre-se: sua saúde é sua maior riqueza. 💎",
        "Você merece se sentir bem. Continue assim! 🌈",
        "Um pequeno gesto de autocuidado faz toda a diferença. 🌺",
        "Parabéns por priorizar sua saúde! 🏆",
        "Você é forte e está fazendo o certo. 💫",
        "Cuide de você hoje para um amanhã melhor. 🌻",
    ]
    
    return random.choice(messages)


def escape_markdown(text: str) -> str:
    """
    Escapa caracteres especiais do Markdown do Telegram.
    
    Args:
        text: Texto a escapar
        
    Returns:
        Texto com caracteres especiais escapados
    """
    special_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
    for char in special_chars:
        text = text.replace(char, f'\\{char}')
    return text


def truncate_text(text: str, max_length: int = 200) -> str:
    """
    Trunca um texto se for muito longo.
    
    Args:
        text: Texto a truncar
        max_length: Comprimento máximo
        
    Returns:
        Texto truncado com "..." se necessário
    """
    if len(text) <= max_length:
        return text
    
    return text[:max_length].rsplit(' ', 1)[0] + "..."
