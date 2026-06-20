# Sugestão de Apostas - Mega-Sena

Aplicativo desktop em Python/Tkinter para carregar o histórico de resultados
da Mega-Sena (planilha oficial da Caixa) em um banco SQLite local e gerar
sugestões de apostas combinando heurísticas estatísticas (atraso, frequência,
distribuição por dezena, inferência bayesiana) com um componente
pseudoaleatório, através de um "dial" ajustável pelo usuário.

## Requisitos

- Python >= 3.10
- [uv](https://docs.astral.sh/uv/) para gerenciamento de pacotes
- Tkinter (no Ubuntu/Debian: `sudo apt-get install python3-tk`)

## Instalação e execução

```bash
uv sync
uv run python main.py
```

## Estrutura do projeto

```
megasena_app/
├── main.py                      # ponto de entrada
├── pyproject.toml               # dependências (gerenciadas via uv)
├── uv.lock
├── CLAUDE.md                    # contexto para continuação com Claude Code
├── megasena/
│   ├── paths.py                 # caminhos centrais (results/, db, config)
│   ├── config.py                # persiste o último caminho navegado
│   ├── database.py              # camada SQLite (tabela `concursos`)
│   ├── loader.py                # carga da planilha Caixa -> SQLite
│   ├── statistics_engine.py     # atraso, frequência, dezena, bayesiano
│   ├── generator.py             # geração de apostas + blend do dial
│   └── gui/
│       ├── app.py               # janela principal (Notebook 3 abas)
│       ├── tab_arquivo.py        # aba 1: localizar/carregar planilha
│       ├── tab_verificacao.py    # aba 2: checar/completar concursos faltantes
│       └── tab_apostas.py        # aba 3: dial + geração de prognósticos
└── results/                     # criado automaticamente (banco + config.json)
```

## Fluxo de uso

1. **Aba "Arquivo / Carga"**: clique em "Procurar arquivo..." para localizar
   a planilha `.xlsx` baixada do site da Caixa. O caminho escolhido fica
   salvo (`results/config.json`) e será o ponto de partida na próxima
   navegação. Em seguida, clique em "Carregar para o banco" — apenas
   concursos ainda não existentes na tabela `concursos` serão inseridos.
2. **Aba "Verificação"**: clique em "Verificar sequência de concursos" para
   detectar buracos entre o primeiro e o último concurso gravados. Selecione
   um concurso faltante na lista e preencha data + 6 dezenas para incluí-lo
   manualmente.
3. **Aba "Apostas Sugeridas"**: defina a quantidade de jogos (sempre aposta
   mínima, 6 dezenas), ajuste o dial entre "Estatístico" e "Aleatório" e
   clique em "Gerar prognóstico". Use "Salvar como .txt" para exportar.

## Nota sobre os critérios estatísticos

Estatisticamente, em um sorteio honesto cada concurso é independente dos
anteriores: nenhuma dezena fica "mais provável" por estar atrasada ou por
ter saído pouco. Os critérios de atraso/frequência/dezena foram implementados
exatamente como solicitado (são heurísticas populares entre apostadores), e a
camada bayesiana (Beta-Binomial, prior uniforme) serve para regularizar esses
escores em direção à uniformidade conforme a amostra cresce. O componente
aleatório usa `numpy.random.default_rng()` (PCG64), semeado por entropia do
SO — um gerador de qualidade estatística bem superior ao Mersenne Twister
legado do `random` padrão do Python.
