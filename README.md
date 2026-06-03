# Automatizador de Exercícios - Descomplica

Automação para passar por todas as aulas (vídeos e textos) e responder os exercícios do portal Descomplica, selecionando a alternativa com o maior texto.

## Como usar

### 1. Configurar credenciais

Crie um arquivo `.env` na pasta do projeto (ou copie o `.env.example` e renomeie):

```
EMAIL=seu_email@descomplica.com
SENHA=sua_senha_aqui
```

### 2. Executar

Dê dois cliques no arquivo **`iniciar.bat`**.

O script vai:
- Instalar Python automaticamente (se não tiver)
- Instalar as dependências necessárias
- Abrir o Chrome e fazer login no portal
- Passar por todas as aulas de todas as turmas
- Clicar em cada vídeo-aula (registra visualização)
- Clicar em textos/leituras (marca como lido)
- Responder os exercícios escolhendo a alternativa mais longa

### Requisitos

- Windows 10/11
- Google Chrome instalado
- Conexão com a internet

Tudo mais é instalado automaticamente pelo `iniciar.bat`.

## Estrutura

```
├── iniciar.bat       # Arquivo para executar (duplo clique)
├── main.py           # Script principal de automação
├── requirements.txt  # Dependências Python
├── .env.example      # Modelo de credenciais
├── .env              # Suas credenciais (criar manualmente)
└── README.md         # Este arquivo
```

## Status do Projeto

- [x] Login automático
- [x] Navegação até disciplinas
- [x] Identificação de exercícios pendentes
- [x] Resolução automática (maior alternativa)
- [ ] Refinamento de seletores CSS após testes reais
