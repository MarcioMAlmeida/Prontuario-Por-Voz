"""
Prontuário por Voz — pipeline de transcrição e extração estruturada (SOAP).

Fluxo: áudio -> Whisper (transcrição) -> Gemini (extração SOAP em JSON) -> validação -> registro.

Uso:
    python pipeline_medico.py AudioTeste1.ogg --cenario "Caso base" --repeticoes 3
    python pipeline_medico.py audios/cronico.ogg --cenario Cronico --referencia roteiros/cronico.txt
    python pipeline_medico.py --modelo-gabarito > gabaritos/cronico.json

Cada execução gera:
    resultados/<arquivo>_<cenario>_exec<N>_<data>.json  (transcrição + prontuário + métricas)
    resultados/metricas.csv                              (uma linha por execução; colunas manuais em branco)
"""

import argparse
import csv
import json
import os
import re
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field, ValidationError

# ==========================================
# 1. Configuração
# ==========================================
MODELO_ASR_PADRAO = "whisper-1"
MODELO_LLM_PADRAO = "gemini-3.6-flash"
PASTA_RESULTADOS_PADRAO = "resultados"


# ==========================================
# 2. Esquema do prontuário (formato SOAP)
# ==========================================
# Todos os campos são opcionais: o modelo deve devolver null quando a
# informação não foi dita na consulta. Isso permite medir omissões e
# alucinações campo a campo.

class Identificacao(BaseModel):
    nome: Optional[str] = Field(None, description="Nome do paciente, como dito na consulta")
    idade: Optional[str] = Field(None, description="Idade do paciente, com a unidade (anos, meses)")
    sexo: Optional[str] = Field(None, description="Sexo do paciente, somente se dito ou inequívoco no diálogo")
    estado_civil: Optional[str] = Field(None, description="Estado civil, como dito na consulta")
    naturalidade_procedencia: Optional[str] = Field(
        None, description="Onde nasceu e onde mora atualmente, com o tempo de residência se dito")
    relator: Optional[str] = Field(None, description="Quem relatou a história: paciente, mãe, pai, acompanhante etc.")


class Subjetivo(BaseModel):
    queixa_principal: Optional[str] = Field(None, description="Motivo da consulta, nas palavras do relato")
    tempo_sintoma: Optional[str] = Field(None, description="Há quanto tempo a queixa principal existe")
    historia_doenca_atual: Optional[str] = Field(None, description="Evolução, características e sintomas associados")
    antecedentes_pessoais: Optional[str] = Field(None, description="Doenças prévias, cirurgias, internações")
    medicamentos_em_uso: Optional[str] = Field(None, description="Medicamentos de uso atual, com dose se dita")
    alergias: Optional[str] = Field(None, description="Alergias relatadas; 'nega alergias' se o paciente negou")
    historia_familiar: Optional[str] = Field(None, description="Doenças em familiares, com o parentesco")
    habitos_de_vida: Optional[str] = Field(None, description="Tabagismo, etilismo, drogas, atividade física, dieta")


class Objetivo(BaseModel):
    sinais_vitais: Optional[str] = Field(None, description="Valores medidos e verbalizados (PA, FC, FR, temperatura, SpO2)")
    exame_fisico: Optional[str] = Field(None, description="Achados do exame físico verbalizados pelo profissional")
    exames_complementares: Optional[str] = Field(None, description="Resultados de exames já disponíveis citados")


class Avaliacao(BaseModel):
    hipoteses_diagnosticas: Optional[str] = Field(
        None, description="Somente hipóteses verbalizadas pelo profissional; nunca deduzidas pelo modelo")


class Plano(BaseModel):
    conduta: Optional[str] = Field(None, description="Conduta terapêutica informada")
    prescricoes: Optional[str] = Field(None, description="Medicamentos prescritos, com dose e posologia se ditas")
    exames_solicitados: Optional[str] = Field(None, description="Exames pedidos na consulta")
    orientacoes_e_encaminhamentos: Optional[str] = Field(None, description="Orientações, retorno, encaminhamentos")


class ProntuarioSOAP(BaseModel):
    identificacao: Identificacao
    subjetivo: Subjetivo
    objetivo: Objetivo
    avaliacao: Avaliacao
    plano: Plano


def caminhos_dos_campos(modelo=ProntuarioSOAP, prefixo="") -> List[str]:
    """Lista os campos folha do esquema, ex.: 'subjetivo.queixa_principal'."""
    caminhos = []
    for nome, campo in modelo.model_fields.items():
        tipo = campo.annotation
        if isinstance(tipo, type) and issubclass(tipo, BaseModel):
            caminhos += caminhos_dos_campos(tipo, f"{prefixo}{nome}.")
        else:
            caminhos.append(f"{prefixo}{nome}")
    return caminhos


CAMPOS_SOAP = caminhos_dos_campos()


def contar_campos_preenchidos(prontuario: dict) -> int:
    total = 0
    for caminho in CAMPOS_SOAP:
        valor = prontuario
        for parte in caminho.split("."):
            valor = valor.get(parte) if isinstance(valor, dict) else None
        if isinstance(valor, str) and valor.strip():
            total += 1
    return total


def modelo_de_gabarito() -> dict:
    """Prontuário vazio no mesmo formato da saída, para preencher à mão como gabarito."""
    vazio = {}
    for caminho in CAMPOS_SOAP:
        secao, campo = caminho.split(".")
        vazio.setdefault(secao, {})[campo] = None
    vazio["_fatos_clinicos_relevantes"] = ["liste aqui cada fato que a nota deveria conter"]
    return vazio


# ==========================================
# 3. Prompt de extração
# ==========================================
PROMPT_EXTRACAO = """Você é um assistente de documentação clínica. Sua tarefa é organizar a transcrição de uma consulta de saúde no formato SOAP.

Regras obrigatórias:
1. Use somente informações ditas explicitamente na transcrição. Não deduza, não complete e não interprete.
2. Se uma informação não foi mencionada, devolva null no campo. Um campo vazio é melhor que um campo inventado.
3. Avaliação: registre apenas hipóteses diagnósticas que o profissional verbalizou. Não sugira diagnósticos.
4. Objetivo: registre apenas medidas e achados de exame que foram falados em voz alta.
5. Negativas relevantes ditas na consulta (ex.: "nega alergias", "nega tabagismo") devem ser registradas.
6. Se a história foi contada por outra pessoa (mãe, acompanhante), indique isso em identificacao.relator e atribua os sintomas ao paciente, não ao relator.
7. Escreva em português, de forma objetiva, em linguagem clínica.

Transcrição da consulta:
\"\"\"{transcricao}\"\"\"
"""


# ==========================================
# 4. Métrica de transcrição (WER)
# ==========================================
def normalizar_texto(texto: str) -> List[str]:
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^\w\s]", " ", texto)
    return texto.split()


def calcular_wer(referencia: str, hipotese: str) -> float:
    """Word Error Rate = (substituições + deleções + inserções) / palavras da referência."""
    ref, hip = normalizar_texto(referencia), normalizar_texto(hipotese)
    if not ref:
        raise ValueError("A transcrição de referência está vazia.")
    anterior = list(range(len(hip) + 1))
    for i, palavra_ref in enumerate(ref, start=1):
        atual = [i] + [0] * len(hip)
        for j, palavra_hip in enumerate(hip, start=1):
            custo = 0 if palavra_ref == palavra_hip else 1
            atual[j] = min(anterior[j] + 1, atual[j - 1] + 1, anterior[j - 1] + custo)
        anterior = atual
    return anterior[-1] / len(ref)


# ==========================================
# 5. Etapas do pipeline
# ==========================================
def criar_clientes():
    from openai import OpenAI
    from google import genai

    chave_openai = os.environ.get("OPENAI_API_KEY")
    chave_gemini = os.environ.get("GEMINI_API_KEY")
    if not chave_openai or not chave_gemini:
        sys.exit("Defina as variáveis de ambiente OPENAI_API_KEY e GEMINI_API_KEY.")
    return OpenAI(api_key=chave_openai), genai.Client(api_key=chave_gemini)


def transcrever(cliente_openai, caminho_audio: Path, modelo_asr: str):
    with open(caminho_audio, "rb") as arquivo_audio:
        resposta = cliente_openai.audio.transcriptions.create(
            model=modelo_asr,
            file=arquivo_audio,
            language="pt",
            response_format="verbose_json",
            temperature=0,
        )
    duracao = getattr(resposta, "duration", None)
    return resposta.text, (float(duracao) if duracao is not None else None)


def extrair_soap(cliente_gemini, transcricao: str, modelo_llm: str) -> str:
    from google.genai import types

    resposta = cliente_gemini.models.generate_content(
        model=modelo_llm,
        contents=PROMPT_EXTRACAO.format(transcricao=transcricao),
        config=types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json",
            response_schema=ProntuarioSOAP,
        ),
    )
    return resposta.text


def validar_saida(texto_resposta: str):
    """Devolve (prontuario_dict, json_valido, esquema_valido)."""
    try:
        dados = json.loads(texto_resposta.strip())
    except (json.JSONDecodeError, AttributeError):
        return None, False, False
    try:
        return ProntuarioSOAP.model_validate(dados).model_dump(), True, True
    except ValidationError:
        return dados, True, False


STATUS_TEMPORARIOS = {408, 429, 500, 502, 503, 504}
ESPERAS_ENTRE_TENTATIVAS_S = [15, 30, 60, 120]  # até 5 tentativas no total


def erro_temporario(erro: Exception) -> bool:
    """Erros de servidor ocupado, limite de taxa ou rede, que costumam passar sozinhos."""
    status = getattr(erro, "status_code", None) or getattr(erro, "code", None)
    if isinstance(status, int) and status in STATUS_TEMPORARIOS:
        return True
    nome = type(erro).__name__
    return any(p in nome for p in ("Connection", "Timeout", "ServerError", "RateLimit"))


def com_novas_tentativas(etapa: str, funcao, *args):
    """Executa a etapa repetindo em erros temporários.

    Devolve (resultado, tempo da tentativa bem-sucedida em s, número de tentativas).
    O tempo de espera entre tentativas NÃO entra no tempo medido, para que a
    latência registrada seja a do processamento, e não a da indisponibilidade.
    """
    tentativa = 0
    while True:
        tentativa += 1
        inicio = time.perf_counter()
        try:
            resultado = funcao(*args)
            return resultado, time.perf_counter() - inicio, tentativa
        except Exception as erro:
            if not erro_temporario(erro) or tentativa > len(ESPERAS_ENTRE_TENTATIVAS_S):
                erro.tentativas = tentativa
                raise
            espera = ESPERAS_ENTRE_TENTATIVAS_S[tentativa - 1]
            print(f"    [{etapa}] erro temporário ({type(erro).__name__}: {str(erro)[:80]}). "
                  f"Nova tentativa em {espera} s...")
            time.sleep(espera)


def executar_pipeline(caminho_audio: Path, clientes, modelo_asr: str, modelo_llm: str):
    cliente_openai, cliente_gemini = clientes

    (transcricao, duracao_audio), t_transcricao, tent_transcricao = com_novas_tentativas(
        "transcrição", transcrever, cliente_openai, caminho_audio, modelo_asr)

    inicio_extracao = time.perf_counter()
    resposta_bruta, t_chamada_llm, tent_extracao = com_novas_tentativas(
        "extração", extrair_soap, cliente_gemini, transcricao, modelo_llm)
    inicio_validacao = time.perf_counter()
    prontuario, json_valido, esquema_valido = validar_saida(resposta_bruta)
    t_extracao = t_chamada_llm + (time.perf_counter() - inicio_validacao)

    return {
        "transcricao": transcricao,
        "resposta_bruta": resposta_bruta,
        "prontuario": prontuario,
        "json_valido": json_valido,
        "esquema_valido": esquema_valido,
        "duracao_audio_s": duracao_audio,
        "t_transcricao_s": t_transcricao,
        "t_extracao_s": t_extracao,
        "t_total_s": t_transcricao + t_extracao,
        "tentativas_transcricao": tent_transcricao,
        "tentativas_extracao": tent_extracao,
        "erro": "",
    }


def resultado_de_falha(erro: Exception) -> dict:
    """Execução que falhou mesmo após as novas tentativas: registrada, não descartada."""
    return {
        "transcricao": "", "resposta_bruta": "", "prontuario": None,
        "json_valido": False, "esquema_valido": False, "duracao_audio_s": None,
        "t_transcricao_s": None, "t_extracao_s": None, "t_total_s": None,
        "tentativas_transcricao": "", "tentativas_extracao": getattr(erro, "tentativas", ""),
        "erro": f"{type(erro).__name__}: {str(erro)[:200]}",
    }


# ==========================================
# 6. Registro dos resultados
# ==========================================
COLUNAS_CSV = [
    # preenchidas pelo script
    "data_hora", "arquivo", "cenario", "execucao", "modelo_asr", "modelo_llm",
    "duracao_audio_s", "t_transcricao_s", "t_extracao_s", "t_total_s", "rtf",
    "wer", "json_valido", "esquema_valido", "campos_preenchidos", "campos_total",
    "tentativas_transcricao", "tentativas_extracao", "erro",
    # preenchidas manualmente, comparando a saída com o gabarito
    "campos_corretos", "campos_parciais", "campos_incorretos", "campos_omitidos",
    "fatos_gabarito", "fatos_presentes",
    "alucinacoes_maiores", "alucinacoes_menores",
    "omissoes_maiores", "omissoes_menores",
    "erros_de_transcricao", "observacoes",
]


def atualizar_cabecalho_csv(caminho_csv: Path):
    """Se o CSV foi criado por uma versão anterior do script, reescreve com as colunas atuais
    sem perder nenhuma linha nem nenhum valor já preenchido à mão."""
    if not caminho_csv.exists():
        return
    with open(caminho_csv, newline="", encoding="utf-8-sig") as f:
        leitor = csv.DictReader(f, delimiter=";")
        if leitor.fieldnames == COLUNAS_CSV:
            return
        linhas = list(leitor)
        colunas_antigas = leitor.fieldnames or []
    colunas = COLUNAS_CSV + [c for c in colunas_antigas if c not in COLUNAS_CSV]
    with open(caminho_csv, "w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=colunas, delimiter=";", restval="")
        escritor.writeheader()
        escritor.writerows(linhas)


def arredondar(valor, casas=2):
    return round(valor, casas) if isinstance(valor, (int, float)) else ""


def registrar(resultado: dict, pasta: Path, arquivo: str, cenario: str, execucao: int,
              modelo_asr: str, modelo_llm: str, wer):
    pasta.mkdir(parents=True, exist_ok=True)
    agora = datetime.now()

    duracao = resultado["duracao_audio_s"]
    rtf = resultado["t_total_s"] / duracao if duracao else None
    prontuario = resultado["prontuario"] if isinstance(resultado["prontuario"], dict) else {}

    linha = {coluna: "" for coluna in COLUNAS_CSV}
    linha.update({
        "data_hora": agora.isoformat(timespec="seconds"),
        "arquivo": arquivo,
        "cenario": cenario,
        "execucao": execucao,
        "modelo_asr": modelo_asr,
        "modelo_llm": modelo_llm,
        "duracao_audio_s": arredondar(duracao),
        "t_transcricao_s": arredondar(resultado["t_transcricao_s"]),
        "t_extracao_s": arredondar(resultado["t_extracao_s"]),
        "t_total_s": arredondar(resultado["t_total_s"]),
        "rtf": arredondar(rtf, 3),
        "wer": arredondar(wer, 4),
        "json_valido": "Sim" if resultado["json_valido"] else "Não",
        "esquema_valido": "Sim" if resultado["esquema_valido"] else "Não",
        "campos_preenchidos": contar_campos_preenchidos(prontuario),
        "campos_total": len(CAMPOS_SOAP),
        "tentativas_transcricao": resultado.get("tentativas_transcricao", ""),
        "tentativas_extracao": resultado.get("tentativas_extracao", ""),
        "erro": resultado.get("erro", ""),
    })

    caminho_csv = pasta / "metricas.csv"
    atualizar_cabecalho_csv(caminho_csv)
    novo = not caminho_csv.exists()
    with open(caminho_csv, "a", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=COLUNAS_CSV, delimiter=";")
        if novo:
            escritor.writeheader()
        escritor.writerow(linha)

    nome_base = re.sub(r"[^\w-]+", "_", f"{Path(arquivo).stem}_{cenario}_exec{execucao}")
    caminho_json = pasta / f"{nome_base}_{agora:%Y%m%d_%H%M%S}.json"
    with open(caminho_json, "w", encoding="utf-8") as f:
        json.dump({"metricas": linha, **resultado}, f, ensure_ascii=False, indent=2)

    return linha, caminho_json


# ==========================================
# 7. Linha de comando
# ==========================================
def main(argv=None):
    parser = argparse.ArgumentParser(description="Prontuário por Voz: áudio de consulta -> prontuário SOAP em JSON")
    parser.add_argument("audio", nargs="?", help="Arquivo de áudio da consulta (.ogg, .mp3, .wav, .m4a)")
    parser.add_argument("--cenario", default="", help="Nome do cenário clínico (vai para a planilha)")
    parser.add_argument("--repeticoes", type=int, default=1, help="Quantas vezes processar o mesmo áudio")
    parser.add_argument("--execucao-inicial", type=int, default=1,
                        help="Número da primeira execução (ex.: 3 para refazer só a 3ª)")
    parser.add_argument("--referencia", help="Arquivo .txt com o texto do roteiro, para calcular o WER")
    parser.add_argument("--modelo-asr", default=MODELO_ASR_PADRAO)
    parser.add_argument("--modelo-llm", default=MODELO_LLM_PADRAO)
    parser.add_argument("--saida", default=PASTA_RESULTADOS_PADRAO, help="Pasta dos resultados")
    parser.add_argument("--modelo-gabarito", action="store_true",
                        help="Imprime um gabarito SOAP vazio para preencher à mão e sai")
    args = parser.parse_args(argv)

    if args.modelo_gabarito:
        print(json.dumps(modelo_de_gabarito(), ensure_ascii=False, indent=2))
        return 0
    if not args.audio:
        parser.error("informe o arquivo de áudio")

    caminho_audio = Path(args.audio)
    if not caminho_audio.exists():
        parser.error(f"arquivo não encontrado: {caminho_audio}")

    texto_referencia = None
    if args.referencia:
        texto_referencia = Path(args.referencia).read_text(encoding="utf-8")

    clientes = criar_clientes()
    pasta = Path(args.saida)
    cenario = args.cenario or caminho_audio.stem

    ultima = args.execucao_inicial + args.repeticoes - 1
    falhas = 0
    for execucao in range(args.execucao_inicial, ultima + 1):
        print(f"\n[{execucao}/{ultima}] Processando {caminho_audio.name} ({cenario})...")
        try:
            resultado = executar_pipeline(caminho_audio, clientes, args.modelo_asr, args.modelo_llm)
        except Exception as erro:
            falhas += 1
            resultado = resultado_de_falha(erro)
            linha, caminho_json = registrar(resultado, pasta, caminho_audio.name, cenario, execucao,
                                            args.modelo_asr, args.modelo_llm, None)
            print(f"    FALHOU após as novas tentativas: {resultado['erro']}")
            print(f"    Falha registrada no CSV. Refaça com: --execucao-inicial {execucao} --repeticoes 1")
            continue

        wer = calcular_wer(texto_referencia, resultado["transcricao"]) if texto_referencia else None
        linha, caminho_json = registrar(resultado, pasta, caminho_audio.name, cenario, execucao,
                                        args.modelo_asr, args.modelo_llm, wer)

        print("    Transcrição:", resultado["transcricao"][:200], "..." if len(resultado["transcricao"]) > 200 else "")
        tentativas = (resultado["tentativas_transcricao"], resultado["tentativas_extracao"])
        if tentativas != (1, 1):
            print(f"    Tentativas: transcrição {tentativas[0]} | extração {tentativas[1]}")
        if resultado["prontuario"] is not None:
            print(json.dumps(resultado["prontuario"], indent=4, ensure_ascii=False))
        else:
            print("    Erro: a IA não retornou JSON válido. Retorno bruto:", resultado["resposta_bruta"])
        print(f"    Tempo: transcrição {linha['t_transcricao_s']} s | extração {linha['t_extracao_s']} s | "
              f"total {linha['t_total_s']} s | RTF {linha['rtf']} | WER {linha['wer'] if linha['wer'] != '' else '-'}")
        print(f"    Campos preenchidos: {linha['campos_preenchidos']}/{linha['campos_total']}")
        print(f"    Salvo em: {caminho_json}")

    print(f"\nPlanilha de métricas: {pasta / 'metricas.csv'}")
    if falhas:
        print(f"Atenção: {falhas} execução(ões) falharam e estão marcadas na coluna 'erro'.")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
