"""
Calcula o WER das execuções já salvas, sem chamar nenhuma API.

Compara a transcrição de cada execução (resultados/*.json) com a transcrição
de referência corrigida por humanos (referencias/<nome do áudio>.txt) e grava
o valor na coluna 'wer' do resultados/metricas.csv. As demais colunas,
inclusive as preenchidas à mão, não são alteradas.

Uso:
    python calcular_wer.py
    python calcular_wer.py --resultados resultados --referencias referencias
"""
import argparse
import csv
import json
from pathlib import Path

from pipeline_medico import calcular_wer, normalizar_texto


def main():
    parser = argparse.ArgumentParser(description="Preenche a coluna WER do metricas.csv")
    parser.add_argument("--resultados", default="resultados")
    parser.add_argument("--referencias", default="referencias")
    args = parser.parse_args()

    pasta_res, pasta_ref = Path(args.resultados), Path(args.referencias)
    caminho_csv = pasta_res / "metricas.csv"

    # transcrição de cada execução, indexada pela mesma chave da linha do CSV
    transcricoes = {}
    for arquivo_json in pasta_res.glob("*.json"):
        dados = json.loads(arquivo_json.read_text(encoding="utf-8"))
        m = dados.get("metricas", {})
        if dados.get("transcricao"):
            chave = (m.get("data_hora"), m.get("arquivo"), str(m.get("execucao")))
            transcricoes[chave] = dados["transcricao"]

    with open(caminho_csv, newline="", encoding="utf-8-sig") as f:
        leitor = csv.DictReader(f, delimiter=";")
        colunas, linhas = leitor.fieldnames, list(leitor)

    referencias, preenchidas = {}, 0
    for linha in linhas:
        chave = (linha["data_hora"], linha["arquivo"], str(linha["execucao"]))
        if chave not in transcricoes:
            continue
        nome = Path(linha["arquivo"]).stem
        if nome not in referencias:
            arquivo_ref = pasta_ref / f"{nome}.txt"
            referencias[nome] = arquivo_ref.read_text(encoding="utf-8") if arquivo_ref.exists() else None
            if referencias[nome] is None:
                print(f"  Sem referência para {nome} (esperado: {arquivo_ref})")
        if referencias[nome]:
            wer = calcular_wer(referencias[nome], transcricoes[chave])
            linha["wer"] = round(wer, 4)
            preenchidas += 1
            print(f"  {linha['cenario']:<18} exec {linha['execucao']}: WER {wer:.2%} "
                  f"({len(normalizar_texto(referencias[nome]))} palavras na referência)")

    with open(caminho_csv, "w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=colunas, delimiter=";")
        escritor.writeheader()
        escritor.writerows(linhas)
    print(f"\nWER gravado em {preenchidas} execução(ões) de {caminho_csv}")


if __name__ == "__main__":
    main()
