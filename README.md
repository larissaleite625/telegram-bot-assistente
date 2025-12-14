# 🤖 Bot Assistente Telegram

Assistente pessoal matinal para Telegram com previsão do tempo, recomendações de roupa, lembretes de medicação e carta de tarot diária.

## ✨ Funcionalidades

### 🌤️ Previsão do Tempo
- Atualização horária automática de São Paulo e Rio de Janeiro
- Dados: temperatura, sensação térmica, condição, umidade e chance de chuva
- API: OpenWeatherMap (gratuita)

### 👔 Recomendação de Roupa
- Baseada no clima atual e previsão para o dia
- Alertas de trânsito intenso (seg, ter, qua)
- Lembrete de guarda-chuva quando há chance de chuva
- Sugestão de camadas para variação de temperatura

### 💊 Lembrete de Medicamento
- Notificação configurável com repetição a cada hora
- Mensagens motivacionais
- Botão de confirmação com registro no banco de dados
- Histórico mensal disponível

### 🔮 Carta de Tarot do Dia
- Sorteio diário de uma das 78 cartas
- Evita repetição nos últimos 7 dias
- Significado e conselho do dia

## 📱 Comandos

| Comando | Descrição |
|---------|-----------|
| `/start` | Boas-vindas e instruções |
| `/clima` | Ver clima atual de SP e RJ |
| `/roupa` | Recomendação de roupa |
| `/tarot` | Sortear carta de tarot |
| `/remedios` | Histórico de medicamentos do mês |
| `/config` | Menu de configurações |
| `/ajuda` | Lista de comandos |

## 🚀 Instalação

### Pré-requisitos

1. **Python 3.10+**
2. **Token do Bot Telegram** (via [@BotFather](https://t.me/BotFather))
3. **API Key OpenWeatherMap** (gratuita em [openweathermap.org](https://openweathermap.org/api))
4. **Seu Chat ID** (via [@userinfobot](https://t.me/userinfobot))

### Passo a Passo

#### 1. Obter Token do Bot (BotFather)

1. Abra o Telegram e busque por [@BotFather](https://t.me/BotFather)
2. Envie `/newbot`
3. Siga as instruções para criar o bot
4. Copie o token fornecido

#### 2. Obter API Key do OpenWeatherMap

1. Acesse [openweathermap.org](https://openweathermap.org)
2. Crie uma conta gratuita
3. Vá em "API Keys" no seu perfil
4. Copie ou gere uma nova chave

#### 3. Descobrir seu Chat ID

1. Abra o Telegram
2. Busque por [@userinfobot](https://t.me/userinfobot)
3. Envie qualquer mensagem
4. O bot responderá com seu ID

#### 4. Instalação Automática

```bash
# Clone ou copie o projeto
cd telegram-bot-assistente

# Execute o instalador
chmod +x install.sh
./install.sh
```

#### 5. Instalação Manual

```bash
# Crie ambiente virtual
python3 -m venv venv
source venv/bin/activate

# Instale dependências
pip install -r requirements.txt

# Configure variáveis
cp .env.example .env
nano .env  # Edite com suas credenciais

# Execute
python bot.py
```

## ⚙️ Configuração

### Arquivo .env

```env
# Obrigatório
TELEGRAM_BOT_TOKEN=seu_token_aqui
OPENWEATHER_API_KEY=sua_api_key_aqui
CHAT_ID=seu_chat_id_aqui

# Opcional
DATABASE_PATH=./bot_data.db
LOG_LEVEL=INFO
TIMEZONE=America/Sao_Paulo
CIDADE_ROUPA=sao_paulo  # ou rio_de_janeiro
```

### Horários Padrão

- **Briefing matinal:** 07:00
- **Primeiro lembrete remédio:** 07:30
- **Limite lembretes:** 09:30
- **Atualização clima:** A cada 1 hora

> Use o comando `/config` para ajustar os horários.

## 🖥️ Deploy 24/7

### Opção A: Raspberry Pi

1. Execute o instalador:
```bash
./install.sh
```

2. Quando perguntado, escolha "s" para instalar como serviço systemd

3. Inicie o serviço:
```bash
sudo systemctl start bot-assistente
```

### Opção B: Oracle Cloud Free Tier

#### 1. Criar Instância

1. Acesse [Oracle Cloud](https://cloud.oracle.com)
2. Crie conta gratuita (Free Tier)
3. Compute → Instances → Create Instance
4. Escolha "Always Free Eligible"
5. Ubuntu 22.04 ou 20.04
6. Gere par de chaves SSH

#### 2. Configurar Firewall

```bash
# No Oracle Cloud Console
# Networking → Virtual Cloud Networks → Security Lists
# Adicione regra de saída para porta 443 (HTTPS - Telegram API)
```

#### 3. Conectar e Instalar

```bash
# Conecte via SSH
ssh -i sua_chave.key ubuntu@IP_DA_INSTANCIA

# Clone o projeto
git clone https://github.com/seu-usuario/telegram-bot-assistente.git
cd telegram-bot-assistente

# Execute instalador
chmod +x install.sh
./install.sh
```

### Comandos Systemd

```bash
# Iniciar
sudo systemctl start bot-assistente

# Parar
sudo systemctl stop bot-assistente

# Reiniciar
sudo systemctl restart bot-assistente

# Status
sudo systemctl status bot-assistente

# Ver logs em tempo real
journalctl -u bot-assistente -f

# Ver últimas 100 linhas de log
journalctl -u bot-assistente -n 100
```

## 📁 Estrutura do Projeto

```
telegram-bot-assistente/
├── bot.py                 # Arquivo principal
├── config.py              # Configurações
├── database.py            # Banco de dados SQLite
├── weather.py             # API de clima
├── tarot.py               # Sistema de tarot
├── scheduler.py           # Agendamentos
├── handlers/
│   ├── __init__.py
│   ├── commands.py        # Comandos (/start, /clima...)
│   ├── callbacks.py       # Botões inline
│   └── messages.py        # Mensagens de texto
├── utils/
│   ├── __init__.py
│   ├── helpers.py         # Funções auxiliares
│   └── logger.py          # Sistema de logging
├── data/
│   └── TAROT - TODAS.csv  # Cartas de tarot
├── logs/                  # Arquivos de log
├── .env.example           # Exemplo de configuração
├── requirements.txt       # Dependências
├── install.sh             # Script de instalação
├── bot-assistente.service # Arquivo systemd
└── README.md              # Este arquivo
```

## 🗄️ Banco de Dados

O bot usa SQLite com as seguintes tabelas:

| Tabela | Descrição |
|--------|-----------|
| `configuracoes` | Horários e preferências do usuário |
| `historico_tarot` | Cartas sorteadas |
| `historico_remedios` | Confirmações de medicamento |
| `historico_clima` | Cache de dados climáticos |

## 🛠️ Desenvolvimento

### Executar em Modo Debug

```bash
# Ative o ambiente virtual
source venv/bin/activate

# Configure LOG_LEVEL=DEBUG no .env

# Execute
python bot.py
```

### Verificar Sintaxe

```bash
python -m py_compile bot.py
python -m py_compile config.py
python -m py_compile database.py
# ... etc
```

## 📝 Formato das Mensagens

### Briefing Matinal

```
☀️ Bom dia! Aqui está seu briefing de 14 de dezembro de 2024

🌡️ CLIMA
São Paulo: 22°C, parcialmente nublado, 30% chance de chuva
Rio de Janeiro: 28°C, ensolarado

👔 ROUPA SUGERIDA
Hoje é quarta-feira - trânsito mais intenso, considere sair 15min antes.
🌤️ Temperatura amena. Uma blusa leve ou camisa de manga é suficiente.

🔮 CARTA DO DIA
*O Sol*
_Positividade, diversão, calor, sucesso, vitalidade._

Tenha um ótimo dia! ✨
```

### Atualização Horária

```
🕐 Atualização de Clima - 14:00

🏙️ São Paulo
🌡️ 24°C (sensação 26°C)
☁️ Parcialmente nublado
💧 Umidade: 65%
🌧️ Chance de chuva: 20%

🏖️ Rio de Janeiro
🌡️ 31°C (sensação 34°C)
☀️ Ensolarado
💧 Umidade: 70%
🌧️ Chance de chuva: 5%
```

## 🔧 Solução de Problemas

### Bot não responde

1. Verifique se o token está correto no `.env`
2. Verifique se o bot está rodando: `sudo systemctl status bot-assistente`
3. Verifique os logs: `journalctl -u bot-assistente -n 50`

### Erro de API de Clima

1. Verifique se a API key está correta
2. Aguarde alguns minutos (rate limit)
3. Verifique conexão com internet

### Erro "Conflict: terminated by other getUpdates request"

Significa que há outra instância do bot rodando:

```bash
# Pare todas as instâncias
pkill -f "python.*bot.py"

# Inicie novamente
sudo systemctl start bot-assistente
```

## 📄 Licença

Este projeto é de uso pessoal. Sinta-se livre para modificar e adaptar às suas necessidades.

## 🙏 Créditos

- [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot)
- [OpenWeatherMap API](https://openweathermap.org/api)
- [APScheduler](https://apscheduler.readthedocs.io/)
