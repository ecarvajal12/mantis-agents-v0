import asyncio
from spade.agent import Agent
from spade.behaviour import PeriodicBehaviour
from core.use_cases import CollectRawLogs, ILogReader, IRawLogTransmitter
from adapters.log_parser_adapter import LogFileAdapter
from adapters.spade_transmitter_adapter import SPADETransmitterAdapter

# Definición de archivos a monitorizar y un diccionario para guardar la posición de lectura
LOG_FILES = {
    "/var/log/dpkg.log": 0,
    "/var/log/alternatives.log": 0,
    # Puedes añadir /var/log/kernel.log u otros aquí
}

class CollectorAgent(Agent):
    """
    Agente R: Lee logs del sistema de archivos y los transmite crudos al Agente P.
    """
    
    # 1. Definición de Atributos del Agente
    def __init__(self, jid, password, hostname, verify_cert=False, debug=False):
        super().__init__(jid, password, verify_cert, debug)
        self.hostname = hostname
        self.log_positions = LOG_FILES.copy()
        
        # 2. Inyección de Dependencias (Interfaces)
        self.log_reader: ILogReader = LogFileAdapter()
        # El transmisor SPADE necesita la referencia al agente para usar self.send()
        self.raw_transmitter: IRawLogTransmitter = SPADETransmitterAdapter(self)
        
        # 3. Inicialización del Caso de Uso (Lógica Pura)
        self.collect_uc = CollectRawLogs(self.log_reader, self.raw_transmitter)

    async def setup(self):
        print(f"Agente R ({self.hostname}) iniciado. JID: {self.jid}")
        # Registrar el comportamiento periódico que ejecuta la lógica de negocio
        collect_b = self.CollectLogBehaviour(period=5)  # Ejecutar cada 5 segundos
        self.add_behaviour(collect_b)

    # 4. Comportamiento (Behavior)
    class CollectLogBehaviour(PeriodicBehaviour):
        async def run(self):
            # Obtener el agente (CollectorAgent)
            agent: CollectorAgent = self.agent
            
            print(f"[{agent.hostname}] Ejecutando recolección de logs...")
            
            for file_path, last_pos in agent.log_positions.items():
                # Ejecutar el Caso de Uso (Lógica de Negocio Pura)
                # Este UC lee, crea la entidad RawLogBlock y la envía al Agente P.
                new_pos = agent.collect_uc.execute(agent.hostname, file_path, last_pos)
                
                # Actualizar el offset de lectura para la próxima ejecución
                agent.log_positions[file_path] = new_pos
                
                await asyncio.sleep(0.5) # Pequeña pausa para no saturar
            
            print(f"[{agent.hostname}] Recolección finalizada.")

# ---