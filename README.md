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

O WER é calculado pelo próprio pipeline com a opção `--referencia` (`calcular_wer.py` é a versão avulsa, mantida por histórico).

## Replicação da avaliação do artigo

As consultas usadas no artigo foram inteiramente geradas por IA, sem participação de pessoas:

| Pasta | Conteúdo |
| --- | --- |
| `cenarios/roteiros/` | Os 4 roteiros (descrição do cenário e diálogo), revisados por médica |
| `cenarios/gerar_audios.py` | Gera os áudios com vozes neurais pt-BR (`pip install edge-tts`) |
| `cenarios/audios_ia/` | Áudios gerados e o texto de referência de cada um (para o WER) |
| `cenarios/gabaritos/` | Prontuário esperado, fatos clínicos e armadilhas de cada cenário |
| `resultados_ia/` | As 12 execuções de 05/12/2026, `metricas.csv`, a pontuação e `pontuar.py` |

Para reproduzir:

```bash
cd cenarios && python gerar_audios.py && cd ..
python pipeline_medico.py cenarios/audios_ia/cenario1_caso_base.mp3 --cenario "Caso base" --repeticoes 3 --saida resultados_ia --referencia cenarios/audios_ia/cenario1_caso_base_referencia.txt
# repita para os cenários 2 a 4
python resultados_ia/pontuar.py
```

Os modelos são acessados por APIs comerciais (whisper-1 e gemini-3.6-flash); versões futuras podem gerar resultados diferentes.

## Privacidade

Os áudios (`*.ogg`) e o arquivo `.env` são ignorados pelo Git. Não envie gravações ou dados de pacientes ao repositório.
