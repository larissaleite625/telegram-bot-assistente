# Bot Assistente Telegram - Módulo de Tarot
# Leitura do CSV e sorteio de cartas

import csv
import random
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import date

from config import Config
from utils.logger import get_logger

logger = get_logger(__name__)


class TarotDeck:
    """
    Classe para gerenciamento do baralho de tarot.
    Carrega as cartas do CSV e gerencia o sorteio.
    """
    
    def __init__(self, csv_path: str = None):
        """
        Inicializa o baralho de tarot.
        
        Args:
            csv_path: Caminho para o arquivo CSV com as cartas
        """
        self.csv_path = csv_path or Config.TAROT_CSV_PATH
        self.cards: List[Dict[str, Any]] = []
        self._loaded = False
    
    def load_cards(self) -> None:
        """Carrega as cartas do arquivo CSV."""
        if self._loaded:
            return
        
        csv_path = Path(self.csv_path)
        
        # Tenta diferentes caminhos se o padrão não existir
        if not csv_path.exists():
            # Tenta o caminho relativo ao projeto
            alternative_paths = [
                Path(__file__).parent / "data" / "TAROT - TODAS.csv",
                Path(__file__).parent.parent / "tarot" / "TAROT - TODAS.csv",
                Path("/home/bastet/.gemini/antigravity/scratch/agent/tarot/TAROT - TODAS.csv"),
            ]
            
            for alt_path in alternative_paths:
                if alt_path.exists():
                    csv_path = alt_path
                    break
            else:
                raise FileNotFoundError(f"Arquivo de tarot não encontrado: {self.csv_path}")
        
        logger.info(f"Carregando cartas de tarot de: {csv_path}")
        
        self.cards = []
        
        with open(csv_path, 'r', encoding='utf-8') as f:
            # O arquivo usa ; como delimitador
            reader = csv.DictReader(f, delimiter=';')
            
            for row in reader:
                # Pula linhas vazias
                if not row.get('Carta'):
                    continue
                
                card = {
                    'id': row.get('ID', ''),
                    'numero': row.get('Numero', ''),
                    'nome': row.get('Carta', ''),
                    'naipe': row.get('Naipe', ''),
                    'elemento': row.get('Elemento', ''),
                    'planeta': row.get('Planeta', ''),
                    'signo': row.get('Signo_Astrologico', ''),
                    'significado': row.get('Significado_Normal', ''),
                    'sim_ou_nao': row.get('Sim_Ou_Nao', ''),
                    'pedra': row.get('Pedra', ''),
                }
                self.cards.append(card)
        
        self._loaded = True
        logger.info(f"Carregadas {len(self.cards)} cartas de tarot")
    
    def get_random_card(self, exclude_cards: List[str] = None) -> Dict[str, Any]:
        """
        Sorteia uma carta aleatória do baralho.
        
        Args:
            exclude_cards: Lista de nomes de cartas a excluir do sorteio
            
        Returns:
            Dados da carta sorteada
        """
        self.load_cards()
        
        if not self.cards:
            raise ValueError("Nenhuma carta disponível no baralho")
        
        exclude_cards = exclude_cards or []
        available_cards = [
            card for card in self.cards 
            if card['nome'] not in exclude_cards
        ]
        
        # Se todas as cartas foram excluídas, usa o baralho completo
        if not available_cards:
            logger.warning("Todas as cartas excluídas, usando baralho completo")
            available_cards = self.cards
        
        return random.choice(available_cards)
    
    def get_card_by_name(self, nome: str) -> Optional[Dict[str, Any]]:
        """
        Busca uma carta pelo nome.
        
        Args:
            nome: Nome da carta
            
        Returns:
            Dados da carta ou None se não encontrada
        """
        self.load_cards()
        
        for card in self.cards:
            if card['nome'].lower() == nome.lower():
                return card
        
        return None
    
    def get_all_cards(self) -> List[Dict[str, Any]]:
        """
        Retorna todas as cartas do baralho.
        
        Returns:
            Lista com todas as cartas
        """
        self.load_cards()
        return self.cards.copy()


def format_tarot_message(card: Dict[str, Any]) -> str:
    """
    Formata a mensagem da carta de tarot para exibição.
    
    Args:
        card: Dados da carta
        
    Returns:
        Mensagem formatada
    """
    nome = card['nome']
    significado = card['significado']
    naipe = card['naipe']
    elemento = card['elemento']
    
    # Monta a mensagem
    msg = f"🔮 *{nome}*\n"
    
    if naipe:
        msg += f"_{naipe}_"
        if elemento:
            msg += f" | {elemento}"
        msg += "\n"
    
    msg += f"\n✨ *Mensagem do dia:*\n"
    msg += f"_{significado}_"
    
    # Adiciona resposta sim/não se disponível
    sim_ou_nao = card.get('sim_ou_nao', '')
    if sim_ou_nao and sim_ou_nao.lower() not in ['', 'nao especificado', 'neutro', 'incerto']:
        if sim_ou_nao.lower() == 'sim':
            msg += "\n\n✅ Esta carta indica *SIM* para perguntas diretas."
        elif sim_ou_nao.lower() == 'nao':
            msg += "\n\n❌ Esta carta indica *NÃO* para perguntas diretas."
        elif sim_ou_nao.lower() == 'talvez':
            msg += "\n\n❔ Esta carta indica *TALVEZ* - reflita com cuidado."
    
    return msg


def format_tarot_brief(card: Dict[str, Any]) -> str:
    """
    Formata a carta de tarot para o briefing matinal (versão resumida).
    
    Args:
        card: Dados da carta
        
    Returns:
        Mensagem formatada resumida
    """
    nome = card['nome']
    significado = card['significado']
    
    # Limita o significado a uma frase mais curta se for muito longo
    if len(significado) > 150:
        significado = significado[:150].rsplit(' ', 1)[0] + "..."
    
    return f"*{nome}*\n_{significado}_"


def generate_daily_advice(card: Dict[str, Any]) -> str:
    """
    Gera um conselho do dia baseado na carta.
    
    Args:
        card: Dados da carta
        
    Returns:
        Conselho personalizado
    """
    significado = card['significado']
    elemento = card.get('elemento', '')
    
    # Conselhos baseados no elemento
    conselhos_elemento = {
        'Fogo': "🔥 Hoje, deixe sua paixão e energia guiarem suas ações.",
        'Água': "💧 Confie em suas emoções e intuição hoje.",
        'Ar': "💨 Mantenha a mente aberta e comunique-se com clareza.",
        'Terra': "🌍 Foque no que é prático e construa algo duradouro.",
    }
    
    conselho = conselhos_elemento.get(elemento, "")
    
    if conselho:
        return f"{conselho}\n\n💫 {significado}"
    
    return f"💫 {significado}"


# Instância global do baralho
tarot_deck = TarotDeck()
