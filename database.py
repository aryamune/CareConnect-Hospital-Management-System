
import mysql.connector
import os
import certifi
from getpass import getpass


def get_db_connection():

    config = {
        "host": os.getenv("MYSQL_HOST", "localhost"),
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "user": os.getenv("MYSQL_USER", "root"),
        "password": os.environ["MYSQL_PASSWORD"],
        "database": os.getenv("MYSQL_DATABASE", "hospital_db")
    }

    if config["host"] not in ("localhost", "127.0.0.1"):
        config.update({
            "ssl_ca": certifi.where(),
            "ssl_verify_cert": True,
            "ssl_verify_identity": True
        })

    return mysql.connector.connect(**config)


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
