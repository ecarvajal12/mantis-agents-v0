import json
from spade.agent import Agent
from spade.behaviour import CyclicBehaviour
from spade.template import Template
from core.use_cases import ProcessAndPersistLogs, ILocalLogRepository
from core.entities import RawLogBlock
from adapters.sqlite_adapter import SQLiteAdapter
from adapters.spade_transmitter_adapter import PROCESSOR_AGENT_JID # JID para este agente

class ProcessorAgent(Agent):
    """
    Agente P: Recibe logs crudos del Agente R, los procesa a LogEntry,
    y los persiste en la base de datos local (SQLite).
    """
    
    # 1. Definición de Atributos del Agente
    def __init__(self, jid, password, verify_cert=False, debug=False):
        super().__init__(jid, password, verify_cert, debug)
        
        # 2. Inyección de Dependencias (Interfaces)
        self.local_repo: ILocalLogRepository = SQLiteAdapter()
        
        # 3. Inicialización del Caso de Uso (Lógica Pura)
        self.process_uc = ProcessAndPersistLogs(self.local_repo)

    async def setup(self):
        print(f"Agente P iniciado. JID: {self.jid}")
        
        # 4. Definición del Template de Mensajes
        # Solo queremos escuchar mensajes de logs crudos
        template = Template(metadata={"performative": "inform", "ontology": "raw_logs"})
        
        # 5. Registrar el comportamiento de recepción
        receive_b = self.ReceiveRawLogBehaviour()
        self.add_behaviour(receive_b, template)

    # 6. Comportamiento (Behavior)
    class ReceiveRawLogBehaviour(CyclicBehaviour):
        async def run(self):
            agent: ProcessorAgent = self.agent
            
            # 1. Esperar mensaje (no bloqueante)
            msg = await self.receive(timeout=10) 

            if msg:
                print(f"[Agente P] Recibido RawLogBlock del agente {msg.sender}.")
                try:
                    # 2. Deserializar el contenido JSON
                    data = json.loads(msg.body)
                    
                    # 3. Crear Entidad RawLogBlock
                    raw_block = RawLogBlock(
                        hostname=data['hostname'],
                        file_path=data['file_path'],
                        raw_content=data['raw_content']
                    )
                    
                    # 4. Ejecutar el Caso de Uso (Lógica de Negocio Pura)
                    # El UC se encarga de parsear y persistir en SQLite.
                    agent.process_uc.execute(raw_block)
                    
                except json.JSONDecodeError:
                    print(f"Error: Mensaje recibido con formato JSON inválido.")
                except Exception as e:
                    print(f"Error en el procesamiento del log: {e}")
            else:
                # print("[Agente P] Esperando mensajes...")
                pass # No hacer nada si no hay mensajes.

# ---