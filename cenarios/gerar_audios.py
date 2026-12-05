"""
Gera os áudios das consultas simuladas a partir dos roteiros (pasta roteiros/*.json),
usando vozes neurais em português do Brasil via edge-tts (gratuito).

Uso:
    pip install edge-tts
    python gerar_audios.py                 # gera todos os cenários
    python gerar_audios.py cenario2_pediatrico

Saídas (pasta audios_ia/):
    <id>.mp3                  áudio da consulta, uma voz por personagem
    <id>_referencia.txt       texto falado, na ordem (transcrição de referência)
    vozes_usadas.json         voz efetivamente usada por personagem, para o artigo
"""
import asyncio
import json
import sys
from pathlib import Path

import edge_tts

PASTA = Path(__file__).resolve().parent
ROTEIROS = PASTA / "roteiros"
SAIDA = PASTA / "audios_ia"
VELOCIDADE = "+0%"   # ritmo de fala; mantenha igual para todos os cenários
TENTATIVAS = 4


async def vozes_ptbr():
    vozes = await edge_tts.list_voices()
    return {v["ShortName"]: v.get("Gender", "") for v in vozes if v["Locale"] == "pt-BR"}


def escolher_voz(pedida, disponiveis, genero_padrao):
    """Usa a voz pedida; se não existir, a primeira pt-BR do mesmo gênero."""
    if pedida in disponiveis:
        return pedida
    for nome, genero in disponiveis.items():
        if genero == genero_padrao:
            print(f"  aviso: voz {pedida} indisponível, usando {nome}")
            return nome
    raise RuntimeError(f"Nenhuma voz pt-BR disponível para substituir {pedida}")


async def sintetizar(texto, voz):
    for tentativa in range(1, TENTATIVAS + 1):
        try:
            audio = b""
            async for parte in edge_tts.Communicate(texto, voz, rate=VELOCIDADE).stream():
                if parte["type"] == "audio":
                    audio += parte["data"]
            if audio:
                return audio
        except Exception as erro:  # falha de rede ou do serviço
            print(f"  tentativa {tentativa} falhou: {erro}")
        await asyncio.sleep(3 * tentativa)
    raise RuntimeError(f"Não foi possível sintetizar: {texto[:40]}...")


async def gerar(arquivo, disponiveis, registro):
    roteiro = json.loads(arquivo.read_text(encoding="utf-8"))
    ident = roteiro["id"]
    print(f"Gerando {ident} ({len(roteiro['falas'])} falas)...")

    vozes = {}
    for personagem, voz in roteiro["personagens"].items():
        genero = "Male" if "Antonio" in voz else "Female"
        vozes[personagem] = escolher_voz(voz, disponiveis, genero)
    registro[ident] = vozes

    blocos, linhas = [], []
    for personagem, texto in roteiro["falas"]:
        blocos.append(await sintetizar(texto, vozes[personagem]))
        linhas.append(texto)

    # Os trechos MP3 têm o mesmo formato e são concatenados diretamente.
    (SAIDA / f"{ident}.mp3").write_bytes(b"".join(blocos))
    (SAIDA / f"{ident}_referencia.txt").write_text("\n".join(linhas), encoding="utf-8")
    print(f"  ok: audios_ia/{ident}.mp3")


async def main():
    SAIDA.mkdir(exist_ok=True)
    filtro = sys.argv[1:] or None
    arquivos = sorted(ROTEIROS.glob("*.json"))
    if filtro:
        arquivos = [a for a in arquivos if a.stem in filtro]
    disponiveis = await vozes_ptbr()
    print("Vozes pt-BR disponíveis:", ", ".join(disponiveis))
    registro = {}
    for arquivo in arquivos:
        await gerar(arquivo, disponiveis, registro)
    (SAIDA / "vozes_usadas.json").write_text(
        json.dumps({"velocidade": VELOCIDADE, "edge_tts": getattr(edge_tts, "__version__", "?"), "cenarios": registro},
                   ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main())
