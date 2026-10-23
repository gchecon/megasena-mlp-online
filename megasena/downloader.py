"""Download e validação do histórico oficial da Mega-Sena (XLSX) a partir da Caixa.

Usado pela aba 'Arquivo / Carga' (botão de download) e pelo script de linha
de comando `baixar_megasena.py`. Depende apenas da biblioteca padrão.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import tempfile
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile

URL_HISTORICO = (
    "https://servicebus3.caixa.gov.br/portaldeloterias/api/resultados/download"
    "?modalidade=Mega-Sena"
)
URL_ULTIMO = "https://servicebus3.caixa.gov.br/portaldeloterias/api/megasena"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
COLUNAS_DEZENAS = ("C", "D", "E", "F", "G", "H")
MAX_BYTES = 25 * 1024 * 1024
ACCEPT_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*"


class ErroDownload(Exception):
    """Falha de rede, de formato ou de consistencia dos resultados."""


@dataclass
class ResultadoDownload:
    destino: Path
    ultimo: int
    total: int
    sha256: str
    alterado: bool  # False se o arquivo local já era idêntico ao baixado


def obter_bytes(
    url: str,
    timeout: float,
    tentativas: int,
    aceitar: str,
    log: Callable[[str], None] | None = None,
) -> bytes:
    cabecalhos = {"User-Agent": "Mozilla/5.0 MegaSenaHistorico/1.0", "Accept": aceitar}
    for tentativa in range(1, tentativas + 1):
        try:
            with urlopen(Request(url, headers=cabecalhos), timeout=timeout) as resposta:
                if resposta.status != 200:
                    raise ErroDownload(f"HTTP {resposta.status} para {url}")
                dados = resposta.read(MAX_BYTES + 1)
                if len(dados) > MAX_BYTES:
                    raise ErroDownload("O arquivo ultrapassou o limite de 25 MiB.")
                if not dados:
                    raise ErroDownload("A Caixa retornou uma resposta vazia.")
                return dados
        except (HTTPError, URLError, TimeoutError, OSError, ErroDownload) as exc:
            if tentativa == tentativas:
                raise ErroDownload(
                    f"Falha ao consultar a Caixa apos {tentativas} tentativa(s): {exc}"
                ) from exc
            espera = min(2 ** (tentativa - 1), 8)
            if log:
                log(f"Tentativa {tentativa} falhou: {exc}. Nova tentativa em {espera}s.")
            time.sleep(espera)
    raise AssertionError("Fluxo de tentativas inconsistente")


def validar_historico(dados: bytes) -> tuple[int, int]:
    """Verifica integridade do XLSX e concursos consecutivos com seis dezenas validas."""
    try:
        with ZipFile(io.BytesIO(dados)) as planilha:
            arquivo_xml = "xl/worksheets/sheet1.xml"
            if arquivo_xml not in planilha.namelist():
                raise ErroDownload("Planilha sem a aba esperada (sheet1.xml).")
            if planilha.testzip() is not None:
                raise ErroDownload("O arquivo XLSX apresentou erro de integridade ZIP.")

            total = 0
            ultimo = 0
            linhas = 0
            with planilha.open(arquivo_xml) as aba:
                for _, elemento in ET.iterparse(aba, events=("end",)):
                    if elemento.tag != NS + "row":
                        continue
                    linhas += 1
                    if linhas == 1:
                        elemento.clear()  # cabecalho
                        continue

                    celulas: dict[str, str] = {}
                    for posicao, celula in enumerate(elemento.findall(NS + "c")):
                        identificador = celula.attrib.get("r", "")
                        correspondencia = re.match(r"[A-Z]+", identificador)
                        # A planilha da Caixa omite referencias de celula (r="A2")
                        # e ate os numeros das linhas em parte do XML. Nesse caso,
                        # as primeiras oito celulas seguem a ordem A, B, C ... H.
                        coluna = (
                            correspondencia.group() if correspondencia
                            else chr(ord("A") + posicao) if posicao < 26 else ""
                        )
                        if coluna not in ("A", *COLUNAS_DEZENAS):
                            continue
                        valor = celula.find(NS + "v")
                        if valor is not None and valor.text is not None:
                            celulas[coluna] = valor.text

                    if not celulas:
                        elemento.clear()
                        continue
                    try:
                        concurso = int(celulas["A"])
                        dezenas = [int(celulas[coluna]) for coluna in COLUNAS_DEZENAS]
                    except (KeyError, ValueError) as exc:
                        raise ErroDownload("Concurso com colunas ausentes ou invalidas.") from exc
                    if concurso != ultimo + 1:
                        raise ErroDownload(
                            f"Sequencia de concursos inconsistente: {ultimo} -> {concurso}."
                        )
                    if len(set(dezenas)) != 6 or any(not 1 <= n <= 60 for n in dezenas):
                        raise ErroDownload(f"Dezenas invalidas no concurso {concurso}.")
                    total += 1
                    ultimo = concurso
                    elemento.clear()

            if total == 0:
                raise ErroDownload("A planilha nao contem concursos.")
            return ultimo, total
    except (BadZipFile, ET.ParseError, OSError) as exc:
        raise ErroDownload(f"Arquivo XLSX invalido: {exc}") from exc


def consultar_ultimo_concurso(
    timeout: float, tentativas: int, log: Callable[[str], None] | None = None
) -> int:
    dados = obter_bytes(URL_ULTIMO, timeout, tentativas, "application/json", log)
    try:
        numero = int(json.loads(dados)["numero"])
        if numero <= 0:
            raise ValueError("Numero de concurso nao positivo")
        return numero
    except (ValueError, KeyError, TypeError) as exc:
        raise ErroDownload("Resposta invalida na consulta ao ultimo concurso.") from exc


def salvar_atomicamente(destino: Path, dados: bytes) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporario: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", prefix=".megasena-", suffix=".tmp", dir=destino.parent, delete=False
        ) as arquivo:
            temporario = Path(arquivo.name)
            arquivo.write(dados)
            arquivo.flush()
            os.fsync(arquivo.fileno())
        temporario.replace(destino)
    finally:
        if temporario is not None:
            temporario.unlink(missing_ok=True)


def baixar_historico(
    destino: Path,
    timeout: float = 25,
    tentativas: int = 3,
    verificar_atualidade: bool = True,
    log: Callable[[str], None] | None = None,
) -> ResultadoDownload:
    """Baixa, valida e salva o histórico em `destino`. Levanta ErroDownload em falhas.

    Se o arquivo baixado não estiver atualizado em relação à API de último
    concurso, o arquivo local existente é preservado.
    """
    dados = obter_bytes(URL_HISTORICO, timeout, tentativas, ACCEPT_XLSX, log)
    ultimo, total = validar_historico(dados)
    if verificar_atualidade:
        ultimo_api = consultar_ultimo_concurso(timeout, tentativas, log)
        if ultimo != ultimo_api:
            raise ErroDownload(
                f"Historico esta no concurso {ultimo}, mas a API informa {ultimo_api}. "
                "O arquivo existente foi preservado; tente mais tarde."
            )

    resumo = hashlib.sha256(dados).hexdigest()
    if destino.is_file() and hashlib.sha256(destino.read_bytes()).hexdigest() == resumo:
        return ResultadoDownload(destino, ultimo, total, resumo, alterado=False)

    salvar_atomicamente(destino, dados)
    return ResultadoDownload(destino, ultimo, total, resumo, alterado=True)
