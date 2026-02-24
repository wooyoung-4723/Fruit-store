import pymysql

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "0000",
    "database": "fruit_db",
    "charset": "utf8mb4"
}

class DB:
    def __init__(self, **config):
        self.config = config

    def connect(self):
        return pymysql.connect(**self.config)

    def view(self):
        sql = "SELECT id, name, price, quantity FROM fruit ORDER BY id"
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql)
                return cur.fetchall()

    def insert_fruit(self, name, price, quantity):
        sql = "INSERT INTO fruit (name, price, quantity) VALUES (%s, %s, %s)"
        with self.connect() as conn:
            try:
                with conn.cursor() as cur:
                    cur.execute(sql, (name, price, quantity))
                conn.commit()
                return True
            except Exception as e:
                conn.rollback()
                print("INSERT 오류:", e)
                return False

    def delete_fruit(self, fruit_id):
        sql = "DELETE FROM fruit WHERE id = %s"
        with self.connect() as conn:
            try:
                with conn.cursor() as cur:
                    cur.execute(sql, (fruit_id,))
                conn.commit()
                return True
            except Exception as e:
                conn.rollback()
                print("DELETE 오류:", e)
                return False

    def update_fruit(self, rows):
        sql = "UPDATE fruit SET name=%s, price=%s, quantity=%s WHERE id=%s"
        with self.connect() as conn:
            try:
                with conn.cursor() as cur:
                    for fruit_id, name, price, quantity in rows:
                        cur.execute(sql, (name ,price, quantity, fruit_id))
                conn.commit()
                return True
            except Exception as e:
                conn.rollback()
                print("UPDATE 오류:", e)
                return False
