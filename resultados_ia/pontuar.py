"""Pontuação das 12 execuções contra os gabaritos (cenarios/gabaritos).

A regra padrão classifica cada campo automaticamente; os casos em EXC e FATOS_AUSENTES
são as classificações manuais do avaliador, descritas na planilha Pontuacao_cenarios_IA.xlsx.
Uso: python pontuar.py  (requer openpyxl)
"""
import json,glob,sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from pathlib import Path
BASE = Path(__file__).resolve().parent
R = str(BASE) + "/"; G = str(BASE.parent / "cenarios" / "gabaritos") + "/"
# Exceções à regra padrão (campo com conteúdo e gabarito com conteúdo = Correto; ambos vazios = Vazio correto)
EXC={
 ("cenario1",1,"plano.conduta"):("Omitido","Campo vazio; o conteúdo está em prescrições e orientações"),
 ("cenario2",3,"subjetivo.historia_doenca_atual"):("Parcial","Falta o contato com vizinhos com dengue (foi para história familiar)"),
 ("cenario2",3,"subjetivo.historia_familiar"):("Preenchido indevido - erro de seção","Vizinhos com dengue registrados como história familiar"),
 ("cenario4",1,"plano.conduta"):("Parcial","Não registra a decisão de não usar antibiótico"),
 ("cenario4",3,"subjetivo.historia_doenca_atual"):("Parcial","Falta o marido com sintomas semelhantes"),
 ("cenario4",3,"plano.conduta"):("Parcial","Não registra a decisão de não usar antibiótico"),
}
FATOS_AUSENTES={("cenario2",e,"Risco de desidratação"):"Omissão maior" for e in (1,2,3)}
FATOS_AUSENTES[("cenario4",3,"Marido com sintomas semelhantes")]="Omissão menor"
wb=Workbook(); ws=wb.active; ws.title="Campos"
ws.append(["Cenário","Execução","Campo","Gabarito","Saída do algoritmo","Classificação","Observação"])
wf=wb.create_sheet("Fatos"); wf.append(["Cenário","Execução","Fato","Crítico","Presente","Classificação"])
res={}
for gpath in sorted(glob.glob(G+"*.json")):
    key=gpath.split("/")[-1][:8]; g=json.load(open(gpath)); cen=g["cenario"]
    for f in sorted(glob.glob(R+key+"*.json")):
        e=int(f.split("_exec")[1][0]); p=json.load(open(f))["prontuario"]
        for b,cs in g["prontuario_esperado"].items():
            for c,v in cs.items():
                k=f"{b}.{c}"; out=p[b][c]
                if (key,e,k) in EXC: cl,obs=EXC[(key,e,k)]
                elif v is None: cl,obs=("Vazio correto" if out in (None,"") else "Preenchido indevido"),""
                else: cl,obs=("Correto" if out else "Omitido"),""
                ws.append([cen,e,k,v or "(vazio)",out or "(vazio)",cl,obs])
                res.setdefault(cen,[]).append((e,cl))
        for x in g["fatos"]:
            aus=FATOS_AUSENTES.get((key,e,x["fato"]))
            wf.append([cen,e,x["fato"],"Sim" if x["critico"] else "Não","Não" if aus else "Sim",aus or "Presente"])
            res.setdefault(cen+"#f",[]).append(not aus)
wr=wb.create_sheet("Resumo",0)
wr.append(["Cenário","Comparações","Corretos","Parciais","Incorretos","Omitidos","Acerto (%)","Vazios corretos","Preenchidos indevidos","Fatos presentes","Fatos esperados","Cobertura (%)"])
T=[0]*10
for cen in ["Caso base","Pediátrico","Assintomático","Gastrointestinal"]:
    cls=[c for _,c in res[cen]]; n=sum(c in("Correto","Parcial","Incorreto","Omitido") for c in cls)
    v=[cls.count("Correto"),cls.count("Parcial"),cls.count("Incorreto"),cls.count("Omitido")]
    vc=cls.count("Vazio correto"); pi=sum(c.startswith("Preenchido") for c in cls)
    fp=sum(res[cen+"#f"]); fe=len(res[cen+"#f"])
    wr.append([cen,n,*v,round(100*v[0]/n,1),vc,pi,fp,fe,round(100*fp/fe,1)])
    for i,x in enumerate([n,*v,vc,pi,fp,fe]): T[i]+=x
    per=[round(100*sum(1 for e,c in res[cen] if e==k and c=="Correto")/sum(1 for e,c in res[cen] if e==k and c in("Correto","Parcial","Incorreto","Omitido")),1) for k in (1,2,3)]
    print(cen,n,v,vc,pi,fp,fe,"por exec",per)
wr.append(["Total",T[0],*T[1:5],round(100*T[1]/T[0],1),T[5],T[6],T[7],T[8],round(100*T[7]/T[8],1)])
print("Total",T, round(100*T[1]/T[0],1), round(100*T[7]/T[8],1))
for s in wb:
    for c in s[1]: c.font=Font(bold=True,color="FFFFFF"); c.fill=PatternFill("solid",fgColor="14213D")
    for row in s.iter_rows():
        for c in row: c.alignment=Alignment(wrap_text=True,vertical="top")
for col,w in zip("ABCDEFG",(16,9,34,50,50,26,40)): ws.column_dimensions[col].width=w
wb.save(BASE / "Pontuacao_cenarios_IA.xlsx")
