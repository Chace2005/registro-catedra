#!/usr/bin/env python3
"""
Automatización de Registro de Cátedra — UPE (Histología y Embriología)
======================================================================
Soporta múltiples secciones (1° F, 1° B o cualquier JSON en data/).
Mantiene estrictamente separados Teoría y Práctica.

Ejemplos:
  python3 scripts/enviar_registro.py --seccion 1b --tipo teoria --hasta 2026-04-30
  python3 scripts/enviar_registro.py --seccion 1b --tipo practica --solo-links --clase 1-5
  python3 scripts/enviar_registro.py --seccion 1b --tipo teoria --clase 1-3 --enviar
"""

import argparse
import datetime
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
LOG_FILE = ROOT_DIR / "enviados_log.json"

ENTRIES = {
    "docente": "entry.1977535415",
    "curso": "entry.25557709",
    "asignatura": "entry.1715968052",
    "seccion": "entry.26725164",
    "modalidad": "entry.1883368672",
    "tipo_clase": "entry.930760689",
    "duracion": "entry.772876262",
    "fecha": "entry.2043673086",
    "unidad": "entry.1199307888",
    "contenido": "entry.993258389",
    "inicio": "entry.1717275882",
    "desarrollo": "entry.1058779983",
    "cierre": "entry.318699504",
    "recursos": "entry.1352727532",
    "observacion": "entry.1342667075",
}


def cargar_datos(ruta: Path) -> dict:
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


def cargar_log() -> dict:
    if LOG_FILE.exists():
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def guardar_log(log: dict) -> None:
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)


def parsear_rango_clases(spec: str) -> set[int]:
    nums: set[int] = set()
    for parte in spec.split(","):
        parte = parte.strip()
        if not parte:
            continue
        if "-" in parte:
            ini, fin = parte.split("-", 1)
            nums.update(range(int(ini), int(fin) + 1))
        else:
            nums.add(int(parte))
    return nums


def construir_campos(item: dict, tipo: str, cfg: dict) -> list[tuple[str, str]]:
    es_teoria = tipo == "teoria"
    duracion = cfg["duracion_teoria"] if es_teoria else cfg["duracion_practica"]
    inicio = list(cfg["inicio_teoria"] if es_teoria else cfg["inicio_practica"])
    desarrollo = list(cfg["desarrollo_teoria"] if es_teoria else cfg["desarrollo_practica"])
    cierre = list(cfg["cierre_teoria"] if es_teoria else cfg["cierre_practica"])
    recursos = list(cfg["recursos_teoria"] if es_teoria else cfg["recursos_practica"])

    eval_txt = (item.get("evaluacion") or "").strip()
    eval_lower = eval_txt.lower()

    if es_teoria:
        if "abp" in eval_lower or "casos" in eval_lower:
            if "Resolución de ejercicios y/o Estudio de casos" not in desarrollo:
                desarrollo.append("Resolución de ejercicios y/o Estudio de casos")
            if "Observación y registro en lista de Cotejo, Escala o Rúbrica" not in cierre:
                cierre.append("Observación y registro en lista de Cotejo, Escala o Rúbrica")
        if "debate" in eval_lower and "Debate y/o discusión" not in desarrollo:
            desarrollo.append("Debate y/o discusión")
        if "proyecto" in eval_lower and "Proyectos interdisciplinarios" not in desarrollo:
            desarrollo.append("Proyectos interdisciplinarios")
        observacion = f"Evaluación: {eval_txt}" if eval_txt else ""
    else:
        grupo = (cfg.get("grupo_practica") or "").strip()
        if grupo and eval_txt:
            observacion = f"{grupo} — Evaluación: {eval_txt}"
        elif grupo:
            observacion = grupo
        else:
            observacion = f"Evaluación: {eval_txt}" if eval_txt else ""

    if item.get("observacion"):
        observacion = item["observacion"]

    pares: list[tuple[str, str]] = [
        (ENTRIES["docente"], cfg["docente"]),
        (ENTRIES["curso"], cfg["curso"]),
        (ENTRIES["asignatura"], cfg["asignatura"]),
        (ENTRIES["seccion"], cfg["seccion"]),
        (ENTRIES["modalidad"], cfg["modalidad"]),
        (ENTRIES["tipo_clase"], item["tipo_clase"]),
        (ENTRIES["duracion"], duracion),
        (ENTRIES["unidad"], item["unidad"]),
        (ENTRIES["contenido"], item["contenido"]),
    ]
    for v in inicio:
        pares.append((ENTRIES["inicio"], v))
    for v in desarrollo:
        pares.append((ENTRIES["desarrollo"], v))
    for v in cierre:
        pares.append((ENTRIES["cierre"], v))
    for v in recursos:
        pares.append((ENTRIES["recursos"], v))
    if observacion:
        pares.append((ENTRIES["observacion"], observacion))
    return pares


def generar_url_prellenada(form_id: str, item: dict, tipo: str, cfg: dict) -> str:
    pares = [("usp", "pp_url")]
    pares.extend(construir_campos(item, tipo, cfg))
    pares.append((ENTRIES["fecha"], item["fecha"]))
    qs = urllib.parse.urlencode(pares, quote_via=urllib.parse.quote)
    return f"https://docs.google.com/forms/d/e/{form_id}/viewform?{qs}"


def obtener_fbzx(form_id: str) -> str:
    url = f"https://docs.google.com/forms/d/e/{form_id}/viewform"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        html = resp.read().decode("utf-8", errors="ignore")
    m = re.search(r'name="fbzx"\s+value="([^"]+)"', html)
    return m.group(1) if m else ""


def enviar_a_google_forms(form_id: str, item: dict, tipo: str, cfg: dict, fbzx: str) -> tuple[bool, str]:
    pares = construir_campos(item, tipo, cfg)
    anio, mes, dia = item["fecha"].split("-")
    pares.extend([
        (f"{ENTRIES['fecha']}_year", anio),
        (f"{ENTRIES['fecha']}_month", str(int(mes))),
        (f"{ENTRIES['fecha']}_day", str(int(dia))),
        ("fvv", "1"),
        ("pageHistory", "0,1"),
        ("submissionTimestamp", "-1"),
    ])
    if fbzx:
        pares.append(("fbzx", fbzx))

    url = f"https://docs.google.com/forms/d/e/{form_id}/formResponse"
    body = urllib.parse.urlencode(pares).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "Mozilla/5.0",
            "Referer": f"https://docs.google.com/forms/d/e/{form_id}/viewform",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            status = resp.status
            html = resp.read().decode("utf-8", errors="ignore")
            ok = status == 200 and (
                "Se ha registrado tu respuesta" in html
                or "Your response has been recorded" in html
                or "formResponse" in resp.geturl()
            )
            return ok, f"HTTP {status}"
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}: {e.reason}"
    except Exception as e:
        return False, str(e)


def main() -> int:
    parser = argparse.ArgumentParser(description="Envío rápido o enlaces prellenados para Registro de Cátedra UPE.")
    parser.add_argument("--seccion", choices=["1a", "1b", "1c", "1d", "1e", "1f", "1g"], default="1a", help="Sección UPE: 1a..1g.")
    parser.add_argument("--turno", choices=["sabado", "lunes", "martes", "jueves"], default="sabado", help="Turno de práctica (solo para 1g).")
    parser.add_argument("--archivo", default="", help="Ruta personalizada a un archivo JSON en data/.")
    parser.add_argument("--tipo", choices=["teoria", "practica"], required=True)
    parser.add_argument("--docente", default="")
    parser.add_argument("--duracion", default="")
    parser.add_argument("--modalidad", choices=["PRESENCIAL", "VIRTUAL A DISTANCIA", "SIN CLASES"], default="")
    parser.add_argument("--desde", default="")
    parser.add_argument("--hasta", default="")
    parser.add_argument("--fecha", default="")
    parser.add_argument("--clase", default="")
    parser.add_argument("--solo-links", action="store_true")
    parser.add_argument("--enviar", action="store_true")
    parser.add_argument("--forzar", action="store_true")
    parser.add_argument("--pausa", type=float, default=1.5)
    args = parser.parse_args()

    ruta = Path(args.archivo) if args.archivo else DATA_DIR / f"upe_{args.seccion}.json"
    datos = cargar_datos(ruta)
    cfg = dict(datos["config"])
    if args.docente:
        cfg["docente"] = args.docente.strip()
    if args.duracion:
        cfg["duracion_teoria" if args.tipo == "teoria" else "duracion_practica"] = args.duracion.strip()
    if args.modalidad:
        cfg["modalidad"] = args.modalidad

    if args.tipo == "practica" and "practica_turnos" in datos and args.turno in datos["practica_turnos"]:
        clases = list(datos["practica_turnos"][args.turno]["items"])
    else:
        clases = list(datos[args.tipo])
    if args.fecha:
        clases = [c for c in clases if c["fecha"] == args.fecha]
    if args.desde:
        clases = [c for c in clases if c["fecha"] >= args.desde]
    if args.hasta:
        clases = [c for c in clases if c["fecha"] <= args.hasta]
    if args.clase:
        permitidos = parsear_rango_clases(args.clase)
        clases = [c for c in clases if c["n"] in permitidos]

    sec_id = datos.get("id", f"upe_{args.seccion}")
    log = cargar_log()
    sec_log = log.setdefault(sec_id, {}).setdefault(args.tipo, {})

    print(f"=== {datos.get('titulo', sec_id)} | {args.tipo.upper()} | Docente: {cfg['docente']} | Clases: {len(clases)} ===\n")

    if args.solo_links:
        for item in clases:
            print(f"[{item['n']:02d}] {item['fecha']} | {item['contenido']}")
            print(f"     {generar_url_prellenada(datos['form_id'], item, args.tipo, cfg)}\n")
        return 0

    if not args.enviar:
        print(">>> MODO SIMULACIÓN (DRY-RUN). Agregá --enviar para ejecutar. <<<\n")
        for item in clases:
            marca = " [YA ENVIADO]" if item["fecha"] in sec_log else ""
            print(f"[{item['n']:02d}] {item['fecha']}{marca} | {item['tipo_clase']} | {item['unidad']} -> {item['contenido']}")
        return 0

    fbzx = obtener_fbzx(datos["form_id"])
    enviados = omitidos = errores = 0
    for item in clases:
        fecha = item["fecha"]
        if fecha in sec_log and not args.forzar:
            print(f"[OMITIDO] #{item['n']:02d} {fecha} ({item['contenido']})")
            omitidos += 1
            continue
        ok, detalle = enviar_a_google_forms(datos["form_id"], item, args.tipo, cfg, fbzx)
        if ok:
            enviados += 1
            sec_log[fecha] = {"n": item["n"], "contenido": item["contenido"], "enviado_en": datetime.datetime.now().isoformat(timespec="seconds")}
            guardar_log(log)
            print(f"[OK]      #{item['n']:02d} {fecha} | {item['contenido']} ({detalle})")
        else:
            errores += 1
            print(f"[ERROR]   #{item['n']:02d} {fecha} | {item['contenido']} ({detalle})")
        if args.pausa > 0:
            time.sleep(args.pausa)

    print(f"\nResumen: {enviados} enviados, {omitidos} omitidos, {errores} errores.")
    return 0 if errores == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
