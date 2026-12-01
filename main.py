import sqlite3
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

# Permitir que Angular (puerto 4200) se conecte a FastAPI (puerto 8000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_NAME = "inventario.db"

class ProductoEntrada(BaseModel):
    nombre: str
    categoria: str
    precio: float
    stock: int

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            categoria TEXT NOT NULL,
            precio REAL NOT NULL,
            stock INTEGER NOT NULL
        )
    """)
    cantidad = conn.execute("SELECT COUNT(*) FROM productos").fetchone()[0]
    if cantidad == 0:
        iniciales = [
            ("Laptop", "Computadoras", 750, 10),
            ("Mouse", "Perifericos", 18, 3),
            ("Teclado", "Perifericos", 30, 15),
            ("Monitor", "Computadoras", 190, 4),
            ("Router", "Redes", 65, 8)
        ]
        conn.executemany(
            "INSERT INTO productos (nombre, categoria, precio, stock) VALUES (?, ?, ?, ?)",
            iniciales
        )
    conn.commit()
    conn.close()

init_db()

@app.get("/productos")
def listar():
    conn = get_db()
    filas = conn.execute("SELECT * FROM productos").fetchall()
    conn.close()
    return [dict(fila) for fila in filas]

@app.get("/productos/{producto_id}")
def buscar(producto_id: int):
    conn = get_db()
    fila = conn.execute("SELECT * FROM productos WHERE id = ?", (producto_id,)).fetchone()
    conn.close()
    if not fila:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return dict(fila)

@app.post("/productos")
def crear(datos: ProductoEntrada):
    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO productos (nombre, categoria, precio, stock) VALUES (?, ?, ?, ?)",
        (datos.nombre, datos.categoria, datos.precio, datos.stock)
    )
    nuevo_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {"id": nuevo_id, **datos.model_dump()}

@app.put("/productos/{producto_id}")
def actualizar(producto_id: int, datos: ProductoEntrada):
    conn = get_db()
    cursor = conn.execute(
        "UPDATE productos SET nombre = ?, categoria = ?, precio = ?, stock = ? WHERE id = ?",
        (datos.nombre, datos.categoria, datos.precio, datos.stock, producto_id)
    )
    conn.commit()
    conn.close()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return {"id": producto_id, **datos.model_dump()}

@app.delete("/productos/{producto_id}")
def eliminar(producto_id: int):
    conn = get_db()
    cursor = conn.execute("DELETE FROM productos WHERE id = ?", (producto_id,))
    conn.commit()
    conn.close()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return {"mensaje": "Eliminado"}