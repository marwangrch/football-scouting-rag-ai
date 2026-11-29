import pandas as pd
import sqlite3

df = pd.read_csv("data/raw/csv/players_data-2025_2026.csv")

columnut_to_keep = [col for col in df.columns if "_stats_" not in col]
df = df[columnut_to_keep]

df["Comp"] = df["Comp"].str.split(" ", n=1).str[1]
df["Nation"] = df["Nation"].str.split(" ").str[-1]
df = df.fillna(0)

conn = sqlite3.connect("data/football.db")
df.to_sql("players_stats", conn, if_exists="replace", index=False)
conn.close()

print("Base SQL créée avec succès ! Nombre de joueurs :", len(df))