import argparse
import uvicorn

from api.aplicacion import crear_aplicacion

app = crear_aplicacion()


def main():
    parser = argparse.ArgumentParser(description="Servidor Web y Swagger SIDOR - Equipo 1")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--puerto", type=int, default=8000)
    argumentos = parser.parse_args()
    uvicorn.run(app, host=argumentos.host, port=argumentos.puerto, log_level="info")


if __name__ == "__main__":
    main()
