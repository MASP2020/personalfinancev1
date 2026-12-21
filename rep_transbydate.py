# 1.- Importar módulos o librerías
from datetime import datetime
from decimal import Decimal
import html
from fastapi import APIRouter, FastAPI
from fastapi.responses import HTMLResponse
from connection import get_connection


# 2.- Creación de variables
router = APIRouter(prefix="/reports/by-date", tags=["Reportes"])
app = FastAPI(title="Personal Finance v1.0 - Reporte de Transacciones por Fecha")


# 3.- Definición de funciones generales
def get_finance_connection():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("USE finance")
    cursor.close()
    return conn


def parse_date(value):
    if value is None:
        return None
    if hasattr(value, "year") and hasattr(value, "month") and hasattr(value, "day"):
        return datetime(value.year, value.month, value.day)
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%m/%d/%Y"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def format_date_mmddyyyy(value) -> str:
    dt = parse_date(value)
    if dt is None:
        return "" if value is None else str(value).strip()
    return dt.strftime("%m/%d/%Y")


def format_month_year_label(value) -> str:
    dt = parse_date(value)
    if dt is None:
        return "Sin Fecha"
    return f"{dt.strftime('%m/%Y')} ({dt.strftime('%B %Y')})"


def format_currency(value) -> str:
    try:
        amount = Decimal(str(value if value is not None else 0))
    except Exception:
        amount = Decimal("0.00")
    return f"${amount:,.2f}"


def to_decimal(value) -> Decimal:
    try:
        return Decimal(str(value if value is not None else 0))
    except Exception:
        return Decimal("0.00")


def get_report_data():
    conn = get_finance_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        query = """
            SELECT
                tr.date_transaction,
                COALESCE(ac.Account, '') AS account_name,
                COALESCE(b.BankName, '') AS bank_name,
                COALESCE(tr.Transaction_ref, '') AS transaction_ref,
                COALESCE(cat.description_category, 'Sin Categoría') AS category_name,
                COALESCE(sh.description_shops, '') AS shop_name,
                COALESCE(tr.Subtotal, 0) AS subtotal,
                COALESCE(tr.Tax, 0) AS tax,
                COALESCE(tr.Tip, 0) AS tip,
                COALESCE(tr.TotalMount, 0) AS total_mount
            FROM transactions tr
            LEFT JOIN accounts ac ON tr.id_account = ac.id_account
            LEFT JOIN Banks b ON ac.id_bank = b.id_bank
            LEFT JOIN categories cat ON tr.id_category = cat.id_category
            LEFT JOIN shops sh ON tr.id_shop = sh.id_shop
            ORDER BY tr.date_transaction DESC
        """
        cursor.execute(query)
        rows = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    # Ordenar explícitamente en Python de la fecha más reciente a la más vieja
    rows.sort(
        key=lambda r: parse_date(r["date_transaction"]) or datetime.min,
        reverse=True,
    )

    grouped = {}
    for row in rows:
        dt = parse_date(row["date_transaction"])
        period_key = (dt.year, dt.month) if dt else (0, 0)
        period_label = format_month_year_label(row["date_transaction"])

        if period_key not in grouped:
            grouped[period_key] = {
                "label": period_label,
                "rows": [],
                "subtotal": Decimal("0.00"),
                "tax": Decimal("0.00"),
                "tip": Decimal("0.00"),
                "total": Decimal("0.00"),
            }
        grouped[period_key]["rows"].append(row)
        grouped[period_key]["subtotal"] += to_decimal(row["subtotal"])
        grouped[period_key]["tax"] += to_decimal(row["tax"])
        grouped[period_key]["tip"] += to_decimal(row["tip"])
        grouped[period_key]["total"] += to_decimal(row["total_mount"])

    # Devolver los grupos ordenados del mes/año más reciente al más antiguo
    ordered_grouped = dict(sorted(grouped.items(), key=lambda item: item[0], reverse=True))
    return ordered_grouped


def build_report_html(grouped_data: dict, error_message: str = "") -> str:
    now = datetime.now()
    date_header = f"{now.strftime('%B')} {now.day}, {now.year} ({now.strftime('%m/%d/%Y')})"

    grand_subtotal = Decimal("0.00")
    grand_tax = Decimal("0.00")
    grand_tip = Decimal("0.00")
    grand_total = Decimal("0.00")
    total_count = 0

    sections_html = []

    for group in grouped_data.values():
        period_label = group["label"]
        grand_subtotal += group["subtotal"]
        grand_tax += group["tax"]
        grand_tip += group["tip"]
        grand_total += group["total"]
        total_count += len(group["rows"])

        rows_html = []
        for r in group["rows"]:
            rows_html.append(
                f"""
                <tr>
                    <td class="text-center">{html.escape(format_date_mmddyyyy(r['date_transaction']))}</td>
                    <td>{html.escape(str(r['account_name']))}</td>
                    <td>{html.escape(str(r['bank_name']))}</td>
                    <td>{html.escape(str(r['transaction_ref']))}</td>
                    <td>{html.escape(str(r['category_name']))}</td>
                    <td>{html.escape(str(r['shop_name']))}</td>
                    <td class="text-right">{format_currency(r['subtotal'])}</td>
                    <td class="text-right">{format_currency(r['tax'])}</td>
                    <td class="text-right">{format_currency(r['tip'])}</td>
                    <td class="text-right bold">{format_currency(r['total_mount'])}</td>
                </tr>
                """
            )

        sections_html.append(
            f"""
            <section class="period-block">
                <div class="period-title">
                    <span>Mes / Año: {html.escape(period_label)}</span>
                    <span class="period-count">{len(group['rows'])} registro(s)</span>
                </div>
                <table>
                    <thead>
                        <tr>
                            <th style="width: 9.5%;">Fecha</th>
                            <th style="width: 11.5%;">Cuenta</th>
                            <th style="width: 11%;">Banco</th>
                            <th style="width: 10%;"># Referencia</th>
                            <th style="width: 12%;">Categoría</th>
                            <th style="width: 14.5%;">Nombre Comercio</th>
                            <th style="width: 8%;" class="text-right">Subtotal</th>
                            <th style="width: 8%;" class="text-right">Impuestos</th>
                            <th style="width: 6.5%;" class="text-right">Propina</th>
                            <th style="width: 9%;" class="text-right">Monto Total</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(rows_html)}
                    </tbody>
                    <tfoot>
                        <tr class="subtotal-row">
                            <td colspan="6" class="text-right">Subtotal {html.escape(period_label)}:</td>
                            <td class="text-right">{format_currency(group['subtotal'])}</td>
                            <td class="text-right">{format_currency(group['tax'])}</td>
                            <td class="text-right">{format_currency(group['tip'])}</td>
                            <td class="text-right">{format_currency(group['total'])}</td>
                        </tr>
                    </tfoot>
                </table>
            </section>
            """
        )

    if error_message:
        content_html = f'<div class="error-box">{html.escape(error_message)}</div>'
    elif not sections_html:
        content_html = '<div class="empty-box">No hay transacciones registradas para mostrar en este reporte.</div>'
    else:
        content_html = f"""
            {''.join(sections_html)}
            <section class="grand-total-box">
                <table>
                    <tbody>
                        <tr class="grand-total-row">
                            <td style="width: 68.5%;" class="text-right">TOTAL GENERAL ({total_count} transacción(es)):</td>
                            <td style="width: 8%;" class="text-right">{format_currency(grand_subtotal)}</td>
                            <td style="width: 8%;" class="text-right">{format_currency(grand_tax)}</td>
                            <td style="width: 6.5%;" class="text-right">{format_currency(grand_tip)}</td>
                            <td style="width: 9%;" class="text-right">{format_currency(grand_total)}</td>
                        </tr>
                    </tbody>
                </table>
            </section>
        """

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Personal Finance v1.0 - Reporte de Transacciones por Fecha</title>
    <style>
        @page {{
            size: 11in 8.5in;
            margin: 0.4in;
        }}

        * {{
            box-sizing: border-box;
        }}

        body {{
            margin: 0;
            padding: 20px;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #eef2f7;
            color: #1f2937;
            -webkit-print-color-adjust: exact;
            print-color-adjust: exact;
        }}

        .toolbar {{
            max-width: 10.2in;
            margin: 0 auto 14px auto;
            display: flex;
            justify-content: flex-end;
            gap: 10px;
        }}

        .btn {{
            border: none;
            border-radius: 6px;
            padding: 9px 16px;
            font-size: 13px;
            font-weight: 600;
            cursor: pointer;
            transition: opacity 0.2s ease;
        }}

        .btn:hover {{
            opacity: 0.9;
        }}

        .btn-print {{
            background-color: #1e3a8a;
            color: #ffffff;
        }}

        .btn-pdf {{
            background-color: #b91c1c;
            color: #ffffff;
        }}

        /* Hoja 8.5 x 11 horizontal (Letter Landscape) */
        .page-sheet {{
            width: 10.2in;
            max-width: 100%;
            min-height: 7.7in;
            margin: 0 auto;
            background-color: #ffffff;
            padding: 0.35in 0.4in;
            border-radius: 8px;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.1);
        }}

        .report-header {{
            border-bottom: 2px solid #1e3a8a;
            padding-bottom: 10px;
            margin-bottom: 16px;
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
            gap: 16px;
        }}

        .report-header h1 {{
            margin: 0;
            font-size: 24px;
            color: #1e3a8a;
            letter-spacing: 0.2px;
        }}

        .report-header h2 {{
            margin: 4px 0 0 0;
            font-size: 14px;
            font-weight: 500;
            color: #4b5563;
        }}

        .report-meta {{
            text-align: right;
            font-size: 12px;
            color: #6b7280;
        }}

        .period-block {{
            margin-bottom: 16px;
            break-inside: avoid;
            page-break-inside: avoid;
        }}

        .period-title {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            background-color: #1e3a8a;
            color: #ffffff;
            padding: 6px 10px;
            font-size: 12.5px;
            font-weight: 600;
            border-radius: 4px 4px 0 0;
        }}

        .period-count {{
            font-size: 11px;
            font-weight: 400;
            opacity: 0.9;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
            table-layout: fixed;
            font-size: 11px;
        }}

        thead th {{
            background-color: #e2e8f0;
            color: #0f172a;
            font-weight: 600;
            padding: 6px 5px;
            border: 1px solid #cbd5e1;
            text-align: left;
        }}

        tbody td {{
            padding: 5px 5px;
            border: 1px solid #e2e8f0;
            vertical-align: middle;
            word-wrap: break-word;
            overflow-wrap: break-word;
        }}

        tbody tr:nth-child(even) {{
            background-color: #f8fafc;
        }}

        tfoot .subtotal-row td {{
            background-color: #f1f5f9;
            font-weight: 700;
            padding: 6px 5px;
            border: 1px solid #cbd5e1;
            color: #0f172a;
        }}

        .grand-total-box {{
            margin-top: 12px;
            break-inside: avoid;
            page-break-inside: avoid;
        }}

        .grand-total-row td {{
            background-color: #0f172a;
            color: #ffffff;
            font-weight: 700;
            font-size: 12px;
            padding: 8px 5px;
            border: 1px solid #0f172a;
        }}

        .text-left {{ text-align: left; }}
        .text-center {{ text-align: center; }}
        .text-right {{ text-align: right; }}
        .bold {{ font-weight: 600; }}

        .error-box {{
            padding: 14px;
            background-color: #fee2e2;
            color: #991b1b;
            border: 1px solid #fca5a5;
            border-radius: 6px;
            font-size: 13px;
        }}

        .empty-box {{
            padding: 20px;
            text-align: center;
            color: #6b7280;
            background-color: #f8fafc;
            border: 1px dashed #cbd5e1;
            border-radius: 6px;
            font-size: 13px;
        }}

        .report-footer {{
            margin-top: 16px;
            padding-top: 8px;
            border-top: 1px solid #cbd5e1;
            text-align: center;
            font-size: 10.5px;
            color: #6b7280;
        }}

        @media print {{
            html, body {{
                width: 11in;
                height: 8.5in;
                margin: 0 !important;
                padding: 0 !important;
                background-color: #ffffff !important;
            }}

            .toolbar {{
                display: none !important;
            }}

            .page-sheet {{
                width: 100% !important;
                max-width: 100% !important;
                min-height: auto !important;
                margin: 0 !important;
                padding: 0 !important;
                border-radius: 0 !important;
                box-shadow: none !important;
            }}

            table {{
                font-size: 9.5px;
            }}

            thead th, tbody td, tfoot .subtotal-row td {{
                padding: 4px 4px;
            }}

            .period-block {{
                break-inside: avoid;
                page-break-inside: avoid;
            }}

            thead {{
                display: table-header-group;
            }}

            tr {{
                break-inside: avoid;
                page-break-inside: avoid;
            }}
        }}
    </style>
</head>
<body>
    <div class="toolbar">
        <button class="btn btn-print" onclick="window.print()">Imprimir (8.5 x 11 Horizontal)</button>
        <button class="btn btn-pdf" onclick="exportToPdf()">Exportar a PDF</button>
    </div>

    <div class="page-sheet">
        <header class="report-header">
            <div>
                <h1>Personal Finance v1.0</h1>
                <h2>{html.escape(date_header)}</h2>
            </div>
            <div class="report-meta">
                <div><strong>Reporte de Transacciones por Fecha (Mes/Año)</strong></div>
                <div>Formato: 8 1/2" x 11" Horizontal (Letter Landscape)</div>
            </div>
        </header>

        <main>
            {content_html}
        </main>

        <footer class="report-footer">
            ® Technology Solutions All rights reserved 2026
        </footer>
    </div>

    <script>
        function exportToPdf() {{
            window.print();
        }}
    </script>
</body>
</html>"""


@router.get("/", response_class=HTMLResponse)
def report_transactions_by_date():
    try:
        grouped_data = get_report_data()
        html_content = build_report_html(grouped_data)
    except Exception as exc:
        html_content = build_report_html({}, error_message=f"Error al generar el reporte: {exc}")
    return HTMLResponse(content=html_content)


# 4.- Ejecución
app.include_router(router)
