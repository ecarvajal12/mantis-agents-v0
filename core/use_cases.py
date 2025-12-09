from abc import ABC, abstractmethod
from typing import List, Optional
from core.entities import LogEntry, RawLogBlock

# --- INTERFACES (GATEWAYS/REPOSITORIOS) ---

class ILogReader(ABC):
    """
    Interfaz para la lectura de archivos de log en el sistema operativo del host.
    Implementada por un Adaptador (ej. LogFileAdapter que usa IO de Python).
    """
    @abstractmethod
    def read_critical_logs(self, file_path: str, last_position: int) -> tuple[List[str], int]:
        """
        Lee nuevas líneas desde la última posición conocida y retorna
        las líneas de log y la nueva posición final.
        """
        pass

class ILocalLogRepository(ABC):
    """
    Interfaz para la persistencia local de logs (SQLite3).
    Implementada por el Adaptador SQLiteAdapter.
    """
    @abstractmethod
    def save_processed_log(self, log_entry: LogEntry) -> LogEntry:
        """Persiste un LogEntry estructurado y devuelve la entidad con su id_local."""
        pass

    @abstractmethod
    def get_unsynced_logs(self, limit: int = 100) -> List[LogEntry]:
        """Recupera los LogEntry que aún no han sido sincronizados."""
        pass

    @abstractmethod
    def mark_as_synced(self, log_ids: List[int]) -> None:
        """Marca los logs especificados por ID como sincronizados."""
        pass

class IRemoteLogTransmitter(ABC):
    """
    Interfaz para la transmisión de logs a través de la red (SPADE).
    Implementada por el Adaptador SPADETransmitter.
    """
    @abstractmethod
    def transmit_logs(self, log_entries: List[LogEntry]) -> bool:
        pass
        
class IRawLogTransmitter(ABC):
    """
    Interfaz para la transmisión de logs crudos entre R y P (SPADE).
    Implementada por el Adaptador SPADETransmitter.
    """
    @abstractmethod
    def transmit_raw_block(self, raw_block: RawLogBlock) -> bool:
        """Envía un bloque de log crudo al Agente Procesador."""
        pass

# ---

# --- CASOS DE USO ESPECÍFICOS DE LOS AGENTES ---

class CollectRawLogs:
    """
    [Agente R - Recolector]
    Caso de uso para leer logs del sistema y empaquetarlos como RawLogBlock.
    """
    def __init__(self, log_reader: ILogReader, raw_transmitter: IRawLogTransmitter):
        self._log_reader = log_reader
        self._raw_transmitter = raw_transmitter

    def execute(self, hostname: str, file_path: str, last_position: int):
        """
        Lee el log, envía el bloque crudo al Agente P y devuelve la nueva posición.
        """
        # 1. Leer logs (Lógica pura, delegando la IO al Adaptador)
        raw_lines, new_position = self._log_reader.read_critical_logs(file_path, last_position)
        
        if raw_lines:
            # 2. Crear Entidad RawLogBlock
            raw_block = RawLogBlock(hostname, file_path, raw_lines)
            
            # 3. Transmitir (Delegando la red al Adaptador)
            success = self._raw_transmitter.transmit_raw_block(raw_block)
            
            if success:
                print(f"[{hostname}] Transmitidos {len(raw_lines)} líneas de log crudo de {file_path}")
            else:
                # Lógica de reintento o manejo de errores de transmisión
                print(f"[{hostname}] ERROR al transmitir logs crudos.")

        return new_position

class ProcessAndPersistLogs:
    """
    [Agente P - Procesador]
    Caso de uso para recibir un RawLogBlock, parsearlo y guardarlo en SQLite.
    NOTA: La recepción del bloque crudo se maneja directamente en el Behavior
    del Agente P, que invoca a este UC para el procesamiento.
    """
    def __init__(self, local_repo: ILocalLogRepository):
        self._local_repo = local_repo
    
    # Este método simula la lógica de parsing; la implementación real
    # de parsing estará en el Agente P o su Adaptador.
    def _parse_line_to_entry(self, hostname: str, file_path: str, line: str) -> Optional[LogEntry]:
        """
        Lógica compleja para convertir una línea de texto a LogEntry.
        Aquí iría la RegEx o la lógica de parsing específica para Debian.
        Por ahora, simulamos una conversión básica.
        """
        try:
            # Ejemplo simplificado: [Timestamp] [Level] Message
            parts = line.split()
            if len(parts) < 3:
                return None
            
            # Asumimos que podemos extraer de alguna manera estos campos
            timestamp = parts[0]
            level = parts[1].upper() # Simplificado
            message = " ".join(parts[2:])
            
            # Filtrar solo logs críticos (ej. ERROR, CRITICAL)
            if level in ['ERROR', 'CRITICAL', 'ALERT', 'EMERG']:
                return LogEntry(hostname=hostname, timestamp=timestamp, level=level, 
                                source_file=file_path, message=message)
            return None
            
        except Exception as e:
            # Manejar errores de parsing
            return None

    def execute(self, raw_block: RawLogBlock):
        """
        Procesa el RawLogBlock y persiste las entidades LogEntry en la DB local.
        """
        saved_count = 0
        for line in raw_block.raw_content:
            log_entry = self._parse_line_to_entry(
                hostname=raw_block.hostname, 
                file_path=raw_block.file_path, 
                line=line
            )
            
            if log_entry:
                # 1. Persistir (Delegando la persistencia al Adaptador SQLite)
                self._local_repo.save_processed_log(log_entry)
                saved_count += 1
                
        print(f"[{raw_block.hostname}] Procesados y guardados {saved_count} logs críticos.")


class SynchronizeLogs:
    """
    [Agente S - Sincronizador]
    Caso de uso para mover logs estructurados de la DB local a la central.
    """
    def __init__(self, local_repo: ILocalLogRepository, remote_transmitter: IRemoteLogTransmitter):
        self._local_repo = local_repo
        self._remote_transmitter = remote_transmitter

    def execute(self, batch_size: int = 100):
        """
        Busca logs pendientes, los envía y marca como sincronizados.
        """
        # 1. Recuperar logs no sincronizados
        logs_to_sync: List[LogEntry] = self._local_repo.get_unsynced_logs(limit=batch_size)
        
        if not logs_to_sync:
            # print("No hay logs pendientes de sincronización.")
            return

        print(f"Iniciando sincronización de {len(logs_to_sync)} logs.")

        # 2. Transmitir (Delegando la red al Adaptador SPADE)
        success = self._remote_transmitter.transmit_logs(logs_to_sync)

        if success:
            # 3. Marcar como sincronizados si la transmisión fue exitosa
            log_ids = [log.id_local for log in logs_to_sync if log.id_local is not None]
            self._local_repo.mark_as_synced(log_ids)
            print(f"Sincronización exitosa. Marcados {len(log_ids)} logs.")
        else:
            # La próxima ejecución intentará reenviar estos mismos logs
            print("ERROR: Falló la transmisión al servidor central. Reintentando después.")

# ---