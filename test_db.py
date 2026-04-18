import db

messages = db.obtener_mensajes()
print(f"{'ID':<5} | {'MENSAJE':<60} | {'FECHA':<20} | {'IP':<15}")
print("-" * 103)
for m in messages:
  print(f"{m[0]:<5} | {m[1]:<60} | {m[2]:<20} | {m[3]:<15}")