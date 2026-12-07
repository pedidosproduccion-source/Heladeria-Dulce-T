import csv
import html
import io
import json
import os
from datetime import date, datetime
import streamlit as st
import streamlit.components.v1 as components

ARCHIVO_INVENTARIO = "inventario.json"
ARCHIVO_VENTAS = "ventas.json"
ARCHIVO_CONTABILIDAD = "contabilidad.json"

NOMBRE_NEGOCIO = "Heladeria Dulce Tentacion"
DIRECCION_NEGOCIO = "Car 52 #1-41"
CELULAR_NEGOCIO = "3186552166"

st.set_page_config(
    page_title=f"{NOMBRE_NEGOCIO} POS",
    page_icon="🍨",
    layout="wide",
    initial_sidebar_state="expanded",
)


def formato_cop(valor):
    """Formatea montos en pesos colombianos (COP) de forma clara."""
    return f"$ {float(valor):,.0f}".replace(",", ".")


st.markdown(
    """
    <style>
        .pos-topbar {
            background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
            padding: 14px 20px;
            border-radius: 12px;
            color: #ffffff;
            margin-bottom: 14px;
            border-bottom: 4px solid #ff5e8e;
        }
        .pos-topbar h1 {
            margin: 0;
            font-size: 1.55rem;
            color: #ffffff;
        }
        .pos-topbar p {
            margin: 4px 0 0 0;
            font-size: 0.9rem;
            color: #e2e8f0;
        }
        .tile-card {
            background: #ffffff;
            border: 1px solid #cbd5e1;
            border-top: 4px solid #ff5e8e;
            border-radius: 10px;
            padding: 10px 12px;
            margin-bottom: 6px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
        }
        .tile-name {
            font-weight: 700;
            font-size: 0.98rem;
            color: #0f172a;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .tile-price {
            font-size: 1.2rem;
            font-weight: 800;
            color: #be185d;
            margin: 2px 0;
        }
        .tile-stock {
            font-size: 0.78rem;
            color: #475569;
        }
        .ticket-panel {
            background: #f8fafc;
            border: 1px solid #cbd5e1;
            border-radius: 12px;
            padding: 14px;
        }
        .total-banner {
            background: #0f172a;
            color: #ffffff;
            padding: 12px 14px;
            border-radius: 10px;
            margin: 10px 0;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .total-banner span.label {
            font-size: 0.95rem;
            color: #cbd5e1;
            font-weight: 600;
        }
        .total-banner span.amount {
            font-size: 1.45rem;
            font-weight: 800;
            color: #4ade80;
        }
        .recibo-preview {
            background: #ffffff;
            color: #111827;
            font-family: "Courier New", Courier, monospace;
            width: 300px;
            max-width: 100%;
            margin: 10px auto;
            padding: 14px 12px;
            border: 1px dashed #64748b;
            border-radius: 6px;
            font-size: 12px;
            line-height: 1.35;
        }
        div.stButton > button {
            border-radius: 8px;
            font-weight: 600;
        }

        @media print {
            [data-testid="stSidebar"],
            [data-testid="stHeader"],
            [data-testid="stToolbar"],
            .pos-topbar,
            .no-print,
            .stButton,
            .stDownloadButton,
            .stTextInput,
            .stNumberInput,
            .stCheckbox,
            .stDateInput,
            [data-testid="stDataFrame"] {
                display: none !important;
            }
            .main .block-container {
                padding: 0 !important;
                margin: 0 !important;
                max-width: 100% !important;
            }
            .recibo-printable {
                width: 76mm !important;
                max-width: 76mm !important;
                margin: 0 !important;
                padding: 2mm !important;
                border: none !important;
                box-shadow: none !important;
                font-family: "Courier New", Courier, monospace !important;
                font-size: 11px !important;
                color: #000000 !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def cargar_datos(archivo, por_defecto):
    if os.path.exists(archivo):
        with open(archivo, "r", encoding="utf-8") as f:
            return json.load(f)
    return por_defecto


def guardar_datos(archivo, datos):
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=4, ensure_ascii=False)


def normalizar_inventario(inventario):
    actualizado = False
    for _, info in inventario.items():
        if "costo_variable" not in info:
            info["costo_variable"] = 0.0
            actualizado = True
        if "categoria" not in info or not info["categoria"]:
            info["categoria"] = "General"
            actualizado = True
    if actualizado:
        guardar_datos(ARCHIVO_INVENTARIO, inventario)
    return inventario


def generar_csv_ventas(ventas_filtradas):
    output = io.StringIO()
    columnas = [
        "Fecha y Hora",
        "ID Ticket",
        "ID Producto",
        "Producto",
        "Cantidad",
        "Precio Unitario",
        "Metodo de Pago",
        "Total",
    ]
    writer = csv.writer(output, delimiter=";")
    writer.writerow(columnas)
    for v in ventas_filtradas:
        writer.writerow([
            v["fecha"],
            v.get("id_ticket", ""),
            v["id_producto"],
            v["producto"],
            v["cantidad"],
            f"{float(v['precio_unitario']):.0f}",
            v.get("metodo_pago", "Efectivo"),
            f"{float(v['total']):.0f}",
        ])
    return ("\ufeff" + output.getvalue()).encode("utf-8")


def renderizar_recibo_termico(recibo, ancho_mm=80):
    ancho_px = 310 if ancho_mm == 80 else 230
    partes_items = []
    for item in recibo["items"]:
        nombre_esc = html.escape(item["producto"])
        cant = int(item["cantidad"])
        p_unit = float(item["precio_unitario"])
        sub = float(item["total"])
        partes_items.append(
            f'<div style="margin-bottom:6px;">'
            f'<div style="font-weight:700;">{nombre_esc}</div>'
            f'<div style="display:flex;justify-content:space-between;">'
            f'<span>{cant} x {formato_cop(p_unit)}</span>'
            f'<strong>{formato_cop(sub)}</strong>'
            f"</div></div>"
        )

    lineas_html = "".join(partes_items)
    negocio_esc = html.escape(NOMBRE_NEGOCIO)
    dir_esc = html.escape(DIRECCION_NEGOCIO)
    cel_esc = html.escape(CELULAR_NEGOCIO)
    metodo_esc = html.escape(recibo.get("metodo_pago", "Efectivo"))
    fecha_esc = html.escape(recibo["fecha"])
    ticket_esc = html.escape(recibo["id_ticket"])

    bloque_efectivo = ""
    if recibo.get("metodo_pago") == "Efectivo" and float(recibo.get("efectivo_recibido", 0.0)) > 0:
        rec = float(recibo["efectivo_recibido"])
        cam = float(recibo.get("cambio", max(0.0, rec - float(recibo["total"]))))
        bloque_efectivo = (
            f'<div style="display:flex;justify-content:space-between;">'
            f"<span>Recibido:</span><span>{formato_cop(rec)}</span></div>"
            f'<div style="display:flex;justify-content:space-between;">'
            f"<span>Cambio:</span><span>{formato_cop(cam)}</span></div>"
        )

    html_recibo = (
        f'<div class="recibo-preview recibo-printable" style="width:{ancho_px}px;">'
        f'<div style="text-align:center;border-bottom:1px dashed #333;padding-bottom:8px;margin-bottom:8px;">'
        f'<div style="font-size:14px;font-weight:800;">{negocio_esc}</div>'
        f'<div style="font-size:11px;">Direccion: {dir_esc}</div>'
        f'<div style="font-size:11px;">Celular: {cel_esc}</div>'
        f'<div style="margin-top:4px;font-size:10px;">Ticket: {ticket_esc}</div>'
        f'<div style="font-size:10px;">{fecha_esc}</div>'
        f"</div>"
        f"{lineas_html}"
        f'<div style="border-top:1px dashed #333;padding-top:8px;margin-top:6px;">'
        f'<div style="display:flex;justify-content:space-between;font-size:14px;font-weight:800;">'
        f"<span>TOTAL:</span><span>{formato_cop(recibo['total'])}</span></div>"
        f'<div style="display:flex;justify-content:space-between;margin-top:4px;">'
        f"<span>Pago:</span><span>{metodo_esc}</span></div>"
        f"{bloque_efectivo}"
        f"</div>"
        f'<div style="text-align:center;border-top:1px dashed #333;margin-top:10px;padding-top:8px;font-size:11px;">'
        f"¡Gracias por tu compra!<br>{negocio_esc} 🍨"
        f"</div></div>"
    )
    st.markdown(html_recibo, unsafe_allow_html=True)


def boton_imprimir_termica(clave_unica="print_btn"):
    components.html(
        f"""
        <div style="text-align: center; margin-top: 6px;">
            <button
                id="{clave_unica}"
                onclick="window.print();"
                style="
                    background-color: #0f172a;
                    color: #ffffff;
                    border: none;
                    border-radius: 8px;
                    padding: 10px 18px;
                    font-size: 14px;
                    font-weight: 700;
                    cursor: pointer;
                    width: 100%;
                "
            >
                🖨️ Imprimir Recibo Térmico
            </button>
        </div>
        """,
        height=52,
    )


inventario = normalizar_inventario(cargar_datos(ARCHIVO_INVENTARIO, {}))
ventas = cargar_datos(ARCHIVO_VENTAS, [])
contabilidad = cargar_datos(
    ARCHIVO_CONTABILIDAD,
    {
        "costos_fijos": [],
        "costos_variables_adicionales": [],
    },
)

if "carrito" not in st.session_state:
    st.session_state.carrito = {}
if "categoria_activa" not in st.session_state:
    st.session_state.categoria_activa = "Todos"
if "metodo_pago" not in st.session_state:
    st.session_state.metodo_pago = "Efectivo"
if "efectivo_entregado" not in st.session_state:
    st.session_state.efectivo_entregado = 0.0
if "vista_activa" not in st.session_state:
    st.session_state.vista_activa = "🧾 Caja POS"
if "ultimo_recibo" not in st.session_state:
    st.session_state.ultimo_recibo = None
if "ancho_papel" not in st.session_state:
    st.session_state.ancho_papel = 80

total_hoy = sum(
    v["total"] for v in ventas if v["fecha"].startswith(date.today().strftime("%Y-%m-%d"))
)
transacciones_hoy = sum(
    1 for v in ventas if v["fecha"].startswith(date.today().strftime("%Y-%m-%d"))
)

st.markdown(
    f"""
    <div class="pos-topbar">
        <h1>🍨 {NOMBRE_NEGOCIO.upper()} · </h1>
        <p>Ventas hoy: <strong>{formato_cop(total_hoy)}</strong> &nbsp;|&nbsp; Registros hoy: <strong>{transacciones_hoy}</strong> &nbsp;|&nbsp; Productos: <strong>{len(inventario)}</strong></p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.sidebar.markdown("### 🎛️ Estación de Trabajo")
modulos = [
    "🧾 Caja POS",
    "📦 Inventario",
    "📜 Ventas y CSV",
    "📊 Contabilidad",
]
for mod in modulos:
    es_actual = st.session_state.vista_activa == mod
    if st.sidebar.button(
        mod,
        key=f"nav_{mod}",
        use_container_width=True,
        type="primary" if es_actual else "secondary",
    ):
        st.session_state.vista_activa = mod
        st.rerun()

st.sidebar.markdown("---")
st.sidebar.markdown("### 🖨️ Impresora Térmica")
a1, a2 = st.sidebar.columns(2)
if a1.button(
    "80 mm",
    key="papel_80",
    use_container_width=True,
    type="primary" if st.session_state.ancho_papel == 80 else "secondary",
):
    st.session_state.ancho_papel = 80
    st.rerun()
if a2.button(
    "58 mm",
    key="papel_58",
    use_container_width=True,
    type="primary" if st.session_state.ancho_papel == 58 else "secondary",
):
    st.session_state.ancho_papel = 58
    st.rerun()

vista = st.session_state.vista_activa

# ---------------------------------------------------------
# 1. CAJA POS
# ---------------------------------------------------------
if vista == "🧾 Caja POS":
    if not inventario:
        st.warning("No hay productos en el catálogo. Pulsa **📦 Inventario** para agregar productos.")
    else:
        col_izq, col_der = st.columns([2.15, 1.2], gap="large")

        with col_izq:
            categorias = ["Todos"] + sorted(
                {info.get("categoria", "General") for info in inventario.values()}
            )
            st.markdown("**Categorías**")
            cat_cols = st.columns(min(len(categorias), 6))
            for idx, cat in enumerate(categorias):
                with cat_cols[idx % len(cat_cols)]:
                    activo = st.session_state.categoria_activa == cat
                    if st.button(
                        cat,
                        key=f"cat_{cat}",
                        use_container_width=True,
                        type="primary" if activo else "secondary",
                    ):
                        st.session_state.categoria_activa = cat
                        st.rerun()

            busqueda = st.text_input(
                "🔍 Buscar producto o código",
                placeholder="Escribe para filtrar rápido...",
            ).strip().lower()

            productos_visibles = [
                (p_id, info)
                for p_id, info in inventario.items()
                if (
                    st.session_state.categoria_activa == "Todos"
                    or info.get("categoria", "General") == st.session_state.categoria_activa
                )
                and (
                    not busqueda
                    or busqueda in p_id.lower()
                    or busqueda in info["nombre"].lower()
                )
            ]

            if not productos_visibles:
                st.info("No hay productos en esta categoría o búsqueda.")
            else:
                cols_por_fila = 3
                for i in range(0, len(productos_visibles), cols_por_fila):
                    fila = st.columns(cols_por_fila)
                    for j, (p_id, info) in enumerate(productos_visibles[i : i + cols_por_fila]):
                        en_carrito = st.session_state.carrito.get(p_id, 0)
                        stock_real = int(info["stock"])
                        stock_disp = stock_real - en_carrito

                        with fila[j]:
                            st.markdown(
                                f"""
                                <div class="tile-card">
                                    <div class="tile-name" title="{info['nombre']}">{info['nombre']}</div>
                                    <div class="tile-price">{formato_cop(info['precio'])}</div>
                                    <div class="tile-stock">{info.get('categoria', 'General')} · Disp: <strong>{max(stock_disp, 0)}</strong></div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
                            b_mas, b_menos = st.columns([2, 1])
                            if b_mas.button(
                                f"+ Agregar ({en_carrito})" if en_carrito > 0 else "+ Agregar",
                                key=f"pos_add_{p_id}",
                                use_container_width=True,
                                type="primary" if en_carrito > 0 else "secondary",
                                disabled=(stock_disp <= 0),
                            ):
                                st.session_state.carrito[p_id] = en_carrito + 1
                                st.rerun()

                            if b_menos.button(
                                "−",
                                key=f"pos_rem_{p_id}",
                                use_container_width=True,
                                disabled=(en_carrito <= 0),
                            ):
                                if en_carrito <= 1:
                                    st.session_state.carrito.pop(p_id, None)
                                else:
                                    st.session_state.carrito[p_id] = en_carrito - 1
                                st.rerun()

        with col_der:
            st.markdown('<div class="ticket-panel">', unsafe_allow_html=True)
            st.markdown("### 🧾 Cuenta / Ticket")

            carrito_valido = {
                p_id: cant
                for p_id, cant in st.session_state.carrito.items()
                if p_id in inventario and cant > 0
            }
            st.session_state.carrito = carrito_valido

            if not carrito_valido:
                st.info("Toca **+ Agregar** en cualquier producto para iniciar la cuenta.")
            else:
                total_cuenta = 0.0
                for p_id, cant in carrito_valido.items():
                    prod = inventario[p_id]
                    subtotal_item = float(prod["precio"]) * cant
                    total_cuenta += subtotal_item

                    r_info, r_btn = st.columns([2.2, 1.4])
                    with r_info:
                        st.markdown(f"**{prod['nombre']}**")
                        st.caption(f"{cant} × {formato_cop(prod['precio'])} = **{formato_cop(subtotal_item)}**")
                    with r_btn:
                        c1, c2, c3 = st.columns(3)
                        if c1.button("−", key=f"t_menos_{p_id}", use_container_width=True):
                            if cant <= 1:
                                st.session_state.carrito.pop(p_id, None)
                            else:
                                st.session_state.carrito[p_id] = cant - 1
                            st.rerun()
                        if c2.button(
                            "+",
                            key=f"t_mas_{p_id}",
                            use_container_width=True,
                            disabled=(cant >= int(prod["stock"])),
                        ):
                            st.session_state.carrito[p_id] = cant + 1
                            st.rerun()
                        if c3.button("✕", key=f"t_del_{p_id}", use_container_width=True):
                            st.session_state.carrito.pop(p_id, None)
                            st.rerun()

                st.markdown(
                    f"""
                    <div class="total-banner">
                        <span class="label">TOTAL A COBRAR</span>
                        <span class="amount">{formato_cop(total_cuenta)}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.markdown("**Método de pago**")
                metodos = ["Efectivo", "Tarjeta", "Transferencia"]
                m_cols = st.columns(3)
                for idx, met in enumerate(metodos):
                    with m_cols[idx]:
                        if st.button(
                            met,
                            key=f"pay_{met}",
                            use_container_width=True,
                            type="primary" if st.session_state.metodo_pago == met else "secondary",
                        ):
                            st.session_state.metodo_pago = met
                            st.rerun()

                recibido = float(st.session_state.efectivo_entregado)
                cambio = max(0.0, recibido - total_cuenta)

                if st.session_state.metodo_pago == "Efectivo":
                    st.markdown("**Pago en efectivo (COP)**")
                    c_exacto, c_input = st.columns([1, 2])
                    if c_exacto.button("Exacto", key="cash_exact", use_container_width=True):
                        st.session_state.efectivo_entregado = float(round(total_cuenta, 0))
                        st.rerun()

                    nuevo_recibido = c_input.number_input(
                        "Efectivo recibido",
                        min_value=0.0,
                        value=float(st.session_state.efectivo_entregado),
                        step=1000.0,
                        format="%.0f",
                        label_visibility="collapsed",
                    )
                    if nuevo_recibido != st.session_state.efectivo_entregado:
                        st.session_state.efectivo_entregado = float(nuevo_recibido)
                        recibido = float(nuevo_recibido)
                        cambio = max(0.0, recibido - total_cuenta)

                    if recibido > 0:
                        if recibido >= total_cuenta:
                            st.success(
                                f"Recibido: {formato_cop(recibido)} · Cambio: {formato_cop(cambio)}"
                            )
                        else:
                            st.warning(
                                f"Recibido: {formato_cop(recibido)} · Faltan: {formato_cop(total_cuenta - recibido)}"
                            )

                st.markdown("")
                btn_cobrar, btn_cancelar = st.columns([2.2, 1])
                if btn_cobrar.button("💵 COBRAR", key="btn_cobrar_pos", type="primary", use_container_width=True):
                    sin_stock = [
                        inventario[p_id]["nombre"]
                        for p_id, cant in carrito_valido.items()
                        if cant > int(inventario[p_id]["stock"])
                    ]
                    if sin_stock:
                        st.error(f"Stock insuficiente en: {', '.join(sin_stock)}")
                    else:
                        ahora_dt = datetime.now()
                        ahora_str = ahora_dt.strftime("%Y-%m-%d %H:%M:%S")
                        id_ticket = f"T-{ahora_dt.strftime('%H%M%S')}"
                        items_recibo = []

                        for p_id, cant in carrito_valido.items():
                            prod = inventario[p_id]
                            prod["stock"] = int(prod["stock"]) - cant
                            total_item = float(prod["precio"]) * cant
                            items_recibo.append({
                                "id_producto": p_id,
                                "producto": prod["nombre"],
                                "cantidad": cant,
                                "precio_unitario": float(prod["precio"]),
                                "total": float(total_item),
                            })
                            ventas.append({
                                "fecha": ahora_str,
                                "id_ticket": id_ticket,
                                "id_producto": p_id,
                                "producto": prod["nombre"],
                                "cantidad": cant,
                                "precio_unitario": float(prod["precio"]),
                                "costo_variable_unitario": float(prod.get("costo_variable", 0.0)),
                                "metodo_pago": st.session_state.metodo_pago,
                                "total": float(total_item),
                            })

                        guardar_datos(ARCHIVO_INVENTARIO, inventario)
                        guardar_datos(ARCHIVO_VENTAS, ventas)

                        rec_final = recibido if st.session_state.metodo_pago == "Efectivo" else total_cuenta
                        cam_final = max(0.0, rec_final - total_cuenta) if st.session_state.metodo_pago == "Efectivo" else 0.0

                        st.session_state.ultimo_recibo = {
                            "id_ticket": id_ticket,
                            "fecha": ahora_str,
                            "items": items_recibo,
                            "total": float(total_cuenta),
                            "metodo_pago": st.session_state.metodo_pago,
                            "efectivo_recibido": float(rec_final),
                            "cambio": float(cam_final),
                        }
                        st.session_state.carrito = {}
                        st.session_state.efectivo_entregado = 0.0
                        st.rerun()

                if btn_cancelar.button("🗑️ Vaciar", key="btn_vaciar_pos", use_container_width=True):
                    st.session_state.carrito = {}
                    st.session_state.efectivo_entregado = 0.0
                    st.rerun()

            if st.session_state.ultimo_recibo:
                st.divider()
                st.markdown("**🧾 Último Recibo Generado**")
                renderizar_recibo_termico(
                    st.session_state.ultimo_recibo,
                    ancho_mm=st.session_state.ancho_papel,
                )
                boton_imprimir_termica("print_ultimo_recibo")
                if st.button("Ocultar recibo", key="hide_last_receipt", use_container_width=True):
                    st.session_state.ultimo_recibo = None
                    st.rerun()

            st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------------------------------------
# # 2. INVENTARIO
# ---------------------------------------------------------
elif vista == "📦 Inventario":
    st.header("Inventario y Costos Unitarios (COP)")

    st.subheader("Agregar o Editar Producto")
    opciones_edicion = ["-- Nuevo producto --"] + [
        f"{p_id} - {info['nombre']}" for p_id, info in inventario.items()
    ]
    seleccion_edicion = st.selectbox("Selecciona un producto para editar", opciones_edicion)

    id_defecto = ""
    nombre_defecto = ""
    cat_defecto = "Helados"
    precio_defecto = 0.0
    cv_defecto = 0.0
    stock_defecto = 0

    if seleccion_edicion != "-- Nuevo producto --":
        p_sel = seleccion_edicion.split(" - ", 1)[0]
        info_sel = inventario[p_sel]
        id_defecto = p_sel
        nombre_defecto = info_sel["nombre"]
        cat_defecto = info_sel.get("categoria", "Helados")
        precio_defecto = float(info_sel["precio"])
        cv_defecto = float(info_sel.get("costo_variable", 0.0))
        stock_defecto = int(info_sel["stock"])

    categorias_pos = ["Helados", "Conos y Copas", "Bebidas", "Toppings", "General"]
    idx_cat = categorias_pos.index(cat_defecto) if cat_defecto in categorias_pos else 0

    with st.form("form_producto", clear_on_submit=False):
        c1, c2, c3 = st.columns([1, 2, 1.2])
        p_id = c1.text_input("Código / ID (ej. H01)", value=id_defecto).strip().upper()
        nombre = c2.text_input("Nombre del producto", value=nombre_defecto).strip()
        categoria = c3.selectbox("Categoría POS", categorias_pos, index=idx_cat)

        n1, n2, n3 = st.columns(3)
        precio = n1.number_input(
            "Precio de venta (COP)",
            min_value=0.0,
            value=precio_defecto,
            step=500.0,
            format="%.0f",
        )
        costo_var = n2.number_input(
            "Costo variable unitario (COP)",
            min_value=0.0,
            value=cv_defecto,
            step=500.0,
            format="%.0f",
        )
        stock = n3.number_input("Stock disponible", min_value=0, value=stock_defecto, step=1)

        if st.form_submit_button("💾 Guardar Cambios", type="primary"):
            if not p_id or not nombre:
                st.error("Ingresa ID y nombre del producto.")
            else:
                if (
                    seleccion_edicion != "-- Nuevo producto --"
                    and p_id != id_defecto
                    and id_defecto in inventario
                ):
                    inventario.pop(id_defecto)
                inventario[p_id] = {
                    "nombre": nombre,
                    "categoria": categoria,
                    "precio": float(precio),
                    "costo_variable": float(costo_var),
                    "stock": int(stock),
                }
                guardar_datos(ARCHIVO_INVENTARIO, inventario)
                st.success(f"Producto '{nombre}' ({p_id}) actualizado.")
                st.rerun()

    st.subheader("Catálogo Actual (Edición directa en tabla)")

    filas_editor = []
    for p_id, info in inventario.items():
        precio_num = float(info.get("precio", 0.0))
        cv_num = float(info.get("costo_variable", 0.0))
        filas_editor.append(
            {
                "ID": p_id,
                "Categoría": info.get("categoria", "General"),
                "Producto": info.get("nombre", ""),
                "Precio": precio_num,
                "Costo Var.": cv_num,
                "Margen": precio_num - cv_num,
                "Stock": int(info.get("stock", 0)),
            }
        )

    df_editado = st.data_editor(
        filas_editor,
        key="editor_catalogo_inventario",
        use_container_width=True,
        hide_index=True,
        disabled=["ID", "Margen"],
        column_config={
            "ID": st.column_config.TextColumn("ID"),
            "Categoría": st.column_config.SelectboxColumn(
                "Categoría",
                options=["Helados", "Conos y Copas", "Copas", "Bebidas", "Toppings", "General"],
            ),
            "Producto": st.column_config.TextColumn("Producto"),
            "Precio": st.column_config.NumberColumn("Precio (COP)", min_value=0.0, step=500.0, format="%.0f"),
            "Costo Var.": st.column_config.NumberColumn("Costo Var. (COP)", min_value=0.0, step=500.0, format="%.0f"),
            "Margen": st.column_config.NumberColumn("Margen (COP)", format="%.0f"),
            "Stock": st.column_config.NumberColumn("Stock", min_value=0, step=1, format="%d"),
        },
    )

    if st.button("💾 Guardar cambios de la tabla", key="btn_guardar_tabla_inv", type="primary"):
        nuevo_inventario = {}
        for fila in df_editado:
            p_id = str(fila.get("ID", "")).strip().upper()
            nombre = str(fila.get("Producto", "")).strip()
            if not p_id or not nombre:
                continue
            precio_val = float(fila.get("Precio", 0.0))
            cv_val = float(fila.get("Costo Var.", 0.0))
            stock_val = int(fila.get("Stock", 0))
            cat_val = str(fila.get("Categoría", "General")).strip()
            nuevo_inventario[p_id] = {
                "nombre": nombre,
                "categoria": cat_val,
                "precio": precio_val,
                "costo_variable": cv_val,
                "stock": stock_val,
            }

        inventario.clear()
        inventario.update(nuevo_inventario)
        guardar_datos(ARCHIVO_INVENTARIO, inventario)
        st.success("Cambios de la tabla guardados en el inventario.")
        st.rerun()

    
    st.subheader("Catálogo Actual")
    if not inventario:
        st.info("Sin productos registrados.")
    else:
        filas = []
        for p_id, info in inventario.items():
            cv = float(info.get("costo_variable", 0.0))
            filas.append({
                "ID": p_id,
                "Categoría": info.get("categoria", "General"),
                "Producto": info["nombre"],
                "Precio": formato_cop(info["precio"]),
                "Costo Var.": formato_cop(cv),
                "Margen": formato_cop(float(info["precio"]) - cv),
                "Stock": int(info["stock"]),
            })
        st.dataframe(filas, use_container_width=True, hide_index=True)

# ---------------------------------------------------------
# 3. VENTAS Y CSV
# ---------------------------------------------------------
elif vista == "📜 Ventas y CSV":
    st.header("Historial de Ventas y Exportación")

    if not ventas:
        st.info("Aún no hay ventas registradas.")
    else:
        f1, f2 = st.columns(2)
        filtrar_fecha = f1.checkbox("Filtrar por fecha")
        fecha_elegida = f2.date_input("Fecha", value=date.today())

        if filtrar_fecha:
            prefijo = fecha_elegida.strftime("%Y-%m-%d")
            ventas_filtradas = [v for v in ventas if str(v.get("fecha", "")).startswith(prefijo)]
            sufijo = prefijo
        else:
            ventas_filtradas = ventas
            sufijo = "todas"

        if not ventas_filtradas:
            st.warning("No hay ventas para la fecha seleccionada.")
        else:
            ventas_activas = [v for v in ventas_filtradas if v.get("estado", "Activa") != "Anulada"]
            total_rec = sum(float(v.get("total", 0.0)) for v in ventas_activas)
            unid_tot = sum(int(v.get("cantidad", 0)) for v in ventas_activas)

            m1, m2, m3 = st.columns(3)
            m1.metric("Total Recaudado", formato_cop(total_rec))
            m2.metric("Unidades Vendidas", unid_tot)
            m3.metric("Registros Activos", len(ventas_activas))

            st.dataframe(ventas_filtradas, use_container_width=True, hide_index=True)

            csv_bytes = generar_csv_ventas(ventas_filtradas)
            nombre_csv = f"reporte_ventas_{sufijo}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            st.download_button(
                label="📥 Descargar CSV para Excel",
                data=csv_bytes,
                file_name=nombre_csv,
                mime="text/csv",
                type="primary",
            )

            tickets_disponibles = sorted(
                {v.get("id_ticket") for v in ventas_filtradas if v.get("id_ticket")},
                reverse=True,
            )
            if tickets_disponibles:
                st.divider()
                st.subheader("🖨️ Reimprimir Recibo de Ticket")
                ticket_sel = st.selectbox("Selecciona un número de ticket", tickets_disponibles)
                items_t = [v for v in ventas_filtradas if v.get("id_ticket") == ticket_sel]
                if items_t:
                    recibo_hist = {
                        "id_ticket": ticket_sel,
                        "fecha": items_t[0]["fecha"],
                        "items": items_t,
                        "total": sum(float(x["total"]) for x in items_t if x.get("estado", "Activa") != "Anulada"),
                        "metodo_pago": items_t[0].get("metodo_pago", "Efectivo"),
                        "efectivo_recibido": 0.0,
                        "cambio": 0.0,
                    }
                    renderizar_recibo_termico(recibo_hist, ancho_mm=st.session_state.ancho_papel)
                    boton_imprimir_termica("print_ticket_hist")

        st.divider()
        st.subheader("Anular Venta o Registrar Devolución")

        opciones_ventas = []
        for idx, v in enumerate(ventas):
            estado = v.get("estado", "Activa")
            ticket_v = v.get("id_ticket", f"Reg-{idx + 1}")
            prod_v = v.get("producto") or v.get("nombre") or ""
            cant_v = int(v.get("cantidad", 0))
            fecha_v = v.get("fecha", "")
            total_v = float(v.get("total", 0.0))
            detalle_prod = f" | {prod_v} x{cant_v}" if prod_v else ""
            opciones_ventas.append(
                (
                    idx,
                    f"Ticket {ticket_v}{detalle_prod} | {fecha_v} | {formato_cop(total_v)} | {estado}",
                )
            )

        etiquetas = [op[1] for op in opciones_ventas]
        seleccion_v = st.selectbox("Selecciona la venta o registro", etiquetas, key="sel_venta_anular")
        idx_sel = opciones_ventas[etiquetas.index(seleccion_v)][0]
        venta_sel = ventas[idx_sel]

        anular_ticket_completo = st.checkbox(
            "Anular todo el ticket (si la venta tuvo varios productos)",
            value=True,
            key="chk_anular_ticket",
        )
        devolver_stock = st.checkbox(
            "Devolver unidades al inventario",
            value=True,
            key="chk_devolver_stock",
        )
        motivo = st.text_input(
            "Motivo (ej. Error de digitación, cliente no lo quiso, devolución)",
            key="motivo_anulacion",
        ).strip()

        if st.button("❌ Anular Venta / Devolver", type="primary", key="btn_anular_venta"):
            ticket_objetivo = venta_sel.get("id_ticket")
            if anular_ticket_completo and ticket_objetivo:
                objetivos = [v for v in ventas if v.get("id_ticket") == ticket_objetivo]
            else:
                objetivos = [venta_sel]

            pendientes = [v for v in objetivos if v.get("estado", "Activa") != "Anulada"]
            if not pendientes:
                st.warning("La venta o ticket seleccionado ya figura como Anulada.")
            else:
                if devolver_stock:
                    for item in pendientes:
                        p_id = item.get("id") or item.get("id_producto")
                        cant = int(item.get("cantidad", 0))
                        if p_id in inventario:
                            inventario[p_id]["stock"] = int(inventario[p_id].get("stock", 0)) + cant
                    guardar_datos(ARCHIVO_INVENTARIO, inventario)

                motivo_final = motivo if motivo else "Anulación / Devolución"
                for item in pendientes:
                    item["estado"] = "Anulada"
                    item["motivo_anulacion"] = motivo_final

                guardar_datos(ARCHIVO_VENTAS, ventas)
                st.success("Venta anulada y stock actualizado.")
                st.rerun()
                    
    

# ---------------------------------------------------------
# 4. CONTABILIDAD Y PUNTO DE EQUILIBRIO
# ---------------------------------------------------------
elif vista == "📊 Contabilidad":
    st.header("Contabilidad: Costos Fijos, Variables y Punto de Equilibrio (COP)")

    col_cf, col_cv = st.columns(2)

    with col_cf:
        st.subheader("🏢 Costos Fijos")
        with st.form("form_cf", clear_on_submit=True):
            concepto_cf = st.text_input("Concepto de costo fijo (ej. Arriendo, Sueldos)")
            monto_cf = st.number_input("Monto (COP)", min_value=0.0, step=50000.0, format="%.0f")
            if st.form_submit_button("➕ Agregar Costo Fijo"):
                if concepto_cf.strip() and monto_cf > 0:
                    contabilidad["costos_fijos"].append({
                        "concepto": concepto_cf.strip(),
                        "monto": float(monto_cf),
                    })
                    guardar_datos(ARCHIVO_CONTABILIDAD, contabilidad)
                    st.rerun()
                else:
                    st.error("Ingresa un concepto y monto mayor a 0.")

        if contabilidad["costos_fijos"]:
            st.dataframe(contabilidad["costos_fijos"], use_container_width=True, hide_index=True)
            if st.button("🗑️ Limpiar Costos Fijos"):
                contabilidad["costos_fijos"] = []
                guardar_datos(ARCHIVO_CONTABILIDAD, contabilidad)
                st.rerun()

    with col_cv:
        st.subheader("🍨 Costos Variables Adicionales (por unidad)")
        with st.form("form_cv", clear_on_submit=True):
            concepto_cv = st.text_input("Concepto variable (ej. Vaso, Servilleta)")
            monto_cv = st.number_input("Costo por unidad (COP)", min_value=0.0, step=100.0, format="%.0f")
            if st.form_submit_button("➕ Agregar Costo Variable"):
                if concepto_cv.strip() and monto_cv > 0:
                    contabilidad["costos_variables_adicionales"].append({
                        "concepto": concepto_cv.strip(),
                        "monto": float(monto_cv),
                    })
                    guardar_datos(ARCHIVO_CONTABILIDAD, contabilidad)
                    st.rerun()
                else:
                    st.error("Ingresa un concepto y costo mayor a 0.")

        if contabilidad["costos_variables_adicionales"]:
            st.dataframe(
                contabilidad["costos_variables_adicionales"],
                use_container_width=True,
                hide_index=True,
            )
            if st.button("🗑️ Limpiar Costos Variables Adicionales"):
                contabilidad["costos_variables_adicionales"] = []
                guardar_datos(ARCHIVO_CONTABILIDAD, contabilidad)
                st.rerun()

    st.divider()
    st.subheader("⚖️ Punto de Equilibrio")

    total_cf = sum(x["monto"] for x in contabilidad["costos_fijos"])
    cv_extra = sum(x["monto"] for x in contabilidad["costos_variables_adicionales"])

    base_calc = st.radio(
        "Base de cálculo",
        ["Catálogo actual", "Ventas reales", "Simulación manual"],
        horizontal=True,
    )

    precio_prom = 0.0
    cv_prom = 0.0

    if base_calc == "Catálogo actual":
        if inventario:
            precios = [float(p["precio"]) for p in inventario.values()]
            cvs = [float(p.get("costo_variable", 0.0)) + cv_extra for p in inventario.values()]
            precio_prom = sum(precios) / len(precios)
            cv_prom = sum(cvs) / len(cvs)
        else:
            st.info("Agrega productos en Inventario para calcular con el catálogo.")
    elif base_calc == "Ventas reales":
        if ventas:
            ing_tot = sum(float(v["total"]) for v in ventas)
            unid_tot = sum(int(v["cantidad"]) for v in ventas)
            cv_tot = sum(
                int(v["cantidad"]) * (float(v.get("costo_variable_unitario", 0.0)) + cv_extra)
                for v in ventas
            )
            precio_prom = ing_tot / unid_tot if unid_tot else 0.0
            cv_prom = cv_tot / unid_tot if unid_tot else 0.0
        else:
            st.info("Registra ventas para calcular sobre ventas reales.")
    else:
        s1, s2 = st.columns(2)
        precio_prom = s1.number_input("Precio promedio (COP)", min_value=0.0, value=5000.0, step=500.0, format="%.0f")
        cv_prom = s2.number_input(
            "Costo variable unitario (COP)",
            min_value=0.0,
            value=2000.0 + cv_extra,
            step=500.0,
            format="%.0f",
        )

    margen = precio_prom - cv_prom
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Costos Fijos", formato_cop(total_cf))
    m2.metric("Precio Promedio", formato_cop(precio_prom))
    m3.metric("Costo Var. Unit. Prom.", formato_cop(cv_prom))
    m4.metric("Margen Unitario", formato_cop(margen))

    if margen <= 0:
        st.error("El margen unitario es menor o igual a $ 0. Ajusta precios o costos variables.")
    else:
        pe_unid = total_cf / margen
        pe_pesos = pe_unid * precio_prom
        r1, r2 = st.columns(2)
        r1.success(f"🎯 Punto de Equilibrio: {pe_unid:,.1f} unidades")
        r2.success(f"💵 Ingresos de Equilibrio: {formato_cop(pe_pesos)}")