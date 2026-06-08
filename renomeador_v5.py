"""
╔══════════════════════════════════════════════════════════════╗
║   RENOMEADOR DE ARQUIVOS v5.0                                ║
║   Interface moderna — André Luiz Nº 10439                   ║
╚══════════════════════════════════════════════════════════════╝
"""

import os, re, json, shutil, tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
from pathlib import Path

# ══════════════════════════════════════════════════════════════
#  TEMA — paleta escura premium
# ══════════════════════════════════════════════════════════════
BG       = "#0a0c12"
BG2      = "#10131d"
BG3      = "#161925"
CARD     = "#1c2030"
CARD2    = "#222740"
BORDER   = "#272d45"
BORDER2  = "#313860"

ACCENT   = "#5b8dee"
ACCENT2  = "#3d6fd4"
ACCENT_G = "#38c97a"
ACCENT_R = "#e85555"
ACCENT_Y = "#f0c040"
ACCENT_P = "#9b6ef5"
ACCENT_C = "#38c9c9"
ACCENT_O = "#f07840"

TXT      = "#eaecf5"
TXT2     = "#7a84a8"
TXT3     = "#434970"
TXT4     = "#2a2f4a"

FN       = ("Consolas", 10)
FNB      = ("Consolas", 10, "bold")
FNS      = ("Consolas", 9)
FNT      = ("Consolas", 12, "bold")
FNBIG    = ("Consolas", 15, "bold")

LOG_FILE = os.path.join(os.path.expanduser("~"), "renomeador_log.json")

# ══════════════════════════════════════════════════════════════
#  LÓGICA
# ══════════════════════════════════════════════════════════════

def listar_arquivos(diretorio, extensao=None, recursivo=False):
    arqs = []
    try:
        if recursivo:
            for raiz, _, nomes in os.walk(diretorio):
                for n in nomes:
                    cp = os.path.join(raiz, n)
                    if extensao and not n.lower().endswith(extensao.lower()):
                        continue
                    arqs.append({"nome": n, "caminho": cp,
                                 "pasta": os.path.relpath(raiz, diretorio),
                                 "tamanho": os.path.getsize(cp)})
        else:
            for n in os.listdir(diretorio):
                cp = os.path.join(diretorio, n)
                if not os.path.isfile(cp): continue
                if extensao and not n.lower().endswith(extensao.lower()): continue
                arqs.append({"nome": n, "caminho": cp, "pasta": ".",
                             "tamanho": os.path.getsize(cp)})
    except Exception:
        pass
    return sorted(arqs, key=lambda a: a["nome"].lower())

def fmt_tam(b):
    for u in ["B","KB","MB","GB"]:
        if b < 1024: return f"{b:.0f} {u}"
        b /= 1024
    return f"{b:.1f} TB"

def executar(diretorio, pares):
    ok = err = 0
    log = []
    for antes, depois in pares:
        ca = os.path.join(diretorio, antes)
        cd = os.path.join(diretorio, depois)
        if os.path.exists(cd) and ca != cd:
            base, ext = os.path.splitext(cd)
            i = 1
            while os.path.exists(f"{base}_C{i}{ext}"): i += 1
            cd = f"{base}_C{i}{ext}"
            depois = os.path.basename(cd)
        try:
            os.rename(ca, cd)
            ok += 1
            log.append(("ok", antes, depois))
        except Exception as e:
            err += 1
            log.append(("err", antes, str(e)))
    return ok, err, log

def salvar_log(operacao, pares, diretorio):
    dados = []
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                dados = json.load(f)
        except: dados = []
    dados.append({"data": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                  "op": operacao, "dir": diretorio,
                  "arqs": [{"a": a, "d": d} for a, d in pares]})
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(dados, f, indent=2, ensure_ascii=False)

# Geradores de pares
def g_prefixo(arqs, pre, suf):
    return [(a["nome"], f"{pre}{Path(a['nome']).stem}{suf}{Path(a['nome']).suffix}")
            for a in arqs if f"{pre}{Path(a['nome']).stem}{suf}{Path(a['nome']).suffix}" != a["nome"]]

def g_seq(arqs, base, ini, zeros):
    return [(a["nome"], f"{base}_{str(ini+i).zfill(zeros) if zeros else str(ini+i)}{Path(a['nome']).suffix}")
            for i, a in enumerate(arqs)]

def g_subst(arqs, busca, troca):
    return [(a["nome"], a["nome"].replace(busca, troca))
            for a in arqs if busca in a["nome"]]

def g_caixa(arqs, modo):
    res = []
    for a in arqs:
        n, e = Path(a["nome"]).stem, Path(a["nome"]).suffix
        if modo == "lower":   novo = n.lower() + e.lower()
        elif modo == "upper": novo = n.upper() + e
        elif modo == "title": novo = n.replace("_"," ").replace("-"," ").title().replace(" ","_") + e
        else:
            palavras = re.split(r"[_\-\s]+", n)
            novo = palavras[0].lower() + "".join(p.capitalize() for p in palavras[1:]) + e
        if novo != a["nome"]: res.append((a["nome"], novo))
    return res

def g_espacos(arqs, modo):
    sub = {"under":"_","hifen":"-","rem":""}[modo]
    return [(a["nome"], a["nome"].replace(" ", sub))
            for a in arqs if " " in a["nome"]]

def g_ext(arqs, de, para):
    de = de if de.startswith(".") else "."+de
    para = para if para.startswith(".") else "."+para
    return [(a["nome"], Path(a["nome"]).stem + para)
            for a in arqs if a["nome"].lower().endswith(de.lower())]

def g_data(arqs, modo, pos):
    res = []
    for a in arqs:
        if modo == "hoje":   ds = datetime.now().strftime("%Y%m%d")
        elif modo == "mod":  ds = datetime.fromtimestamp(os.path.getmtime(a["caminho"])).strftime("%Y%m%d")
        else:                ds = datetime.fromtimestamp(os.path.getmtime(a["caminho"])).strftime("%Y-%m")
        n, e = Path(a["nome"]).stem, Path(a["nome"]).suffix
        novo = f"{ds}_{n}{e}" if pos == "ini" else f"{n}_{ds}{e}"
        res.append((a["nome"], novo))
    return res

def g_remover(arqs, modo, val="", qtd=0):
    res = []
    for a in arqs:
        n, e = Path(a["nome"]).stem, Path(a["nome"]).suffix
        if modo == "chars":    [n := n.replace(c,"") for c in val]
        elif modo == "esp":    n = re.sub(r"[^a-zA-Z0-9_\-]","",n)
        elif modo == "nums":   n = re.sub(r"[0-9]","",n)
        elif modo == "ini":    n = n[qtd:]
        elif modo == "fim":    n = n[:-qtd] if qtd>0 else n
        if not n.strip(): n = "arquivo"
        if (n+e) != a["nome"]: res.append((a["nome"], n+e))
    return res

def g_inserir(arqs, txt, pos, n=0):
    res = []
    for a in arqs:
        stem, ext = Path(a["nome"]).stem, Path(a["nome"]).suffix
        if pos == "ini":  novo = txt + stem + ext
        elif pos == "fim": novo = stem + txt + ext
        else:              novo = stem[:n] + txt + stem[n:] + ext
        res.append((a["nome"], novo))
    return res

def g_regex(arqs, pad, sub):
    try: rx = re.compile(pad)
    except: return None
    return [(a["nome"], rx.sub(sub, a["nome"]))
            for a in arqs if rx.sub(sub, a["nome"]) != a["nome"] and rx.sub(sub, a["nome"])]


# ══════════════════════════════════════════════════════════════
#  WIDGETS CUSTOMIZADOS
# ══════════════════════════════════════════════════════════════

class FlatEntry(tk.Entry):
    def __init__(self, master, **kw):
        kw.setdefault("bg", CARD2); kw.setdefault("fg", TXT)
        kw.setdefault("insertbackground", ACCENT); kw.setdefault("relief", "flat")
        kw.setdefault("font", FN); kw.setdefault("bd", 0)
        super().__init__(master, **kw)

class FlatBtn(tk.Button):
    def __init__(self, master, cor=ACCENT, **kw):
        kw.setdefault("fg", "#fff"); kw.setdefault("relief", "flat")
        kw.setdefault("cursor", "hand2"); kw.setdefault("bd", 0)
        kw.setdefault("activeforeground", "#fff")
        kw.setdefault("font", FNS)
        kw["bg"] = cor; kw["activebackground"] = cor
        super().__init__(master, **kw)

class Radio(tk.Radiobutton):
    def __init__(self, master, **kw):
        kw.setdefault("bg", BG3); kw.setdefault("fg", TXT2)
        kw.setdefault("selectcolor", CARD2); kw.setdefault("activebackground", BG3)
        kw.setdefault("font", FNS); kw.setdefault("cursor", "hand2")
        super().__init__(master, **kw)

class Check(tk.Checkbutton):
    def __init__(self, master, **kw):
        kw.setdefault("bg", BG2); kw.setdefault("fg", TXT2)
        kw.setdefault("selectcolor", CARD2); kw.setdefault("activebackground", BG2)
        kw.setdefault("font", FNS); kw.setdefault("cursor", "hand2")
        super().__init__(master, **kw)

def lbl(master, txt, cor=TXT2, font=FNS, **kw):
    return tk.Label(master, text=txt, fg=cor, bg=kw.pop("bg", master.cget("bg")),
                    font=font, **kw)

def sep(master, cor=BORDER):
    tk.Frame(master, bg=cor, height=1).pack(fill="x", pady=6)

def secao(master, titulo, cor=ACCENT):
    f = tk.Frame(master, bg=master.cget("bg"))
    f.pack(fill="x", pady=(8,2))
    tk.Frame(f, bg=cor, width=3).pack(side="left", fill="y", padx=(0,6))
    lbl(f, titulo, cor=cor, font=FNB).pack(side="left")
    return f


# ══════════════════════════════════════════════════════════════
#  APLICATIVO PRINCIPAL
# ══════════════════════════════════════════════════════════════

class Renomeador(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Renomeador v5.0  —  André Luiz Nº 10439")
        self.geometry("1180x720")
        self.minsize(960, 580)
        self.configure(bg=BG)
        self._arqs = []
        self._pares = []
        self._dir   = tk.StringVar()
        self._ext   = tk.StringVar()
        self._rec   = tk.BooleanVar(value=False)
        self._build()

    # ── BUILD GERAL ───────────────────────────────────────────

    def _build(self):
        self._cabecalho()

        # Layout principal: esquerda (operações) | direita (listas)
        main = tk.Frame(self, bg=BG)
        main.pack(fill="both", expand=True, padx=10, pady=4)
        main.columnconfigure(0, weight=0, minsize=370)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        self._painel_esq(main)
        self._painel_dir(main)
        self._rodape()

    def _cabecalho(self):
        hdr = tk.Frame(self, bg=BG2, pady=0)
        hdr.pack(fill="x")

        # Faixa de acento no topo
        tk.Frame(hdr, bg=ACCENT, height=3).pack(fill="x")

        inner = tk.Frame(hdr, bg=BG2, pady=10, padx=16)
        inner.pack(fill="x")

        # Logo / título
        logo = tk.Frame(inner, bg=BG2)
        logo.pack(side="left")
        tk.Label(logo, text="⚙", font=("Consolas", 22), fg=ACCENT, bg=BG2).pack(side="left", padx=(0,8))
        tk.Label(logo, text="RENOMEADOR", font=("Consolas", 16, "bold"),
                 fg=TXT, bg=BG2).pack(side="left")
        tk.Label(logo, text=" v5.0", font=("Consolas", 14), fg=ACCENT, bg=BG2).pack(side="left")

        # Barra de pasta
        bar = tk.Frame(inner, bg=BG2)
        bar.pack(side="left", fill="x", expand=True, padx=20)

        lbl(bar, "📁", font=("Consolas",12)).pack(side="left")
        self._e_dir = FlatEntry(bar, textvariable=self._dir, width=40,
                                bg=CARD, font=FNS)
        self._e_dir.pack(side="left", padx=4, ipady=4)
        FlatBtn(bar, text="Abrir", cor=ACCENT, padx=10, pady=4,
                command=self._abrir_dir).pack(side="left", padx=2)

        lbl(bar, "  Ext:", font=FNS).pack(side="left", padx=(10,2))
        FlatEntry(bar, textvariable=self._ext, width=7,
                  bg=CARD, font=FNS).pack(side="left", ipady=4)
        lbl(bar, " ex: .jpg", cor=TXT3, font=("Consolas",8)).pack(side="left")

        Check(bar, text=" Subpastas", variable=self._rec,
              bg=BG2).pack(side="left", padx=10)

        FlatBtn(bar, text="🔍 Carregar", cor=ACCENT_G, padx=12, pady=4,
                font=FNB, command=self._carregar).pack(side="left", padx=4)

        # Badge autor
        tk.Label(inner, text="André Luiz  Nº 10439",
                 font=("Consolas", 8), fg=TXT3, bg=BG2).pack(side="right")

    def _painel_esq(self, parent):
        outer = tk.Frame(parent, bg=BG2, bd=0)
        outer.grid(row=0, column=0, sticky="nsew", padx=(0,8))

        # Scroll no painel esquerdo
        canvas = tk.Canvas(outer, bg=BG2, bd=0, highlightthickness=0)
        sb = tk.Scrollbar(outer, orient="vertical", command=canvas.yview,
                          bg=BG2, troughcolor=BG3, width=6)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        f = tk.Frame(canvas, bg=BG2)
        canvas.create_window((0,0), window=f, anchor="nw")
        f.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<MouseWheel>", lambda e: canvas.yview_scroll(-1*(e.delta//120), "units"))

        nb = ttk.Notebook(f)
        nb.pack(fill="both", expand=True, padx=6, pady=4)

        s = ttk.Style()
        s.theme_use("default")
        s.configure("R.TNotebook", background=BG2, borderwidth=0, tabmargins=0)
        s.configure("R.TNotebook.Tab", background=CARD, foreground=TXT3,
                    font=FNS, padding=[10,5], borderwidth=0)
        s.map("R.TNotebook.Tab",
              background=[("selected", ACCENT)],
              foreground=[("selected","#fff")])
        nb.configure(style="R.TNotebook")

        self._aba_basico(nb)
        self._aba_texto(nb)
        self._aba_formato(nb)
        self._aba_avancado(nb)

    def _frame_aba(self, nb, titulo):
        f = tk.Frame(nb, bg=BG3, padx=10, pady=8)
        nb.add(f, text=f" {titulo} ")
        return f

    # ── ABA BÁSICO ────────────────────────────────────────────

    def _aba_basico(self, nb):
        f = self._frame_aba(nb, "Básico")

        # Prefixo / Sufixo
        secao(f, "Prefixo / Sufixo", ACCENT)
        g1 = tk.Frame(f, bg=BG3); g1.pack(fill="x", pady=2)
        lbl(g1,"Prefixo:", bg=BG3, width=9, anchor="w").pack(side="left")
        self._e_pre = FlatEntry(g1, bg=CARD); self._e_pre.pack(side="left",fill="x",expand=True,ipady=3)
        g2 = tk.Frame(f, bg=BG3); g2.pack(fill="x", pady=2)
        lbl(g2,"Sufixo:", bg=BG3, width=9, anchor="w").pack(side="left")
        self._e_suf = FlatEntry(g2, bg=CARD); self._e_suf.pack(side="left",fill="x",expand=True,ipady=3)
        FlatBtn(f, text="▶  Aplicar Prefixo / Sufixo", cor=ACCENT,
                padx=10, pady=5, command=self._op_pre).pack(fill="x", pady=6)

        sep(f)

        # Sequência
        secao(f, "Numeração Sequencial", ACCENT_C)
        g3 = tk.Frame(f, bg=BG3); g3.pack(fill="x", pady=2)
        lbl(g3,"Nome base:", bg=BG3, width=10, anchor="w").pack(side="left")
        self._e_seq_base = FlatEntry(g3, bg=CARD); self._e_seq_base.insert(0,"foto")
        self._e_seq_base.pack(side="left",fill="x",expand=True,ipady=3)
        g4 = tk.Frame(f, bg=BG3); g4.pack(fill="x", pady=2)
        lbl(g4,"Início:", bg=BG3, width=6, anchor="w").pack(side="left")
        self._e_seq_ini = FlatEntry(g4, bg=CARD, width=5); self._e_seq_ini.insert(0,"1")
        self._e_seq_ini.pack(side="left", ipady=3, padx=(0,8))
        lbl(g4,"Zeros:", bg=BG3, width=5, anchor="w").pack(side="left")
        self._e_seq_zer = FlatEntry(g4, bg=CARD, width=4); self._e_seq_zer.insert(0,"3")
        self._e_seq_zer.pack(side="left", ipady=3)
        lbl(g4,"  (0=sem)", cor=TXT3, bg=BG3, font=("Consolas",8)).pack(side="left")
        FlatBtn(f, text="▶  Aplicar Numeração", cor=ACCENT_C,
                padx=10, pady=5, command=self._op_seq).pack(fill="x", pady=6)

        sep(f)

        # Substituir
        secao(f, "Substituir Texto", ACCENT_G)
        g5 = tk.Frame(f, bg=BG3); g5.pack(fill="x", pady=2)
        lbl(g5,"Buscar:", bg=BG3, width=9, anchor="w").pack(side="left")
        self._e_bus = FlatEntry(g5, bg=CARD); self._e_bus.pack(side="left",fill="x",expand=True,ipady=3)
        g6 = tk.Frame(f, bg=BG3); g6.pack(fill="x", pady=2)
        lbl(g6,"Trocar por:", bg=BG3, width=9, anchor="w").pack(side="left")
        self._e_tro = FlatEntry(g6, bg=CARD); self._e_tro.pack(side="left",fill="x",expand=True,ipady=3)
        FlatBtn(f, text="▶  Aplicar Substituição", cor=ACCENT_G,
                padx=10, pady=5, command=self._op_sub).pack(fill="x", pady=6)

    # ── ABA TEXTO ─────────────────────────────────────────────

    def _aba_texto(self, nb):
        f = self._frame_aba(nb, "Texto")

        # Caixa
        secao(f, "Alterar Caixa", ACCENT_Y)
        self._v_caixa = tk.StringVar(value="lower")
        for txt, val in [("tudo minúsculo","lower"),("TUDO MAIÚSCULO","upper"),
                         ("Primeira Letra Cada Palavra","title"),("camelCase","camel")]:
            Radio(f, text=txt, variable=self._v_caixa, value=val, bg=BG3).pack(anchor="w", padx=6)
        FlatBtn(f, text="▶  Aplicar Caixa", cor=ACCENT_Y,
                padx=10, pady=5, command=self._op_caixa).pack(fill="x", pady=6)

        sep(f)

        # Espaços
        secao(f, "Tratar Espaços", ACCENT_O)
        self._v_esp = tk.StringVar(value="under")
        for txt, val in [("Espaço → underline  _","under"),
                         ("Espaço → hífen  -","hifen"),
                         ("Remover espaços","rem")]:
            Radio(f, text=txt, variable=self._v_esp, value=val, bg=BG3).pack(anchor="w", padx=6)
        FlatBtn(f, text="▶  Aplicar Espaços", cor=ACCENT_O,
                padx=10, pady=5, command=self._op_esp).pack(fill="x", pady=6)

        sep(f)

        # Inserir
        secao(f, "Inserir Texto", ACCENT_P)
        g1 = tk.Frame(f, bg=BG3); g1.pack(fill="x", pady=2)
        lbl(g1,"Texto:", bg=BG3, width=7, anchor="w").pack(side="left")
        self._e_ins = FlatEntry(g1, bg=CARD); self._e_ins.pack(side="left",fill="x",expand=True,ipady=3)
        self._v_ins = tk.StringVar(value="ini")
        r = tk.Frame(f, bg=BG3); r.pack(fill="x", pady=2)
        for txt, val in [("Início","ini"),("Final","fim"),("Posição N","pos")]:
            Radio(r, text=txt, variable=self._v_ins, value=val, bg=BG3).pack(side="left", padx=4)
        g2 = tk.Frame(f, bg=BG3); g2.pack(fill="x", pady=2)
        lbl(g2,"Posição N:", bg=BG3, width=9, anchor="w").pack(side="left")
        self._e_ins_n = FlatEntry(g2, bg=CARD, width=6); self._e_ins_n.insert(0,"0")
        self._e_ins_n.pack(side="left", ipady=3)
        FlatBtn(f, text="▶  Inserir Texto", cor=ACCENT_P,
                padx=10, pady=5, command=self._op_ins).pack(fill="x", pady=6)

    # ── ABA FORMATO ───────────────────────────────────────────

    def _aba_formato(self, nb):
        f = self._frame_aba(nb, "Formato")

        # Extensão
        secao(f, "Alterar Extensão", ACCENT_C)
        r = tk.Frame(f, bg=BG3); r.pack(fill="x", pady=4)
        lbl(r,"De:", bg=BG3, width=4, anchor="w").pack(side="left")
        self._e_ext_de = FlatEntry(r, bg=CARD, width=9); self._e_ext_de.insert(0,".jpeg")
        self._e_ext_de.pack(side="left", ipady=3, padx=(0,8))
        lbl(r,"Para:", bg=BG3, width=5, anchor="w").pack(side="left")
        self._e_ext_pa = FlatEntry(r, bg=CARD, width=9); self._e_ext_pa.insert(0,".jpg")
        self._e_ext_pa.pack(side="left", ipady=3)
        FlatBtn(f, text="▶  Alterar Extensão", cor=ACCENT_C,
                padx=10, pady=5, command=self._op_ext).pack(fill="x", pady=6)

        sep(f)

        # Data
        secao(f, "Adicionar Data ao Nome", ACCENT_G)
        self._v_data = tk.StringVar(value="hoje")
        for txt, val in [("Data de hoje","hoje"),
                         ("Data de modificação","mod"),
                         ("Ano-Mês de modificação","anomes")]:
            Radio(f, text=txt, variable=self._v_data, value=val, bg=BG3).pack(anchor="w", padx=6)
        self._v_dpos = tk.StringVar(value="fim")
        r2 = tk.Frame(f, bg=BG3); r2.pack(fill="x", pady=4)
        lbl(r2,"Posição:", bg=BG3, width=8, anchor="w").pack(side="left")
        Radio(r2, text="Início", variable=self._v_dpos, value="ini", bg=BG3).pack(side="left")
        Radio(r2, text="Final", variable=self._v_dpos, value="fim", bg=BG3).pack(side="left", padx=8)
        FlatBtn(f, text="▶  Adicionar Data", cor=ACCENT_G,
                padx=10, pady=5, command=self._op_data).pack(fill="x", pady=6)

        sep(f)

        # Remover chars
        secao(f, "Remover Caracteres", ACCENT_R)
        self._v_rem = tk.StringVar(value="chars")
        for txt, val in [("Caracteres específicos:","chars"),
                         ("Caracteres especiais (só letras/nº/_-)","esp"),
                         ("Todos os números","nums"),
                         ("N caracteres do início","ini"),
                         ("N caracteres do final","fim")]:
            Radio(f, text=txt, variable=self._v_rem, value=val, bg=BG3).pack(anchor="w", padx=6)
        g = tk.Frame(f, bg=BG3); g.pack(fill="x", pady=4)
        lbl(g,"Chars / N:", bg=BG3, width=9, anchor="w").pack(side="left")
        self._e_rem = FlatEntry(g, bg=CARD, width=14); self._e_rem.pack(side="left", ipady=3)
        FlatBtn(f, text="▶  Remover Caracteres", cor=ACCENT_R,
                padx=10, pady=5, command=self._op_rem).pack(fill="x", pady=6)

    # ── ABA AVANÇADO ──────────────────────────────────────────

    def _aba_avancado(self, nb):
        f = self._frame_aba(nb, "Avançado")

        # Regex
        secao(f, "Expressão Regular (Regex)", ACCENT_P)
        lbl(f,"Padrão:", bg=BG3).pack(anchor="w", pady=(2,0))
        self._e_rx_p = FlatEntry(f, bg=CARD); self._e_rx_p.insert(0,r"(\d+)_foto")
        self._e_rx_p.pack(fill="x", ipady=4, pady=2)
        lbl(f,"Substituto (\\1 = grupo 1):", bg=BG3).pack(anchor="w", pady=(4,0))
        self._e_rx_s = FlatEntry(f, bg=CARD); self._e_rx_s.insert(0,r"foto_\1")
        self._e_rx_s.pack(fill="x", ipady=4, pady=2)
        FlatBtn(f, text="▶  Aplicar Regex", cor=ACCENT_P,
                padx=10, pady=5, command=self._op_rx).pack(fill="x", pady=6)

        sep(f)

        # Por .txt
        secao(f, "Renomear por Lista .txt", ACCENT_C)
        lbl(f,"1 nome por linha, na ordem da lista abaixo", cor=TXT3,
            bg=BG3, font=("Consolas",8)).pack(anchor="w")
        r = tk.Frame(f, bg=BG3); r.pack(fill="x", pady=4)
        self._e_txt = FlatEntry(r, bg=CARD); self._e_txt.pack(side="left",fill="x",expand=True,ipady=3)
        FlatBtn(r, text="…", cor=ACCENT, padx=8, pady=3,
                command=self._pick_txt).pack(side="left", padx=2)
        FlatBtn(f, text="▶  Aplicar por .txt", cor=ACCENT_C,
                padx=10, pady=5, command=self._op_txt).pack(fill="x", pady=6)

        sep(f)

        # Desfazer
        secao(f, "Desfazer", ACCENT_Y)
        lbl(f,"Reverte a última operação realizada", cor=TXT3,
            bg=BG3, font=("Consolas",8)).pack(anchor="w", pady=2)
        FlatBtn(f, text="↩  Desfazer Última Operação", cor=ACCENT_Y,
                padx=10, pady=5, command=self._desfazer).pack(fill="x", pady=4)

    # ── PAINEL DIREITO ────────────────────────────────────────

    def _painel_dir(self, parent):
        f = tk.Frame(parent, bg=BG2)
        f.grid(row=0, column=1, sticky="nsew")
        f.rowconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)
        f.columnconfigure(0, weight=1)

        # ── Lista de arquivos ──
        top = tk.Frame(f, bg=BG2)
        top.grid(row=0, column=0, sticky="nsew", pady=(0,4))
        top.rowconfigure(1, weight=1)
        top.columnconfigure(0, weight=1)

        # Header lista
        hf = tk.Frame(top, bg=BG3, pady=6, padx=10)
        hf.grid(row=0, column=0, sticky="ew")
        tk.Frame(hf, bg=ACCENT, width=3).pack(side="left", fill="y", padx=(0,6))
        self._lbl_qtd = tk.Label(hf, text="ARQUIVOS  ( 0 )", font=FNB,
                                 fg=TXT2, bg=BG3)
        self._lbl_qtd.pack(side="left")
        FlatBtn(hf, text="↺ Recarregar", cor=CARD2, padx=8, pady=2,
                command=self._carregar).pack(side="right")

        # Treeview arquivos
        s = ttk.Style()
        s.configure("F.Treeview", background=CARD, foreground=TXT,
                    fieldbackground=CARD, rowheight=22, font=FNS, borderwidth=0)
        s.configure("F.Treeview.Heading", background=BG3, foreground=TXT2, font=FNB)
        s.map("F.Treeview", background=[("selected",CARD2)], foreground=[("selected",TXT)])

        tf = tk.Frame(top, bg=BG2)
        tf.grid(row=1, column=0, sticky="nsew", padx=2)
        tf.rowconfigure(0, weight=1); tf.columnconfigure(0, weight=1)

        self._tree = ttk.Treeview(tf, style="F.Treeview",
                                  columns=("nome","ext","tam","pasta"),
                                  show="headings", selectmode="extended")
        for col, txt, w in [("nome","Nome",260),("ext","Ext",60),
                             ("tam","Tamanho",80),("pasta","Pasta",140)]:
            self._tree.heading(col, text=txt)
            self._tree.column(col, width=w)
        self._tree.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(tf, orient="vertical", command=self._tree.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self._tree.configure(yscrollcommand=sb.set)

        # ── Prévia ──
        bot = tk.Frame(f, bg=BG2)
        bot.grid(row=1, column=0, sticky="nsew")
        bot.rowconfigure(1, weight=1)
        bot.columnconfigure(0, weight=1)

        # Header prévia
        hf2 = tk.Frame(bot, bg=BG3, pady=6, padx=10)
        hf2.grid(row=0, column=0, sticky="ew")
        tk.Frame(hf2, bg=ACCENT_G, width=3).pack(side="left", fill="y", padx=(0,6))
        tk.Label(hf2, text="PRÉVIA", font=FNB, fg=TXT2, bg=BG3).pack(side="left")
        self._lbl_prev = tk.Label(hf2, text="nenhuma operação selecionada",
                                  font=FNS, fg=TXT3, bg=BG3)
        self._lbl_prev.pack(side="left", padx=8)

        # Botões de ação
        FlatBtn(hf2, text="✖ Limpar", cor=CARD2, padx=8, pady=2,
                command=self._limpar_prev).pack(side="right", padx=4)
        self._btn_conf = FlatBtn(hf2, text="✔  CONFIRMAR E RENOMEAR",
                                 cor=ACCENT_G, padx=12, pady=4,
                                 font=FNB, command=self._confirmar)
        self._btn_conf.pack(side="right", padx=4)

        # Treeview prévia
        pf = tk.Frame(bot, bg=BG2)
        pf.grid(row=1, column=0, sticky="nsew", padx=2, pady=2)
        pf.rowconfigure(0, weight=1); pf.columnconfigure(0, weight=1)

        self._prev = ttk.Treeview(pf, style="F.Treeview",
                                  columns=("antes","depois"),
                                  show="headings")
        self._prev.heading("antes", text="ANTES")
        self._prev.heading("depois", text="DEPOIS")
        self._prev.column("antes", width=300)
        self._prev.column("depois", width=300)
        self._prev.grid(row=0, column=0, sticky="nsew")
        sb2 = ttk.Scrollbar(pf, orient="vertical", command=self._prev.yview)
        sb2.grid(row=0, column=1, sticky="ns")
        self._prev.configure(yscrollcommand=sb2.set)
        self._prev.tag_configure("ok",  foreground=ACCENT_G)
        self._prev.tag_configure("err", foreground=ACCENT_R)

    def _rodape(self):
        rod = tk.Frame(self, bg=BG2, pady=5)
        rod.pack(fill="x")
        tk.Frame(rod, bg=BORDER, height=1).pack(fill="x")
        inner = tk.Frame(rod, bg=BG2, pady=5, padx=14)
        inner.pack(fill="x")
        self._lbl_st = tk.Label(inner, text="Selecione uma pasta e clique em Carregar.",
                                font=FNS, fg=TXT2, bg=BG2)
        self._lbl_st.pack(side="left")
        tk.Label(inner, text="Criado e desenvolvido por André Luiz — Nº 10439",
                 font=("Consolas",8), fg=TXT3, bg=BG2).pack(side="right")

    # ── OPERAÇÕES ─────────────────────────────────────────────

    def _op_pre(self):
        self._preview(g_prefixo(self._arqs, self._e_pre.get(), self._e_suf.get()),
                      "Prefixo/Sufixo")

    def _op_seq(self):
        try:
            ini = int(self._e_seq_ini.get())
            zer = int(self._e_seq_zer.get())
        except ValueError:
            return self._err("Início e Zeros devem ser números.")
        self._preview(g_seq(self._arqs, self._e_seq_base.get(), ini, zer), "Sequência")

    def _op_sub(self):
        b = self._e_bus.get()
        if not b: return self._err("Preencha o campo Buscar.")
        self._preview(g_subst(self._arqs, b, self._e_tro.get()), f"Substituir '{b}'")

    def _op_caixa(self):
        self._preview(g_caixa(self._arqs, self._v_caixa.get()), "Caixa")

    def _op_esp(self):
        self._preview(g_espacos(self._arqs, self._v_esp.get()), "Espaços")

    def _op_ins(self):
        txt = self._e_ins.get()
        if not txt: return self._err("Preencha o texto a inserir.")
        pos = self._v_ins.get()
        n = 0
        if pos == "pos":
            try: n = int(self._e_ins_n.get())
            except: return self._err("Posição N deve ser número.")
        self._preview(g_inserir(self._arqs, txt, pos, n), "Inserir texto")

    def _op_ext(self):
        de = self._e_ext_de.get().strip()
        pa = self._e_ext_pa.get().strip()
        if not de or not pa: return self._err("Preencha os dois campos de extensão.")
        self._preview(g_ext(self._arqs, de, pa), f"Extensão {de}→{pa}")

    def _op_data(self):
        self._preview(g_data(self._arqs, self._v_data.get(), self._v_dpos.get()), "Data")

    def _op_rem(self):
        modo = self._v_rem.get()
        val  = self._e_rem.get()
        qtd  = 0
        if modo in ("ini","fim"):
            try: qtd = int(val)
            except: return self._err("Digite um número em Chars / N.")
        self._preview(g_remover(self._arqs, modo, val, qtd), "Remover chars")

    def _op_rx(self):
        pad = self._e_rx_p.get().strip()
        if not pad: return self._err("Preencha o padrão regex.")
        pares = g_regex(self._arqs, pad, self._e_rx_s.get())
        if pares is None: return self._err("Regex inválida!")
        self._preview(pares, "Regex")

    def _op_txt(self):
        p = self._e_txt.get().strip()
        if not os.path.exists(p): return self._err("Arquivo .txt não encontrado.")
        with open(p,"r",encoding="utf-8") as f:
            novos = [l.strip() for l in f if l.strip()]
        if len(novos) != len(self._arqs):
            return self._err(f"Incompatível: {len(self._arqs)} arquivos, {len(novos)} nomes no .txt")
        pares = []
        for a, novo in zip(self._arqs, novos):
            ext = Path(a["nome"]).suffix
            if not Path(novo).suffix: novo += ext
            pares.append((a["nome"], novo))
        self._preview(pares, "Por .txt")

    # ── CONFIRMAR / DESFAZER ──────────────────────────────────

    def _confirmar(self):
        if not self._pares:
            return messagebox.showwarning("Atenção","Nenhuma prévia. Escolha uma operação.")
        if not messagebox.askyesno("Confirmar",
                f"Renomear {len(self._pares)} arquivo(s)?\n\nPoderá desfazer depois."):
            return
        ok, err, log = executar(self._dir.get(), self._pares)
        salvar_log("rename", self._pares, self._dir.get())

        for i in self._prev.get_children(): self._prev.delete(i)
        for st, a, d in log:
            icone = "✅" if st=="ok" else "❌"
            self._prev.insert("","end", values=(a, f"{icone} {d}"),
                              tags=("ok" if st=="ok" else "err",))

        self._st(f"✅ Concluído!  {ok} renomeados  |  {err} erro(s).", ACCENT_G)
        self._pares = []
        self._carregar()

    def _desfazer(self):
        if not os.path.exists(LOG_FILE):
            return messagebox.showinfo("Desfazer","Nenhum log encontrado.")
        try:
            with open(LOG_FILE,"r",encoding="utf-8") as f: log = json.load(f)
        except:
            return messagebox.showerror("Erro","Log corrompido.")
        if not log:
            return messagebox.showinfo("Desfazer","Log vazio.")

        ultima = log[-1]
        if not messagebox.askyesno("Desfazer",
                f"Desfazer: {ultima['op']}\n{ultima['data']}\n{len(ultima['arqs'])} arquivo(s)?"): return

        d = ultima.get("dir","")
        rev = 0
        for item in reversed(ultima["arqs"]):
            cb = os.path.join(d, item["d"])
            ca = os.path.join(d, item["a"])
            try:
                if os.path.exists(cb) and not os.path.exists(ca):
                    os.rename(cb, ca); rev += 1
            except: pass
        log.pop()
        with open(LOG_FILE,"w",encoding="utf-8") as f:
            json.dump(log, f, indent=2, ensure_ascii=False)
        self._st(f"↩  {rev} arquivo(s) revertido(s).", ACCENT_Y)
        self._carregar()

    # ── HELPERS ───────────────────────────────────────────────

    def _abrir_dir(self):
        d = filedialog.askdirectory()
        if d:
            self._dir.set(d)
            self._carregar()

    def _pick_txt(self):
        p = filedialog.askopenfilename(filetypes=[("Text","*.txt")])
        if p:
            self._e_txt.delete(0,"end")
            self._e_txt.insert(0,p)

    def _carregar(self):
        d = self._dir.get().strip()
        if not d or not os.path.isdir(d):
            return self._err("Pasta inválida.")
        ext = self._ext.get().strip() or None
        self._arqs = listar_arquivos(d, ext, self._rec.get())
        for i in self._tree.get_children(): self._tree.delete(i)
        for a in self._arqs:
            self._tree.insert("","end",
                values=(a["nome"], Path(a["nome"]).suffix,
                        fmt_tam(a["tamanho"]), a["pasta"]))
        self._lbl_qtd.config(text=f"ARQUIVOS  ( {len(self._arqs)} )")
        self._limpar_prev()
        self._st(f"✅  {len(self._arqs)} arquivo(s) carregados  —  {d}", ACCENT_G)

    def _preview(self, pares, op):
        if not self._arqs: return self._err("Carregue os arquivos primeiro.")
        if not pares: return self._err(f"'{op}': nenhum arquivo afetado.")
        self._pares = pares
        for i in self._prev.get_children(): self._prev.delete(i)
        for a, d in pares:
            self._prev.insert("","end", values=(a,d), tags=("ok",))
        self._lbl_prev.config(text=f"{len(pares)} arquivo(s) → clique em CONFIRMAR")
        self._st(f"Prévia: {op}  —  {len(pares)} arquivo(s). Confirme para aplicar.", ACCENT_Y)

    def _limpar_prev(self):
        for i in self._prev.get_children(): self._prev.delete(i)
        self._pares = []
        self._lbl_prev.config(text="nenhuma operação selecionada")

    def _st(self, msg, cor=TXT2):
        self._lbl_st.config(text=msg, fg=cor)

    def _err(self, msg):
        self._st(f"⚠  {msg}", ACCENT_R)
        messagebox.showwarning("Atenção", msg)


# ══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    try:
        Renomeador().mainloop()
    except KeyboardInterrupt:
        pass
