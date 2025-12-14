# Bot Assistente Telegram - Configurações
# Arquivo central de configuração do bot

import os
from dotenv import load_dotenv
from pathlib import Path

# Carrega variáveis de ambiente do arquivo .env
load_dotenv()


class Config:
    """
    Classe de configuração do bot.
    Centraliza todas as variáveis de ambiente e constantes do sistema.
    """
    
    # === Tokens e Chaves de API ===
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    OPENWEATHER_API_KEY: str = os.getenv("OPENWEATHER_API_KEY", "")
    CHAT_ID: str = os.getenv("CHAT_ID", "")
    
    # === Banco de Dados ===
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", "./bot_data.db")
    
    # === Logging ===
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "./logs/bot.log")
    
    # === Timezone ===
    TIMEZONE: str = os.getenv("TIMEZONE", "America/Sao_Paulo")
    
    # === Cidades para Previsão do Tempo ===
    CITIES: dict = {
        "sao_paulo": {
            "name": "São Paulo",
            "lat": -23.5505,
            "lon": -46.6333,
            "emoji": "🏙️"
        },
        "rio_de_janeiro": {
            "name": "Rio de Janeiro",
            "lat": -22.9068,
            "lon": -43.1729,
            "emoji": "🏖️"
        }
    }
    
    # === Cidade padrão para recomendação de roupa ===
    CIDADE_ROUPA: str = os.getenv("CIDADE_ROUPA", "sao_paulo")  # sao_paulo ou rio_de_janeiro
    
    # === Horários Padrão ===
    DEFAULT_HORARIO_BRIEFING: str = "07:00"
    DEFAULT_HORARIO_REMEDIO: str = "07:30"
    DEFAULT_HORARIO_LIMITE_REMEDIO: str = "09:30"  # Limite para lembrete de remédio
    DEFAULT_HORARIO_SAIDA_TRABALHO: str = "08:00"
    
    # === OpenWeatherMap API ===
    OPENWEATHER_BASE_URL: str = "https://api.openweathermap.org/data/2.5"
    OPENWEATHER_UNITS: str = "metric"  # Celsius
    OPENWEATHER_LANG: str = "pt_br"
    
    # === Retry Configuration ===
    MAX_RETRIES: int = 3
    RETRY_DELAY_BASE: float = 1.0  # Segundos (backoff exponencial)
    
    # === Tarot ===
    TAROT_CSV_PATH: str = os.getenv(
        "TAROT_CSV_PATH", 
        str(Path(__file__).parent / "data" / "TAROT - TODAS.csv")
    )
    TAROT_HISTORY_DAYS: int = 7  # Dias para evitar repetição de cartas
    
    # === Intervalo de Atualização de Clima (em minutos) ===
    WEATHER_UPDATE_INTERVAL: int = 60  # 1 hora
    
    # === Intervalo de Lembrete de Remédio (em minutos) ===
    MEDICINE_REMINDER_INTERVAL: int = 60  # 1 hora
    
    @classmethod
    def validate(cls) -> list[str]:
        """
        Valida as configurações obrigatórias.
        
        Returns:
            Lista de erros de validação (vazia se tudo OK)
        """
        errors = []
        
        if not cls.TELEGRAM_BOT_TOKEN:
            errors.append("TELEGRAM_BOT_TOKEN não configurado")
        
        if not cls.OPENWEATHER_API_KEY:
            errors.append("OPENWEATHER_API_KEY não configurado")
        
        if not cls.CHAT_ID:
            errors.append("CHAT_ID não configurado")
        
        return errors
    
    @classmethod
    def is_valid(cls) -> bool:
        """
        Verifica se todas as configurações obrigatórias estão definidas.
        
        Returns:
            True se válido, False caso contrário
        """
        return len(cls.validate()) == 0


# Constantes para emojis de condição climática
WEATHER_EMOJIS = {
    "clear": "☀️",
    "clouds": "☁️",
    "few clouds": "🌤️",
    "scattered clouds": "⛅",
    "broken clouds": "🌥️",
    "overcast clouds": "☁️",
    "rain": "🌧️",
    "light rain": "🌦️",
    "moderate rain": "🌧️",
    "heavy rain": "⛈️",
    "thunderstorm": "⛈️",
    "snow": "❄️",
    "mist": "🌫️",
    "fog": "🌫️",
    "haze": "🌫️",
    "drizzle": "🌦️",
}

# Dias da semana com trânsito mais intenso (segunda=0, terça=1, quarta=2)
DIAS_TRANSITO_INTENSO = [0, 1, 2]  # Segunda, Terça, Quarta

# Limites de temperatura para recomendações de roupa
TEMP_MUITO_FRIO = 15  # °C
TEMP_FRIO = 18  # °C
TEMP_AGRADAVEL = 22  # °C
TEMP_QUENTE = 25  # °C
TEMP_MUITO_QUENTE = 30  # °C

# Limite de chance de chuva para alertar
RAIN_CHANCE_THRESHOLD = 30  # %
