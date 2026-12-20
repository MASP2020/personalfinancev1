# ----------------------------------------------------------------
# 1.- Importar módulos o librerías

from connection import get_connection
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from mysql.connector import Error


# ----------------------------------------------------------------
# 2.- Creación de variables

router = APIRouter(prefix="/shops", tags=["mant_shops"])

TABLE_NAME = "shops"
PK_COLUMN = "id_shop"
CATEGORIES_TABLE = "categories"


class ShopIn(BaseModel):
    id_category: int
    description_shops: str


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


def validar_payload(payload: ShopIn):
    descripcion = payload.description_shops.strip()

    if payload.id_category <= 0:
        raise HTTPException(status_code=400, detail="Debes seleccionar una Category válida.")
    if not descripcion:
        raise HTTPException(status_code=400, detail="El Nombre del Comercio es obligatorio.")

    return payload.id_category, descripcion


@router.get("/api/options")
def listar_categorias():
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            f"SELECT id_category, description_category FROM {CATEGORIES_TABLE} ORDER BY description_category"
        )
        return {"categories": cursor.fetchall()}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.get("/api")
def listar_shops():
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor(dictionary=True)
        query = f"""
            SELECT
                s.{PK_COLUMN} AS id_shop,
                s.id_category,
                c.description_category,
                s.description_shops
            FROM {TABLE_NAME} s
            LEFT JOIN {CATEGORIES_TABLE} c ON s.id_category = c.id_category
            ORDER BY s.{PK_COLUMN}
        """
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
def crear_shop(payload: ShopIn):
    id_category, descripcion = validar_payload(payload)
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"""
            INSERT INTO {TABLE_NAME} (id_category, description_shops)
            VALUES (%s, %s)
        """
        cursor.execute(query, (id_category, descripcion))
        conn.commit()
        return {"id_shop": cursor.lastrowid, "message": "Registro creado correctamente."}
    except Error as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@router.put("/api/{record_id}")
def actualizar_shop(record_id: int, payload: ShopIn):
    id_category, descripcion = validar_payload(payload)
    conn = None
    cursor = None
    try:
        conn = get_finance_connection()
        cursor = conn.cursor()
        query = f"""
            UPDATE {TABLE_NAME}
            SET id_category = %s, description_shops = %s
            WHERE {PK_COLUMN} = %s
        """
        cursor.execute(query, (id_category, descripcion, record_id))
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
def eliminar_shop(record_id: int):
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
def pantalla_shops():
    return """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <title>Comercios</title>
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
            .form-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
                gap: 12px;
                align-items: end;
            }
            .field { display: flex; flex-direction: column; }
            label { font-size: 13px; margin-bottom: 4px; color: #475569; font-weight: bold; }
            input, select {
                padding: 10px 12px;
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                font-size: 14px;
                background: #ffffff;
            }
            .form-actions { display: flex; gap: 8px; margin-top: 14px; }
            .search-bar {
                display: flex;
                gap: 8px;
                align-items: center;
                margin-bottom: 14px;
            }
            .search-bar input {
                flex: 1;
            }
            .btn {
                padding: 10px 16px;
                border: none;
                border-radius: 8px;
                cursor: pointer;
                font-size: 14px;
                font-weight: bold;
            }
            .btn:disabled { opacity: 0.45; cursor: not-allowed; }
            .btn-primary { background: #2563eb; color: #ffffff; }
            .btn-secondary { background: #e2e8f0; color: #1e293b; }
            .btn-edit { background: #f59e0b; color: #ffffff; padding: 6px 10px; font-size: 12px; }
            .btn-delete { background: #ef4444; color: #ffffff; padding: 6px 10px; font-size: 12px; }
            table { width: 100%; border-collapse: collapse; margin-top: 8px; }
            th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid #e2e8f0; font-size: 14px; }
            th { background: #f8fafc; color: #334155; }
            .actions { display: flex; gap: 6px; }
            .pagination {
                display: flex;
                align-items: center;
                justify-content: space-between;
                flex-wrap: wrap;
                gap: 10px;
                margin-top: 16px;
                padding-top: 12px;
                border-top: 1px solid #e2e8f0;
                font-size: 13px;
                color: #475569;
            }
            .pagination-controls { display: flex; align-items: center; gap: 8px; }
            .pagination select { padding: 6px 8px; font-size: 13px; }
            .btn-page { padding: 6px 12px; font-size: 13px; }
            #mensaje { margin-top: 10px; font-size: 13px; color: #0f766e; min-height: 18px; }
            .error { color: #b91c1c !important; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>Comercios</h1>
            <form id="form-shop">
                <input type="hidden" id="record-id" />
                <div class="form-grid">
                    <div class="field">
                        <label for="id_category">Category</label>
                        <select id="id_category" required>
                            <option value="">-- Seleccionar Category --</option>
                        </select>
                    </div>
                    <div class="field">
                        <label for="description_shops">Nombre del Comercio</label>
                        <input type="text" id="description_shops" placeholder="Ej. Publix" required />
                    </div>
                </div>
                <div class="form-actions">
                    <button type="submit" class="btn btn-primary" id="btn-guardar">Guardar</button>
                    <button type="button" class="btn btn-secondary" onclick="limpiarFormulario()">Cancelar</button>
                </div>
            </form>
            <div id="mensaje"></div>
        </div>

        <div class="card">
            <div class="search-bar">
                <input
                    type="text"
                    id="search-input"
                    placeholder="Buscar por ID, categoría o nombre del comercio..."
                    oninput="filtrarDatos()"
                />
                <button type="button" class="btn btn-secondary" onclick="limpiarBusqueda()">Limpiar</button>
            </div>

            <table>
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Category</th>
                        <th>Nombre del Comercio</th>
                        <th>Acciones</th>
                    </tr>
                </thead>
                <tbody id="tabla-body"></tbody>
            </table>

            <div class="pagination">
                <div class="pagination-controls">
                    <label for="page-size">Mostrar:</label>
                    <select id="page-size" onchange="cambiarTamanoPagina()">
                        <option value="10" selected>10</option>
                        <option value="20">20</option>
                        <option value="50">50</option>
                    </select>
                    <span>por página</span>
                </div>
                <div class="pagination-controls">
                    <button type="button" class="btn btn-secondary btn-page" id="btn-prev" onclick="cambiarPagina(-1)">Anterior</button>
                    <span id="page-info">Página 1 de 1 (0 registros)</span>
                    <button type="button" class="btn btn-secondary btn-page" id="btn-next" onclick="cambiarPagina(1)">Siguiente</button>
                </div>
            </div>
        </div>

        <script>
            const API_URL = '/shops/api';
            const OPTIONS_URL = '/shops/api/options';

            let todosLosDatos = [];
            let datosFiltrados = [];
            let paginaActual = 1;
            let tamanoPagina = 10;

            function normalizar(texto) {
                return String(texto || '')
                    .toLowerCase()
                    .normalize('NFD')
                    .replace(/[\u0300-\u036f]/g, '');
            }

            function mostrarMensaje(texto, esError = false) {
                const el = document.getElementById('mensaje');
                el.textContent = texto;
                el.className = esError ? 'error' : '';
            }

            function escapeHtml(texto) {
                return String(texto)
                    .replace(/&/g, '&amp;')
                    .replace(/</g, '&lt;')
                    .replace(/>/g, '&gt;')
                    .replace(/"/g, '&quot;')
                    .replace(/'/g, '&#39;');
            }

            async function cargarOpciones() {
                try {
                    const res = await fetch(OPTIONS_URL);
                    const data = await res.json();
                    if (!res.ok) throw new Error(data.detail || 'Error al cargar categorías');

                    const selectCat = document.getElementById('id_category');
                    selectCat.innerHTML = '<option value="">-- Seleccionar Category --</option>';
                    data.categories.forEach(c => {
                        const opt = document.createElement('option');
                        opt.value = c.id_category;
                        opt.textContent = c.description_category;
                        selectCat.appendChild(opt);
                    });
                } catch (err) {
                    mostrarMensaje(err.message, true);
                }
            }

            async function cargarDatos() {
                try {
                    const res = await fetch(API_URL);
                    const data = await res.json();
                    if (!res.ok) throw new Error(data.detail || 'Error al cargar datos');

                    todosLosDatos = data;
                    aplicarFiltro(false);
                } catch (err) {
                    mostrarMensaje(err.message, true);
                }
            }

            function aplicarFiltro(resetPagina = true) {
                const termino = normalizar(document.getElementById('search-input').value.trim());
                if (!termino) {
                    datosFiltrados = [...todosLosDatos];
                } else {
                    datosFiltrados = todosLosDatos.filter(item => {
                        const texto = normalizar(
                            `${item.id_shop} ${item.description_category || ''} ${item.description_shops || ''}`
                        );
                        return texto.includes(termino);
                    });
                }

                if (resetPagina) {
                    paginaActual = 1;
                } else {
                    const totalPaginas = Math.max(1, Math.ceil(datosFiltrados.length / tamanoPagina));
                    if (paginaActual > totalPaginas) paginaActual = totalPaginas;
                }
                renderizarTabla();
            }

            function filtrarDatos() {
                aplicarFiltro(true);
            }

            function limpiarBusqueda() {
                document.getElementById('search-input').value = '';
                aplicarFiltro(true);
            }

            function renderizarTabla() {
                const tbody = document.getElementById('tabla-body');
                tbody.innerHTML = '';

                const total = datosFiltrados.length;
                const totalPaginas = Math.max(1, Math.ceil(total / tamanoPagina));
                const inicio = (paginaActual - 1) * tamanoPagina;
                const fin = inicio + tamanoPagina;
                const paginaDatos = datosFiltrados.slice(inicio, fin);

                if (paginaDatos.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="4">No hay registros que coincidan con la búsqueda.</td></tr>';
                } else {
                    paginaDatos.forEach(item => {
                        const tr = document.createElement('tr');
                        tr.innerHTML = `
                            <td>${item.id_shop}</td>
                            <td>${escapeHtml(item.description_category || item.id_category || '')}</td>
                            <td>${escapeHtml(item.description_shops || '')}</td>
                            <td class="actions">
                                <button type="button" class="btn btn-edit" onclick='editar(${JSON.stringify(item)})'>Editar</button>
                                <button type="button" class="btn btn-delete" onclick="eliminar(${item.id_shop})">Eliminar</button>
                            </td>
                        `;
                        tbody.appendChild(tr);
                    });
                }

                document.getElementById('page-info').textContent =
                    `Página ${paginaActual} de ${totalPaginas} (${total} registros)`;
                document.getElementById('btn-prev').disabled = paginaActual <= 1;
                document.getElementById('btn-next').disabled = paginaActual >= totalPaginas;
            }

            function cambiarPagina(delta) {
                const totalPaginas = Math.max(1, Math.ceil(datosFiltrados.length / tamanoPagina));
                const nueva = paginaActual + delta;
                if (nueva >= 1 && nueva <= totalPaginas) {
                    paginaActual = nueva;
                    renderizarTabla();
                }
            }

            function cambiarTamanoPagina() {
                tamanoPagina = parseInt(document.getElementById('page-size').value, 10);
                paginaActual = 1;
                renderizarTabla();
            }

            function editar(item) {
                document.getElementById('record-id').value = item.id_shop;
                document.getElementById('id_category').value = item.id_category ?? '';
                document.getElementById('description_shops').value = item.description_shops || '';
                document.getElementById('btn-guardar').textContent = 'Actualizar';
                mostrarMensaje('Editando registro ID ' + item.id_shop);
            }

            function limpiarFormulario() {
                document.getElementById('record-id').value = '';
                document.getElementById('id_category').value = '';
                document.getElementById('description_shops').value = '';
                document.getElementById('btn-guardar').textContent = 'Guardar';
            }

            document.getElementById('form-shop').addEventListener('submit', async (e) => {
                e.preventDefault();
                const id = document.getElementById('record-id').value;
                const payload = {
                    id_category: parseInt(document.getElementById('id_category').value, 10),
                    description_shops: document.getElementById('description_shops').value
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

            (async function iniciar() {
                await cargarOpciones();
                await cargarDatos();
            })();
        </script>
    </body>
    </html>
    """
