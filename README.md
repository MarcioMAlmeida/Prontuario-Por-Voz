# Prontuário por Voz

Algoritmo de escriba digital desenvolvido no TCC II (Sistemas de Informação – IF Sudeste MG, Campus Juiz de Fora).
Transforma o áudio de uma consulta em um rascunho de prontuário no formato SOAP (22 campos), a ser revisado e assinado pelo profissional.

**Fluxo:** áudio → Whisper (transcrição) → Gemini (extração estruturada com esquema SOAP) → validação → registro de métricas.

## Instalação

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows (PowerShell); no Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

As chaves de acesso são lidas de variáveis de ambiente e **nunca** devem ser escritas no código:

- `OPENAI_API_KEY`
- `GEMINI_API_KEY`

## Uso

```bash
python pipeline_medico.py Cenario1.ogg --cenario "Caso base" --repeticoes 3
python pipeline_medico.py --modelo-gabarito > gabarito.json
```

Cada execução gera `resultados/<arquivo>_<cenario>_exec<N>_<data>.json` (transcrição, prontuário e métricas) e uma linha em `resultados/metricas.csv`.

Em falhas temporárias das APIs (408, 429, 5xx, rede), a etapa é repetida até 5 vezes, com esperas de 15, 30, 60 e 120 s; o tempo de espera não entra na medição.

`calcular_wer.py` é uma ferramenta auxiliar de cálculo de WER, mantida por histórico (a métrica não foi usada no artigo final).

## Privacidade

Os áudios (`*.ogg`) e o arquivo `.env` são ignorados pelo Git. Não envie gravações ou dados de pacientes ao repositório.
