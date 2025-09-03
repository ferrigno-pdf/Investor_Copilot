import streamlit as st
import pandas as pd

from buscador_semantico import port_search, transform_query
from holding_utils import (
    load_data,
    latest_holdings,
    pick_result,
    get_portfolio_holdings,
    get_asset_class,
    get_sector,
    get_top_positions,
    get_geo_exposure
)
from onepager import get_all_client_info, fill_one_pager, render_onepager, create_json

# ==============================
# 1. Cargar datos
# ==============================
ports, holds = load_data("data/Mock_Portafolios_site.xlsx", "data/Holdings_Mock_site.xlsx")
benchmarks = pd.read_excel("data/Benchmarks_Mock_site.xlsx")

st.set_page_config(page_title="Investor Copilot", layout="wide")
st.title("Investor Copilot")
# ==============================
# Instrucciones de uso
# ==============================
if st.button("Instrucciones de uso"):
    st.markdown("""
    ## Guía rápida de uso

    Bienvenido al **Investor Copilot**.  
    Esta aplicación te permite buscar clientes, visualizar sus holdings y generar un **One-Pager interactivo** con métricas y gráficos.
                
    ### Búsqueda Inteligente
    El buscador utiliza un motor **semántico basado en machine learning**,  
    lo que significa que entiende la intención de tu consulta y no solo busca coincidencias exactas de texto.
    
    Para este proyecto, se utilizaron bases de datos mock, por lo que campos como ID no tienen la misma convención que la de una real.
    
    ## Pasos de uso:
    ### 1. **Buscar cliente o contrato**  
       - Escribe el nombre del cliente o el ID de contrato en la barra de búsqueda.
       - La aplicación mostrará los resultados más relevantes.
    
    ##### Ejemplos de búsqueda:
    Todos estos son ejemplos reales que puedes utilizar
    - `"Carlos López"`
    - `"CT101"` (Esto es el ID del contrato, el campo con más peso en la búsqueda)
    - `"contrato CT105"`
    - `"Perez"`
    - `"diaz r4"` (r4 es riesgo 4)

    ### 2. **Seleccionar cliente**  
       - Usa el selector de índice para elegir cuál de los resultados cargar.

    ### 3. **Explorar holdings**  
       - Haz clic en **Ver Holdings** para ver la composición del portafolio:  
         - Por clase de activo, sector y país.  
         - Top posiciones principales.  

    ### 4. **Generar One-Pager**  
       - Haz clic en **Generar One-Pager** para visualizar un reporte dinámico con:  
         - KPIs principales (rendimiento, volatilidad, Sharpe, etc.).  
         - Gráficos interactivos de performance y asset allocation.  
         - Tabla filtrable de holdings.  
         - Alertas operativas y notas.

    ---
    **Tip:**  
    Puedes hacer clic en segmentos de los gráficos de asignación (donas) para filtrar holdings por clase de activo, sector o país.
    """)

# ==============================
# 2. Input de búsqueda
# ==============================
query = st.text_input("Buscar cliente o contrato", "")

if query:
    res = port_search(transform_query(query), top_k=5)
    if res.empty:
        st.warning("No se encontraron resultados.")
    else:
        st.write("Resultados de búsqueda:")
        st.dataframe(res)

        idx = st.number_input(
            "Elige índice de cliente (fila de la tabla)", 
            min_value=0, 
            max_value=len(res) - 1, 
            step=1
        )

        sel = pick_result(res, i=idx)

        # ==============================
        # 3. Botón: ver holdings
        # ==============================
        if st.button("Ver Holdings"):
            hold_latest = latest_holdings(holds)
            hold_pf = get_portfolio_holdings(hold_latest, sel)

            st.subheader(f"Holdings de {sel['Nombre_Cliente']}")
            st.dataframe(hold_pf)

            col1, col2 = st.columns(2)

            with col1:
                st.subheader("Por Asset Class")
                st.dataframe(get_asset_class(hold_pf))

                st.subheader("Top posiciones")
                st.dataframe(get_top_positions(hold_pf, top=10))

            with col2:
                st.subheader("Por Sector")
                st.dataframe(get_sector(hold_pf))

                st.subheader("Exposición Geográfica")
                st.dataframe(get_geo_exposure(hold_pf))

        # ==============================
        # 4. Botón: generar One-Pager
        # ==============================
    # if st.button("Generar One-Pager"):
    #     port_pf = get_all_client_info(ports, sel)
    #     ctx = fill_one_pager(port_pf, holds, benchmarks)

    #     import json
    #     json_str = json.dumps(ctx, ensure_ascii=False)

    #     # Cargar template
    #     with open("onepager_template.html", encoding="utf-8") as f:
    #         html_template = f.read()

    #     # Inyectar JSON directamente
    #     html_template = html_template.replace(
    #         "let data = {};",
    #         f"let data = {json_str};"
    #     )

    #     # Renderizar en Streamlit
    #     st.components.v1.html(html_template, height=1200, scrolling=True)
    
    if st.button("Generar One-Pager"):
        port_pf = get_all_client_info(ports, sel)
        ctx = fill_one_pager(port_pf, holds, benchmarks)

        data = create_json(ctx)

        import json
        json_str = json.dumps(data, ensure_ascii=False)
        print(json_str)

        # Cargar template
        with open("onepager_template.html", encoding="utf-8") as f:
            html_template = f.read()

         # Inyectar JSON directamente antes de cerrar </body>
            injection = f"<script>let data = {json_str}; init();</script></body>"
            html_with_data = html_template.replace("</body>", injection)

    # Mostrar en Streamlit
            st.components.v1.html(html_with_data, height=1200, scrolling=True)

