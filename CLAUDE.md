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

## Layout do código

| Arquivo | Responsabilidade |
|---|---|
| `main.py` | entry point, chama `megasena.gui.app.main()` |
| `megasena/paths.py` | único lugar que sabe onde fica `results/` (db + config) |
| `megasena/config.py` | json simples com `last_file_path` / `last_dir` |
| `megasena/database.py` | schema SQLite (`concursos`), CRUD, `get_missing_concursos()` |
| `megasena/loader.py` | `load_excel_to_db()` — valida colunas e insere só o que falta |
| `megasena/statistics_engine.py` | `compute_statistical_weights()` — vetor de 60 pesos (atraso, freq, dezena, bayes) |
| `megasena/generator.py` | `blend_weights()` (dial) + `generate_bets()` (amostragem sem reposição) |
| `megasena/gui/app.py` | janela principal, `ttk.Notebook` com as 3 abas |
| `megasena/gui/tab_arquivo.py` | aba 1 (requisitos 1, 2, 5) |
| `megasena/gui/tab_verificacao.py` | aba 2 (requisito 6) |
| `megasena/gui/tab_apostas.py` | aba 3 (requisitos 7, 8, 9, 10) |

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
acumulados, etc.) é ignorado por enquanto.

## Como rodar / testar

```bash
uv sync
uv run python main.py
```

Para testar sem display (CI / sandbox), use Xvfb:

```bash
sudo apt-get install -y python3-tk xvfb   # se necessário
xvfb-run -a uv run python main.py
```

Os módulos `database`, `loader`, `statistics_engine` e `generator` são
puros (sem Tkinter) e podem ser testados isoladamente via `python -c "..."`
ou testes pytest, sem precisar de display.

## Decisões de design relevantes

- **`results/` é criado em runtime** (`paths.ensure_results_dir()`), nunca
  versionado — adicione `results/` ao `.gitignore`.
- **Carga idempotente**: `loader.load_excel_to_db()` sempre lê o
  `get_existing_concursos()` antes de inserir, então rodar a carga várias
  vezes com a mesma planilha nunca duplica linhas (usa também
  `INSERT OR IGNORE` como segunda camada de proteção).
- **Dial (requisito 9)**: `generator.blend_weights(stat_weights, dial)` faz
  `(1-dial)*stat + dial*uniforme`, com `dial` em `[0, 1]`. Em `dial=0` o
  peso aleatório é zero; em `dial=1` o peso estatístico é zero.
- **PRNG**: `numpy.random.default_rng()` (PCG64) é usado tanto para o
  componente "aleatório puro" quanto para a amostragem ponderada (estatística
  + aleatória misturadas), via `rng.choice(..., replace=False, p=weights)`.
- **Aviso estatístico**: os critérios de atraso/frequência são heurísticas
  pedidas explicitamente no requisito 8, não uma afirmação de que alteram a
  probabilidade real de sorteios futuros (cada concurso é independente). Ver
  nota completa em `statistics_engine.py` e no README.

## Possíveis próximos passos (não implementados ainda)

- Testes automatizados (pytest) para `database`, `loader`, `statistics_engine`,
  `generator`.
- Validação mais rica na carga (datas malformadas, dezenas fora de 1-60, etc.)
- Exibir estatísticas (frequência/atraso) na própria aba de apostas, não só
  o resultado final.
- Persistir os pesos `StatWeights` (atraso/frequência/dezena/bayes) como
  preferência configurável na UI, hoje são apenas os defaults da dataclass.
- Empacotamento como executável standalone (PyInstaller) se for necessário
  distribuir sem exigir Python instalado.
