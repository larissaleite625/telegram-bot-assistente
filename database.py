# Bot Assistente Telegram - Banco de Dados
# Gerenciamento do SQLite com aiosqlite

import aiosqlite
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any
from pathlib import Path

from config import Config


class Database:
    """
    Classe para gerenciamento do banco de dados SQLite.
    Utiliza aiosqlite para operações assíncronas.
    """
    
    def __init__(self, db_path: str = None):
        """
        Inicializa a conexão com o banco de dados.
        
        Args:
            db_path: Caminho para o arquivo do banco de dados
        """
        self.db_path = db_path or Config.DATABASE_PATH
        self._connection: Optional[aiosqlite.Connection] = None
    
    async def connect(self) -> None:
        """Estabelece conexão com o banco de dados."""
        # Garante que o diretório existe
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._connection = await aiosqlite.connect(self.db_path)
        self._connection.row_factory = aiosqlite.Row
        await self._create_tables()
    
    async def close(self) -> None:
        """Fecha a conexão com o banco de dados."""
        if self._connection:
            await self._connection.close()
            self._connection = None
    
    async def _create_tables(self) -> None:
        """Cria as tabelas necessárias se não existirem."""
        async with self._connection.cursor() as cursor:
            # Tabela de configurações
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS configuracoes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    horario_briefing TEXT DEFAULT '07:00',
                    horario_remedio TEXT DEFAULT '07:30',
                    horario_limite_remedio TEXT DEFAULT '09:30',
                    horario_saida_trabalho TEXT DEFAULT '08:00',
                    cidade_roupa TEXT DEFAULT 'sao_paulo',
                    chat_id TEXT UNIQUE
                )
            """)
            
            # Tabela de histórico de tarot
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS historico_tarot (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    data DATE NOT NULL,
                    carta_nome TEXT NOT NULL,
                    carta_mensagem TEXT,
                    UNIQUE(data)
                )
            """)
            
            # Tabela de histórico de remédios
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS historico_remedios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    data DATE NOT NULL,
                    horario_confirmacao DATETIME,
                    confirmado BOOLEAN DEFAULT FALSE,
                    UNIQUE(data)
                )
            """)
            
            # Tabela de histórico de clima
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS historico_clima (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    data_hora DATETIME NOT NULL,
                    cidade TEXT NOT NULL,
                    temperatura REAL,
                    sensacao_termica REAL,
                    condicao TEXT,
                    umidade INTEGER,
                    chance_chuva INTEGER
                )
            """)
            
            await self._connection.commit()
    
    # ========== CONFIGURAÇÕES ==========
    
    async def get_config(self, chat_id: str) -> Optional[Dict[str, Any]]:
        """
        Obtém as configurações de um usuário.
        
        Args:
            chat_id: ID do chat do usuário
            
        Returns:
            Dicionário com as configurações ou None se não existir
        """
        async with self._connection.cursor() as cursor:
            await cursor.execute(
                "SELECT * FROM configuracoes WHERE chat_id = ?",
                (chat_id,)
            )
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None
    
    async def create_or_update_config(
        self,
        chat_id: str,
        horario_briefing: str = None,
        horario_remedio: str = None,
        horario_limite_remedio: str = None,
        horario_saida_trabalho: str = None,
        cidade_roupa: str = None
    ) -> None:
        """
        Cria ou atualiza as configurações de um usuário.
        
        Args:
            chat_id: ID do chat do usuário
            horario_briefing: Horário do briefing matinal (HH:MM)
            horario_remedio: Horário do primeiro lembrete de remédio (HH:MM)
            horario_limite_remedio: Horário limite para lembretes (HH:MM)
            horario_saida_trabalho: Horário de saída para o trabalho (HH:MM)
            cidade_roupa: Cidade para recomendação de roupa
        """
        existing = await self.get_config(chat_id)
        
        if existing:
            # Atualiza apenas os campos fornecidos
            updates = []
            values = []
            
            if horario_briefing is not None:
                updates.append("horario_briefing = ?")
                values.append(horario_briefing)
            if horario_remedio is not None:
                updates.append("horario_remedio = ?")
                values.append(horario_remedio)
            if horario_limite_remedio is not None:
                updates.append("horario_limite_remedio = ?")
                values.append(horario_limite_remedio)
            if horario_saida_trabalho is not None:
                updates.append("horario_saida_trabalho = ?")
                values.append(horario_saida_trabalho)
            if cidade_roupa is not None:
                updates.append("cidade_roupa = ?")
                values.append(cidade_roupa)
            
            if updates:
                values.append(chat_id)
                async with self._connection.cursor() as cursor:
                    await cursor.execute(
                        f"UPDATE configuracoes SET {', '.join(updates)} WHERE chat_id = ?",
                        values
                    )
                    await self._connection.commit()
        else:
            # Cria nova configuração
            async with self._connection.cursor() as cursor:
                await cursor.execute(
                    """
                    INSERT INTO configuracoes 
                    (chat_id, horario_briefing, horario_remedio, horario_limite_remedio, 
                     horario_saida_trabalho, cidade_roupa)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        chat_id,
                        horario_briefing or Config.DEFAULT_HORARIO_BRIEFING,
                        horario_remedio or Config.DEFAULT_HORARIO_REMEDIO,
                        horario_limite_remedio or Config.DEFAULT_HORARIO_LIMITE_REMEDIO,
                        horario_saida_trabalho or Config.DEFAULT_HORARIO_SAIDA_TRABALHO,
                        cidade_roupa or Config.CIDADE_ROUPA
                    )
                )
                await self._connection.commit()
    
    # ========== HISTÓRICO DE TAROT ==========
    
    async def get_recent_tarot_cards(self, days: int = 7) -> List[str]:
        """
        Obtém as cartas sorteadas nos últimos dias.
        
        Args:
            days: Número de dias para buscar
            
        Returns:
            Lista com os nomes das cartas recentes
        """
        cutoff_date = date.today() - timedelta(days=days)
        async with self._connection.cursor() as cursor:
            await cursor.execute(
                "SELECT carta_nome FROM historico_tarot WHERE data >= ?",
                (cutoff_date.isoformat(),)
            )
            rows = await cursor.fetchall()
            return [row['carta_nome'] for row in rows]
    
    async def save_tarot_card(self, carta_nome: str, carta_mensagem: str) -> None:
        """
        Salva a carta do dia no histórico.
        
        Args:
            carta_nome: Nome da carta sorteada
            carta_mensagem: Mensagem/significado da carta
        """
        today = date.today().isoformat()
        async with self._connection.cursor() as cursor:
            await cursor.execute(
                """
                INSERT OR REPLACE INTO historico_tarot (data, carta_nome, carta_mensagem)
                VALUES (?, ?, ?)
                """,
                (today, carta_nome, carta_mensagem)
            )
            await self._connection.commit()
    
    async def get_today_tarot(self) -> Optional[Dict[str, Any]]:
        """
        Obtém a carta de tarot de hoje se já foi sorteada.
        
        Returns:
            Dicionário com dados da carta ou None
        """
        today = date.today().isoformat()
        async with self._connection.cursor() as cursor:
            await cursor.execute(
                "SELECT * FROM historico_tarot WHERE data = ?",
                (today,)
            )
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None
    
    # ========== HISTÓRICO DE REMÉDIOS ==========
    
    async def check_medicine_taken_today(self) -> bool:
        """
        Verifica se o remédio foi tomado hoje.
        
        Returns:
            True se o remédio foi confirmado hoje
        """
        today = date.today().isoformat()
        async with self._connection.cursor() as cursor:
            await cursor.execute(
                "SELECT confirmado FROM historico_remedios WHERE data = ?",
                (today,)
            )
            row = await cursor.fetchone()
            return row and row['confirmado']
    
    async def confirm_medicine(self) -> None:
        """Confirma que o remédio foi tomado hoje."""
        today = date.today().isoformat()
        now = datetime.now().isoformat()
        async with self._connection.cursor() as cursor:
            await cursor.execute(
                """
                INSERT OR REPLACE INTO historico_remedios 
                (data, horario_confirmacao, confirmado)
                VALUES (?, ?, TRUE)
                """,
                (today, now)
            )
            await self._connection.commit()
    
    async def get_medicine_history(self, month: int = None, year: int = None) -> List[Dict[str, Any]]:
        """
        Obtém o histórico de remédios de um mês.
        
        Args:
            month: Mês (1-12), padrão: mês atual
            year: Ano, padrão: ano atual
            
        Returns:
            Lista de registros do mês
        """
        if month is None:
            month = date.today().month
        if year is None:
            year = date.today().year
        
        # Calcula o primeiro e último dia do mês
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1)
        else:
            end_date = date(year, month + 1, 1)
        
        async with self._connection.cursor() as cursor:
            await cursor.execute(
                """
                SELECT * FROM historico_remedios 
                WHERE data >= ? AND data < ?
                ORDER BY data
                """,
                (start_date.isoformat(), end_date.isoformat())
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def create_medicine_entry_if_not_exists(self) -> None:
        """Cria entrada de remédio para hoje se não existir."""
        today = date.today().isoformat()
        async with self._connection.cursor() as cursor:
            await cursor.execute(
                """
                INSERT OR IGNORE INTO historico_remedios (data, confirmado)
                VALUES (?, FALSE)
                """,
                (today,)
            )
            await self._connection.commit()
    
    # ========== HISTÓRICO DE CLIMA ==========
    
    async def save_weather(
        self,
        cidade: str,
        temperatura: float,
        sensacao_termica: float,
        condicao: str,
        umidade: int,
        chance_chuva: int
    ) -> None:
        """
        Salva dados de clima no histórico.
        
        Args:
            cidade: Nome da cidade
            temperatura: Temperatura atual em °C
            sensacao_termica: Sensação térmica em °C
            condicao: Condição climática
            umidade: Umidade relativa em %
            chance_chuva: Chance de chuva em %
        """
        now = datetime.now().isoformat()
        async with self._connection.cursor() as cursor:
            await cursor.execute(
                """
                INSERT INTO historico_clima 
                (data_hora, cidade, temperatura, sensacao_termica, condicao, umidade, chance_chuva)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (now, cidade, temperatura, sensacao_termica, condicao, umidade, chance_chuva)
            )
            await self._connection.commit()
    
    async def get_last_weather(self, cidade: str) -> Optional[Dict[str, Any]]:
        """
        Obtém o último registro de clima de uma cidade.
        
        Args:
            cidade: Nome da cidade
            
        Returns:
            Dicionário com dados do clima ou None
        """
        async with self._connection.cursor() as cursor:
            await cursor.execute(
                """
                SELECT * FROM historico_clima 
                WHERE cidade = ? 
                ORDER BY data_hora DESC 
                LIMIT 1
                """,
                (cidade,)
            )
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None


# Instância global do banco de dados
db = Database()
