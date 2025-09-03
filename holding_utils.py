import pandas as pd
from datetime import date

path = "data/"
file = "Mock_Portafolios_site.xlsx"
port_path = path + file

file1 = "Holdings_Mock_site.xlsx"
hold_path = path + file1

file2 = "Benchmarks_Mock_site.xlsx"
bench_path = path + file2

def load_data(port_path: str, hold_path: str):
    """Carga los datos del portafolio y de los holdings"""
    
    ports, holdings = pd.read_excel(port_path), pd.read_excel(hold_path)
    if "AsOfDate" in holdings.columns:
        holdings["AsOfDate"] = pd.to_datetime(holdings["AsOfDate"])
    if "Fecha_Apertura" in ports.columns:
        ports["Fecha_Apertura"] = pd.to_datetime(ports["Fecha_Apertura"])
    if "Proxima_Revision" in ports.columns:
        ports["Proxima_Revision"] = pd.to_datetime(ports["Proxima_Revision"])
    return ports, holdings

def latest_holdings(holdings: pd.DataFrame) -> pd.DataFrame:
    """Devuelve solo el último AsOfDate (para vista actual)."""
    
    if "AsOfDate" not in holdings.columns or holdings.empty:
        return holdings.copy()
    asof_max = holdings["AsOfDate"].max()
    return holdings.loc[holdings["AsOfDate"] == asof_max].copy()

def pick_result(res_df: pd.DataFrame, i: int = 0) -> pd.DataFrame:
    if res_df.empty:
        return {}
    row = res_df.reset_index(drop=True).iloc[i]
    return {
        "Portfolio_ID": row.get("Portfolio_ID", None),
        "Contrato_ID":  row.get("Contrato_ID", None),
        "Cliente_ID":   row.get("Cliente_ID", None),
        "Nombre_Cliente": row.get("Nombre_Cliente", row.get("Nombre", "")),
    }

def get_portfolio_holdings(hold_latest: pd.DataFrame, sel: dict) -> pd.DataFrame:
    """Filtra holdings por Contrato_ID, o en su defecto por Portfolio_ID"""
    df = hold_latest
    contract_id, portfolio_id = sel.get("Contrato_ID"), sel.get("Portfolio_ID")

    if contract_id is not None and pd.notna(contract_id):
        df = df[df["Contrato_ID"] == contract_id]

    elif portfolio_id is not None and pd.notna(portfolio_id):
        df = df[df["Portfolio_ID"] == portfolio_id]

    else:
        return df.iloc[0:0].copy() # base de datos vacía

    return df.sort_values("Weight_Pct", ascending=False).reset_index(drop=True)

def get_asset_class(hold_pf: pd.DataFrame):
    """Devuelve agregados por asset class"""
    return (hold_pf.groupby("Asset_Class", as_index=False)["Weight_Pct"]
                    .sum().sort_values("Weight_Pct", ascending=False)).reset_index(drop=True)

def get_sector(hold_pf: pd.DataFrame):
    """Devuelve agregados por sector"""
    return (hold_pf.groupby("Sector", as_index=False)["Weight_Pct"]
                    .sum().sort_values("Weight_Pct", ascending=False)).reset_index(drop=True)

def get_full_summary(hold_pf: pd.DataFrame, top=10):
    asset_class = get_asset_class(hold_pf)
    sector = get_sector(hold_pf)
    top_pos = get_top_positions(hold_pf, top=top)
    return asset_class, sector, top_pos

def get_top_positions(hold_pf: pd.DataFrame, top=10):
    """Devuelve las top n posiciones del portafolio"""
    cols = ["Ticker", "Nombre_Activo", "Asset_Class", "Sector", "Weight_Pct", "Market_Value_MXN"]
    top_pos = (hold_pf[cols].sort_values("Weight_Pct", ascending=False)[:top]).reset_index(drop=True)
    return top_pos

def get_geo_exposure(hold_pf: pd.DataFrame):
    """Devuelve agregados por pais"""
    return (hold_pf.groupby("Pais", as_index=False)["Weight_Pct"]
                 .sum().sort_values("Weight_Pct", ascending=False).reset_index(drop=True))

def get_other(hold_pf: pd.DataFrame, other):
    """Devuelve agregado por otra medida que no sea asset_class, sector, top_positions o pais"""
    return (hold_pf.groupby(other, as_index=False)["Weight_Pct"]
            .sum().sort_values("Weight_Pct", ascending=False).reset_index(drop=True))
