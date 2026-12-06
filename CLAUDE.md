# CLAUDE.md — Prontuário por Voz

Algoritmo de escriba digital (TCC II, IF Sudeste MG, agora evoluindo para produto próprio com o orientador).
Transforma o áudio de uma consulta em um **rascunho** de prontuário SOAP com 22 campos, que o profissional revisa e assina.
Fluxo: áudio → Whisper (transcrição) → Gemini (extração com esquema Pydantic) → validação → métricas.

## Princípio central
**Campo vazio é melhor que campo inventado.** Toda mudança no prompt, no esquema ou no modelo deve preservar isso.
Qualquer alteração que afete a saída precisa ser reavaliada nos 4 cenários (ver "Avaliação").

## Stack
- Python 3, `openai` (Whisper `whisper-1`), `google-genai` (Gemini), `pydantic>=2`
- Chaves só por variável de ambiente: `OPENAI_API_KEY`, `GEMINI_API_KEY` (`.env` é ignorado pelo Git)

## Comandos
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python pipeline_medico.py <audio> --cenario "<nome>" --repeticoes 3 [--saida <pasta>] [--referencia <txt>]
python pipeline_medico.py --modelo-gabarito > gabarito.json
```

## Estrutura
| Caminho | Conteúdo |
| --- | --- |
| `pipeline_medico.py` | Pipeline completo: configuração, esquema SOAP (Pydantic), prompts, chamadas, retries, métricas, CLI |
| `calcular_wer.py` | WER avulso (histórico; o pipeline já calcula com `--referencia`) |
| `cenarios/roteiros/` | 4 consultas simuladas, revisadas por médica |
| `cenarios/gerar_audios.py` | Gera áudios com vozes neurais pt-BR (`edge-tts`) |
| `cenarios/gabaritos/` | Prontuário esperado, fatos clínicos e armadilhas de cada cenário |
| `resultados_ia/` | Execuções de 05/12/2026 usadas no artigo, `metricas.csv`, `pontuar.py` |

## Avaliação
Os resultados em `resultados_ia/` são os do artigo: **não sobrescreva**. Para novos experimentos use outra pasta em `--saida`
(ex.: `resultados_<data>_<mudanca>/`) e compare com `pontuar.py`.

## Convenções
- Código e comentários em português; funções pequenas, com type hints.
- Mudanças no esquema SOAP: atualizar também `--modelo-gabarito`, os gabaritos e o README.
- Nunca versionar áudios reais (`*.ogg`), transcrições de pacientes reais ou chaves.
- Commits em Conventional Commits, em português.

## Rumo do projeto (produto)
- O pipeline continua em Python e vai virar um serviço HTTP (ex.: FastAPI) chamado pela API Java/Spring do app.
- Apps nativos: Android (Kotlin) primeiro, iOS (Swift) depois.
- Antes de virar serviço: separar `pipeline_medico.py` em módulos (`esquema`, `transcricao`, `extracao`, `metricas`, `cli`) e criar testes com respostas das APIs simuladas (mocks).

## Definição de pronto
1. O pipeline roda num cenário de ponta a ponta sem erro.
2. Se a saída pode ter mudado: avaliação nos 4 cenários em pasta nova e comparação registrada.
3. README e este arquivo atualizados.
