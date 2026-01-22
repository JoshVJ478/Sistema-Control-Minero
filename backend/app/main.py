from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.db.session import get_db
from pydantic import BaseModel
from datetime import date, time
from typing import List

app = FastAPI(title="Mineria RDM API", version="1.0.0")

# --- MODELOS DE DATOS (Schemas) ---

class EventoCrear(BaseModel):
    hora_inicio: time
    hora_fin: time
    id_actividad: int
    comentario: str = ""

class ReporteCrear(BaseModel):
    id_equipo: int
    fecha_reporte: date
    turno: str
    id_operador: str
    observaciones: str = ""
    # Motor
    horometro_inicial: float
    horometro_final: float
    tipo_motor: str
    # Lista de Eventos
    eventos: List[EventoCrear]

class EquipoCrear(BaseModel):
    codigo_interno: str
    tipo_equipo: str
    marca_modelo: str

# --- ENDPOINTS ---

@app.get("/")
def read_root():
    return {"mensaje": "API Minera Funcionando 🚜"}

# 1. GESTIÓN DE EQUIPOS
@app.get("/api/equipos")
def obtener_equipos(db: Session = Depends(get_db)):
    result = db.execute(text("SELECT id_equipo, codigo_interno, tipo_equipo, marca_modelo, estado FROM equipos ORDER BY codigo_interno"))
    return [{"id": row[0], "codigo": row[1], "tipo": row[2], "modelo": row[3], "estado": "Activo" if row[4] else "Inactivo"} for row in result]

@app.post("/api/equipos/nuevo")
def crear_equipo(equipo: EquipoCrear, db: Session = Depends(get_db)):
    try:
        nuevo = text("INSERT INTO equipos (codigo_interno, tipo_equipo, marca_modelo, estado) VALUES (:cod, :tipo, :marca, true)")
        db.execute(nuevo, {"cod": equipo.codigo_interno, "tipo": equipo.tipo_equipo, "marca": equipo.marca_modelo})
        db.commit()
        return {"mensaje": "Equipo creado exitosamente"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))

@app.delete("/api/equipos/{id_equipo}")
def eliminar_equipo(id_equipo: int, db: Session = Depends(get_db)):
    try:
        check = db.execute(text("SELECT COUNT(*) FROM reporte_cabecera WHERE id_equipo = :id"), {"id": id_equipo}).scalar()
        if check > 0:
            raise HTTPException(status_code=400, detail="No se puede eliminar: El equipo tiene reportes asociados.")
        db.execute(text("DELETE FROM equipos WHERE id_equipo = :id"), {"id": id_equipo})
        db.commit()
        return {"mensaje": "Equipo eliminado"}
    except HTTPException as he:
        raise he
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

# 2. ACTIVIDADES Y CONFIGURACIÓN
@app.get("/api/actividades")
def obtener_actividades(db: Session = Depends(get_db)):
    result = db.execute(text("SELECT id_actividad, codigo, descripcion, categoria_calculo FROM tipos_actividad"))
    return [{"id": row[0], "codigo": row[1], "descripcion": row[2], "categoria": row[3]} for row in result]

@app.get("/api/configurar-categorias")
def configurar_categorias(db: Session = Depends(get_db)):
    try:
        db.execute(text("DELETE FROM lecturas_horometros"))
        db.execute(text("DELETE FROM detalle_eventos"))
        db.execute(text("DELETE FROM reporte_cabecera"))
        db.execute(text("DELETE FROM tipos_actividad"))
        
        # Insertar categorías oficiales del PDF
        sql = text("""
        INSERT INTO tipos_actividad (codigo, descripcion, categoria_calculo) VALUES
        ('OP-01', 'Perforación efectiva', 'OPERATIVO'),
        ('MANT-01', 'Falla Hidráulica (Manguera)', 'PARADA_MANTENIMIENTO'),
        ('DEM-01', 'Refrigerio / Almuerzo', 'DEMORA_OPERATIVA'),
        ('MANT-02', 'Cambio de Neumáticos', 'PARADA_MANTENIMIENTO'),
        ('OP-02', 'Acarreo de Mineral', 'OPERATIVO');
        """)
        db.execute(sql)
        db.commit()
        return {"mensaje": "✅ Base de datos reiniciada y categorías configuradas."}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/magia")
def poblar_flota(db: Session = Depends(get_db)):
    try:
        sql = text("""
        INSERT INTO equipos (codigo_interno, tipo_equipo, marca_modelo, estado) VALUES
        ('SCOOP-07', 'Cargador LHD', 'Cat R1600H', true),
        ('DUMPER-12', 'Camión Bajo Perfil', 'Epiroc MT42', true),
        ('SIMBA-04', 'Taladro de Largos', 'Sandvik DL421', true);
        """)
        db.execute(sql)
        db.commit()
        return {"mensaje": "✨ ¡Magia realizada! Flota expandida."}
    except Exception:
        return {"mensaje": "La flota ya existía."}

# 3. REPORTES
@app.post("/api/reportes")
def crear_reporte(reporte: ReporteCrear, db: Session = Depends(get_db)):
    try:
        # Validación de 12 Horas
        horas_totales = 0.0
        for evt in reporte.eventos:
            inicio = evt.hora_inicio.hour + (evt.hora_inicio.minute / 60.0)
            fin = evt.hora_fin.hour + (evt.hora_fin.minute / 60.0)
            if fin < inicio: fin += 24.0
            horas_totales += (fin - inicio)
        
        horas_totales = round(horas_totales, 2)
        if reporte.eventos and horas_totales != 12.00:
            raise HTTPException(status_code=400, detail=f"⚠️ Validación fallida: Las actividades suman {horas_totales} horas. Deben ser 12.00 exactas.")

        # Insertar Cabecera
        q_cab = text("""
            INSERT INTO reporte_cabecera (id_equipo, fecha_reporte, turno, id_operador, observaciones_generales)
            VALUES (:id_equipo, :fecha, :turno, :operador, :obs) RETURNING id_reporte
        """)
        res = db.execute(q_cab, {
            "id_equipo": reporte.id_equipo, "fecha": reporte.fecha_reporte,
            "turno": reporte.turno, "operador": reporte.id_operador, "obs": reporte.observaciones
        })
        id_reporte = res.fetchone()[0]

        # Insertar Horómetros
        q_hor = text("INSERT INTO lecturas_horometros (id_reporte, tipo_motor, lectura_inicial, lectura_final) VALUES (:id, :tipo, :ini, :fin)")
        db.execute(q_hor, {"id": id_reporte, "tipo": reporte.tipo_motor, "ini": reporte.horometro_inicial, "fin": reporte.horometro_final})

        # Insertar Eventos
        q_evt = text("INSERT INTO detalle_eventos (id_reporte, hora_inicio, hora_fin, duracion_horas, id_actividad, comentario_evento) VALUES (:id, :ini, :fin, :dur, :act, :com)")
        for evt in reporte.eventos:
            t1 = evt.hora_inicio.hour * 3600 + evt.hora_inicio.minute * 60
            t2 = evt.hora_fin.hour * 3600 + evt.hora_fin.minute * 60
            if t2 < t1: t2 += 24 * 3600
            duracion = round((t2 - t1) / 3600, 2)
            db.execute(q_evt, {"id": id_reporte, "ini": evt.hora_inicio, "fin": evt.hora_fin, "dur": duracion, "act": evt.id_actividad, "com": evt.comentario})

        db.commit()
        return {"mensaje": "Reporte Validado y Guardado ✅"}
    except HTTPException as he:
        raise he
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/reportes/historial")
def obtener_historial_reportes(db: Session = Depends(get_db)):
    try:
        query = text("""
            SELECT r.id_reporte, r.fecha_reporte, e.codigo_interno, r.turno, r.id_operador, lh.horas_acumuladas
            FROM reporte_cabecera r
            JOIN equipos e ON r.id_equipo = e.id_equipo
            LEFT JOIN lecturas_horometros lh ON r.id_reporte = lh.id_reporte
            ORDER BY r.fecha_reporte DESC, r.id_reporte DESC
        """)
        result = db.execute(query)
        return [{"ID": row[0], "Fecha": row[1], "Equipo": row[2], "Turno": row[3], "Operador": row[4], "Horas Motor": float(row[5] or 0.0)} for row in result]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 4. HORÓMETROS INTELIGENTES
@app.get("/api/horometros/ultimo")
def obtener_ultimo_horometro(id_equipo: int, tipo_motor: str, db: Session = Depends(get_db)):
    try:
        query = text("""
            SELECT lh.lectura_final 
            FROM lecturas_horometros lh
            JOIN reporte_cabecera r ON lh.id_reporte = r.id_reporte
            WHERE r.id_equipo = :id AND lh.tipo_motor = :tipo
            ORDER BY r.fecha_reporte DESC, r.id_reporte DESC
            LIMIT 1
        """)
        resultado = db.execute(query, {"id": id_equipo, "tipo": tipo_motor}).scalar()
        return {"ultimo_valor": float(resultado) if resultado else 0.0}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 5. KPIS Y DASHBOARD
@app.get("/api/kpis")
def obtener_kpis(db: Session = Depends(get_db)):
    try:
        q_ht = text("SELECT COALESCE(SUM(duracion_horas), 0) FROM detalle_eventos")
        ht = float(db.execute(q_ht).scalar() or 0.0)
        
        q_hm = text("""
            SELECT COALESCE(SUM(de.duracion_horas), 0) FROM detalle_eventos de
            JOIN tipos_actividad ta ON de.id_actividad = ta.id_actividad
            WHERE ta.categoria_calculo = 'PARADA_MANTENIMIENTO'
        """)
        hm = float(db.execute(q_hm).scalar() or 0.0)
        
        # Disponibilidad
        disp = 100.0
        if ht > 0: disp = ((ht - hm) / ht) * 100.0
            
        # Gráficos
        q_eq = text("""
            SELECT e.codigo_interno, SUM(de.duracion_horas) FROM detalle_eventos de
            JOIN reporte_cabecera r ON de.id_reporte = r.id_reporte
            JOIN equipos e ON r.id_equipo = e.id_equipo GROUP BY e.codigo_interno
        """)
        data_eq = {row[0]: float(row[1]) for row in db.execute(q_eq).fetchall()}

        q_act = text("""
            SELECT ta.descripcion, COUNT(*) as c FROM detalle_eventos de
            JOIN tipos_actividad ta ON de.id_actividad = ta.id_actividad
            GROUP BY ta.descripcion ORDER BY c DESC LIMIT 5
        """)
        data_act = {row[0]: row[1] for row in db.execute(q_act).fetchall()}

        return {
            "total_horas_reportadas": ht,
            "horas_mantenimiento": hm,
            "disponibilidad_kpi": round(disp, 2),
            "horas_por_equipo": data_eq,
            "top_actividades": data_act
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))