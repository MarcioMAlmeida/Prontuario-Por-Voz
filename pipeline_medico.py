import os
import json
import time
from openai import OpenAI
from google import genai

# ==========================================
# 1. Configurações de API
# ==========================================
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

# Inicializar os clientes com o novo padrão
client_openai = OpenAI(api_key=OPENAI_API_KEY)
client_gemini = genai.Client(api_key=GEMINI_API_KEY)


def executar_pipeline(caminho_audio):
    print("\n[1] A iniciar o Pipeline de Processamento...")

    # ⏱️ INÍCIO DO CRONÓMETRO
    tempo_inicio = time.time()

    # ==========================================
    # 2. Transcrição (Speech-to-Text via Whisper)
    # ==========================================
    print(f"[2] A transcrever o ficheiro: {caminho_audio}")
    with open(caminho_audio, "rb") as arquivo_audio:
        transcricao = client_openai.audio.transcriptions.create(
            model="whisper-1",
            file=arquivo_audio
        )
    texto_bruto = transcricao.text
    print(f"    Texto transcrito: '{texto_bruto}'")

    # ==========================================
    # 3. Extração (NLP via Gemini Pro)
    # ==========================================
    print("\n[3] A extrair entidades médicas com o Gemini...")

    # Prompt estruturado: O "cérebro" do seu TCC
    prompt_sistema = f"""
    Você é um assistente médico especialista em extração de dados.
    Leia a transcrição bruta de uma consulta médica abaixo e extraia as seguintes informações:
    - Nome do paciente
    - Idade
    - Queixa Principal
    - Tempo de Sintoma
    - Observações Extras (se houver)

    Regra de ouro: Retorne APENAS um formato JSON válido, sem explicações adicionais ou marcações Markdown.

    Transcrição da Consulta:
    "{texto_bruto}"
    """

    # Chamada com o modelo correto que descobrimos
    resposta = client_gemini.models.generate_content(
        model='gemini-3.6-flash',
        contents=prompt_sistema,
    )

    # ==========================================
    # 4. Saída (Output Estruturado)
    # ==========================================
    print("\n[4] Prontuário Estruturado (JSON):")
    try:
        prontuario_json = json.loads(resposta.text.strip())
        print(json.dumps(prontuario_json, indent=4, ensure_ascii=False))
    except json.JSONDecodeError:
        print("Erro: A IA não retornou um formato JSON válido.")
        print("Retorno Bruto:", resposta.text)

    # ⏱️ FIM DO CRONÓMETRO E CÁLCULO
    tempo_fim = time.time()
    tempo_total = tempo_fim - tempo_inicio

    # Exibir o resultado de forma limpa para o artigo
    print("\n==========================================")
    print(f"⏱️ Tempo total de execução: {tempo_total:.2f} segundos")
    print("==========================================")


# Executar o script
if __name__ == "__main__":
    # Mantive o ficheiro que gravou no formato correto
    arquivo_teste = "AudioTeste1.ogg"

    if os.path.exists(arquivo_teste):
        executar_pipeline(arquivo_teste)
    else:
        print(f"Ficheiro '{arquivo_teste}' não encontrado. Crie um áudio de teste com este nome.")