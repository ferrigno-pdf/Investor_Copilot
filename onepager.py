import io, base64
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from datetime import date
from jinja2 import Environment, FileSystemLoader
import json
from holding_utils import (
    get_asset_class,
    get_sector,
    get_geo_exposure
)


def get_all_client_info(port_pf, sel):
    """Obtiene datos del cliente para analizar KPIs y comparar con benchmark"""
    df = port_pf
    contract_id = sel.get("Contrato_ID")
    # checa si puedes quitar los que no usas en el grafico de barras
    other_info = [
        "Benchmark", "PE_Ratio_Promedio", "Rendimiento_YTD", "Rendimiento_1Y", "Volatilidad",
        "Sharpe_Ratio", "Max_Drawdown", "Cash_Actual", "Cash_Min", "Cash_Max"
    ]

    if contract_id is not None and pd.notna(contract_id):
        df = df[df["Contrato_ID"] == contract_id]

    else:
        return df.iloc[0:0].copy() # base de datos vacía

    return df

def get_header_data(port_pf):
    """
    Obtiene todos los datos para el encabezado del one-pager. Regresa un diccionario
    """
    data = [
        "Portfolio_ID", "Cliente_ID", "Nombre_Cliente", "Custodio", "Estrategia", 
        "Riesgo", "Benchmark", "AUM_MXN"
    ]
    return port_pf[data].to_dict('records')[0]

def get_alerts(port_pf, bench_pf):
    """
    Funcion para obtener las alertas del portafolio de un cliente.
    """
    today = date.today()
    today_t = pd.to_datetime(today)
    days = port_pf["Proxima_Revision"] - today_t
    next_revision = days.iloc[0].days
    revision_alert = True if next_revision < 1 else False
    
    cash_actual, cash_min, cash_max = port_pf["Cash_Actual"].iloc[0], port_pf["Cash_Min"].iloc[0], port_pf["Cash_Max"].iloc[0]
    cash_out_of_range = cash_actual < cash_min or cash_actual > cash_max
    # drift no se puede implementar
    drawdown_port, drawdown_bench = port_pf["Max_Drawdown"].iloc[0], bench_pf["Max_Drawdown"].iloc[0]
    drawdown_alert = drawdown_port <= drawdown_bench

    return {
        "Next_Revision": next_revision, "Revision_Alert": bool(revision_alert), 
        "Cash_Alert": bool(cash_out_of_range), "Drawdown_Alert": bool(drawdown_alert)
    }

def fig_to_base64(fig) -> str:
    """
    Convierte graficos a figuras (string) para utilizar en HTML
    Ya no se usa por la conversión del one-pager a javascript
    """
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=200)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("ascii")

def plot_pie_charts(hold_pf, metric):
    """
    Grafica los pie charts de cada metrica relevante del cliente
    Ya no se usa por la conversión del one-pager a javascript
    """
    dic = {"Asset_Class": get_asset_class, "Pais": get_geo_exposure, "Sector": get_sector}
    if metric in dic.keys():
        fig = plt.figure(figsize=(3.2, 3.2))
        df1 = dic[metric](hold_pf)
        plt.pie(df1["Weight_Pct"], labels=df1[metric], autopct="%1.1f%%")
        return fig_to_base64(fig)
    else:
        return None

def bar_plot_helper(labels: list, metric_c: list, metric_b: list, bench_name: str, 
                    ylabel_a: str, title_a: str, fig_a: tuple=(6,3), width: int=0.35, legend=False):
    
    """
    Funcion helper que grafica barras
    Ya no se usa por la conversión del one-pager a javascript
    """
    x, fig = range(len(labels)), plt.figure(figsize=fig_a)
    
    plt.bar([i - width/2 for i in x], metric_c, width, label="Portafolio Cliente")
    plt.bar([i + width/2 for i in x], metric_b, width, label=f"{bench_name} (Benchmark)")
    plt.xticks(list(x), labels)
    plt.ylabel(ylabel_a)
    plt.title(title_a)
    if legend:
        plt.legend()
    return fig_to_base64(fig)

def plot_client_returns(client_kpis, bench_pf):
    """
    Grafica los retornos del portafolio del cliente vs su benchmark
    Ya no se usa por la conversión del one-pager a javascript
    """
    labels = ["YTD", "1Y"]
    port_return = [client_kpis["Rendimiento_YTD"].iloc[0], client_kpis["Rendimiento_1Y"].iloc[0]]

    benchmark_cliente = client_kpis["Benchmark"].iloc[0]
    
    bench_return = [bench_pf["Rendimiento_YTD"].iloc[0], bench_pf["Rendimiento_1Y"].iloc[0]]

    fig = bar_plot_helper(
        labels, port_return, bench_return, benchmark_cliente, "%", 
        "", legend=True
    )
    
    return fig

def plot_client_risk(client_kpis, bench_pf):
    """
    Grafica volatilidad (beta) y Sharpe Ratio del portafolio vs benchmark
    Ya no se usa por la conversión del one-pager a javascript
    """
    labels = ["Sharpe Ratio", "Volatilidad"]
    port_risk = [client_kpis["Sharpe_Ratio"].iloc[0], client_kpis["Volatilidad"].iloc[0]]

    benchmark_cliente = client_kpis["Benchmark"].iloc[0]
    
    bench_risk = [bench_pf["Sharpe_Ratio"].iloc[0], bench_pf["Volatilidad"].iloc[0]]

    fig = bar_plot_helper(
        labels, port_risk, bench_risk, benchmark_cliente, "Valor", 
        ""
    )
    
    return fig

def plot_client_drawdown(client_kpis, bench_pf):
    """
    Grafica drawdown del cliente vs benchmark
    Ya no se usa por la conversión del one-pager a javascript
    """
    labels = ["Max Drawdown"]
    
    port_drawdown, bench_drawdown = [client_kpis["Max_Drawdown"].iloc[0]], [bench_pf["Max_Drawdown"].iloc[0]]
    benchmark_cliente = client_kpis["Benchmark"].iloc[0]
    fig = bar_plot_helper(
        labels, port_drawdown, bench_drawdown, benchmark_cliente, "%", 
        ""
    )
    
    return fig

def layout_kpi_plots(client_kpis, bench_pf):
    """
    Acomoda graficas de barras para el one-pager
    Para generar graficas en python. Debido a que el one-pager se actualizo
    a javascript, ya no tiene uso.
    """
    charts = {
        "kpi_returns": plot_client_returns(client_kpis, bench_pf),
        "kpi_risk": plot_client_risk(client_kpis, bench_pf),
        "kpi_drawdown": plot_client_drawdown(client_kpis, bench_pf)
    }
    return charts

def fill_one_pager(port_pf, hold_pf, benchmarks):
    """
    Funcion para llenar el one-pager. Se crea un diccionario con todos los datos
    para utilizarlos en el render.
    """
    # Cambia todos bench_pf a benchmarks
    """Funcion para llenar el one-pager a partir de toda la info"""
    dic = {}
    # info para el encabezado
    dic.update(get_header_data(port_pf))
    # agrega P/E ratio
    dic.update({"PE_Client": port_pf["PE_Ratio_Promedio"].iloc[0]})
    # cash actual del cliente
    dic.update({"Cash_Actual": port_pf["Cash_Actual"].iloc[0]})
    # info KPIs del cliente
    kpis = ["Benchmark", "Rendimiento_YTD", "Rendimiento_1Y", "Volatilidad", "Sharpe_Ratio", "Max_Drawdown"]
    client_kpis = port_pf[kpis]
    # KPIs Benchmark
    benchmark_cliente = client_kpis["Benchmark"].iloc[0]
    bench_pf = benchmarks[benchmark_cliente == benchmarks["Benchmark"]]
    # graficas KPIs
    # bar_charts = layout_kpi_plots(client_kpis, bench_pf)
    # dic.update(bar_charts)
    # se les agrega sufijo para agregar en el diccionario
    client_kpis_suff = client_kpis.add_suffix("_pf").to_dict('records')[0]
    bench_suff = bench_pf.add_suffix("_bm").to_dict('records')[0]
    dic.update(client_kpis_suff)
    dic.update(bench_suff)
    # all pie_charts
    # metrics_pie = ["Asset_Class", "Pais", "Sector"]
    # pie_charts = {f"Pie_{metric}": plot_pie_charts(hold_pf, metric) for metric in metrics_pie}
    # dic.update(pie_charts)
    # top holdings
    holding_cols = ["Ticker", "Nombre_Activo", "Weight_Pct", "Asset_Class", "Sector", "Pais"]
    # Top 10 Holdings
    holdings_lst = hold_pf[holding_cols].to_dict('records')[:10]
    dic.update({"Holdings": holdings_lst})
    # Corte (AsOfDate)
    asofdate = pd.to_datetime(hold_pf["AsOfDate"]).max().date()
    dic.update({"asofdate": str(asofdate)})
    # alertas
    alerts = get_alerts(port_pf, bench_pf)
    dic.update(alerts)
    # IPS y Notas
    restrictions_ips = port_pf["Restricciones_IPS"].iloc[0].split(";")
    notes = list(filter(None, port_pf["Notas"].iloc[0].split(".")))
    # agrega todo a dic para generar HTML
    dic.update({"Restricciones": restrictions_ips, "Notas": notes})
    print(dic)
    return dic


def create_json(ctx: dict, filename="dashboard_data.json"):
    """Convierte el output de fill_one_pager al formato del dashboard JS."""
    data = {
        "header": {
            "Portfolio_ID": ctx["Portfolio_ID"],
            "Cliente_ID": ctx["Cliente_ID"],
            "Nombre_Cliente": ctx["Nombre_Cliente"],
            "Custodio": ctx["Custodio"],
            "Estrategia": ctx["Estrategia"],
            "Riesgo": ctx["Riesgo"],
            "Benchmark": ctx["Benchmark"],
            "AUM_MXN": ctx["AUM_MXN"],
            "asofdate": ctx["asofdate"]
        },
        "kpis": {
            "PE_Client": ctx.get("PE_Client"),
            "portfolio": {
                "Rendimiento_YTD_pf": ctx["Rendimiento_YTD_pf"],
                "Rendimiento_1Y_pf": ctx["Rendimiento_1Y_pf"],
                "Volatilidad_pf": ctx["Volatilidad_pf"],
                "Sharpe_Ratio_pf": ctx["Sharpe_Ratio_pf"],
                "Max_Drawdown_pf": ctx["Max_Drawdown_pf"],
            },
            "benchmark": {
                "Rendimiento_YTD_bm": ctx["Rendimiento_YTD_bm"],
                "Rendimiento_1Y_bm": ctx["Rendimiento_1Y_bm"],
                "Volatilidad_bm": ctx["Volatilidad_bm"],
                "Sharpe_Ratio_bm": ctx["Sharpe_Ratio_bm"],
                "Max_Drawdown_bm": ctx["Max_Drawdown_bm"],
            }
        },
        "holdings": ctx["Holdings"],
        "alerts": {
            "Next_Revision": ctx.get("Next_Revision"),
            "Revision_Alert": ctx.get("Revision_Alert", False),
            "Cash_Alert": ctx.get("Cash_Alert", False),
            "Drawdown_Alert": ctx.get("Drawdown_Alert", False),
        },
        "notes": {
            "Restricciones": ctx.get("Restricciones", []),
            "Notas": ctx.get("Notas", [])
        }
    }
    return data

def render_onepager(ctx, template_dir=".", template_name="onepager_template.html",
                    out_html="onepager_out.html", out_pdf=None):
    env = Environment(loader=FileSystemLoader(template_dir))
    tmpl = env.get_template(template_name)
    html = tmpl.render(**ctx)

    # guardar archivo:
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)

    return html