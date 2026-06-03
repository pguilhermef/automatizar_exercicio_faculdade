# Automatizador de Exercícios - Descomplica

Script em Python + Selenium que automatiza a resolução de exercícios pendentes no portal Descomplica (Análise e Desenvolvimento de Sistemas).

## Estratégia

1. Faz login no portal com credenciais do `.env`
2. Navega até a página de disciplinas do módulo
3. Identifica exercícios que ainda não foram realizados
4. Para cada exercício, entra em cada aula
5. Na parte de exercícios, **seleciona sempre a alternativa com o maior texto**

## Pré-requisitos

- Python 3.10+
- Google Chrome instalado

## Instalação

```bash
pip install -r requirements.txt
```

## Configuração

Crie um arquivo `.env` na raiz do projeto:

```env
EMAIL=seu_email@exemplo.com
SENHA=sua_senha
```

## Execução

```bash
python main.py
```

O navegador abrirá visualmente (headless desabilitado) para que você possa acompanhar o que está sendo feito.

## Estrutura

```
├── .env              # Credenciais (NÃO commitado)
├── .gitignore        # Ignora .env e arquivos desnecessários
├── main.py           # Script principal
├── requirements.txt  # Dependências Python
└── README.md         # Este arquivo
```

## Status do Projeto

- [x] Login automático
- [x] Navegação até disciplinas
- [x] Identificação de exercícios pendentes
- [x] Resolução automática (maior alternativa)
- [ ] Refinamento de seletores CSS após testes reais
