# CLAUDE.md

Contexto para continuar este projeto com Claude Code.

## O que é

Aplicativo desktop Python/Tkinter que lê a planilha de resultados históricos
da Mega-Sena (formato oficial da Caixa, `.xlsx`), guarda tudo em SQLite, e
gera sugestões de apostas combinando heurísticas estatísticas com um
componente aleatório, controlado por um "dial" estatístico↔aleatório.

## Stack

- Python >= 3.10, gerenciado via **uv** (`uv sync`, `uv run`)
- Tkinter (`ttk`) para a interface — sem frameworks externos de GUI
- pandas + openpyxl para ler a planilha
- numpy (`default_rng`, PCG64) para os pesos estatísticos e a amostragem
  aleatória ponderada sem reposição
- sqlite3 (stdlib) para persistência
- pytest (dev) para a suíte de testes
- PyInstaller (dev) para gerar executável standalone

## Layout do código

| Arquivo                              | Responsabilidade                                                                        |
| ------------------------------------ | --------------------------------------------------------------------------------------- |
| `main.py`                            | entry point, chama `megasena.gui.app.main()`                                            |
| `megasena/paths.py`                  | único lugar que sabe onde fica `results/`; detecta contexto PyInstaller frozen          |
| `megasena/config.py`                 | json com `last_file_path`, `last_dir` e `stat_weights` (pesos persistidos)              |
| `megasena/database.py`               | schema SQLite (`concursos`), CRUD, `get_missing_concursos()`                            |
| `megasena/loader.py`                 | `load_excel_to_db()` — valida colunas, valores e insere só o que falta; retorna avisos  |
| `megasena/downloader.py`             | `baixar_historico()` — baixa o XLSX da Caixa, valida e salva em `results/` (stdlib only)|
| `baixar_megasena.py`                 | CLI de download; reutiliza `megasena/downloader.py`                                     |
| `megasena/statistics_engine.py`      | `compute_statistical_weights()` — vetor de 60 pesos (atraso, freq, dezena, bayes)       |
| `megasena/generator.py`              | `blend_weights()` (dial) + `generate_bets()` + `format_bets_with_stats()`              |
| `megasena/gui/app.py`                | janela principal, `ttk.Notebook` com as 4 abas                                          |
| `megasena/gui/tab_arquivo.py`        | aba 1 — localizar/carregar planilha OU baixar da Caixa e carregar; exibe avisos        |
| `megasena/gui/tab_verificacao.py`    | aba 2 — checar e preencher concursos faltantes na sequência                             |
| `megasena/gui/tab_estatisticas.py`   | aba 3 — tabela dos 60 números com Freq/Atraso/Bayesiano/Nota Final; ordenável           |
| `megasena/gui/tab_apostas.py`        | aba 4 — dial, pesos configuráveis, geração e exportação de prognósticos com stats       |
| `tests/conftest.py`                  | fixture `db` (SQLite in-memory + monkeypatch de `get_connection`)                       |
| `tests/test_database.py`             | 14 testes CRUD                                                                          |
| `tests/test_loader.py`               | 12 testes de carga e validação                                                          |
| `tests/test_statistics_engine.py`    | 17 testes do motor estatístico                                                          |
| `tests/test_generator.py`            | 13 testes de geração e formatação                                                       |
| `megasena.spec`                      | arquivo de build PyInstaller (onedir, sem console)                                      |

## Schema do banco (`results/megasena.db`)

```sql
CREATE TABLE concursos (
    concurso INTEGER PRIMARY KEY,
    data_sorteio TEXT NOT NULL,
    bola1 INTEGER NOT NULL, bola2 INTEGER NOT NULL, bola3 INTEGER NOT NULL,
    bola4 INTEGER NOT NULL, bola5 INTEGER NOT NULL, bola6 INTEGER NOT NULL
);
```

A planilha da Caixa tem 20 colunas; só usamos `Concurso`, `Data do Sorteio`
e `Bola1..Bola6` (ver `loader.REQUIRED_COLUMNS`). O resto (rateios,
acumulados, etc.) é ignorado.

## Como rodar / testar

```bash
# App
uv sync
uv run python main.py

# Testes (63 testes, sem Tkinter, sem display)
uv sync --group dev
uv run pytest tests/ -v

# Empacotamento
uv run pyinstaller megasena.spec   # gera dist/megasena/
```

Para testar sem display (CI / sandbox), use Xvfb:

```bash
sudo apt-get install -y python3-tk xvfb
xvfb-run -a uv run python main.py
```

## Decisões de design relevantes

- **`results/` é criado em runtime** (`paths.ensure_results_dir()`), nunca
  versionado — adicione `results/` ao `.gitignore`.
- **Carga idempotente**: `loader.load_excel_to_db()` retorna
  `(inseridos, total, avisos)`. Lê `get_existing_concursos()` antes de
  inserir; usa `INSERT OR IGNORE` como segunda proteção. Linhas com dados
  inválidos (dezenas fora de 1–60, duplicatas, data ausente) são puladas e
  descritas em `avisos`.
- **Dial (requisito 9)**: `generator.blend_weights(stat_weights, dial)` faz
  `(1-dial)*stat + dial*uniforme`, com `dial` em `[0, 1]`. Em `dial=0` o
  peso aleatório é zero; em `dial=1` o peso estatístico é zero.
- **PRNG**: `numpy.random.default_rng()` (PCG64) é usado tanto para o
  componente "aleatório puro" quanto para a amostragem ponderada, via
  `rng.choice(..., replace=False, p=weights)`.
- **Pesos `StatWeights` persistidos**: os quatro pesos (atraso, frequência,
  dezena, bayesiano) são configuráveis na aba Apostas e salvos em
  `results/config.json`. A aba Estatísticas os usa para calcular a Nota Final.
- **Contexto frozen (PyInstaller)**: `paths.py` detecta `sys.frozen` e usa
  `Path(sys.executable).parent` como raiz, para que `results/` fique ao lado
  do `.exe` (gravável), não dentro do bundle temporário somente-leitura.
- **Aviso estatístico**: os critérios de atraso/frequência são heurísticas
  pedidas explicitamente no requisito 8, não uma afirmação de que alteram a
  probabilidade real de sorteios futuros (cada concurso é independente). Ver
  nota completa em `statistics_engine.py` e no README.

## Melhorias implementadas

- [OK] Testes automatizados (pytest) para `database`, `loader`, `statistics_engine`,
  `generator`.
- [OK] Validação mais rica na carga (datas malformadas, dezenas fora de 1-60, etc.)
- [OK] Exibir estatísticas (frequência/atraso) na própria aba de apostas, não só
  o resultado final.
- [OK] Persistir os pesos `StatWeights` (atraso/frequência/dezena/bayes) como
  preferência configurável na UI.
- [OK] Aba "Estatísticas" com tabela dos 60 números ordenados por pontuação,
  com colunas Frequência / Atraso / Bayesiano / Nota Final, ordenável por
  clique nos cabeçalhos.
- [OK] Empacotamento como executável standalone (PyInstaller).