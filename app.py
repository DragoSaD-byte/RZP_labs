import getpass
import json

import psycopg

with open("config.json") as f:
    cfg = json.load(f)

user = input("Логин: ")
password = getpass.getpass("Пароль: ")

with psycopg.connect(**cfg, user=user, password=password) as conn:
    print(conn.execute("SELECT VERSION();").fetchone()[0])