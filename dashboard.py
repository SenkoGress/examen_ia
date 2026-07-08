import streamlit as st
import pandas as pd
import re
import matplotlib.pyplot as plt

st.set_page_config(page_title="Dashboard Observabilidad Cencosud", layout="wide", page_icon="📊")
st.title("📊 Dashboard de Observabilidad - Agente Cencosud")
st.markdown("Monitor de métricas de rendimiento (KPIs), trazabilidad del sistema y cumplimiento normativo (Ley 19.628).")

# Mapa de colores fijo por estado, para que el significado nunca cambie entre corridas
COLOR_ESTADO = {
    "ÉXITO": "#50E3C2",
    "DENEGADO (Privacidad)": "#E02020",
    "ERROR": "#F5A623"
}

@st.cache_data(ttl=5)
def procesar_logs(ruta_archivo):
    datos = []
    try:
        with open(ruta_archivo, 'r', encoding='utf-8', errors='replace') as f:
            lineas = f.readlines()
            contador = 0
            for linea in lineas:
                if "ESTADO:" in linea:
                    contador += 1
                    trace_match = re.search(r'TraceID: (.*?) \|', linea)
                    trace_id = trace_match.group(1) if trace_match else "Desconocido"

                    if "ESTADO: ÉXITO" in linea:
                        estado = "ÉXITO"
                    elif "ESTADO: DENEGADO" in linea:
                        estado = "DENEGADO (Privacidad)"
                    else:
                        estado = "ERROR"

                    latencia_match = re.search(r'LATENCIA(?: AL FALLO)?: (.*?)s', linea)
                    latencia = float(latencia_match.group(1)) if latencia_match else 0.0

                    datos.append({
                        "N° Consulta": contador,
                        "Trace ID": trace_id,
                        "Estado": estado,
                        "Latencia (s)": round(latencia, 2)
                    })
    except FileNotFoundError:
        return pd.DataFrame()
    return pd.DataFrame(datos)

df_logs = procesar_logs('trazabilidad_cencosud.log')

if not df_logs.empty:
    st.subheader("📈 Métricas Clave de Rendimiento y Seguridad")
    col1, col2, col3, col4 = st.columns(4)

    total_consultas = len(df_logs)
    exitos = len(df_logs[df_logs['Estado'] == 'ÉXITO'])
    tasa_exito = (exitos / total_consultas) * 100 if total_consultas > 0 else 0
    latencia_media = df_logs['Latencia (s)'].mean()
    bloqueos = len(df_logs[df_logs['Estado'] == 'DENEGADO (Privacidad)'])

    col1.metric("Total Consultas", total_consultas)
    col2.metric("Tasa de Éxito", f"{tasa_exito:.1f}%")
    col3.metric("Latencia Media", f"{latencia_media:.2f} s")
    col4.metric("Bloqueos Normativos (Ley 19.628)", bloqueos, delta="Seguro", delta_color="normal")

    st.divider()
    st.subheader("🧠 Diagnóstico de Latencia y Escalabilidad")
    max_lat = df_logs['Latencia (s)'].max()
    min_lat = df_logs['Latencia (s)'].min()

    diag_col1, diag_col2, diag_col3 = st.columns(3)
    with diag_col1:
        st.info(f"**Patrón detectado**\n\nFluctuación entre **{min_lat}s** (mínimo) y **{max_lat}s** (máximo) por consulta.")
    with diag_col2:
        st.warning("**Causa raíz**\n\nEl bucle de razonamiento múltiple (ReAct) de los agentes se comunica de forma síncrona con la API del LLM.")
    with diag_col3:
        st.success("**Propuesta de mejora**\n\nImplementar un enrutador semántico previo a CrewAI: consultas de rutina vía RAG directo (< 3s), reservando la orquestación de agentes para casos complejos.")

    st.divider()
    col_grafico1, col_grafico2 = st.columns(2)

    with col_grafico1:
        st.subheader("Fluctuación de Latencia por Consulta")
        fig1, ax1 = plt.subplots(figsize=(12, 4))
        ax1.plot(df_logs['N° Consulta'], df_logs['Latencia (s)'], marker='o', linestyle='-', color='#4A90E2', linewidth=3, markersize=8)
        ax1.set_xlabel("Número de Consulta", color='white', fontsize=11)
        ax1.set_ylabel("Latencia (s)", color='white', fontsize=11)
        ax1.set_xticks(df_logs['N° Consulta'])
        fig1.patch.set_facecolor('#0E1117')
        ax1.set_facecolor('#0E1117')
        ax1.tick_params(colors='white', labelsize=9)
        ax1.grid(color='gray', linestyle='--', linewidth=0.5, alpha=0.3)
        st.pyplot(fig1, use_container_width=True)

    with col_grafico2:
        st.subheader("Distribución de Estados")
        estado_counts = df_logs['Estado'].value_counts()
        fig2, ax2 = plt.subplots(figsize=(12, 4))

        colores_usados = [COLOR_ESTADO.get(estado, '#888888') for estado in estado_counts.index]

        ax2.bar(estado_counts.index.astype(str), estado_counts.values, color=colores_usados)
        ax2.set_ylabel("Cantidad de Consultas", color='white', fontsize=11)
        fig2.patch.set_facecolor('#0E1117')
        ax2.set_facecolor('#0E1117')
        ax2.tick_params(colors='white', labelsize=9)
        ax2.grid(axis='y', color='gray', linestyle='--', linewidth=0.5, alpha=0.3)
        st.pyplot(fig2, use_container_width=True)

    st.divider()
    st.subheader("🔍 Matriz de Registro y Trazabilidad")
    tabla_final = df_logs.sort_values(by="N° Consulta", ascending=False).reset_index(drop=True)
    st.dataframe(tabla_final, use_container_width=True, hide_index=True)

else:
    st.info("Esperando datos... Ejecuta 'app.py' y realiza consultas para alimentar el dashboard.")