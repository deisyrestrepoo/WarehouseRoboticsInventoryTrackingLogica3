"""Ejecuta el benchmark de Unit 4 aislado del proceso de Streamlit."""
import json
import tempfile

from unit4.ParallelEfficiency import experimento


def main():
    with tempfile.TemporaryDirectory() as directorio:
        filas = experimento(
            tamanos=(1, 20), workers=(1, 2, 4, 8),
            repeticiones=5, directorio_shards=directorio,
        )
    print(json.dumps(filas))


if __name__ == "__main__":
    main()
