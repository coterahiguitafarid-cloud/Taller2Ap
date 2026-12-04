import os

from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

# La URI se toma del entorno para no guardar credenciales en el repositorio.
# Acepta los mismos nombres que la API principal.
MONGO_URI = (
    os.getenv("MONGO_URL")
    or os.getenv("MONGODB_URI")
    or os.getenv("MONGO_URI")
    or ""
)

if not MONGO_URI:
    client = None
    db = None
    collection = None
    print("MongoDB no configurado: define MONGO_URL o MONGODB_URI.")
else:
    # Crear una instancia del cliente de MongoDB y asignar un tiempo de espera
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)

    # Crear la base de datos y la colección
    db = client.dataap
    collection = db.trainee

if client is not None:
    try:
        # Intentar obtener información del servidor para verificar la conexión
        client.server_info()
        client.admin.command("ping")
        print("Conexión exitosa a MongoDB")
    except (ConnectionFailure, ServerSelectionTimeoutError) as e:
        print(f"Error al conectar a MongoDB: {e}")