from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import mysql.connector
import os
from datetime import datetime
from typing import Optional

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )

class Tarea(BaseModel):
    titulo: str
    descripcion: Optional[str] = None
    prioridad: str
    estado: str = "pendiente"

class TareaUpdate(BaseModel):
    titulo: Optional[str] = None
    descripcion: Optional[str] = None
    prioridad: Optional[str] = None
    estado: Optional[str] = None

@app.get("/")
def read_root():
    return FileResponse("static/index.html")

@app.get("/api/tareas")
def obtener_tareas():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM tareas ORDER BY created_at DESC")
        tareas = cursor.fetchall()
        cursor.close()
        conn.close()
        
        for tarea in tareas:
            if isinstance(tarea.get('created_at'), datetime):
                tarea['created_at'] = tarea['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        
        return {"tareas": tareas}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/tareas/{tarea_id}")
def obtener_tarea(tarea_id: int):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM tareas WHERE id = %s", (tarea_id,))
        tarea = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if not tarea:
            raise HTTPException(status_code=404, detail="Tarea no encontrada")
        
        if isinstance(tarea.get('created_at'), datetime):
            tarea['created_at'] = tarea['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        
        return tarea
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/tareas")
def crear_tarea(tarea: Tarea):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO tareas (titulo, descripcion, prioridad, estado) VALUES (%s, %s, %s, %s)",
            (tarea.titulo, tarea.descripcion, tarea.prioridad, tarea.estado)
        )
        conn.commit()
        tarea_id = cursor.lastrowid
        cursor.close()
        conn.close()
        
        return {"mensaje": "Tarea creada exitosamente", "id": tarea_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/tareas/{tarea_id}")
def actualizar_tarea(tarea_id: int, tarea: TareaUpdate):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM tareas WHERE id = %s", (tarea_id,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            raise HTTPException(status_code=404, detail="Tarea no encontrada")
        
        updates = []
        values = []
        if tarea.titulo is not None:
            updates.append("titulo = %s")
            values.append(tarea.titulo)
        if tarea.descripcion is not None:
            updates.append("descripcion = %s")
            values.append(tarea.descripcion)
        if tarea.prioridad is not None:
            updates.append("prioridad = %s")
            values.append(tarea.prioridad)
        if tarea.estado is not None:
            updates.append("estado = %s")
            values.append(tarea.estado)
        
        if updates:
            values.append(tarea_id)
            query = f"UPDATE tareas SET {', '.join(updates)} WHERE id = %s"
            cursor.execute(query, values)
            conn.commit()
        
        cursor.close()
        conn.close()
        
        return {"mensaje": "Tarea actualizada exitosamente"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/tareas/{tarea_id}")
def eliminar_tarea(tarea_id: int):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM tareas WHERE id = %s", (tarea_id,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            raise HTTPException(status_code=404, detail="Tarea no encontrada")
        
        cursor.execute("DELETE FROM tareas WHERE id = %s", (tarea_id,))
        conn.commit()
        cursor.close()
        conn.close()
        
        return {"mensaje": "Tarea eliminada exitosamente"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/estadisticas")
def obtener_estadisticas():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("SELECT COUNT(*) as total FROM tareas")
        total = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as pendientes FROM tareas WHERE estado = 'pendiente'")
        pendientes = cursor.fetchone()['pendientes']
        
        cursor.execute("SELECT COUNT(*) as en_progreso FROM tareas WHERE estado = 'en_progreso'")
        en_progreso = cursor.fetchone()['en_progreso']
        
        cursor.execute("SELECT COUNT(*) as completadas FROM tareas WHERE estado = 'completada'")
        completadas = cursor.fetchone()['completadas']
        
        cursor.close()
        conn.close()
        
        return {
            "total": total,
            "pendientes": pendientes,
            "en_progreso": en_progreso,
            "completadas": completadas
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
