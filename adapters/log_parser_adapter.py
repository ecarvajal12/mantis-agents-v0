import os
from typing import List
from core.use_cases import ILogReader

class LogFileAdapter(ILogReader):
    """
    Implementa la interfaz ILogReader.
    Utiliza IO estándar de Python para leer logs desde un punto de inicio (offset).
    """
    def read_critical_logs(self, file_path: str, last_position: int) -> tuple[List[str], int]:
        """
        Lee nuevas líneas desde 'last_position' hasta el final del archivo.
        Retorna las líneas leídas y la nueva posición.
        """
        lines = []
        new_position = last_position
        
        if not os.path.exists(file_path):
            print(f"Advertencia: Archivo no encontrado en {file_path}")
            return [], last_position

        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                # Mover el puntero al inicio de la última posición conocida
                f.seek(last_position)
                
                # Leer nuevas líneas
                for line in f:
                    # NOTA: En este adaptador SÓLO leemos y retornamos. 
                    # El filtrado crítico se hace en el Agente P.
                    lines.append(line.strip())
                
                # Obtener la posición actual (el final de la lectura)
                new_position = f.tell()
                
        except IOError as e:
            print(f"Error de IO al leer {file_path}: {e}")
            return [], last_position

        return lines, new_position

# ---