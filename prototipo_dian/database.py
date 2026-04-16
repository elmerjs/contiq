from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base # Importamos la base de nuestros modelos

# Configuración de la conexión
# Usuario: postgres | Clave: root | Host: localhost | Puerto: 5432 | BD: contiq_db
DATABASE_URL = "postgresql://postgres:root@localhost:5432/contiq_db"

# El engine es el "motor" de comunicación
engine = create_engine(DATABASE_URL)

# La sesión es la que usaremos para hacer consultas
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def probar_conexion():
    try:
        # Intentamos conectar
        with engine.connect() as connection:
            print("---------------------------------------")
            print("¡CONEXIÓN EXITOSA A CONTIQ_DB!")
            print("PostgreSQL está listo para trabajar.")
            print("---------------------------------------")
    except Exception as e:
        print("xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")
        print(f"Error al conectar: {e}")
        print("xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")

if __name__ == "__main__":
    probar_conexion()

def crear_tablas():
    try:
        # Esta línea lee tus modelos y crea las tablas en PostgreSQL
        Base.metadata.create_all(bind=engine)
        print("---------------------------------------")
        print("¡TABLAS DE CONTIQ CREADAS CON ÉXITO!")
        print("Revisa tu pgAdmin y verás 'clientes' y 'facturas'.")
        print("---------------------------------------")
    except Exception as e:
        print(f"Error al crear tablas: {e}")

if __name__ == "__main__":
    # probar_conexion() # Ya sabemos que funciona
    crear_tablas()