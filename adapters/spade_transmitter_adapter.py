import json
from typing import List
from spade.message import Message
from core.entities import LogEntry, RawLogBlock
from core.use_cases import IRawLogTransmitter, IRemoteLogTransmitter

# Configuración
CENTRAL_AGENT_JID = "central_agent@localhost"  # Debe ser ajustado al entorno XMPP/SPADE
PROCESSOR_AGENT_JID = "processor_agent@localhost" # Debe ser ajustado

class SPADETransmitterAdapter(IRawLogTransmitter, IRemoteLogTransmitter):
    """
    Implementa las interfaces de transmisión usando el framework SPADE.
    Requiere una referencia al agente que enviará los mensajes.
    """
    def __init__(self, agent_reference):
        # La referencia al agente SPADE es necesaria para acceder al método send()
        self.agent = agent_reference

    def transmit_raw_block(self, raw_block: RawLogBlock) -> bool:
        """
        [Implementa IRawLogTransmitter] Envía RawLogBlock de R a P.
        """
        try:
            # 1. Serializar el RawLogBlock a JSON
            content_dict = {
                "hostname": raw_block.hostname,
                "file_path": raw_block.file_path,
                "raw_content": raw_block.raw_content
            }
            content_json = json.dumps(content_dict)
            
            # 2. Construir el mensaje SPADE
            msg = Message(
                to=PROCESSOR_AGENT_JID,
                body=content_json,
                # Usar INFORM para notificar al Agente P sobre nuevos logs crudos
                metadata={"performative": "inform", "ontology": "raw_logs"}
            )
            
            # 3. Enviar el mensaje
            # El método send() de SPADE es asíncrono, pero se ejecuta en el loop del agente.
            self.agent.send(msg)
            return True
        except Exception as e:
            print(f"Error al enviar RawLogBlock a P: {e}")
            return False

    def transmit_logs(self, log_entries: List[LogEntry]) -> bool:
        """
        [Implementa IRemoteLogTransmitter] Envía LogEntry de S a C.
        """
        try:
            # 1. Serializar la lista de LogEntry a JSON
            content_list = [entry.to_dict() for entry in log_entries]
            content_json = json.dumps(content_list)
            
            # 2. Construir el mensaje SPADE
            msg = Message(
                to=CENTRAL_AGENT_JID,
                body=content_json,
                # Usar INFORM para notificar al Agente Central sobre los datos a persistir
                metadata={"performative": "inform", "ontology": "structured_logs"}
            )
            
            # 3. Enviar el mensaje
            self.agent.send(msg)
            return True
        except Exception as e:
            print(f"Error al enviar LogEntries a C: {e}")
            return False

# ---