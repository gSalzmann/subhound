"""
Subhound – fareja e baixa legendas para os vídeos de uma pasta, consultando
vários provedores (OpenSubtitles, SubDL, SubSource, Legendas.net e Gestdown),
além de extrair as legendas que já vêm embutidas no próprio vídeo.

A janela é uma página (ui/index.html) exibida pelo pywebview, que usa o
WebView2 do Windows. Este arquivo liga a página ao núcleo em Python.

Requer:  pip install pywebview

Opções de linha de comando:
  --lang pt|en        força o idioma da interface (o padrão é o do Windows)
  --atalho [pasta]    cria o atalho "Subhound" na Área de Trabalho (ou na pasta) e sai
  --autoteste <arq>   abre a janela, grava em <arq> o que foi carregado e fecha (usado pelo build)
"""

import ctypes
import json
import os
import subprocess
import sys
import time
import webbrowser
from ctypes import wintypes
from pathlib import Path

# No Subhound.exe (PyInstaller) os arquivos da interface ficam na pasta temporária _MEIPASS.
CONGELADO = bool(getattr(sys, "frozen", False))
AQUI = Path(getattr(sys, "_MEIPASS", "") or Path(__file__).resolve().parent)
sys.path.insert(0, str(AQUI))

import ajustes  # noqa: E402
import nucleo  # noqa: E402

# Idioma da interface: o do Windows; --lang pt / --lang en força um deles (para testes).
if "--lang" in sys.argv[:-1]:
    nucleo.definir_lingua(sys.argv[sys.argv.index("--lang") + 1].lower()[:2])
t = nucleo.t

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
        t("Falta instalar um componente.\n\nAbra o Prompt de Comando e execute:\n\n"
          "    python -m pip install pywebview\n\ndepois abra o programa de novo.",
          "A component is missing.\n\nOpen the Command Prompt and run:\n\n"
          "    python -m pip install pywebview\n\nthen open the program again."))
    sys.exit(1)

TITULO = "Subhound"
ICONE = AQUI / "ui" / "icone.ico"
CORES_JANELA = {"escuro": "#0E1014", "claro": "#F4F5F8"}
SITES_PERMITIDOS = ("https://www.opensubtitles.com/", "https://opensubtitles.com/",
                    "https://subdl.com/", "https://legendas.net/", "https://subsource.net/",
                    f"https://github.com/{nucleo.REPOSITORIO}/")
# Os fps que o ajuste de sincronia aceita (a legenda foi feita para um, o vídeo tem outro).
FPS_VALIDOS = (23.976, 24.0, 25.0, 29.97, 30.0)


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
        self._originais = {}      # legenda -> bytes de antes do primeiro ajuste de sincronia (para desfazer)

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
        c["lingua"] = nucleo.LINGUA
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
            elif provedor == "original":
                p = nucleo.ArquivoOriginal()
            else:
                return {"ok": False, "erro": t("Provedor desconhecido.", "Unknown provider.")}
            return {"ok": True, "mensagem": p.testar()}
        except nucleo.ErroAPI as e:
            return {"ok": False, "erro": str(e)}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "erro": t(f"Erro inesperado: {e}", f"Unexpected error: {e}")}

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
            return {"ok": False, "erro": t("Escolha a pasta com seus vídeos.", "Choose the folder with your videos.")}
        if not Path(pasta).is_dir():
            return {"ok": False, "erro": t(f"Pasta não encontrada: {pasta}", f"Folder not found: {pasta}")}
        try:
            itens, cortou = nucleo.listar_videos(pasta, bool(subpastas))
        except OSError as e:
            return {"ok": False, "erro": t(f"Não consegui ler a pasta: {e.strerror or e}", f"Could not read the folder: {e.strerror or e}")}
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
            return {"ok": False, "erro": t("Este provedor não está mais ativo.", "This provider is no longer active.")}
        idioma = idioma or nucleo.PADROES["idioma"]
        chave = (int(i), idioma)
        try:
            opcoes, obra = nucleo.buscar_em_um(p, self._video(i), idioma, self._obras.get(chave))
        except nucleo.ErroAPI as e:
            return {"ok": False, "erro": str(e)}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "erro": t(f"Erro inesperado: {e}", f"Unexpected error: {e}")}
        if obra is not None:
            self._obras[chave] = obra       # pista para os provedores consultados em seguida
        return {"ok": True, "opcoes": opcoes,
                "obra": {"poster": obra.get("poster"), "titulo": obra.get("titulo")} if obra else None}

    def baixar(self, i, provedor, ref, idioma):
        p = self._obter_provedores().get(provedor)
        if p is None:
            return {"ok": False, "erro": t("Este provedor não está mais ativo. Busque de novo.",
                              "This provider is no longer active. Search again.")}
        if provedor == "opensubtitles" and not p.api_key:
            return {"ok": False, "sem_chave": True,
                    "erro": t("Para baixar do OpenSubtitles é preciso informar a chave de API.",
                              "Downloading from OpenSubtitles requires an API key.")}
        try:
            video = self._video(i)
            info = nucleo.interpretar_nome(video.stem)
            c = self._config()
            if provedor == "original":
                conteudo, ext, extra = p.obter(ref, video, info, self._progresso(i, ref))
            else:
                conteudo, ext, extra = p.obter(ref, video, info)
            origem = ""
            if c["converter_utf8"]:     # acentos certos em TVs e players: sempre UTF-8 com BOM
                conteudo, origem = ajustes.para_utf8(conteudo, ext, idioma)
            # o nome segue as opções de Download, venha a legenda de um provedor ou de dentro do vídeo
            destino = nucleo.destino_legenda(video, idioma, ext, c["idioma_no_nome"], c["substituir"])
            nucleo.gravar_legenda(destino, conteudo)
            self._originais.pop(str(destino), None)
        except nucleo.ErroAPI as e:
            return {"ok": False, "erro": str(e), "cota": self._cota(p, False)}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "erro": t(f"Erro inesperado: {e}", f"Unexpected error: {e}")}
        self._videos[int(i)]["tem_legenda"] = True
        return {"ok": True, "arquivo": destino.name, "provedor": provedor,
                "cota": self._cota(p, False), "aviso": extra.get("aviso"),
                "convertida": origem not in ("", "utf-8", "utf-8-sig")}

    def _progresso(self, i, ref):
        """Avisa a página do andamento de uma extração demorada (o vídeo inteiro precisa ser lido)."""
        opcao = json.dumps("original:" + str(ref).partition(":")[0])
        ultimo = [time.time()]

        def avisar(fracao):
            if time.time() - ultimo[0] < 0.4 or not self._janela:
                return
            ultimo[0] = time.time()
            try:
                self._janela.evaluate_js(f"progressoExtracao({int(i)}, {opcao}, {int(fracao * 100)})")
            except Exception:  # noqa: BLE001 - o andamento é só informativo
                pass
        return avisar

    # ---------- sincronia ----------

    @staticmethod
    def _explicar_ajuste(erro):
        return {
            "formato": t("Só dá para ajustar a sincronia de legendas .srt, .vtt, .ass e .ssa.",
                         "Sync can only be adjusted in .srt, .vtt, .ass and .ssa subtitles."),
            "sem_tempos": t("Não encontrei os horários das falas nesta legenda.",
                            "Could not find the timings of the lines in this subtitle."),
            "texto": t("Este arquivo não parece uma legenda de texto.", "This file does not look like a text subtitle."),
        }.get(str(erro), str(erro))

    def _legenda(self, i, nome):
        """O arquivo de legenda `nome` ao lado do vídeo i (só aceita os que a lista mostra)."""
        arq = next((a for a in nucleo.legendas_do_video(self._video(i)) if a.name == nome), None)
        if arq is None:
            raise nucleo.ErroAPI(t("A legenda não está mais na pasta.", "The subtitle is no longer in the folder."))
        return arq

    def _ler_legenda(self, arq):
        if arq.stat().st_size > ajustes.TAMANHO_MAXIMO:
            raise ajustes.ErroAjuste("texto")
        lido = ajustes.decodificar(arq.read_bytes(), self._config()["idioma"].split(",")[0])
        if lido is None:
            raise ajustes.ErroAjuste("texto")
        return lido

    def legendas(self, i):
        """As legendas ao lado do vídeo, com o número de falas e o início da primeira."""
        itens = []
        for arq in nucleo.legendas_do_video(self._video(i)):
            item = {"nome": arq.name, "ajustada": str(arq) in self._originais}
            try:
                texto, _ = self._ler_legenda(arq)
                item.update(ajustes.resumo(texto, arq.suffix), ajustavel=True)
                if not item["falas"]:
                    raise ajustes.ErroAjuste("sem_tempos")
            except (OSError, ajustes.ErroAjuste) as e:
                item.update(ajustavel=False, motivo=self._explicar_ajuste(e) if isinstance(e, ajustes.ErroAjuste) else str(e))
            itens.append(item)
        return {"ok": True, "legendas": itens}

    def ajustar_legenda(self, i, nome, deslocamento_ms, fps_legenda, fps_video):
        """Adianta/atrasa (ms; positivo = a legenda aparece depois) e converte a taxa de quadros."""
        try:
            arq = self._legenda(i, nome)
            deslocamento = float(deslocamento_ms or 0)
            de, para = float(fps_legenda or 0), float(fps_video or 0)
            if abs(deslocamento) > 3600000 or (de or para) and (de not in FPS_VALIDOS or para not in FPS_VALIDOS):
                return {"ok": False, "erro": t("Ajuste fora do intervalo aceito.", "Adjustment out of the accepted range.")}
            original = arq.read_bytes()
            texto, codificacao = self._ler_legenda(arq)
            novo, falas = ajustes.ajustar(texto, arq.suffix, deslocamento, de / para if de and para else 1.0)
            nucleo.gravar_legenda(arq, ajustes.codificar(novo, codificacao, self._config()["converter_utf8"]))
            self._originais.setdefault(str(arq), original)
            return {"ok": True, "falas": falas, **ajustes.resumo(novo, arq.suffix)}
        except ajustes.ErroAjuste as e:
            return {"ok": False, "erro": self._explicar_ajuste(e)}
        except (nucleo.ErroAPI, OSError, ValueError) as e:
            return {"ok": False, "erro": str(e)}

    def desfazer_ajuste(self, i, nome):
        """Volta a legenda ao que era antes do primeiro ajuste feito nesta sessão."""
        try:
            arq = self._legenda(i, nome)
            original = self._originais.get(str(arq))
            if original is None:
                return {"ok": False, "erro": t("Não há ajuste para desfazer.", "There is no adjustment to undo.")}
            nucleo.gravar_legenda(arq, original)
            del self._originais[str(arq)]
            texto, _ = self._ler_legenda(arq)
            return {"ok": True, **ajustes.resumo(texto, arq.suffix)}
        except (ajustes.ErroAjuste, nucleo.ErroAPI, OSError) as e:
            return {"ok": False, "erro": self._explicar_ajuste(e) if isinstance(e, ajustes.ErroAjuste) else str(e)}

    # ---------- versão nova ----------

    def versao_nova(self):
        """Consulta o GitHub (a página só chama isto com a opção ligada)."""
        try:
            return {"ok": True, "nova": nucleo.versao_nova()}
        except Exception as e:  # noqa: BLE001 - o aviso é só informativo
            return {"ok": False, "erro": str(e)}

    # ---------- limites de download ----------

    @staticmethod
    def _cota(p, consultar):
        try:
            return p.cota(consultar)
        except Exception as e:  # noqa: BLE001 - o limite é só informativo: nunca derruba um download
            print("cota:", e)
            return None

    def cota(self, provedor):
        """O limite de downloads de UM provedor. A página chama uma vez por provedor, em paralelo."""
        p = self._obter_provedores().get(provedor)
        cota = self._cota(p, True) if p is not None else None
        return {"ok": cota is not None, "cota": cota}


def criar_atalho(pasta=None):
    """Cria o atalho "Subhound" (com o ícone do programa) na Área de Trabalho ou na
    pasta informada. Uso:  python subhound.pyw --atalho [pasta]"""
    if CONGELADO:       # o atalho aponta para o próprio Subhound.exe, que já traz o ícone
        alvo, argumentos, icone = sys.executable, "", sys.executable
        trabalho = str(Path(sys.executable).parent)
    else:
        pythonw = Path(sys.executable).with_name("pythonw.exe")
        alvo = str(pythonw if pythonw.exists() else sys.executable)
        argumentos, icone, trabalho = f'"{AQUI / "subhound.pyw"}"', str(ICONE), str(AQUI)
    ambiente = dict(os.environ, SUBHOUND_ALVO=alvo, SUBHOUND_ARGS=argumentos, SUBHOUND_DIR=trabalho,
                    SUBHOUND_ICO=icone, SUBHOUND_DESTINO=str(Path(pasta).resolve()) if pasta else "")
    comando = ("$d = $env:SUBHOUND_DESTINO; if (-not $d) { $d = [Environment]::GetFolderPath('Desktop') }; "
               "$s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'Subhound.lnk')); "
               "$s.TargetPath = $env:SUBHOUND_ALVO; $s.Arguments = $env:SUBHOUND_ARGS; "
               "$s.WorkingDirectory = $env:SUBHOUND_DIR; $s.IconLocation = $env:SUBHOUND_ICO; "
               "$s.Description = 'Subhound'; $s.Save(); $s.FullName")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", comando], env=ambiente,
                       capture_output=True, text=True, creationflags=0x08000000)
    ok = r.returncode == 0 and bool(r.stdout.strip())
    texto = (t("Atalho criado:", "Shortcut created:") + " " + r.stdout.strip() if ok
             else t("Não foi possível criar o atalho.", "Could not create the shortcut.") + " " + r.stderr.strip())
    print(texto)
    if CONGELADO:       # o .exe não tem console: avisa numa caixa de mensagem
        caixa(texto, 0x40 if ok else 0x10)
    return ok


def caixa(texto, opcoes=0x40):
    """Caixa de mensagem do Windows; devolve o botão escolhido (6 = Sim)."""
    return ctypes.windll.user32.MessageBoxW(None, texto, "Subhound", opcoes)


def conferir_webview2(perguntar=True):
    """A janela é desenhada pelo WebView2 (vem no Windows 11 e junto com o Edge). Sem ele o
    pywebview cairia no motor do Internet Explorer, que não abre esta interface."""
    try:
        from webview.platforms import winforms
        if winforms.renderer == "edgechromium":
            return True
    except Exception as e:  # não deu para saber: segue e deixa o pywebview decidir
        print("conferir_webview2:", e)
        return True
    if not perguntar:
        return False
    sim = caixa(t("O Subhound precisa do Microsoft Edge WebView2, que não foi encontrado neste computador.\n\n"
                  "Abrir a página da Microsoft para baixá-lo?",
                  "Subhound needs Microsoft Edge WebView2, which was not found on this computer.\n\n"
                  "Open Microsoft's page to download it?"), 0x34) == 6      # Sim/Não + aviso
    if sim:
        webbrowser.open("https://developer.microsoft.com/microsoft-edge/webview2/")
    return False


def autoteste(janela, arquivo):
    """Espera a página ficar pronta, grava em `arquivo` o que foi carregado e fecha a janela."""
    import time
    dados = {"ok": False}
    try:
        for _ in range(160):
            if janela.evaluate_js("document.body.classList.contains('pronto')"):
                break
            time.sleep(0.25)
        for _ in range(60):     # os limites de download chegam logo depois, um provedor por vez
            if janela.evaluate_js("!!S.provIds && comLimite().every(id => S.cotas[id] && !S.cotas[id].carregando)"):
                break
            time.sleep(0.25)
        dados = janela.evaluate_js(
            "({ok: document.body.classList.contains('pronto'), titulo: document.title, lingua: LINGUA,"
            " lang: document.documentElement.lang, versao: S.cfg.versao, config: S.cfg.arquivo_config,"
            " botao: (document.querySelector('#heroi button, #rodape button') || {}).innerText || '',"
            " logo: !!document.querySelector('.logo .marca-svg'), motor: navigator.userAgent, provedores: S.provIds,"
            " limites: [...document.querySelectorAll('#cotas .cota')].map(e => e.innerText.trim())})")
    except Exception as e:  # noqa: BLE001
        dados = {"ok": False, "erro": str(e)}
    dados["portatil"] = nucleo.PORTATIL
    try:                # a internet funciona de dentro do programa? (o Gestdown não exige conta)
        dados["rede"] = nucleo.Gestdown().testar()
    except Exception as e:  # noqa: BLE001
        dados["rede"] = f"FALHOU: {e}"
    Path(arquivo).write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    janela.destroy()


def main():
    if "--atalho" in sys.argv:
        resto = sys.argv[sys.argv.index("--atalho") + 1:]
        sys.exit(0 if criar_atalho(resto[0] if resto else None) else 1)
    try:  # faz a barra de tarefas mostrar o ícone do app, não o do Python
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("gSalzmann.Subhound")
    except Exception:
        pass
    em_teste = "--autoteste" in sys.argv[:-1]
    if not conferir_webview2(perguntar=not em_teste):
        if em_teste:
            Path(sys.argv[sys.argv.index("--autoteste") + 1]).write_text(
                json.dumps({"ok": False, "erro": "WebView2 não encontrado"}), encoding="utf-8")
        sys.exit(1)
    api = Api()
    tema = api._tema()
    janela = webview.create_window(
        TITULO, url=str(AQUI / "ui" / "index.html"), js_api=api,
        width=1220, height=780, min_size=(940, 600),
        background_color=CORES_JANELA[tema], text_select=False)
    api._janela = janela
    janela.events.shown += lambda: estilizar_janela(janela, tema)
    if em_teste:
        webview.start(autoteste, (janela, sys.argv[sys.argv.index("--autoteste") + 1]))
    else:
        webview.start()


if __name__ == "__main__":
    main()
