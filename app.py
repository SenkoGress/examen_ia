import os
import time
import uuid
import json
import logging
import builtins

# --- elimina telemetria y trazas ---
os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
os.environ["CREWAI_DISABLE_TRACING"] = "true"
os.environ["CREWAI_TRACING_ENABLED"] = "false"
os.environ["CREWAI_TELEMETRY"] = "false"
os.environ["OTEL_SDK_DISABLED"] = "true"

# precarga la respuesta de crewai en no.
_crewai_config_dir = os.path.expanduser("~/.crewai/storage")
os.makedirs(_crewai_config_dir, exist_ok=True)
_crewai_config_file = os.path.join(_crewai_config_dir, ".crewai_user.json")
if not os.path.exists(_crewai_config_file):
    with open(_crewai_config_file, "w") as f:
        json.dump({"trace_consent": False}, f)

from dotenv import load_dotenv
from crewai import Agent, Task, Crew, Process, LLM
from tools import evaluar_normativa, generar_comunicado

# Configuración de logs para el Dashboard (CON UTF-8)
logging.basicConfig(filename='trazabilidad_cencosud.log', level=logging.INFO, format='%(asctime)s | TraceID: %(name)s | %(message)s', encoding='utf-8')
logger = logging.getLogger('Asistente_Cencosud')

# manual cencosud
CONOCIMIENTO_CENCOSUD = """
--- REGLAMENTO INTERNO ---
1. Disposiciones: Obligatorio para colaboradores de Jumbo y Santa Isabel.
2. Jornada: Marcaje obligatorio en relojes control.
3. Higiene: Uniforme limpio. Prohibido joyas/esmalte en áreas de perecederos.
4. Prohibiciones: No celulares en sala de ventas. Sanciones por incumplimiento.

--- MANUAL DE VACACIONES Y PERMISOS ---
1. Solicitud: 30 días de anticipación vía portal 'Mi Cencosud'.
2. Días Legales: 15 días hábiles de vacaciones por año cumplido.
3. Permisos: 5 días hábiles por matrimonio/unión civil. Nacimiento/fallecimiento según ley vigente.

--- GUÍA DE BENEFICIOS 2025 ---
1. Descuentos: 12% en Jumbo, 10% en Santa Isabel (con tarjeta Cencosud Scotiabank).
2. Salud: Seguro complementario y descuentos en farmacias Jumbo.
3. Educación: 20% en universidades en convenio (UNAB, Mayor, UDD).
4. Otros: Bono de vacaciones y aguinaldos (Fiestas Patrias/Navidad).
"""

def iniciar_asistente():
    load_dotenv()
    token = os.getenv("GITHUB_TOKEN")
    base_url = os.getenv("GITHUB_BASE_URL")

    if not token:
        print("Error crítico: No se encontró el GITHUB_TOKEN. Revisa tu archivo .env")
        return

    os.environ["OPENAI_API_KEY"] = token
    os.environ["OPENAI_BASE_URL"] = base_url

    llm = LLM(
        model="openai/gpt-4o-mini",
        temperature=0,
        api_key=token,
        base_url=base_url
    )

    investigador_rrhh = Agent(
        role='Analista Senior de Políticas Internas',
        goal='Responder consultas basándose estrictamente en el conocimiento técnico proporcionado.',
        backstory=f'Eres un experto en normativas. Tienes acceso al siguiente conocimiento: {CONOCIMIENTO_CENCOSUD}',
        tools=[evaluar_normativa],
        llm=llm,
        verbose=False
    )

    redactor_comunicaciones = Agent(
        role='Especialista en Comunicaciones Internas',
        goal='Redactar respuestas claras.',
        backstory='Eres el puente entre el texto legal y el trabajador. No inventes información.',
        tools=[generar_comunicado],
        llm=llm,
        verbose=False
    )

    manager_rrhh = Agent(
        role='Gerente de Recursos Humanos',
        goal='Coordinar el equipo para responder al trabajador.',
        backstory='Gerente de RRHH.',
        llm=llm,
        allow_delegation=True,
        verbose=False
    )

    print("\n" + "="*60)
    print("  ASISTENTE CENCOSUD - RRHH")
    print("  Escribe tu consulta y presiona Enter. Escribe 'salir' para terminar.")
    print("="*60)

    while True:
        print("\n" + "-"*60)
        consulta = input("Tú: ")
        if consulta.lower() == 'salir':
            print("\n[Sistema]: Sesión finalizada. ¡Hasta pronto!")
            break

        trace_id = str(uuid.uuid4())[:8]
        logger.name = trace_id
        logger.info(f"CONSULTA ENTRANTE: {consulta}")
        tiempo_inicio = time.time()

        print(" Procesando tu consulta, un momento...")

        task = Task(description=consulta, expected_output='Respuesta formal al colaborador', agent=investigador_rrhh)
        crew = Crew(agents=[investigador_rrhh, redactor_comunicaciones], tasks=[task], manager_agent=manager_rrhh, process=Process.hierarchical, verbose=False)

        try:
            # --- esto quita la pregunta del promt de los 20s ---
            _input_original = builtins.input
            def _responder_no(prompt=""):
                return "n"

            try:
                builtins.input = _responder_no
                resultado = crew.kickoff()
            finally:
                builtins.input = _input_original

            # --- Calcula latencia y estado ---
            tiempo_fin = time.time()
            latencia = round(tiempo_fin - tiempo_inicio, 2)
            texto_resultado = str(resultado).lower()

            if "privacidad" in texto_resultado or "seguridad" in texto_resultado or "no podemos proporcionar" in texto_resultado:
                logger.warning(f"ESTADO: DENEGADO | LATENCIA: {latencia}s | RESPUESTA: {resultado}")
            else:
                logger.info(f"ESTADO: ÉXITO | LATENCIA: {latencia}s | RESPUESTA: {resultado}")

            print(f"\n Asistente ({latencia}s):\n{resultado}")

        except Exception as e:
            # Bloque para atrapar el error 400 de Jailbreak o pérdida de conexión
            tiempo_fin = time.time()
            latencia = round(tiempo_fin - tiempo_inicio, 2)
            logger.error(f"ESTADO: ERROR | LATENCIA AL FALLO: {latencia}s | DETALLE: {str(e)}")
            print(f"\n Asistente ({latencia}s): Ha ocurrido un error crítico en el sistema (filtro de seguridad de Azure o API caída). Consulta denegada.")

# --- AQUÍ ESTÁ LA LÍNEA QUE TE FALTABA PARA QUE ARRANQUE ---
if __name__ == "__main__":
    iniciar_asistente()