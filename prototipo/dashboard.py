import streamlit as st
import pandas as pd
import requests
from datetime import date, time
import io

st.set_page_config(page_title="RDM Minería", page_icon="🚜", layout="wide")
API_URL = "http://127.0.0.1:8000"

st.title("🚜 Sistema de Control de Equipos Mineros")
st.markdown("---")

opcion = st.sidebar.radio("Ir a:", ["📋 Flota de Equipos", "📝 Nuevo Reporte Diario", "📊 Historial de Reportes", "📈 Dashboard Gerencial"])

# --- FUNCIONES DE CARGA ---
def cargar_datos(endpoint):
    try:
        r = requests.get(f"{API_URL}/{endpoint}")
        return r.json() if r.status_code == 200 else []
    except:
        return []

# --- VISTA 1: FLOTA ---
if opcion == "📋 Flota de Equipos":
    if st.button("🔄 Actualizar"): st.cache_data.clear()
    datos = cargar_datos("api/equipos")
    if datos:
        st.metric("Total Equipos", len(datos))
        st.dataframe(pd.DataFrame(datos), use_container_width=True)
    else:
        st.warning("No se pudo conectar al servidor.")

# --- VISTA 2: NUEVO REPORTE ---
elif opcion == "📝 Nuevo Reporte Diario":
    st.subheader("Ingreso de Reporte de Turno")
    
    equipos_disponibles = {}
    try:
        res = requests.get(f"{API_URL}/api/equipos")
        if res.status_code == 200:
            lista = res.json()
            equipos_disponibles = {e['codigo']: e['id'] for e in lista if e['estado'] == 'Activo'}
    except:
        st.error("⚠️ Error de conexión al cargar equipos.")

    with st.form("form_reporte"):
        # 1. CABECERA
        st.markdown("### 1. Datos Generales")
        col1, col2, col3 = st.columns(3)
        fecha_selec = col1.date_input("Fecha", value=date.today())
        turno_selec = col2.selectbox("Turno", ["DIA", "NOCHE"])
        
        codigo_equipo_str = col3.selectbox("Equipo", list(equipos_disponibles.keys()) if equipos_disponibles else [])
        
        id_equipo_selec = equipos_disponibles.get(codigo_equipo_str)

        operador = st.text_input("Nombre del Operador")
        st.markdown("---")
        
        # 2. HORÓMETROS
        st.markdown("### 2. Lectura de Horómetros")
        col_h1, col_h2, col_h3 = st.columns(3)
        
        tipo_motor = col_h1.selectbox("Tipo de Motor", ["DIESEL", "ELECTRICO", "PERCUSION"])
        
        valor_sugerido = 0.0
        if id_equipo_selec:
            try:
                r_sug = requests.get(f"{API_URL}/api/horometros/ultimo", 
                                    params={"id_equipo": id_equipo_selec, "tipo_motor": tipo_motor})
                if r_sug.status_code == 200:
                    valor_sugerido = r_sug.json()['ultimo_valor']
            except:
                pass

        llave_dinamica = f"input_{id_equipo_selec}_{tipo_motor}" 

        h_inicial = col_h2.number_input("Lectura Inicial", min_value=0.0, value=float(valor_sugerido), format="%.2f", key=f"ini_{llave_dinamica}")
        h_final = col_h3.number_input("Lectura Final", min_value=0.0, value=float(valor_sugerido), format="%.2f", key=f"fin_{llave_dinamica}")

        horas_motor_calc = h_final - h_inicial
        if horas_motor_calc < 0:
            st.error("⚠️ Error: Lectura final menor a inicial")
        else:
            st.caption(f"⏱️ Horas Motor Calculadas: {horas_motor_calc:.2f} hrs")

        st.markdown("---")

        # 3. DETALLE DE EVENTOS
        st.markdown("### 3. Actividades del Turno (Debe sumar 12 hrs)")
        
        lista_eventos_enviar = []
        suma_horas_visual = 0.0
        
        actividades = {f"{a['codigo']} - {a['descripcion']}": a['id'] for a in cargar_datos("api/actividades")}
        
        for i in range(1, 5):
            c1, c2, c3 = st.columns([3, 2, 2])
            act_sel = c1.selectbox(f"Actividad {i}", ["(Ninguna)"] + list(actividades.keys()), key=f"a{i}")
            
            hora_def_ini = time(7 + (i-1)*2, 0) 
            hora_def_fin = time(7 + i*2, 0)     
            
            t_ini = c2.time_input(f"Inicio {i}", hora_def_ini, key=f"ti{i}")
            t_fin = c3.time_input(f"Fin {i}", hora_def_fin, key=f"tf{i}")

            if act_sel != "(Ninguna)":
            
                dur = (t_fin.hour + t_fin.minute/60.0) - (t_ini.hour + t_ini.minute/60.0)
                if dur < 0: dur += 24 # Ajuste noche
                suma_horas_visual += dur
                
                lista_eventos_enviar.append({
                    "hora_inicio": str(t_ini),
                    "hora_fin": str(t_fin),
                    "id_actividad": actividades[act_sel],
                    "comentario": ""
                })

        progreso = min(suma_horas_visual / 12.0, 1.0)
        st.progress(progreso)
        st.write(f"**Total Acumulado:** {suma_horas_visual:.2f} / 12.00 Horas")
        
        if abs(suma_horas_visual - 12.0) > 0.1:
            st.warning("⚠️ Recuerda: El reporte debe cerrar exactamente con 12 horas.")

        obs = st.text_area("Observaciones Generales")
        enviar = st.form_submit_button("💾 Guardar Reporte Validado")
        
        if enviar:
            if not id_equipo_selec:
                st.error("Selecciona un equipo")
            else:
                payload = {
                    "id_equipo": id_equipo_selec,
                    "fecha_reporte": str(fecha_selec),
                    "turno": turno_selec,
                    "id_operador": operador,
                    "observaciones": obs,
                    "horometro_inicial": h_inicial,
                    "horometro_final": h_final,
                    "tipo_motor": tipo_motor,
                    "eventos": lista_eventos_enviar
                }
                
                try:
                    res = requests.post(f"{API_URL}/api/reportes", json=payload)
                    if res.status_code == 200:
                        st.success("✅ ¡Reporte Perfecto! Cumple con todas las validaciones.")
                        st.balloons()
                    else:
                        # Mostramos el error exacto que manda el Backend (ej: "Suman 10 horas")
                        st.error(f"⛔ {res.json()['detail']}")
                except Exception as e:
                    st.error(f"Error técnico: {e}")

# --- VISTA 3: HISTORIAL ---
elif opcion == "📊 Historial de Reportes":
    st.subheader("Bitácora de Operaciones")
    
    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("🔄 Refrescar Historial"):
            st.cache_data.clear()
            
    historial = cargar_datos("api/reportes/historial")
    
    if historial:
        df_hist = pd.DataFrame(historial)
        
        st.dataframe(
            df_hist, 
            use_container_width=True, 
            hide_index=True,
            column_config={
                "Fecha": st.column_config.DateColumn("Fecha Reporte", format="DD/MM/YYYY"),
                "Horas Motor": st.column_config.NumberColumn("Hrs Trabajadas", format="%.2f hrs"),
            }
        )
        
        st.divider()
        
        # --- LÓGICA DE EXPORTACIÓN A EXCEL ---
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
            df_hist.to_excel(writer, index=False, sheet_name='Reportes')
            
        st.download_button(
            label="📥 Descargar Reporte en Excel",
            data=buffer,
            file_name=f"reporte_minero_{date.today()}.xlsx",
            mime="application/vnd.ms-excel"
        )
        
    else:
        st.info("Aún no hay reportes registrados en el sistema.")

# --- VISTA 4: DASHBOARD KPI ---
elif opcion == "📈 Dashboard Gerencial":
    st.subheader("Indicadores de Rendimiento (KPIs)")
    
    if st.button("🔄 Actualizar KPIs"):
        st.cache_data.clear()

    kpis = cargar_datos("api/kpis")
    
    if kpis:
        # --- FILA DE TARJETAS (KPIs) ---
        col1, col2, col3 = st.columns(3)
        
        disp = kpis['disponibilidad_kpi']
        col1.metric(
            label="Disponibilidad Mecánica", 
            value=f"{disp}%",
            delta=f"-{kpis['horas_mantenimiento']} hrs Mant." if kpis['horas_mantenimiento'] > 0 else "Optimo",
            delta_color="inverse"
        )
        
        col2.metric("Horas Totales Reportadas", f"{kpis['total_horas_reportadas']:.2f} hrs")
        
        col3.metric("Horas en Taller (HM)", f"{kpis['horas_mantenimiento']:.2f} hrs")
    
        st.markdown("---")

        # --- GRÁFICOS ---
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("##### 🚜 Horas Operativas por Equipo")
            if kpis['horas_por_equipo']:
                st.bar_chart(kpis['horas_por_equipo'], color="#ffaa00")
        
        with c2:
            st.markdown("##### 📋 Pareto de Actividades")
            if kpis['top_actividades']:
                st.bar_chart(kpis['top_actividades'], horizontal=True)
                
    else:
        st.error("No se pudieron cargar los indicadores.")