import asyncio
import getpass # Para obtener la contraseña de forma segura si es necesario
import os
import socket # Para obtener el hostname

from agents.agent_r_collector import CollectorAgent
from agents.agent_p_processor import ProcessorAgent
from adapters.spade_transmitter_adapter import CENTRAL_AGENT_JID, PROCESSOR_AGENT_JID

# --- CONFIGURACIÓN ---
# Nota: Debes tener un servidor XMPP/SPADE corriendo (ej. Openfire, Prosody, o un servidor local).
XMPP_SERVER_DOMAIN = "localhost"  # Reemplazar con el dominio de tu servidor XMPP

# JIDs y contraseñas (usa una herramienta de gestión de credenciales en producción)
HOST_HOSTNAME = socket.gethostname()

COLLECTOR_JID = f"collector_{HOST_HOSTNAME}@{XMPP_SERVER_DOMAIN}"
PROCESSOR_JID = PROCESSOR_AGENT_JID # Debe coincidir con la configuración del Adaptador
PASSWORD = "password_segura"
# ---

async def main():
    # Inicializar Agente Procesador (P)
    agent_p = ProcessorAgent(jid=PROCESSOR_JID, password=PASSWORD)
    future_p = agent_p.start()
    await future_p
    
    # Inicializar Agente Recolector (R)
    agent_r = CollectorAgent(jid=COLLECTOR_JID, password=PASSWORD, hostname=HOST_HOSTNAME)
    future_r = agent_r.start()
    await future_r
    
    print(f"Agentes R y P desplegados en el host {HOST_HOSTNAME}.")
    
    # Mantener el script corriendo para que los agentes permanezcan activos
    while True:
        await asyncio.sleep(1)

if __name__ == "__main__":
    if not os.environ.get("SPADE_LOG_LEVEL"):
        os.environ["SPADE_LOG_LEVEL"] = "WARNING"
        
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Sistema de Agentes detenido por el usuario.")
    except Exception as e:
        print(f"Ocurrió un error: {e}")