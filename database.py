import mysql.connector
import os
from getpass import getpass

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=os.environ["MYSQL_PASSWORD"],
        database="hospital_db"
    )

if __name__ == "__main__":
    try:
        if "MYSQL_PASSWORD" not in os.environ:
            os.environ["MYSQL_PASSWORD"] = getpass(
                "Enter MySQL password: "
            )

        connection = get_db_connection()

        if connection.is_connected():
            print("Database connection established successfully!")
            connection.close()

    except mysql.connector.Error as e:
        print("Database connection failed:", e)