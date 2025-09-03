import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

path = "data/"
file = "Mock_Portafolios_site.xlsx"
ports = pd.read_excel(path + file)

file1 = "Mock_Clientes_site.xlsx"
clientes = pd.read_excel(path + file1, usecols=["Cliente_ID", "Nombre", "Apellido"])

portafolios = ports.merge(clientes, on="Cliente_ID", how='left', validate='m:1')

import unicodedata

def strip_accents(s: str) -> str:
    """
    Funcion para quitar acentos de entradas
    """
    if not isinstance(s, str):
        return "" if pd.isna(s) else str(s)
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")

def norm(x): return strip_accents(str(x).lower())

def generate_text(row):
    """
    Construye una lista de textos concatenados a partir de las filas de la base de datos
    """
    # se puede modificar manualmente si se desean otros nombres o datos
    nombre = row.get('Nombre', '') or ""
    apellido = row.get("Apellido", '') or ""
    cust    = row.get("Custodio","") or ""
    strat   = row.get("Estrategia","") or ""
    risk    = row.get("Riesgo","") or ""
    bench   = row.get("Benchmark","") or ""
    ctr     = row.get("Contrato_ID","") or ""
    
    lst = [
        # cliente se utiliza tres veces
        f"cliente {nombre} {apellido}",
        f"cliente {apellido}",
        f"cliente {nombre}",
        # contrato se utiliza dos veces por la prioridad
        f"contrato {ctr}",
        f"contrato {ctr}",
        # lo restante una vez
        f"custodio {cust}",
        f"estrategia {strat}",
        f"riesgo {risk}",
        f"benchmark {bench}",
    ]
    return norm(" ".join(lst))

docs = portafolios.apply(generate_text, axis=1).to_list()

import re
def transform_query(q: str) -> str:
    """
    Optimiza el query para que TF-IDF reconozca los campos que nos importan.
    Prioridades:
      1) contrato (muy alto peso)
      2) nombre del cliente (alto)
      3) riesgo (medio)
    El resto con peso normal
    """
    qn = norm(q)
    parts = []
    
    # 1) contrato con prioridad maxima 3x
    m = re.findall(r"\b(?:ct-?\d+|[a-z]{2,5}-\d{5,})\b", qn)
    if m:
        parts.append(("contrato " + m[0].upper() + " ") * 5)

    # 2) nombre/apellido 2x
    tokens = re.findall(r"[a-zñáéíóú]+", qn)
    for t in tokens:
        parts.append(f"cliente {t} ")

    # 3) riesgo tipo rN o N
    mr = re.search(r"(?:riesgo|perfil|r)\s*([0-5])", qn)
    if mr:
        r = mr.group(1)
        parts.append(f"riesgo {r} riesgo r{r} ")

    # 4) custodio/estrategia (peso normal)
    if "ibkr" in qn: parts.append("custodio ibkr ")
    if "bbva" in qn: parts.append("custodio bbva ")
    if "actinver" in qn: parts.append("custodio act ")
    if "jpm" in qn or "jp morgan" in qn: parts.append("custodio jpm ")
    if "goldman" in qn: parts.append("custodio gs ")

    for k in ["growth","value","income","index","quant"]:
        if k in qn: parts.append(f"estrategia {k} ")

    return q if not parts else "".join(parts).strip()

# Se crea matriz [n_portafolios x vocabulario] utilizando scikit-learn
from sklearn.feature_extraction.text import TfidfVectorizer
vectorizer = TfidfVectorizer(ngram_range=(1,2), min_df=1)
X = vectorizer.fit_transform(docs)
# X.shape

def port_search(query: str, top_k: int = 5):
    """Funcion para la busqueda de portafolios utilizando cosine similarity"""
    q = norm(query)
    q = transform_query(q)
    q_vec = vectorizer.transform([q])
    sims = cosine_similarity(q_vec, X)[0]
    idx = np.argsort(-sims)[:top_k]
    out = portafolios.iloc[idx].copy()
    out.insert(1, "Relevancia", sims[idx].round(4)) # similarity score
    return out.reset_index(drop=True)

def filter_res(df, cols):
    """
    Toma como argumento una base de datos y una lista de columnas.
    Regresa una base de datos con las columnas incluidas en la lista.
    """
    res = None
    try:
        res = df[cols]
    except:
        print("Una de las columnas que ingresaste no existe")
        return
    return res

