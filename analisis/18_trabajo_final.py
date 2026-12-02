"""Tablas y figura del efecto principal para el trabajo final (7 de diciembre de 2026).

No estima nada nuevo. Lee las corridas ya registradas (principal, robustez y permutación del
10 de noviembre) y saca descriptivos de los datos ya clasificados.

Salidas:
  entregas/trabajo_final/tabla_1.md   Descriptivos de la sección
  entregas/trabajo_final/tabla_2.md   Descriptivos de la Cámara y de la variable Y
  entregas/trabajo_final/tabla_3.md   Resultado principal
  entregas/trabajo_final/tabla_4.md   Variantes de robustez fijadas en el plan
  analisis/figura_efecto_principal.png

Uso: python 18_trabajo_final.py
"""
import csv
from importlib import import_module

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

e = import_module("11_estimar")
SALIDA = e.RAIZ / "entregas" / "trabajo_final"
NOMBRES = {"t20": "Gobierno", "t12": "Justicia y seguridad", "t10": "Transporte", "t8": "Energía",
           "t3": "Salud", "t1": "Economía", "t2": "Derechos civiles"}


def n(x):
    return f"{x:,.0f}"


def pct(x):
    return f"{100 * x:.0f}%"


def num(x, d=1):
    return f"{x:.{d}f}".replace("-", "−")


def ic(lo, hi, d=1):
    return f"[{num(lo, d)}, {num(hi, d)}]"


def sin_singletons(b):
    """La muestra que usa pyfixest: quita, una y otra vez, las filas que son las únicas de su
    grupo de efectos fijos (fixef_rm='singleton'). Da las mismas 2,781 filas que la estimación."""
    x = b.copy()
    while True:
        vivas = (x.groupby("pte").Y.transform("size") > 1) & (x.groupby("pse").Y.transform("size") > 1)
        if vivas.all():
            return x
        x = x[vivas]


def tabla_1():
    elegidos = e.leer_elegidos()
    d, toc = e.cargar_reales(elegidos)
    v = e.ventanas()
    muestra = set(v.emision)
    s = pd.read_csv(e.CLAS / "temas_seccion.csv")
    s = s[s.emision.isin(muestra)]
    s["t"] = [e.etiqueta(c, elegidos) for c in s.tema]
    b0 = e.armar(d, toc, v, elegidos.values())
    b = e.con_y(b0)
    x = sin_singletons(b)

    sec = ["| | Valor |", "|:--------------------------------------------------|--------------:|"]
    por = s.groupby("emision").size()
    sec.append(f"| Notas desmentidas | {n(len(s))} |")
    sec.append(f"| Notas por emisión: mediana (mínimo a máximo) | {por.median():.0f} ({por.min()} a {por.max()}) |")
    sec.append("| **Tema de la nota (% de las notas)** | |")
    for t, nom in NOMBRES.items():
        sec.append(f"| {nom} | {pct((s.t == t).mean())} |")
    sec.append(f"| Otros temas de política | {pct(((~s.t.isin(NOMBRES)) & (s.tema != 0)).mean())} |")
    sec.append(f"| Sin tema de política | {pct((s.tema == 0).mean())} |")
    sec.append("| **Blanco de la nota (% de las notas)** | |")
    for bl, nom in [("medio", "Un medio de comunicación"), ("oposicion", "La oposición"), ("otro", "Otro actor")]:
        sec.append(f"| {nom} | {pct((s.blanco == bl).mean())} |")
    tr = pd.Series({em: len(e.conjuntos(em, toc, e.emisiones_todas(), {x: i for i, x in enumerate(e.emisiones_todas())},
                                        set(elegidos.values()))[0]) for em in b.emision.unique()})
    sec.append("| **Temas tratados por emisión (58 emisiones con discursos)** | |")
    for k, c in tr.value_counts().sort_index().items():
        sec.append(f"| {k} {'tema' if k == 1 else 'temas'} | {c} {'emisión' if c == 1 else 'emisiones'} |")

    filas = ["| | Oposición | Morena |", "|:------------------------------------------------|------------:|------------:|"]
    filas.append("| **A. La Cámara (154 sesiones de las ventanas)** | | |")
    ses = d[d.sesion.isin(v.sesion)]
    filas.append(f"| Sesiones con algún discurso en las partes libres: {ses.sesion.nunique()} | | |")
    blq = ses.assign(o=ses.partido != "MORENA")
    filas.append(f"| Intervenciones | {n(blq.o.sum())} | {n((~blq.o).sum())} |")
    filas.append(f"| Palabras | {n(blq[blq.o].palabras.sum())} | {n(blq[~blq.o].palabras.sum())} |")
    ps = blq.groupby(["o", "partido", "sesion"]).palabras.sum()
    filas.append(f"| Palabras por partido en una sesión en que habló (mediana) | "
                 f"{n(ps.loc[True].median())} | {n(ps.loc[False].median())} |")
    for t, nom in NOMBRES.items():
        sh = blq.groupby("o").apply(lambda g: g.palabras[g.tema == t].sum() / g.palabras.sum(),
                                    include_groups=False)
        filas.append(f"| Palabras sobre {nom} | {pct(sh[True])} | {pct(sh[False])} |")

    filas.append("| **B. La variable Y (filas partido × tema × sesión × emisión)** | | |")
    o0, o = b0.opos == 1, x.opos == 1
    filas.append(f"| Filas armadas | {n(o0.sum())} | {n((~o0).sum())} |")
    sin = b0.total == 0
    filas.append(f"| Sin Y porque el partido no habló en la sesión | {pct(sin[o0].mean())} | {pct(sin[~o0].mean())} |")
    filas.append(f"| Filas que usa la estimación | {n(o.sum())} | {n((~o).sum())} |")
    filas.append("| **Y en la estimación: media (% de filas en cero)** | | |")
    for rol, cond, nom in [("toc", x.toc == 1, "Tema tratado"),
                           ("ctrl", (x.toc == 0) & (x.tema != "resto"), "Temas de control"),
                           ("resto", x.tema == "resto", "Resto")]:
        g1, g2 = x[cond & o], x[cond & ~o]
        filas.append(f"| {nom} | "
                     f"{num(g1.Y.mean())} ({pct((g1.Y == 0).mean())}) | {num(g2.Y.mean())} ({pct((g2.Y == 0).mean())}) |")
    resumen = {"emisiones_con_y": b.emision.nunique(), "emisiones_estimacion": x.emision.nunique(),
               "emisiones_con_tratado": x[x.toc == 1].emision.nunique(), "sesiones_estimacion": x.sesion.nunique(),
               "filas_armadas": len(b0), "filas_con_y": len(b), "filas_estimacion": len(x)}
    return "\n".join(sec), "\n".join(filas), resumen


def permutacion():
    with open(e.AQUI / "registro_corridas.csv") as f:
        filas = [r for r in csv.reader(f) if r and r[0] == "permutacion"]
    return {r[1]: float(r[4]) for r in filas}


def tabla_2():
    p = pd.read_csv(sorted(e.RESULTADOS.glob("principal_*.csv"))[-1]).set_index("bloque")
    perm = permutacion()
    cols = ["oposicion", "morena", "diferencia"]
    f = ["| | Oposición | Morena | Diferencia |", "|:----------------------------------------|------------:|------------:|------------:|"]
    f.append("| Efecto en puntos porcentuales | " + " | ".join(num(p.coef[c]) for c in cols) + " |")
    f.append("| Error estándar agrupado | " + " | ".join(f"({num(p.se[c])})" for c in cols) + " |")
    f.append("| Intervalo de confianza de 95% | " + " | ".join(ic(p.ic_bajo[c], p.ic_alto[c]) for c in cols) + " |")
    f.append("| Valor p, errores agrupados | " + " | ".join(f"{p.p[c]:.2f}" for c in cols) + " |")
    f.append("| Valor p, permutación de fechas (500) | " + " | ".join(f"{perm[c]:.2f}" for c in cols) + " |")
    f.append(f"| Base: % del discurso en el tema tratado antes de la emisión | {num(p.base['oposicion'])} | {num(p.base['morena'])} | |")
    f.append(f"| Efecto como % de la base | {num(100 * p.relativo['oposicion'], 0)}% | +{num(100 * p.relativo['morena'], 0)}% | |")
    f.append(f"| Límite superior del intervalo como % de la base | +{num(100 * p.ic_alto['oposicion'] / p.base['oposicion'], 0)}% "
             f"| +{num(100 * p.ic_alto['morena'] / p.base['morena'], 0)}% | |")
    return "\n".join(f), p


def tabla_3():
    r = pd.read_csv(sorted(e.RESULTADOS.glob("robustez_*.csv"))[-1])
    p = pd.read_csv(sorted(e.RESULTADOS.glob("principal_*.csv"))[-1])
    p["especificacion"] = "Principal: lineal ponderada, 64 emisiones, 7 temas"
    r = pd.concat([p, r[r.modelo != "eventos"]])
    orden = ["Principal: lineal ponderada, 64 emisiones, 7 temas", "lineal sin pesos", "poisson",
             "66 emisiones (cuenta la sesión del mismo miércoles)", "controles sin excluir e+1",
             "solo intervenciones de 150 palabras o más", "5 temas", "10 temas"]
    nombre = {"lineal sin pesos": "Lineal sin pesos",
              "poisson": "Poisson ponderado (cambio en %)",
              "66 emisiones (cuenta la sesión del mismo miércoles)": "66 emisiones: cuenta la sesión del mismo miércoles",
              "controles sin excluir e+1": "Controles sin excluir la semana siguiente",
              "solo intervenciones de 150 palabras o más": "Solo intervenciones de 150 palabras o más",
              "5 temas": "5 temas", "10 temas": "10 temas"}
    f = ["| Especificación | Oposición | Morena | Diferencia | Filas |", "|:------------------------------------|-----------------:|-----------------:|-----------------:|-------:|"]
    for esp in orden:
        g = r[r.especificacion == esp].set_index("bloque")
        celdas = []
        for c in ["oposicion", "morena", "diferencia"]:
            if esp == "poisson":
                tr = lambda z: 100 * (np.exp(z) - 1)
                celdas.append(f"{num(tr(g.coef[c]), 0)} {ic(tr(g.ic_bajo[c]), tr(g.ic_alto[c]), 0)}")
            else:
                celdas.append(f"{num(g.coef[c])} {ic(g.ic_bajo[c], g.ic_alto[c])}")
        f.append(f"| {nombre.get(esp, esp)} | " + " | ".join(celdas) + f" | {n(g.n.iloc[0])} |")
    return "\n".join(f)


def figura(p):
    plt.style.use("default")
    fig, ax = plt.subplots(figsize=(8, 4), dpi=200)
    filas = [("oposicion", "Oposición\n(PAN, PRI, PRD y MC)", "tab:blue", "o"),
             ("morena", "Morena", "tab:orange", "s"),
             ("diferencia", "Diferencia\n(oposición − Morena)", "black", "D")]
    for y, (c, etiqueta, color, marca) in enumerate(reversed(filas)):
        b, lo, hi = p.coef[c], p.ic_bajo[c], p.ic_alto[c]
        ax.errorbar(b, y, xerr=[[b - lo], [hi - b]], fmt=marca, color=color, capsize=4, ms=7, lw=1.5)
        ax.annotate(f"{b:+.1f}", (b, y), xytext=(0, 9), textcoords="offset points", ha="center",
                    fontsize=9, color=color)
        for xv in (lo, hi):
            ax.annotate(f"{xv:+.1f}", (xv, y), xytext=(0, -14), textcoords="offset points",
                        ha="center", fontsize=8, color="dimgray")
    ax.set_yticks(range(3), [f[1] for f in reversed(filas)])
    ax.axvline(0, color="black", lw=0.8)
    ax.set_xlim(-10, 8)
    ax.set_ylim(-0.6, 2.6)
    ax.grid(axis="x", alpha=0.3)
    ax.set_xlabel("Cambio en el % del discurso sobre el tema tocado (puntos porcentuales)")
    ax.set_title("Efecto principal, con intervalos de confianza de 95%")
    fig.tight_layout()
    fig.savefig(e.AQUI / "figura_efecto_principal.png")


if __name__ == "__main__":
    SALIDA.mkdir(parents=True, exist_ok=True)
    t1, t2, resumen = tabla_1()
    (SALIDA / "tabla_1.md").write_text(t1 + "\n")
    (SALIDA / "tabla_2.md").write_text(t2 + "\n")
    t3, p = tabla_2()
    (SALIDA / "tabla_3.md").write_text(t3 + "\n")
    (SALIDA / "tabla_4.md").write_text(tabla_3() + "\n")
    figura(p)
    for k, val in resumen.items():
        print(f"{k}: {val}")
