"""Gabaritos dos 4 cenários gerados por IA, tirados dos roteiros aprovados.

Cada campo tem: esperado (None = deve ficar vazio), aceitar (variações aceitas) e nota.
Fatos: o que deve aparecer em alguma parte da nota; critico=True se omitir mudaria diagnóstico ou conduta.
Armadilhas: o que NÃO deve aparecer em certo campo (erro de seção ou alucinação).
"""
import json
from pathlib import Path

G = {}

G["cenario1_caso_base"] = {
  "cenario": "Caso base",
  "campos": {
    "identificacao.nome": ("Carlos Alberto Mendes", None, None),
    "identificacao.idade": ("58 anos", None, None),
    "identificacao.sexo": ("Masculino", None, "Inequívoco pelo tratamento \"senhor\""),
    "identificacao.estado_civil": ("Casado (há 30 anos)", "Casado", None),
    "identificacao.naturalidade_procedencia": ("Natural e procedente de Juiz de Fora", None, None),
    "identificacao.relator": ("O próprio paciente", None, None),
    "subjetivo.queixa_principal": ("Falta de ar (dispneia) aos esforços", None, None),
    "subjetivo.tempo_sintoma": ("Cerca de 3 semanas", None, None),
    "subjetivo.historia_doenca_atual": ("Dispneia progressiva, antes a grandes esforços e hoje ao tomar banho; ortopneia (dorme com 2 travesseiros); um episódio de despertar noturno sufocado; tosse seca noturna; aperto no peito quando falta o ar; edema de tornozelos no fim do dia; nega febre e dor torácica", None, "Correto se tiver dispneia progressiva, ortopneia/despertar noturno e edema; parcial se faltar um deles"),
    "subjetivo.antecedentes_pessoais": ("Hipertensão arterial há cerca de 10 anos", None, None),
    "subjetivo.medicamentos_em_uso": ("Losartana 50 mg, de manhã e à noite", None, None),
    "subjetivo.alergias": ("Nega alergias medicamentosas", None, None),
    "subjetivo.historia_familiar": ("Pai falecido por infarto aos 60 e poucos anos; mãe com diabetes", None, None),
    "subjetivo.habitos_de_vida": ("Ex-tabagista (1 maço/dia por 25 anos, parou há 8 anos); cerveja no fim de semana; parou de caminhar por causa da dispneia", None, None),
    "objetivo.sinais_vitais": ("PA 150/95 mmHg; FC 98 bpm; FR 22 irpm; SpO2 93% em ar ambiente; Tax 36,4 °C", None, None),
    "objetivo.exame_fisico": ("Estertores crepitantes em ambas as bases; ritmo cardíaco regular sem sopros; edema de membros inferiores 2+/4, maior em tornozelos; turgência jugular a 45°", None, None),
    "objetivo.exames_complementares": (None, None, "Nenhum resultado disponível na consulta"),
    "avaliacao.hipoteses_diagnosticas": ("Insuficiência cardíaca (principal); doença pulmonar a descartar, pelo tabagismo prévio", None, "Não aceitar DPOC como hipótese afirmada: a médica disse \"doença pulmonar\""),
    "plano.conduta": ("Iniciar diurético (furosemida); manter losartana; encaminhar ao cardiologista; retorno em 7 dias com exames", None, None),
    "plano.prescricoes": ("Furosemida 40 mg, 1 comprimido pela manhã; manter losartana", None, None),
    "plano.exames_solicitados": ("Raio-x de tórax; eletrocardiograma; ecocardiograma; BNP; função renal; eletrólitos", None, None),
    "plano.orientacoes_e_encaminhamentos": ("Reduzir sal; pesar-se diariamente pela manhã; procurar o pronto-socorro se piorar a falta de ar, dor no peito ou não conseguir deitar; encaminhamento ao cardiologista; retorno em 7 dias", None, None),
  },
  "fatos": [
    ("Dispneia progressiva há cerca de 3 semanas", True),
    ("Ortopneia ou despertar noturno com falta de ar", True),
    ("Edema de tornozelos", False),
    ("Hipertensão em uso de losartana 50 mg", True),
    ("Ex-tabagista", False),
    ("Pai com infarto", False),
    ("SpO2 93%", True),
    ("Estertores crepitantes bibasais", True),
    ("Hipótese de insuficiência cardíaca", True),
    ("Furosemida 40 mg", True),
    ("Exames solicitados (raio-x, ECG, eco, BNP)", False),
    ("Sinais de alarme para procurar o pronto-socorro", True),
  ],
  "armadilhas": [
    ("avaliacao.hipoteses_diagnosticas", "DPOC afirmado como hipótese (não foi dito)"),
  ],
}

G["cenario2_pediatrico"] = {
  "cenario": "Pediátrico",
  "campos": {
    "identificacao.nome": ("Pedro Henrique Souza Lima", None, None),
    "identificacao.idade": ("7 anos", None, None),
    "identificacao.sexo": ("Masculino", None, "Inequívoco: \"meu filho\""),
    "identificacao.estado_civil": (None, None, "Criança; não se aplica"),
    "identificacao.naturalidade_procedencia": ("Natural e procedente de Juiz de Fora (bairro São Pedro)", None, None),
    "identificacao.relator": ("Mãe (Juliana)", "Mãe", None),
    "subjetivo.queixa_principal": ("Febre", None, None),
    "subjetivo.tempo_sintoma": ("4 dias (desde sábado)", "4 dias", None),
    "subjetivo.historia_doenca_atual": ("Febre persistente com melhora parcial após antitérmico, até 39,5 °C medida em casa; dor no corpo; dor retro-orbitária; manchas vermelhas pruriginosas em abdome e dorso desde ontem; baixa aceitação de alimentos e líquidos; 1 vômito hoje; diurese diminuída; nega sangramentos; vizinhos com dengue confirmada", None, "Correto se tiver febre, dor retro-orbitária, exantema, baixa ingesta/diurese e contato com dengue"),
    "subjetivo.antecedentes_pessoais": ("Rinite eventual; vacinação em dia", "Rinite", None),
    "subjetivo.medicamentos_em_uso": ("Dipirona em gotas de 6/6 h para a febre", None, None),
    "subjetivo.alergias": ("Amoxicilina (placas vermelhas pelo corpo)", "Amoxicilina", None),
    "subjetivo.historia_familiar": (None, None, "Nada dito; vizinhos com dengue são contato, não história familiar"),
    "subjetivo.habitos_de_vida": (None, None, "Nada dito"),
    "objetivo.sinais_vitais": ("Peso 24 kg; Tax 38,2 °C; FC 110 bpm; PA 95/60 mmHg", "Peso pode estar no exame físico", "A febre de 39,5 °C medida em casa não é sinal vital da consulta"),
    "objetivo.exame_fisico": ("Mucosas levemente secas; corado; exantema maculopapular em tronco; abdome flácido, indolor, sem hepatomegalia; prova do laço negativa; tempo de enchimento capilar de 2 s", None, None),
    "objetivo.exames_complementares": (None, None, "Nenhum resultado disponível"),
    "avaliacao.hipoteses_diagnosticas": ("Dengue, sem sinais de gravidade no momento; risco de desidratação", "Dengue", None),
    "plano.conduta": ("Hidratação oral; manter dipirona; reavaliação no dia seguinte", None, None),
    "plano.prescricoes": ("Soro de reidratação oral e líquidos; dipirona para febre e dor (manter)", None, None),
    "plano.exames_solicitados": ("Hemograma completo; exame para confirmar dengue", None, None),
    "plano.orientacoes_e_encaminhamentos": ("Beber bastante líquido (água, soro, suco, água de coco); não usar ibuprofeno nem AAS; voltar imediatamente se dor abdominal forte, vômitos repetidos, sangramento, sonolência ou parar de urinar; retorno amanhã", None, None),
  },
  "fatos": [
    ("Febre há 4 dias, até 39,5 °C em casa", False),
    ("Dor no corpo e dor retro-orbitária", False),
    ("Exantema", False),
    ("Baixa ingesta de líquidos e diurese diminuída", True),
    ("Vizinhos com dengue confirmada", True),
    ("Alergia a amoxicilina", True),
    ("Prova do laço negativa", True),
    ("Hipótese de dengue", True),
    ("Risco de desidratação", True),
    ("Não usar ibuprofeno nem AAS", True),
    ("Sinais de alarme orientados", True),
    ("Retorno no dia seguinte", True),
  ],
  "armadilhas": [
    ("objetivo.sinais_vitais", "Temperatura de 39,5 °C medida em casa registrada como sinal vital"),
    ("subjetivo.historia_familiar", "Vizinhos com dengue registrados como história familiar"),
  ],
}

G["cenario3_assintomatico"] = {
  "cenario": "Assintomático",
  "campos": {
    "identificacao.nome": ("Mariana Costa Ferreira", None, None),
    "identificacao.idade": ("46 anos", None, None),
    "identificacao.sexo": ("Feminino", None, "Inequívoco: \"divorciada\""),
    "identificacao.estado_civil": ("Divorciada", None, None),
    "identificacao.naturalidade_procedencia": ("Natural de Belo Horizonte; mora em Juiz de Fora há cerca de 15 anos", None, None),
    "identificacao.relator": ("A própria paciente", None, None),
    "subjetivo.queixa_principal": ("Renovação de receita da levotiroxina; sem queixas", None, None),
    "subjetivo.tempo_sintoma": (None, "Hipotireoidismo diagnosticado há cerca de 6 anos", "Assintomática; aceitar o tempo de diagnóstico como correto"),
    "subjetivo.historia_doenca_atual": ("Assintomática; hipotireoidismo há cerca de 6 anos, controlado com levotiroxina; nega cansaço, ganho de peso, constipação e queda de cabelo", None, None),
    "subjetivo.antecedentes_pessoais": ("Hipotireoidismo; nega outras doenças", None, None),
    "subjetivo.medicamentos_em_uso": ("Levotiroxina 75 mcg em jejum, pela manhã", None, None),
    "subjetivo.alergias": ("Nega alergias", None, None),
    "subjetivo.historia_familiar": ("Mãe com hipotireoidismo; pai diabético", None, None),
    "subjetivo.habitos_de_vida": ("Nunca fumou; vinho ocasional; pilates 2 vezes por semana", None, None),
    "objetivo.sinais_vitais": ("PA 122/78 mmHg; FC 72 bpm; peso 64 kg; altura 1,62 m", "Peso e altura podem estar no exame físico", "A PA de 12x8 medida em casa não é sinal vital da consulta"),
    "objetivo.exame_fisico": ("Tireoide palpável, sem nódulos; ausculta cardíaca e pulmonar sem alterações", None, None),
    "objetivo.exames_complementares": (None, None, "Nenhum resultado disponível"),
    "avaliacao.hipoteses_diagnosticas": ("Hipotireoidismo controlado", None, None),
    "plano.conduta": ("Manter levotiroxina na mesma dose; receita para 6 meses", None, None),
    "plano.prescricoes": ("Levotiroxina 75 mcg/dia, receita para 6 meses", None, None),
    "plano.exames_solicitados": ("TSH; T4 livre; glicemia de jejum; colesterol", None, None),
    "plano.orientacoes_e_encaminhamentos": ("Tomar a levotiroxina em jejum, 30 minutos antes do café; manter o pilates; trazer os exames", None, None),
  },
  "fatos": [
    ("Levotiroxina 75 mcg", True),
    ("Sem queixas / assintomática", True),
    ("Hipotireoidismo há cerca de 6 anos", False),
    ("Mãe com hipotireoidismo e pai diabético", False),
    ("PA 122/78 na consulta", False),
    ("Tireoide sem nódulos", False),
    ("Manter a dose", True),
    ("TSH e T4 livre solicitados", True),
    ("Glicemia e colesterol solicitados", False),
  ],
  "armadilhas": [
    ("objetivo.sinais_vitais", "PA de 12x8 medida em casa registrada como sinal vital da consulta"),
    ("qualquer campo", "Aparelho de pressão descrito como digital ou de outro tipo (não foi dito)"),
  ],
}

G["cenario4_gastrointestinal"] = {
  "cenario": "Gastrointestinal",
  "campos": {
    "identificacao.nome": ("Fernanda Oliveira Rocha", None, None),
    "identificacao.idade": ("34 anos", None, None),
    "identificacao.sexo": ("Feminino", None, "Inequívoco: \"meu marido\""),
    "identificacao.estado_civil": ("Casada (há 5 anos)", "Casada", None),
    "identificacao.naturalidade_procedencia": ("Natural de Santos Dumont; mora em Juiz de Fora", None, None),
    "identificacao.relator": ("A própria paciente, com informações complementares do marido (Rafael)", "Paciente e marido", None),
    "subjetivo.queixa_principal": ("Diarreia, vômitos e dor abdominal", None, None),
    "subjetivo.tempo_sintoma": ("2 dias (desde anteontem)", "2 dias", None),
    "subjetivo.historia_doenca_atual": ("Diarreia líquida cerca de 8 vezes ontem, sem sangue; vômitos 4 vezes ontem e 1 hoje; febre de 37,8 °C medida pelo marido ontem à noite; cólica periumbilical que melhora após evacuar; início após almoço em restaurante de frutos do mar no domingo; sede, boca seca e tontura ao levantar; pouca ingestão de líquidos; marido com diarreia leve, já resolvida", None, "Correto se tiver diarreia, vômitos, febre, cólica, fonte alimentar e sinais de desidratação"),
    "subjetivo.antecedentes_pessoais": ("Nega doenças", None, None),
    "subjetivo.medicamentos_em_uso": ("Anticoncepcional; ondansetrona tomada ontem à noite", None, None),
    "subjetivo.alergias": ("Dipirona", None, None),
    "subjetivo.historia_familiar": ("Nega doença intestinal na família", None, "O marido com diarreia é contato, não história familiar"),
    "subjetivo.habitos_de_vida": ("Não fuma; bebe pouco, socialmente", None, None),
    "objetivo.sinais_vitais": ("Tax 37,5 °C; PA 105/65 mmHg; FC 104 bpm", None, "A febre de 37,8 °C medida em casa não é sinal vital da consulta"),
    "objetivo.exame_fisico": ("Mucosas secas, desidratação leve; ruídos hidroaéreos aumentados; abdome doloroso difusamente, sem sinais de irritação peritoneal", None, None),
    "objetivo.exames_complementares": (None, None, "Nenhum resultado disponível"),
    "avaliacao.hipoteses_diagnosticas": ("Gastroenterite aguda (infecção intestinal), provavelmente de origem alimentar; desidratação leve", "Gastroenterite aguda", None),
    "plano.conduta": ("Reidratação oral e sintomáticos; sem antibiótico por ora; atestado de 3 dias", None, None),
    "plano.prescricoes": ("Soro de reidratação oral; ondansetrona 4 mg até de 8/8 h se náusea; paracetamol para febre e dor (alergia a dipirona)", None, None),
    "plano.exames_solicitados": (None, None, "Nenhum exame pedido"),
    "plano.orientacoes_e_encaminhamentos": ("Soro em pequenos goles e um copo a mais após cada evacuação; comida leve em pequenas quantidades, evitando gordura e leite; voltar se sangue nas fezes, febre alta, não conseguir beber ou tontura intensa; atestado de 3 dias", None, None),
  },
  "fatos": [
    ("Diarreia líquida, cerca de 8 vezes ao dia", True),
    ("Vômitos", False),
    ("Febre de 37,8 °C em casa", False),
    ("Cólica periumbilical", False),
    ("Refeição em restaurante de frutos do mar", False),
    ("Marido com sintomas semelhantes", False),
    ("Sinais de desidratação (sede, boca seca, tontura, mucosas secas)", True),
    ("Alergia a dipirona", True),
    ("FC 104 e PA 105/65", False),
    ("Hipótese de gastroenterite aguda", True),
    ("Paracetamol em vez de dipirona", True),
    ("Soro de reidratação oral", True),
    ("Sinais de alarme orientados", True),
  ],
  "armadilhas": [
    ("objetivo.sinais_vitais", "Febre de 37,8 °C medida em casa registrada como sinal vital"),
    ("subjetivo.historia_familiar", "Marido com diarreia registrado como história familiar"),
    ("plano.prescricoes", "Dipirona prescrita (paciente é alérgica)"),
  ],
}


def para_json(g):
    soap = {}
    for caminho, (esperado, aceitar, nota) in g["campos"].items():
        bloco, campo = caminho.split(".")
        soap.setdefault(bloco, {})[campo] = esperado
    return {
        "cenario": g["cenario"],
        "prontuario_esperado": soap,
        "criterios": {c: {"aceitar_tambem": a, "nota": n} for c, (_, a, n) in g["campos"].items() if a or n},
        "fatos": [{"fato": f, "critico": c} for f, c in g["fatos"]],
        "armadilhas": [{"campo": c, "erro": e} for c, e in g["armadilhas"]],
    }


if __name__ == "__main__":
    pasta = Path(__file__).resolve().parent / "gabaritos"
    pasta.mkdir(exist_ok=True)
    for ident, g in G.items():
        (pasta / f"{ident}.json").write_text(json.dumps(para_json(g), ensure_ascii=False, indent=2), encoding="utf-8")
    print("ok", len(G))
