"""
Subhound – fareja e baixa legendas para os vídeos de uma pasta, consultando
vários provedores (OpenSubtitles, SubDL, SubSource, Legendas.net e Gestdown).

A janela é uma página (ui/index.html) exibida pelo pywebview, que usa o
WebView2 do Windows. Este arquivo liga a página ao núcleo em Python.

Requer:  pip install pywebview
"""

import ctypes
import os
import subprocess
import sys
import webbrowser
from ctypes import wintypes
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import nucleo  # noqa: E402

nucleo.migrar_config_antiga()

# Aberto pelo pythonw não existe console: manda mensagens para um arquivo de log.
if sys.stderr is None or sys.stdout is None:
    nucleo.PASTA_CONFIG.mkdir(parents=True, exist_ok=True)
    _log = open(nucleo.PASTA_CONFIG / "erro.log", "w", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or _log
    sys.stderr = sys.stderr or _log

try:
    import webview
except ImportError:
    import tkinter
    from tkinter import messagebox
    tkinter.Tk().withdraw()
    messagebox.showerror(
        "Subhound",
        "Falta instalar um componente.\n\nAbra o Prompt de Comando e execute:\n\n"
        "    python -m pip install pywebview\n\ndepois abra o programa de novo.")
    sys.exit(1)

TITULO = "Subhound"
ICONE = AQUI / "ui" / "icone.ico"
CORES_JANELA = {"escuro": "#0E1014", "claro": "#F4F5F8"}
SITES_PERMITIDOS = ("https://www.opensubtitles.com/", "https://opensubtitles.com/",
                    "https://subdl.com/", "https://legendas.net/", "https://subsource.net/")


def estilizar_janela(janela, tema):
    """Pinta a barra de título do Windows na cor do app e aplica o ícone."""
    try:
        user32, dwm = ctypes.windll.user32, ctypes.windll.dwmapi
        try:
            hwnd = int(janela.native.Handle.ToInt64())
        except Exception:
            user32.FindWindowW.restype = wintypes.HWND
            hwnd = user32.FindWindowW(None, TITULO)
        if not hwnd:
            return
        hwnd = wintypes.HWND(hwnd)

        def atributo(numero, valor):
            v = ctypes.c_int(valor)
            dwm.DwmSetWindowAttribute(hwnd, numero, ctypes.byref(v), ctypes.sizeof(v))

        cor = CORES_JANELA.get(tema, CORES_JANELA["escuro"]).lstrip("#")
        colorref = int(cor[4:6] + cor[2:4] + cor[0:2], 16)   # 0x00BBGGRR
        atributo(20, 0 if tema == "claro" else 1)             # barra de título escura
        atributo(35, colorref)                                # cor da barra (Windows 11)
        atributo(34, colorref)                                # cor da borda

        if ICONE.exists():
            user32.LoadImageW.restype = wintypes.HANDLE
            user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT,
                                            wintypes.WPARAM, wintypes.LPARAM]
            for tipo, lado in ((1, 48), (0, 16)):             # ICON_BIG, ICON_SMALL
                h = user32.LoadImageW(None, str(ICONE), 1, lado, lado, 0x10)
                if h:
                    user32.SendMessageW(hwnd, 0x80, tipo, h)  # WM_SETICON
    except Exception as e:  # puramente estético: nunca deve derrubar o app
        print("estilizar_janela:", e)


class Api:
    """Métodos chamados pela página (window.pywebview.api.*)."""

    def __init__(self):
        self._cfg = nucleo.carregar_config()
        self._videos = []
        self._obras = {}          # (vídeo, idioma) -> obra identificada pelo OpenSubtitles
        self._provedores = None
        self._janela = None

    # ---------- internos ----------

    def _config(self):
        c = {**nucleo.PADROES, **self._cfg}
        if "filtro" not in self._cfg and self._cfg.get("ocultar_com_legenda"):
            c["filtro"] = "sem"
        if c["tema"] != "claro":
            c["tema"] = "escuro"
        return c

    def _obter_provedores(self):
        if self._provedores is None:
            self._cfg = {**self._cfg, **nucleo.carregar_config()}
            self._provedores = nucleo.criar_provedores(self._cfg)
        return self._provedores

    def _video(self, i):
        return self._videos[int(i)]["caminho"]

    def _tema(self):
        return self._config()["tema"]

    # ---------- estado e configurações ----------

    def estado(self):
        c = {k: v for k, v in self._config().items() if k in nucleo.PADROES}
        c["arquivo_config"] = str(nucleo.ARQ_CONFIG)
        c["versao"] = nucleo.APP_VERSION
        return c

    def salvar_config(self, dados):
        novo = {}
        for chave, valor in (dados or {}).items():
            padrao = nucleo.PADROES.get(chave)
            if chave == "pasta" or padrao is None:
                continue
            novo[chave] = bool(valor) if isinstance(padrao, bool) else str(valor)
        for chave in ("api_key", "usuario", "subdl_api_key", "subsource_api_key", "legendasnet_email"):
            if chave in novo:
                novo[chave] = novo[chave].strip()
        self._cfg = nucleo.salvar_config(novo)
        if any(k in novo for k in nucleo.CHAVES_CONTA):
            self._provedores = None
        if "tema" in novo and self._janela:
            estilizar_janela(self._janela, self._tema())
        return {"ok": True}

    def testar_provedor(self, provedor, dados):
        """Testa as credenciais digitadas na tela, mesmo antes de salvar."""
        d = {k: str(v or "") for k, v in (dados or {}).items()}
        try:
            if provedor == "opensubtitles":
                p = nucleo.OpenSubtitles(d.get("api_key"), d.get("usuario"), d.get("senha"))
            elif provedor == "subdl":
                p = nucleo.SubDL(d.get("subdl_api_key"))
            elif provedor == "legendasnet":
                p = nucleo.LegendasNet(d.get("legendasnet_email"), d.get("legendasnet_senha"))
            elif provedor == "subsource":
                p = nucleo.SubSource(d.get("subsource_api_key"))
            elif provedor == "gestdown":
                p = nucleo.Gestdown()
            else:
                return {"ok": False, "erro": "Provedor desconhecido."}
            return {"ok": True, "mensagem": p.testar()}
        except nucleo.ErroAPI as e:
            return {"ok": False, "erro": str(e)}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "erro": f"Erro inesperado: {e}"}

    # ---------- pasta ----------

    def escolher_pasta(self):
        inicial = self._cfg.get("pasta") or str(Path.home())
        tipo = getattr(getattr(webview, "FileDialog", None), "FOLDER", None)
        if tipo is None:
            tipo = webview.FOLDER_DIALOG
        escolha = self._janela.create_file_dialog(tipo, directory=inicial)
        if not escolha:
            return None
        return str(Path(escolha[0] if isinstance(escolha, (list, tuple)) else escolha))

    def listar(self, pasta, subpastas):
        pasta = (pasta or "").strip()
        if not pasta:
            return {"ok": False, "erro": "Escolha a pasta com seus vídeos."}
        if not Path(pasta).is_dir():
            return {"ok": False, "erro": f"Pasta não encontrada: {pasta}"}
        try:
            itens, cortou = nucleo.listar_videos(pasta, bool(subpastas))
        except OSError as e:
            return {"ok": False, "erro": f"Não consegui ler a pasta: {e.strerror or e}"}
        self._videos = itens
        self._obras = {}
        self._cfg = nucleo.salvar_config({"pasta": pasta, "subpastas": bool(subpastas)})
        videos = [{k: v for k, v in item.items() if k != "caminho"} | {"i": i}
                  for i, item in enumerate(itens)]
        return {"ok": True, "pasta": pasta, "videos": videos, "cortou": cortou}

    def mostrar_no_explorer(self, i):
        subprocess.Popen(["explorer", "/select,", str(self._video(i))])
        return {"ok": True}

    def abrir_link(self, url):
        if str(url).startswith(SITES_PERMITIDOS):
            webbrowser.open(url)
        return {"ok": True}

    # ---------- busca e download ----------

    def provedores(self):
        """Provedores ativos e configurados, na ordem em que a busca os consulta."""
        return list(self._obter_provedores())

    def buscar_em(self, i, idioma, provedor):
        """Busca em UM provedor. A página chama este método uma vez por provedor
        (em paralelo) e mostra cada resultado assim que ele chega."""
        p = self._obter_provedores().get(provedor)
        if p is None:
            return {"ok": False, "erro": "Este provedor não está mais ativo."}
        idioma = idioma or "pt-br"
        chave = (int(i), idioma)
        try:
            opcoes, obra = nucleo.buscar_em_um(p, self._video(i), idioma, self._obras.get(chave))
        except nucleo.ErroAPI as e:
            return {"ok": False, "erro": str(e)}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "erro": f"Erro inesperado: {e}"}
        if obra is not None:
            self._obras[chave] = obra       # pista para os provedores consultados em seguida
        return {"ok": True, "opcoes": opcoes,
                "obra": {"poster": obra.get("poster"), "titulo": obra.get("titulo")} if obra else None}

    def baixar(self, i, provedor, ref, idioma):
        p = self._obter_provedores().get(provedor)
        if p is None:
            return {"ok": False, "erro": "Este provedor não está mais ativo. Busque de novo."}
        if provedor == "opensubtitles" and not p.api_key:
            return {"ok": False, "sem_chave": True,
                    "erro": "Para baixar do OpenSubtitles é preciso informar a chave de API."}
        try:
            video = self._video(i)
            info = nucleo.interpretar_nome(video.stem)
            conteudo, ext, extra = p.obter(ref, video, info)
            c = self._config()
            destino = nucleo.destino_legenda(video, idioma, ext, c["idioma_no_nome"], c["substituir"])
            nucleo.gravar_legenda(destino, conteudo)
        except nucleo.ErroAPI as e:
            return {"ok": False, "erro": str(e)}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "erro": f"Erro inesperado: {e}"}
        self._videos[int(i)]["tem_legenda"] = True
        return {"ok": True, "arquivo": destino.name, "provedor": provedor,
                "restantes": extra.get("restantes"), "renova": extra.get("renova"), "aviso": extra.get("aviso")}


def criar_atalho(pasta=None):
    """Cria o atalho "Subhound" (com o ícone do programa) na Área de Trabalho ou na
    pasta informada. Uso:  python subhound.pyw --atalho [pasta]"""
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    ambiente = dict(os.environ,
                    SUBHOUND_PY=str(pythonw if pythonw.exists() else sys.executable),
                    SUBHOUND_APP=str(AQUI / "subhound.pyw"), SUBHOUND_DIR=str(AQUI), SUBHOUND_ICO=str(ICONE),
                    SUBHOUND_DESTINO=str(Path(pasta).resolve()) if pasta else "")
    comando = ("$d = $env:SUBHOUND_DESTINO; if (-not $d) { $d = [Environment]::GetFolderPath('Desktop') }; "
               "$s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'Subhound.lnk')); "
               "$s.TargetPath = $env:SUBHOUND_PY; $s.Arguments = '\"' + $env:SUBHOUND_APP + '\"'; "
               "$s.WorkingDirectory = $env:SUBHOUND_DIR; $s.IconLocation = $env:SUBHOUND_ICO; "
               "$s.Description = 'Subhound'; $s.Save(); $s.FullName")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", comando], env=ambiente,
                       capture_output=True, text=True, creationflags=0x08000000)
    if r.returncode == 0 and r.stdout.strip():
        print("Atalho criado:", r.stdout.strip())
        return True
    print("Não foi possível criar o atalho.", r.stderr.strip())
    return False


def main():
    if "--atalho" in sys.argv:
        resto = sys.argv[sys.argv.index("--atalho") + 1:]
        sys.exit(0 if criar_atalho(resto[0] if resto else None) else 1)
    try:  # faz a barra de tarefas mostrar o ícone do app, não o do Python
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("gSalzmann.Subhound")
    except Exception:
        pass
    api = Api()
    tema = api._tema()
    janela = webview.create_window(
        TITULO, url=str(AQUI / "ui" / "index.html"), js_api=api,
        width=1220, height=780, min_size=(940, 600),
        background_color=CORES_JANELA[tema], text_select=False)
    api._janela = janela
    janela.events.shown += lambda: estilizar_janela(janela, tema)
    webview.start()


if __name__ == "__main__":
    main()
