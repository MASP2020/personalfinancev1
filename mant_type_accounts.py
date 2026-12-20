# ----------------------------------------------------------------
# 1.- Importar módulos o librerías

from connection import get_connection
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from mysql.connector import Error


# ----------------------------------------------------------------
# 2.- Creación de variables

router = APIRouter(prefix="/type-accounts", tags=["mant_type_accounts"])

TABLE_NAME = "type_accounts"
PK_COLUMN = "id_type_Account"
DESC_COLUMN = "DescripTypeAccount"


class TypeAccountIn(BaseModel):
    DescripTypeAccount: str


# ----------------------------------------------------------------
# 3.- Definición de funciones / endpoints CRUD

def get_finance_connection():
    conn = get_connection()
    if conn is None:
        raise HTTPException(status_code=500, detail="No se pudo conectar a la base de datos.")
    cursor = conn.cursor()
    cursor.execute("USE finance")
    cursor.close()
    return conn


@router.get("/api")
def listar_type_accounts():
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor(dictionary=True)
        query = f"SELECT {PK_COLUMN} AS id, {DESC_COLUMN} FROM {TABLE_NAME} ORDER BY {PK_COLUMN}"
        cursor.execute(query)
        return cursor.fetchall()
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.post("/api")
def crear_type_account(payload: TypeAccountIn):
    descripcion = payload.DescripTypeAccount.strip()
    if not descripcion:
        raise HTTPException(status_code=400, detail="La descripción es obligatoria.")
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"INSERT INTO {TABLE_NAME} ({DESC_COLUMN}) VALUES (%s)"
        cursor.execute(query, (descripcion,))
        conn.commit()
        return {"id": cursor.lastrowid, "message": "Registro creado correctamente."}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.put("/api/{record_id}")
def actualizar_type_account(record_id: int, payload: TypeAccountIn):
    descripcion = payload.DescripTypeAccount.strip()
    if not descripcion:
        raise HTTPException(status_code=400, detail="La descripción es obligatoria.")
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"UPDATE {TABLE_NAME} SET {DESC_COLUMN} = %s WHERE {PK_COLUMN} = %s"
        cursor.execute(query, (descripcion, record_id))
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Registro no encontrado.")
        return {"message": "Registro actualizado correctamente."}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.delete("/api/{record_id}")
def eliminar_type_account(record_id: int):
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"DELETE FROM {TABLE_NAME} WHERE {PK_COLUMN} = %s"
        cursor.execute(query, (record_id,))
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Registro no encontrado.")
        return {"message": "Registro eliminado correctamente."}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.get("/", response_class=HTMLResponse)
def pantalla_type_accounts():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>Tipos de cuentas</title>
        <style>
            * { box-sizing: border-box; font-family: Arial, sans-serif; }
            body { margin: 0; padding: 24px; background: #f4f6f9; color: #1f2937; }
            .card {
                background: #ffffff;
                border-radius: 10px;
                padding: 24px;
                box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
                width: 100%;
                margin-bottom: 20px;
            }
            h1 { margin: 0 0 16px; font-size: 22px; }
            .form-row { display: flex; gap: 12px; flex-wrap: wrap; align-items: flex-end; }
            .field { display: flex; flex-direction: column; flex: 1; min-width: 240px; }
            label { font-size: 13px; margin-bottom: 4px; color: #475569; font-weight: bold; }
            input {
                padding: 10px 12px;
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                font-size: 14px;
            }
            .btn {
                padding: 10px 16px;
                border: none;
                border-radius: 8px;
                cursor: pointer;
                font-size: 14px;
                font-weight: bold;
            }
            .btn-primary { background: #2563eb; color: #ffffff; }
            .btn-secondary { background: #e2e8f0; color: #1e293b; }
            .btn-edit { background: #f59e0b; color: #ffffff; padding: 6px 10px; font-size: 12px; }
            .btn-delete { background: #ef4444; color: #ffffff; padding: 6px 10px; font-size: 12px; }
            table { width: 100%; border-collapse: collapse; margin-top: 8px; }
            th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid #e2e8f0; font-size: 14px; }
            th { background: #f8fafc; color: #334155; }
            .actions { display: flex; gap: 6px; }
            #mensaje { margin-top: 10px; font-size: 13px; color: #0f766e; min-height: 18px; }
            .error { color: #b91c1c !important; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>Tipos de cuentas</h1>
            <form id="form-type-account" class="form-row">
                <input type="hidden" id="record-id" />
                <div class="field">
                    <label for="DescripTypeAccount">Descripción</label>
                    <input type="text" id="DescripTypeAccount" placeholder="Ej. Cuenta corriente" required />
                </div>
                <button type="submit" class="btn btn-primary" id="btn-guardar">Guardar</button>
                <button type="button" class="btn btn-secondary" onclick="limpiarFormulario()">Cancelar</button>
            </form>
            <div id="mensaje"></div>
        </div>

        <div class="card">
            <table>
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Descripción</th>
                        <th>Acciones</th>
                    </tr>
                </thead>
                <tbody id="tabla-body"></tbody>
            </table>
        </div>

        <script>
            const API_URL = '/type-accounts/api';

            function mostrarMensaje(texto, esError = false) {
                const el = document.getElementById('mensaje');
                el.textContent = texto;
                el.className = esError ? 'error' : '';
            }

            async function cargarDatos() {
                try {
                    const res = await fetch(API_URL);
                    const data = await res.json();
                    if (!res.ok) throw new Error(data.detail || 'Error al cargar datos');

                    const tbody = document.getElementById('tabla-body');
                    tbody.innerHTML = '';

                    if (data.length === 0) {
                        tbody.innerHTML = '<tr><td colspan="3">No hay registros.</td></tr>';
                        return;
                    }

                    data.forEach(item => {
                        const tr = document.createElement('tr');
                        tr.innerHTML = `
                            <td>${item.id}</td>
                            <td>${escapeHtml(item.DescripTypeAccount || '')}</td>
                            <td class="actions">
                                <button type="button" class="btn btn-edit" onclick='editar(${JSON.stringify(item)})'>Editar</button>
                                <button type="button" class="btn btn-delete" onclick="eliminar(${item.id})">Eliminar</button>
                            </td>
                        `;
                        tbody.appendChild(tr);
                    });
                } catch (err) {
                    mostrarMensaje(err.message, true);
                }
            }

            function escapeHtml(texto) {
                return String(texto)
                    .replace(/&/g, '&amp;')
                    .replace(/</g, '&lt;')
                    .replace(/>/g, '&gt;')
                    .replace(/"/g, '&quot;')
                    .replace(/'/g, '&#39;');
            }

            function editar(item) {
                document.getElementById('record-id').value = item.id;
                document.getElementById('DescripTypeAccount').value = item.DescripTypeAccount || '';
                document.getElementById('btn-guardar').textContent = 'Actualizar';
                mostrarMensaje('Editando registro ID ' + item.id);
            }

            function limpiarFormulario() {
                document.getElementById('record-id').value = '';
                document.getElementById('DescripTypeAccount').value = '';
                document.getElementById('btn-guardar').textContent = 'Guardar';
            }

            document.getElementById('form-type-account').addEventListener('submit', async (e) => {
                e.preventDefault();
                const id = document.getElementById('record-id').value;
                const payload = {
                    DescripTypeAccount: document.getElementById('DescripTypeAccount').value
                };

                try {
                    const res = await fetch(id ? `${API_URL}/${id}` : API_URL, {
                        method: id ? 'PUT' : 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(payload)
                    });
                    const data = await res.json();
                    if (!res.ok) throw new Error(data.detail || 'Error al guardar');

                    mostrarMensaje(data.message);
                    limpiarFormulario();
                    cargarDatos();
                } catch (err) {
                    mostrarMensaje(err.message, true);
                }
            });

            async function eliminar(id) {
                if (!confirm('¿Seguro que deseas eliminar el registro ID ' + id + '?')) return;
                try {
                    const res = await fetch(`${API_URL}/${id}`, { method: 'DELETE' });
                    const data = await res.json();
                    if (!res.ok) throw new Error(data.detail || 'Error al eliminar');

                    mostrarMensaje(data.message);
                    cargarDatos();
                } catch (err) {
                    mostrarMensaje(err.message, true);
                }
            }

            cargarDatos();
        </script>
    </body>
    </html>
    """
