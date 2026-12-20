import mysql.connector

def get_connection():
    """Crea y devuelve una conexión a la Base de Datos."""
    try:
        database = mysql.connector.connect(
            user='root',
            password='root',
            host='localhost',
            database='finance',
            port=3306
        )
        print("Conexión a la Base de Datos establecida!!!")
        return database
    except mysql.connector.Error as ex:
        print(f"Error al conectar a MySQL: {ex}")
        raise
