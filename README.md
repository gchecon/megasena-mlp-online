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

### Download pela linha de comando

O mesmo download está disponível fora da interface (execute a partir da raiz
do projeto):

```bash
uv run python baixar_megasena.py
uv run python baixar_megasena.py --destino caminho/arquivo.xlsx --timeout 25 --tentativas 3
```

Este script apenas salva o `.xlsx`; não altera o banco SQLite.

## Estrutura do projeto

```
megasena-mlp-online/
├── main.py                        # ponto de entrada
├── baixar_megasena.py             # CLI: baixa a planilha oficial da Caixa
├── pyproject.toml                 # dependências (gerenciadas via uv)
├── megasena.spec                  # configuração de build PyInstaller
├── megasena/
│   ├── paths.py                   # caminhos centrais (results/, db, config)
│   ├── config.py                  # persiste último caminho e pesos estatísticos
│   ├── database.py                # camada SQLite (tabela `concursos`)
│   ├── loader.py                  # carga + validação da planilha Caixa → SQLite
│   ├── downloader.py              # download + validação do XLSX direto da Caixa
│   ├── statistics_engine.py       # atraso, frequência, dezena, bayesiano
│   ├── generator.py               # geração de apostas + blend do dial
│   └── gui/
│       ├── app.py                 # janela principal (Notebook 4 abas)
│       ├── tab_arquivo.py         # aba 1: localizar/baixar/carregar planilha
│       ├── tab_verificacao.py     # aba 2: checar/completar concursos faltantes
│       ├── tab_estatisticas.py    # aba 3: tabela estatística dos 60 números
│       └── tab_apostas.py         # aba 4: dial + pesos + geração de prognósticos
├── tests/                         # suíte pytest (63 testes, sem display)
│   ├── conftest.py
│   ├── test_database.py
│   ├── test_loader.py
│   ├── test_statistics_engine.py
│   └── test_generator.py
└── results/                       # criado automaticamente (banco + config.json)
```

## Empacotamento (executável standalone)

Para distribuir sem exigir Python instalado, use o PyInstaller via `megasena.spec`:

```bash
uv sync --group dev          # instala PyInstaller (e pytest)
uv run pyinstaller megasena.spec
```

O executável e todas as dependências ficam em `dist/megasena/`. Distribua
essa pasta inteira; a subpasta `results/` (banco + config) é criada
automaticamente ao lado do `.exe` na primeira execução.

> **Nota:** o modo `onedir` (pasta) foi escolhido sobre `onefile` porque
> resulta em inicialização significativamente mais rápida — nenhuma
> descompressão temporária é necessária.

## Testes

A suíte cobre `database`, `loader`, `statistics_engine` e `generator` com
63 testes pytest (sem Tkinter, sem display).

```bash
# Instalar dependências de desenvolvimento (só na primeira vez)
uv sync --group dev

# Rodar todos os testes
uv run pytest tests/ -v
```

Os testes de banco de dados usam SQLite in-memory (sem tocar em
`results/megasena.db`). Os testes de loader criam arquivos `.xlsx` temporários
via `tmp_path` do pytest.

## Fluxo de uso

1. **Aba "Arquivo / Carga"**: clique em "Procurar arquivo..." para localizar
   a planilha `.xlsx` baixada do site da Caixa. O caminho escolhido fica
   salvo (`results/config.json`) e será o ponto de partida na próxima
   navegação. Em seguida, clique em "Carregar para o banco" — apenas
   concursos ainda não existentes na tabela `concursos` serão inseridos.
   Linhas com dados inválidos (dezenas fora de 1–60, data ausente, dezenas
   repetidas) são ignoradas e listadas em um aviso.

   **OU**, clique em "Baixar da Internet e carregar" para obter a planilha
   diretamente do site da Caixa, sem precisar baixá-la manualmente. O arquivo
   é validado (integridade do XLSX, sequência de concursos, dezenas válidas e
   conferência com o último concurso informado pela API da Caixa), salvo em
   `results/megasena_resultados.xlsx` e carregado no banco com as mesmas
   regras e mensagens do botão "Carregar para o banco". O download roda em
   segundo plano, sem travar a janela. Se o histórico baixado estiver
   desatualizado em relação à API, o arquivo local existente é preservado.
2. **Aba "Verificação"**: clique em "Verificar sequência de concursos" para
   detectar buracos entre o primeiro e o último concurso gravados. Selecione
   um concurso faltante na lista e preencha data + 6 dezenas para incluí-lo
   manualmente.
3. **Aba "Estatísticas"**: clique em "Analisar" para ver a tabela com os 60
   números ordenados pela Nota Final (pontuação combinada). Clique em qualquer
   cabeçalho de coluna para reordenar por Frequência, Atraso, Bayesiano ou Nº.
4. **Aba "Apostas Sugeridas"**: configure os pesos dos critérios estatísticos
   (persistidos entre sessões), ajuste o dial entre "Estatístico" e "Aleatório",
   defina a quantidade de jogos e clique em "Gerar prognóstico". O resultado
   exibe frequência e atraso por dezena. Use "Salvar como .txt" para exportar.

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