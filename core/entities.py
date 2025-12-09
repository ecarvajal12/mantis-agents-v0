from typing import List, Optional

class RawLogBlock:
    """
    Representa el bloque de texto puro extraído de un archivo de log
    por el Agente Recolector (R).
    """
    def __init__(self, hostname: str, file_path: str, raw_content: List[str]):
        # Identificador del host de origen
        self.hostname = hostname
        # Ruta del archivo de log de origen (/var/log/syslog, etc.)
        self.file_path = file_path
        # Contenido de log como una lista de líneas de texto puro
        self.raw_content = raw_content

class LogEntry:
    """
    Representa un registro de log estructurado y procesado.
    Es la entidad principal de negocio que se persiste y sincroniza.
    """
    def __init__(self,
                 hostname: str,
                 timestamp: str, # ISO format string for simplicity and portability
                 level: str,     # DEBUG, INFO, WARNING, ERROR, CRITICAL
                 source_file: str,
                 message: str,
                 id_local: Optional[int] = None):
        
        self.hostname = hostname
        self.timestamp = timestamp
        self.level = level
        self.source_file = source_file
        self.message = message
        # ID para seguimiento en la base de datos local (SQLite).
        self.id_local = id_local 

    def to_dict(self):
        """Convierte la entidad a un diccionario para serialización/almacenamiento."""
        return {
            "hostname": self.hostname,
            "timestamp": self.timestamp,
            "level": self.level,
            "source_file": self.source_file,
            "message": self.message,
            "id_local": self.id_local
        }

# ---