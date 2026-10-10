"""Verificacao de cobertura na origem Status. Apenas leituras; sem dados pessoais."""
from __future__ import annotations
import calendar
from datetime import date,timedelta
from typing import Any

def _fold(text):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD",str(text or "").upper()) if unicodedata.category(c)!="Mn")

def last_full_months(end:date, n:int=3, as_of:date|None=None):
    max_day=min(end,(as_of or date.today())-timedelta(days=1))
    last=date(max_day.year,max_day.month,1)-timedelta(days=1)
    if max_day.day==calendar.monthrange(max_day.year,max_day.month)[1]:
        last=max_day
    months=[]
    for _ in range(n):
        start=date(last.year,last.month,1)
        months.append((start,last))
        last=start-timedelta(days=1)
    return list(reversed(months))

def _count(client,city_id:int|None,type_id:int,begin:date,end:date):
    body={"eventTypesId":type_id,
          "dateFilter":{"beginDate":begin.isoformat(),"endDate":end.isoformat()}}
    if city_id is not None:
        body["cityId"]=city_id
    answer=client.call("POST","/event/occurrences",
                       params={"page":0,"size":1,"sort":"id,asc"},json=body)
    if not isinstance(answer,dict) or not isinstance(answer.get("totalElements"),int):
        raise RuntimeError("Resposta invalida ao conferir cobertura do Status")
    return answer["totalElements"]

def check_status_coverage(client,city_id:int,all_types:list,cvli_ids:set,scenarios:list,end:date)->dict[str,Any]:
    """Dois endpoints + controles CVLI; uma ausencia anormal nao pode virar mes concluido."""
    periods=last_full_months(end,3)
    # Para backfills antigos nao afirmamos que a mesma cobertura era esperada.
    if periods[-1][1].year<2025:
        return {"status":"historico_nao_validado","periodos":[],
                "alerta":"Coleta historica; validar cobertura por epoca em separado."}
    shot_types=sorted([(int(t["id"]),str(t.get("name",""))) for t in all_types
                       if "DISPARO" in _fold(t.get("name",""))])
    if not shot_types:
        raise RuntimeError("Catalogo atual nao expoe tipos de disparo.")
    known={int(t["id"]):str(t.get("name","")) for t in all_types}
    control_ids=sorted(int(t) for t in cvli_ids
                       if "HOMICIDIO" in _fold(known.get(int(t),"")))
    if not control_ids:
        control_ids=sorted(int(t) for t in cvli_ids)
    if not control_ids:
        raise RuntimeError("Nao foram descobertos tipos CVLI de controle.")
    shot_scenarios=[s for s in scenarios if "DISPARO" in _fold(s.get("name",""))]
    if not shot_scenarios: raise RuntimeError("Cenario de disparo ausente no catalogo.")
    entries=[]
    shot_sum=0;cvli_sum=0
    for begin,finish in periods:
        shots={str(tid):_count(client,city_id,tid,begin,finish) for tid,_ in shot_types}
        controls={str(tid):_count(client,city_id,tid,begin,finish) for tid in control_ids}
        shot_sum+=sum(shots.values())
        cvli_sum+=sum(controls.values())
        entries.append({"inicio":str(begin),"fim":str(finish),
                        "disparos_por_tipo":shots,"cvli_controle_por_tipo":controls,
                        "disparos_total":sum(shots.values()),"cvli_controle_total":sum(controls.values())})
    # API do painel: segunda verificacao independente, apenas ultimo mes.
    begin,finish=periods[-1]
    scene_id=int(shot_scenarios[0]["id"])
    query={"scenario":scene_id,
           "timeFilter":{"beginTime":"00:00:00","endTime":"23:59:59"},
           "dateFilter":{"beginDate":str(begin),"endDate":str(finish)},
           "weekDays":[0,1,2,3,4,5,6]}
    algorithm=client.call("POST","/algorithms/load_events",json=query)
    if not isinstance(algorithm,list):
        raise RuntimeError("Endpoint de algoritmos mudou o formato da resposta.")
    algorithm_count=len(algorithm)
    if cvli_sum==0:
        status="inconclusivo_sem_controle"
    elif shot_sum==0 and algorithm_count==0:
        status="lacuna_disparos"
    elif shot_sum==0 and algorithm_count>0:
        status="divergencia_de_endpoints"
    else:
        status="cobertura_a_investigar"
    return {
        "status":status,
        "inicio":str(periods[0][0]),"fim":str(periods[-1][1]),
        "tipos_disparo":{str(tid):name for tid,name in shot_types},
        "tipos_cvli_controle":{str(tid):known.get(tid) for tid in control_ids},
        "periodos":entries,"total_disparos_paginado":shot_sum,
        "total_cvli_controle":cvli_sum,
        "disparos_endpoint_algoritmo_ultimo_mes":algorithm_count,
        "alerta":("A API retorna dados de CVLI, mas nenhum disparo recente nos dois endpoints."
                  " Nao afirmar ausencia real do fenomeno nem concluir a coleta silenciosamente.")
    }


def check_cvli_cvp_coverage(client,city_id:int,all_types:list,cvli_ids:set,
                            cvp_ids:set,end:date)->dict[str,Any]:
    """Cobertura de CVLI/CVP, sem depender da fonte descontinuada de disparos.

    Confere dois controles de CVP e um de CVLI por mes completo.
    """
    all_names={int(t["id"]):_fold(t.get("name","")) for t in all_types}
    def match(ids,name):
        result=sorted(int(t) for t in ids if all_names.get(int(t))==name)
        if not result: raise RuntimeError(f"Tipo de controle {name} ausente da selecao.")
        return result
    cvli_control=match(cvli_ids,"HOMICIDIO DOLOSO")
    cvp_control=match(cvp_ids,"ROUBO A PESSOA")+match(cvp_ids,"ROUBO DE VEICULO CARRO")
    months=last_full_months(end)
    rows=[]
    for begin,stop in months:
        cvli=sum(_count(client,city_id,tid,begin,stop) for tid in cvli_control)
        cvp=sum(_count(client,city_id,tid,begin,stop) for tid in cvp_control)
        rows.append({"inicio":str(begin),"fim":str(stop),
                     "cvli_controle":cvli,"cvp_controle":cvp})
    if all(row["cvli_controle"]>0 and row["cvp_controle"]>0 for row in rows):
        state="ok_cvli_cvp"
    else:
        state="lacuna_cvli_cvp"
    return {"status":state,"inicio":str(months[0][0]),"fim":str(months[-1][1]),
            "periodos":rows,"tipos_cvli":len(set(cvli_ids)),
            "tipos_cvp":len(set(cvp_ids)),
            "total_cvli_controle":sum(row["cvli_controle"] for row in rows),
            "total_cvp_controle":sum(row["cvp_controle"] for row in rows),
            "metodo":"Sinais sentinela de CVLI/CVP; nao substituem auditoria integral do catalogo."}
