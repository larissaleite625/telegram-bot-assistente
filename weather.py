# Bot Assistente Telegram - Módulo de Clima
# Integração com OpenWeatherMap API

import aiohttp
import asyncio
from typing import Dict, Any, Optional, Tuple
from datetime import datetime

from config import Config, WEATHER_EMOJIS
from utils.logger import get_logger

logger = get_logger(__name__)


class WeatherAPI:
    """
    Classe para integração com a API do OpenWeatherMap.
    Suporta retry com backoff exponencial.
    """
    
    def __init__(self):
        self.api_key = Config.OPENWEATHER_API_KEY
        self.base_url = Config.OPENWEATHER_BASE_URL
        self.units = Config.OPENWEATHER_UNITS
        self.lang = Config.OPENWEATHER_LANG
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Obtém ou cria a sessão HTTP."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session
    
    async def close(self) -> None:
        """Fecha a sessão HTTP."""
        if self._session and not self._session.closed:
            await self._session.close()
    
    async def _make_request(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Faz uma requisição à API com retry e backoff exponencial.
        
        Args:
            endpoint: Endpoint da API (ex: 'weather', 'forecast')
            params: Parâmetros da requisição
            
        Returns:
            Dados JSON da resposta
            
        Raises:
            Exception: Se todas as tentativas falharem
        """
        url = f"{self.base_url}/{endpoint}"
        params['appid'] = self.api_key
        params['units'] = self.units
        params['lang'] = self.lang
        
        session = await self._get_session()
        last_error = None
        
        for attempt in range(Config.MAX_RETRIES):
            try:
                async with session.get(url, params=params, timeout=10) as response:
                    if response.status == 200:
                        return await response.json()
                    elif response.status == 401:
                        raise Exception("API key inválida")
                    elif response.status == 429:
                        # Rate limit - espera mais tempo
                        wait_time = Config.RETRY_DELAY_BASE * (2 ** (attempt + 2))
                        logger.warning(f"Rate limit atingido, aguardando {wait_time}s")
                        await asyncio.sleep(wait_time)
                    else:
                        raise Exception(f"Erro HTTP {response.status}")
                        
            except asyncio.TimeoutError:
                last_error = "Timeout na requisição"
                logger.warning(f"Timeout (tentativa {attempt + 1}/{Config.MAX_RETRIES})")
            except aiohttp.ClientError as e:
                last_error = str(e)
                logger.warning(f"Erro de conexão (tentativa {attempt + 1}): {e}")
            except Exception as e:
                last_error = str(e)
                logger.error(f"Erro na requisição: {e}")
            
            # Backoff exponencial
            if attempt < Config.MAX_RETRIES - 1:
                wait_time = Config.RETRY_DELAY_BASE * (2 ** attempt)
                await asyncio.sleep(wait_time)
        
        raise Exception(f"Falha após {Config.MAX_RETRIES} tentativas: {last_error}")
    
    async def get_current_weather(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Obtém o clima atual de uma localização.
        
        Args:
            lat: Latitude
            lon: Longitude
            
        Returns:
            Dados do clima atual
        """
        data = await self._make_request('weather', {'lat': lat, 'lon': lon})
        
        return {
            'temperatura': round(data['main']['temp'], 1),
            'sensacao_termica': round(data['main']['feels_like'], 1),
            'umidade': data['main']['humidity'],
            'condicao': data['weather'][0]['description'],
            'condicao_id': data['weather'][0]['main'].lower(),
            'vento': round(data['wind']['speed'] * 3.6, 1),  # m/s para km/h
            'chance_chuva': 0  # Atualizado pelo forecast
        }
    
    async def get_forecast(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Obtém a previsão do tempo para os próximos dias.
        
        Args:
            lat: Latitude
            lon: Longitude
            
        Returns:
            Dados da previsão
        """
        data = await self._make_request('forecast', {'lat': lat, 'lon': lon})
        
        # Processa os próximos períodos (a cada 3h)
        forecasts = []
        for item in data['list'][:8]:  # Próximas 24h
            forecasts.append({
                'datetime': item['dt_txt'],
                'temperatura': round(item['main']['temp'], 1),
                'condicao': item['weather'][0]['description'],
                'chance_chuva': round(item.get('pop', 0) * 100)  # Probability of precipitation
            })
        
        return {
            'forecasts': forecasts,
            'cidade': data['city']['name']
        }
    
    async def get_complete_weather(self, city_key: str) -> Dict[str, Any]:
        """
        Obtém clima atual e previsão completos para uma cidade.
        
        Args:
            city_key: Chave da cidade em Config.CITIES
            
        Returns:
            Dados completos do clima
        """
        if city_key not in Config.CITIES:
            raise ValueError(f"Cidade desconhecida: {city_key}")
        
        city = Config.CITIES[city_key]
        lat, lon = city['lat'], city['lon']
        
        # Busca clima atual e previsão em paralelo
        current, forecast = await asyncio.gather(
            self.get_current_weather(lat, lon),
            self.get_forecast(lat, lon)
        )
        
        # Adiciona chance de chuva do forecast
        if forecast['forecasts']:
            current['chance_chuva'] = forecast['forecasts'][0]['chance_chuva']
        
        return {
            'cidade': city['name'],
            'cidade_key': city_key,
            'emoji': city['emoji'],
            'atual': current,
            'previsao': forecast['forecasts']
        }


def get_weather_emoji(condicao: str) -> str:
    """
    Retorna o emoji correspondente à condição climática.
    
    Args:
        condicao: Descrição da condição climática
        
    Returns:
        Emoji correspondente
    """
    condicao_lower = condicao.lower()
    
    for key, emoji in WEATHER_EMOJIS.items():
        if key in condicao_lower:
            return emoji
    
    # Fallback
    if 'rain' in condicao_lower or 'chuva' in condicao_lower:
        return '🌧️'
    elif 'cloud' in condicao_lower or 'nuvem' in condicao_lower or 'nublado' in condicao_lower:
        return '☁️'
    elif 'sun' in condicao_lower or 'clear' in condicao_lower or 'sol' in condicao_lower or 'limpo' in condicao_lower:
        return '☀️'
    
    return '🌡️'


def format_weather_update(weather_data: Dict[str, Any]) -> str:
    """
    Formata os dados do clima para exibição na atualização horária.
    
    Args:
        weather_data: Dados do clima de get_complete_weather
        
    Returns:
        Mensagem formatada
    """
    atual = weather_data['atual']
    emoji = weather_data['emoji']
    nome = weather_data['cidade']
    weather_emoji = get_weather_emoji(atual['condicao'])
    
    return (
        f"{emoji} {nome}\n"
        f"🌡️ {atual['temperatura']}°C (sensação {atual['sensacao_termica']}°C)\n"
        f"{weather_emoji} {atual['condicao'].capitalize()}\n"
        f"💧 Umidade: {atual['umidade']}%\n"
        f"🌧️ Chance de chuva: {atual['chance_chuva']}%"
    )


def format_weather_brief(weather_data: Dict[str, Any]) -> str:
    """
    Formata os dados do clima para o briefing matinal (versão resumida).
    
    Args:
        weather_data: Dados do clima de get_complete_weather
        
    Returns:
        Mensagem formatada resumida
    """
    atual = weather_data['atual']
    nome = weather_data['cidade']
    weather_emoji = get_weather_emoji(atual['condicao'])
    
    msg = f"{nome}: {atual['temperatura']}°C, {atual['condicao']}"
    
    if atual['chance_chuva'] > 0:
        msg += f", {atual['chance_chuva']}% chance de chuva"
    
    return msg


async def get_all_cities_weather() -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Obtém o clima de São Paulo e Rio de Janeiro.
    
    Returns:
        Tupla com dados de SP e RJ
    """
    api = WeatherAPI()
    try:
        sp_weather = await api.get_complete_weather('sao_paulo')
        rj_weather = await api.get_complete_weather('rio_de_janeiro')
        return sp_weather, rj_weather
    finally:
        await api.close()


def format_hourly_weather_message(sp_data: Dict[str, Any], rj_data: Dict[str, Any]) -> str:
    """
    Formata a mensagem de atualização horária de clima.
    
    Args:
        sp_data: Dados de São Paulo
        rj_data: Dados do Rio de Janeiro
        
    Returns:
        Mensagem formatada completa
    """
    now = datetime.now()
    hora = now.strftime("%H:%M")
    
    return (
        f"🕐 *Atualização de Clima - {hora}*\n\n"
        f"{format_weather_update(sp_data)}\n\n"
        f"{format_weather_update(rj_data)}"
    )


# Instância global da API
weather_api = WeatherAPI()
