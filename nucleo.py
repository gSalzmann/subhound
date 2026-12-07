"""
Núcleo do Subhound: configuração, leitura de pastas e os provedores de
legendas (OpenSubtitles, SubDL, SubSource, Legendas.net e Gestdown), mais o
"Arquivo original", que lista as legendas embutidas no próprio vídeo.

Só usa a biblioteca padrão do Python. A interface fica em subhound.pyw + ui/.
"""

import difflib
import hashlib
import http.client as http_client
import io
import json
import os
import re
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import embutidas

APP_NAME = "Subhound"
APP_VERSION = "1.4.0"
USER_AGENT = f"{APP_NAME} v{APP_VERSION}"


# ----------------------------------------------------------------------------
# Idioma da interface: português se o Windows estiver em português, inglês nos demais
# ----------------------------------------------------------------------------

def lingua_do_windows():
    try:
        import ctypes
        primario = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        return "pt" if primario == 0x16 else "en"      # 0x16 = LANG_PORTUGUESE
    except Exception:
        return "en"


LINGUA = lingua_do_windows()


def t(pt, en):
    """O texto no idioma da interface."""
    return en if LINGUA == "en" else pt

EXTENSOES_VIDEO = {".mkv", ".mp4", ".avi", ".mov", ".wmv", ".m4v", ".mpg",
                   ".mpeg", ".ts", ".webm", ".flv", ".divx", ".ogm"}
EXTENSOES_LEGENDA = {".srt", ".sub", ".ass", ".ssa", ".vtt"}


def pasta_do_programa():
    """Onde está o Subhound.exe (ou o subhound.pyw, quando roda pelo código-fonte)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


# Modo portátil: havendo um config.json ao lado do programa (pode estar vazio), as
# configurações e o erro.log ficam ali, e não em %APPDATA%\Subhound.
PASTA_PROGRAMA = pasta_do_programa()
PORTATIL = (PASTA_PROGRAMA / "config.json").is_file()
_APPDATA = Path(os.environ.get("APPDATA", Path.home()))
PASTA_CONFIG = PASTA_PROGRAMA if PORTATIL else _APPDATA / APP_NAME
ARQ_CONFIG = PASTA_CONFIG / "config.json"
# Pasta usada quando o programa ainda se chamava "Legendas" (ver migrar_config_antiga).
PASTA_CONFIG_ANTIGA = _APPDATA / "LegendasOS"

# Opções gravadas em config.json e seus valores padrão.
PADROES = {
    "pasta": "", "idioma": "pt-br", "subpastas": True, "filtro": "todos",
    "tema": "escuro", "destaque": "ambar", "posters": True,
    "ocultar_automaticas": False, "ocultar_surdos": False,
    "idioma_no_nome": False, "substituir": False, "converter_utf8": True,
    "verificar_versao": True,
    "embutidas_ativo": True,
    "os_ativo": True, "api_key": "", "usuario": "", "senha": "",
    "subdl_ativo": True, "subdl_api_key": "",
    "legendasnet_ativo": True, "legendasnet_email": "", "legendasnet_senha": "",
    "subsource_ativo": True, "subsource_api_key": "",
    "gestdown_ativo": True,
}


def definir_lingua(lingua):
    """Fixa o idioma da interface ("pt" ou "en") e, com ele, o idioma em que as
    legendas são buscadas por padrão."""
    global LINGUA
    LINGUA = "en" if lingua == "en" else "pt"
    PADROES["idioma"] = "en" if LINGUA == "en" else "pt-br"


definir_lingua(LINGUA)

CHAVES_CONTA = ("embutidas_ativo", "os_ativo", "api_key", "usuario", "senha", "subdl_ativo", "subdl_api_key",
                "legendasnet_ativo", "legendasnet_email", "legendasnet_senha",
                "subsource_ativo", "subsource_api_key", "gestdown_ativo")


# ----------------------------------------------------------------------------
# Configuração
# ----------------------------------------------------------------------------

def carregar_config():
    try:
        return json.loads(ARQ_CONFIG.read_text(encoding="utf-8"))
    except Exception:
        return {}


def migrar_config_antiga():
    """Na primeira vez com o nome novo, traz as configurações da pasta antiga
    (que fica intacta). Devolve True se copiou alguma coisa."""
    antigo = PASTA_CONFIG_ANTIGA / "config.json"
    if ARQ_CONFIG.exists() or not antigo.exists():
        return False
    try:
        PASTA_CONFIG.mkdir(parents=True, exist_ok=True)
        ARQ_CONFIG.write_bytes(antigo.read_bytes())
        return True
    except OSError:
        return False


def salvar_config(cfg):
    """Grava mesclando com o que já está no disco, para que uma segunda janela
    do programa não apague dados salvos pela outra."""
    PASTA_CONFIG.mkdir(parents=True, exist_ok=True)
    atual = carregar_config()
    atual.update(cfg)
    ARQ_CONFIG.write_text(json.dumps(atual, indent=2, ensure_ascii=False), encoding="utf-8")
    return atual


# ----------------------------------------------------------------------------
# Arquivos e nomes
# ----------------------------------------------------------------------------

def hash_opensubtitles(caminho):
    """Hash oficial do OpenSubtitles: tamanho + soma dos primeiros e últimos 64 KB."""
    bloco = 65536
    tamanho = os.path.getsize(caminho)
    if tamanho < bloco * 2:
        return None
    h = tamanho
    with open(caminho, "rb") as f:
        for pos in (0, tamanho - bloco):
            f.seek(pos)
            for (v,) in struct.iter_unpack("<Q", f.read(bloco)):
                h = (h + v) & 0xFFFFFFFFFFFFFFFF
    return f"{h:016x}"


def normalizar(nome):
    nome = re.sub(r"\.(srt|sub|ass|ssa|vtt|mkv|mp4|avi)$", "", (nome or "").strip(), flags=re.I)
    return re.sub(r"[^a-z0-9]+", " ", nome.lower()).strip()


def interpretar_nome(stem):
    """Extrai título, ano, temporada e episódio a partir do nome do arquivo."""
    texto = re.sub(r"[._]+", " ", stem)
    info = {}
    m = re.search(r"\bS(\d{1,2})\s?E(\d{1,3})\b", texto, re.I) or \
        re.search(r"\b(\d{1,2})x(\d{2,3})\b", texto, re.I)
    if m:
        info["season_number"] = int(m.group(1))
        info["episode_number"] = int(m.group(2))
        texto = texto[:m.start()]
    else:
        m = re.search(r"[\(\[ ]((?:19|20)\d{2})[\)\] ]?", texto + " ")
        if m and m.start() > 0:
            info["year"] = int(m.group(1))
            texto = texto[:m.start()]
    titulo = re.sub(r"[\(\[\]\)\-]+", " ", texto)
    info["query"] = re.sub(r"\s+", " ", titulo).strip().lower() or stem.lower()
    return info


def classificar(stem_video, nomes):
    """Compara o nome do vídeo com os nomes de uma legenda.
    Devolve (nível, semelhança %): nível 1 = nome idêntico, 2 = outra versão."""
    alvo = normalizar(stem_video)
    melhores = [normalizar(n) for n in nomes if n]
    if not melhores:
        return 2, 0
    if alvo in melhores:
        return 1, 100
    return 2, round(100 * max(difflib.SequenceMatcher(None, alvo, n).ratio() for n in melhores))


def listar_videos(pasta, subpastas=True, limite=3000):
    """Lista os vídeos da pasta. Devolve (itens, cortou_no_limite)."""
    pasta = Path(pasta)
    itens = []
    for raiz, dirs, arquivos in os.walk(pasta):
        if subpastas:
            dirs[:] = sorted((d for d in dirs if not d.startswith((".", "$"))), key=str.lower)
        else:
            dirs[:] = []
        legendas = [a.lower() for a in arquivos
                    if os.path.splitext(a)[1].lower() in EXTENSOES_LEGENDA]
        for nome in sorted(arquivos, key=str.lower):
            stem, ext = os.path.splitext(nome)
            if ext.lower() not in EXTENSOES_VIDEO:
                continue
            caminho = Path(raiz) / nome
            try:
                tamanho = caminho.stat().st_size
            except OSError:
                tamanho = 0
            info = interpretar_nome(stem)
            rel = os.path.relpath(raiz, pasta)
            itens.append({
                "caminho": caminho,
                "nome": nome,
                "pasta": "" if rel == "." else rel,
                "titulo": info["query"].title(),
                "ano": info.get("year"),
                "temporada": info.get("season_number"),
                "episodio": info.get("episode_number"),
                "tamanho": tamanho,
                "tem_legenda": any(l.startswith(stem.lower() + ".") for l in legendas),
            })
            if len(itens) >= limite:
                return itens, True
    return itens, False


def destino_legenda(video, idioma, ext=".srt", idioma_no_nome=False, substituir=False):
    """Caminho onde salvar a legenda, ao lado do vídeo.
    Padrão: Filme.srt (ou Filme.pt-BR.srt com idioma_no_nome). Se o arquivo já
    existir e não for para substituir, numera: Filme.pt-BR.srt, Filme.pt-BR.2.srt…"""
    base = Path(video).with_suffix("")
    idioma = re.sub(r"[^A-Za-z0-9-]", "", idioma or "") or "leg"
    destino = Path(f"{base}.{idioma}{ext}" if idioma_no_nome else f"{base}{ext}")
    if destino.exists() and not substituir:
        destino = Path(f"{base}.{idioma}{ext}")
        n = 2
        while destino.exists():
            destino = Path(f"{base}.{idioma}.{n}{ext}")
            n += 1
    return destino


def legendas_do_video(video):
    """As legendas que estão ao lado do vídeo (Filme.srt, Filme.pt-BR.srt…), pela mesma regra que
    marca o vídeo como "com legenda"."""
    video = Path(video)
    prefixo = video.stem.lower() + "."
    try:
        return sorted((a for a in video.parent.iterdir()
                       if a.is_file() and a.suffix.lower() in EXTENSOES_LEGENDA and a.name.lower().startswith(prefixo)),
                      key=lambda a: a.name.lower())
    except OSError:
        return []


def gravar_legenda(destino, conteudo):
    try:
        Path(destino).write_bytes(conteudo)
    except OSError as e:
        raise ErroAPI(t(f"Não consegui salvar a legenda em {destino}: {e.strerror}",
                              f"Could not save the subtitle to {destino}: {e.strerror}"))


# ----------------------------------------------------------------------------
# Base dos provedores
# ----------------------------------------------------------------------------

class ErroAPI(Exception):
    pass


class ErroCredencial(ErroAPI):
    """Chave ou senha recusada: não adianta tentar a busca de outro jeito."""


def tentar_buscas(tentativas, buscar):
    """Roda as buscas em ordem e devolve os itens da primeira que achar algo.
    Uma tentativa que falha (por exemplo, um filtro que o serviço não aceita)
    não impede as seguintes; o erro só sobe se nenhuma funcionar."""
    erro = None
    alguma_ok = False
    for params in tentativas:
        try:
            itens = buscar(params)
        except ErroCredencial:
            raise
        except ErroAPI as e:
            erro = e
            continue
        alguma_ok = True
        if itens:
            return itens
    if erro and not alguma_ok:
        raise erro
    return []


class Ritmo:
    """Garante um intervalo mínimo entre requisições a um mesmo serviço."""

    def __init__(self, intervalo):
        self.intervalo = intervalo
        self._ultima = 0.0
        self._trava = threading.Lock()

    def esperar(self):
        with self._trava:
            falta = self.intervalo - (time.time() - self._ultima)
            if falta > 0:
                time.sleep(falta)
            self._ultima = time.time()


def http(url, metodo="GET", cabecalhos=None, corpo=None, timeout=30):
    """Faz uma requisição e devolve (status, cabeçalhos, bytes) mesmo em erro HTTP."""
    cab = {"User-Agent": USER_AGENT}
    cab.update(cabecalhos or {})
    dados = None
    if corpo is not None:
        dados = json.dumps(corpo).encode()
        cab["Content-Type"] = "application/json"
    # Quedas de conexão (o servidor fecha no meio, tempo esgotado) costumam ser
    # passageiras: as consultas são repetidas até 3 vezes. Envios (POST) não,
    # para não correr o risco de gastar duas vezes a cota de download.
    tentativas = 3 if metodo == "GET" else 1
    tentativa, raiz_pedida = 0, False
    while tentativa < tentativas:
        req = urllib.request.Request(url, data=dados, headers=cab, method=metodo)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:
            try:
                return e.code, e.headers, e.read()
            except (OSError, http_client.HTTPException) as erro_leitura:
                erro = erro_leitura
        except urllib.error.URLError as e:
            erro = e.reason
            # Certificado recusado: a raiz pode só não estar instalada ainda. Depois que o Windows valida
            # o certificado (e instala a raiz), repete a mesma tentativa — a conexão nem chegou a enviar nada.
            if isinstance(erro, ssl.SSLCertVerificationError) and not raiz_pedida:
                raiz_pedida = True
                if _pedir_raiz_ao_windows(url):
                    continue
        except (OSError, http_client.HTTPException) as e:
            erro = e
        tentativa += 1
        if tentativa < tentativas:
            time.sleep(1.2 * tentativa)
    raise ErroAPI(t("Falha de conexão: ", "Connection failed: ") + _explicar_conexao(erro))


def _pedir_raiz_ao_windows(url):
    """O Python só confia nos certificados raiz que já estão instalados no Windows, mas o Windows
    instala sob demanda as raízes do programa da Microsoft quando ele mesmo valida um certificado.
    Pega o certificado do servidor (sem confiar nele) e pede ao Windows (CryptoAPI) para montar a
    cadeia; se ela for válida, a raiz que faltava passa a estar instalada. Devolve True nesse caso.
    Nada é desligado: a nova tentativa continua com a verificação completa do Python."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        partes = urllib.parse.urlsplit(url)
        sem_verificar = ssl.create_default_context()
        sem_verificar.check_hostname = False
        sem_verificar.verify_mode = ssl.CERT_NONE
        with socket.create_connection((partes.hostname, partes.port or 443), timeout=10) as s, \
                sem_verificar.wrap_socket(s, server_hostname=partes.hostname) as tls:
            der = tls.getpeercert(True)

        class UsoDaChave(ctypes.Structure):      # CERT_ENHKEY_USAGE
            _fields_ = [("cUsageIdentifier", wintypes.DWORD), ("rgpszUsageIdentifier", ctypes.c_void_p)]

        class Uso(ctypes.Structure):             # CERT_USAGE_MATCH
            _fields_ = [("dwType", wintypes.DWORD), ("Usage", UsoDaChave)]

        class ParametrosDaCadeia(ctypes.Structure):     # CERT_CHAIN_PARA
            _fields_ = [("cbSize", wintypes.DWORD), ("RequestedUsage", Uso)]

        crypt = ctypes.WinDLL("crypt32")
        crypt.CertCreateCertificateContext.restype = ctypes.c_void_p
        crypt.CertCreateCertificateContext.argtypes = [wintypes.DWORD, ctypes.c_char_p, wintypes.DWORD]
        crypt.CertGetCertificateChain.restype = wintypes.BOOL
        crypt.CertGetCertificateChain.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                                  ctypes.POINTER(ParametrosDaCadeia), wintypes.DWORD, ctypes.c_void_p,
                                                  ctypes.POINTER(ctypes.c_void_p)]
        crypt.CertFreeCertificateChain.argtypes = [ctypes.c_void_p]
        crypt.CertFreeCertificateContext.argtypes = [ctypes.c_void_p]
        certificado = crypt.CertCreateCertificateContext(0x10001, der, len(der))   # X509_ASN | PKCS_7_ASN
        if not certificado:
            return False
        try:
            parametros = ParametrosDaCadeia(cbSize=ctypes.sizeof(ParametrosDaCadeia))
            cadeia = ctypes.c_void_p()
            if not crypt.CertGetCertificateChain(None, certificado, None, None, ctypes.byref(parametros), 0, None,
                                                 ctypes.byref(cadeia)) or not cadeia:
                return False
            # CERT_CHAIN_CONTEXT começa com cbSize e TrustStatus.dwErrorStatus (0 = cadeia válida)
            erros = ctypes.cast(cadeia, ctypes.POINTER(wintypes.DWORD))[1]
            crypt.CertFreeCertificateChain(cadeia)
            return erros == 0
        finally:
            crypt.CertFreeCertificateContext(certificado)
    except Exception as e:  # noqa: BLE001 - é só uma segunda chance; o erro original é o que se explica
        print("_pedir_raiz_ao_windows:", e)
        return False


def _explicar_conexao(erro):
    texto = str(erro)
    if isinstance(erro, (ConnectionResetError, ConnectionAbortedError, http_client.RemoteDisconnected,
                         http_client.IncompleteRead)) or "10054" in texto or "10053" in texto:
        return t("o servidor encerrou a conexão. Tente de novo em instantes.",
                              "the server closed the connection. Try again in a moment.")
    if isinstance(erro, TimeoutError) or "timed out" in texto:
        return t("o servidor demorou demais para responder.", "the server took too long to answer.")
    if isinstance(erro, ssl.SSLCertVerificationError):
        return t("o certificado de segurança do servidor não pôde ser conferido. Confira a data e a hora do Windows "
                 "e se um antivírus ou proxy não está interceptando as conexões.",
                 "the server's security certificate could not be verified. Check the Windows date and time, and "
                 "whether an antivirus or proxy is intercepting connections.")
    if "getaddrinfo" in texto or "11001" in texto:
        return t("sem acesso à internet ou o endereço do servidor não foi encontrado.",
                              "no internet access, or the server address was not found.")
    return texto


def _json(dados):
    try:
        return json.loads(dados.decode("utf-8", "replace"))
    except ValueError:
        return {}


# ----------------------------------------------------------------------------
# Versão nova
# ----------------------------------------------------------------------------

REPOSITORIO = "gSalzmann/subhound"
PAGINA_VERSOES = f"https://github.com/{REPOSITORIO}/releases"


def _numero_da_versao(texto):
    return tuple(int(n) for n in re.findall(r"\d+", str(texto))[:3])


def versao_nova():
    """Pergunta ao GitHub qual é a última versão publicada. Devolve {"versao", "url"} quando ela é
    mais nova que esta, ou None. Só o pedido é enviado: nada sobre o computador ou os vídeos."""
    status, _, corpo = http(f"https://api.github.com/repos/{REPOSITORIO}/releases/latest",
                            cabecalhos={"Accept": "application/vnd.github+json"}, timeout=10)
    if status != 200:
        raise ErroAPI(f"HTTP {status}")
    dados = _json(corpo)
    tag = str(dados.get("tag_name") or "").strip()
    if not tag or _numero_da_versao(tag) <= _numero_da_versao(APP_VERSION):
        return None
    url = str(dados.get("html_url") or "")
    if not url.startswith(PAGINA_VERSOES + "/"):
        url = PAGINA_VERSOES + "/latest"
    return {"versao": tag.lstrip("vV"), "url": url}


def nova_opcao(provedor, ref, release, idioma, nomes, video, **extras):
    nivel, semelhanca = classificar(Path(video).stem, nomes)
    opcao = {
        "id": f"{provedor}:{ref}", "provedor": provedor, "ref": ref,
        "release": release or t("(sem nome)", "(no name)"), "idioma": idioma,
        "nivel": nivel, "similaridade": semelhanca,
        "downloads": None, "nota": 0, "automatica": False, "surdos": False,
        "confiavel": False, "partes": 1, "pacote": False, "data": "", "enviado_por": "",
    }
    opcao.update(extras)
    return opcao


def ordenar(opcoes):
    # entre as feitas para o arquivo, a que já está dentro do vídeo vem antes
    opcoes.sort(key=lambda o: (o["nivel"], not o.get("embutida"), o["automatica"], -o["similaridade"], -(o["downloads"] or 0)))
    return opcoes


# ----------------------------------------------------------------------------
# Limites de download
# ----------------------------------------------------------------------------
# Cada provedor tem um método cota(), que devolve o que se sabe do limite dele:
#   {"provedor", "tipo", "limite", "restantes", "renova", "estimada"}
# tipo: "downloads"    limite de downloads por dia
#       "requisicoes"  limite de requisições (buscas e downloads juntos), sem saldo acompanhado
#       "livre"        sem limite diário
#       "sem_chave"    falta a credencial que libera o download
#       "desconhecido" o provedor não informa o limite desta conta
# "renova" é o instante (segundos desde 1970) em que a cota volta ao total e
# "estimada" avisa que o saldo foi contado pelo programa, não informado pelo provedor.
# O que o provedor informa a cada download (ou o que o programa conta, quando ele não
# informa nada) fica anotado em cotas.json, ao lado do config.json, para continuar à
# vista na próxima vez que o programa abrir.

ARQ_COTAS = PASTA_CONFIG / "cotas.json"
_trava_cotas = threading.Lock()


def _marca(*partes):
    """Identifica a conta sem guardar a credencial: a anotação de uma conta não vale para outra."""
    return hashlib.sha256("|".join(partes).encode()).hexdigest()[:12]


def _inteiro(valor):
    """int para números e textos só de dígitos; None para o resto."""
    if isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        return valor
    return int(valor) if isinstance(valor, str) and valor.strip().isdigit() else None


def _instante(texto):
    """"2026-11-27T00:00:00.000Z" -> segundos desde 1970 (None se não for uma data)."""
    try:
        d = datetime.fromisoformat(str(texto).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return int((d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp())


def _ler_cotas():
    try:
        d = json.loads(ARQ_COTAS.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def anotacao(provedor, conta):
    """O que está anotado para esta conta do provedor ({} se nada, ou se era de outra conta)."""
    a = _ler_cotas().get(provedor)
    return a if isinstance(a, dict) and a.get("conta") == conta else {}


def anotar_cota(provedor, conta, **dados):
    with _trava_cotas:
        tudo = _ler_cotas()
        atual = tudo.get(provedor)
        if not isinstance(atual, dict) or atual.get("conta") != conta:
            atual = {}
        tudo[provedor] = {**atual, **dados, "conta": conta, "visto": int(time.time())}
        try:
            PASTA_CONFIG.mkdir(parents=True, exist_ok=True)
            ARQ_COTAS.write_text(json.dumps(tudo, indent=2), encoding="utf-8")
        except OSError:
            pass            # sem onde gravar, a cota só deixa de ser lembrada entre uma abertura e outra


def nova_cota(provedor, tipo="downloads", limite=None, restantes=None, renova=None, estimada=False):
    return {"provedor": provedor, "tipo": tipo, "limite": limite, "restantes": restantes,
            "renova": renova, "estimada": estimada}


def cota_anotada(provedor, conta):
    """A cota conforme a última anotação. Passada a hora da renovação (ou um dia inteiro,
    quando o provedor não diz a hora), o saldo voltou a ser o limite todo."""
    a = anotacao(provedor, conta)
    limite, restantes, renova = _inteiro(a.get("limite")), _inteiro(a.get("restantes")), _inteiro(a.get("renova"))
    agora = time.time()
    if (renova and renova <= agora) or (not renova and (_inteiro(a.get("visto")) or agora) < agora - 86400):
        restantes, renova = limite, None
    return nova_cota(provedor, limite=limite, restantes=restantes, renova=renova)


# ----------------------------------------------------------------------------
# OpenSubtitles.com
# ----------------------------------------------------------------------------

class OpenSubtitles:
    id = "opensubtitles"
    nome = "OpenSubtitles"

    def __init__(self, api_key="", usuario="", senha=""):
        self.api_key = (api_key or "").strip()
        self.usuario = (usuario or "").strip()
        self.senha = senha or ""
        self.token = None
        self.host = "api.opensubtitles.com"
        self._ritmo = Ritmo(0.35)       # a API permite ~5 requisições por segundo

    def _req(self, metodo, caminho, params=None, corpo=None, tentativas=3):
        url = f"https://{self.host}/api/v1{caminho}"
        if params:
            # A API exige parâmetros em ordem alfabética (senão responde 301).
            url += "?" + urllib.parse.urlencode(sorted(params.items()))
        cab = {"Accept": "application/json"}
        if self.api_key:
            cab["Api-Key"] = self.api_key
        if self.token:
            cab["Authorization"] = f"Bearer {self.token}"
        for tentativa in range(tentativas):
            self._ritmo.esperar()
            status, _, dados = http(url, metodo, cab, corpo)
            if status == 429 and tentativa < tentativas - 1:
                time.sleep(1.5 * (tentativa + 1))
                continue
            resposta = _json(dados)
            if status >= 400:
                msg = resposta.get("message") or dados.decode("utf-8", "replace")
                erro = ErroAPI(f"HTTP {status}: {str(msg)[:300]}")
                erro.resposta = resposta        # a recusa por cota traz o saldo e a hora da renovação
                raise erro
            return resposta

    @property
    def conta(self):
        return _marca(self.api_key, self.usuario)

    def _anotar(self, r):
        """Guarda o saldo que vem na resposta de um download (ou na recusa por cota esgotada)."""
        restantes, feitos = _inteiro(r.get("remaining")), _inteiro(r.get("requests"))
        if restantes is None:
            return
        dados = {"restantes": max(0, restantes), "renova": _instante(r.get("reset_time_utc"))}
        if feitos is not None and feitos + restantes > 0:
            dados["limite"] = feitos + restantes        # downloads já contados + os que faltam
        anotar_cota(self.id, self.conta, **dados)

    def cota(self, consultar=True):
        if not self.api_key:
            return nova_cota(self.id, "sem_chave")
        if consultar and self.usuario and self.senha:
            # Com login a API informa o saldo da conta. Sem login ele só vem na resposta de um download.
            try:
                if not self.token:
                    self.login()
                d = self._req("GET", "/infos/user").get("data") or {}
                restantes = _inteiro(d.get("remaining_downloads"))
                if restantes is not None:
                    dados = {"restantes": max(0, restantes), "renova": _instante(d.get("reset_time_utc"))}
                    if _inteiro(d.get("allowed_downloads")):
                        dados["limite"] = _inteiro(d.get("allowed_downloads"))
                    anotar_cota(self.id, self.conta, **dados)
            except ErroAPI:
                pass
        return cota_anotada(self.id, self.conta)

    def login(self):
        if not (self.usuario and self.senha):
            return False
        r = self._req("POST", "/login", corpo={"username": self.usuario, "password": self.senha})
        self.token = r.get("token")
        if r.get("base_url"):
            self.host = r["base_url"].replace("https://", "").rstrip("/")
        return bool(self.token)

    def testar(self):
        if not self.api_key:
            raise ErroAPI(t("Informe a chave de API.", "Enter the API key."))
        try:
            # A busca aceita qualquer chave; só o download a confere. Pedir um
            # arquivo inexistente valida a chave sem gastar a cota: chave boa
            # responde 406 "Invalid file_id", chave ruim responde 403.
            self._req("POST", "/download", corpo={"file_id": 0})
        except ErroAPI as e:
            if "403" in str(e) or "401" in str(e):
                raise ErroAPI(t("O OpenSubtitles não aceitou a chave de API.", "OpenSubtitles did not accept the API key."))
            if "406" not in str(e):
                raise
        if self.usuario and self.senha:
            self.token = None
            try:
                self.login()
            except ErroAPI as e:
                raise ErroAPI(t(f"A chave funciona, mas o login falhou: {e}", f"The key works, but the login failed: {e}"))
            return t(f"Chave válida e login feito como {self.usuario}.", f"Valid key, logged in as {self.usuario}.")
        return t("Chave válida.", "Valid key.")

    def buscar(self, video, info, idiomas):
        """Devolve (opções, dados da obra)."""
        video = Path(video)
        params = dict(info)
        params["languages"] = idiomas
        try:
            mh = hash_opensubtitles(video)
            if mh:
                params["moviehash"] = mh
        except OSError:
            pass

        try:
            resultados = self._req("GET", "/subtitles", params).get("data", [])
        except ErroAPI as e:
            # Busca por hash exige chave válida; sem ela, tenta só pelo nome.
            if "moviehash" not in params or "403" not in str(e):
                raise
            params.pop("moviehash")
            resultados = self._req("GET", "/subtitles", params).get("data", [])

        # Se a busca com ano/hash não achou nada, tenta só pelo título.
        if not resultados and ("year" in params or "moviehash" in params):
            simples = {"query": info["query"], "languages": idiomas}
            for k in ("season_number", "episode_number"):
                if k in info:
                    simples[k] = info[k]
            resultados = self._req("GET", "/subtitles", simples).get("data", [])

        pares = [(self._montar(item, video), item["attributes"]) for item in resultados
                 if item.get("attributes", {}).get("files")]
        pares.sort(key=lambda p: (p[0]["nivel"], p[0]["automatica"],
                                  -p[0]["similaridade"], -(p[0]["downloads"] or 0)))
        obra = self._obra(pares[0][1], info) if pares else {}
        return [p[0] for p in pares], obra

    @staticmethod
    def _montar(item, video):
        a = item["attributes"]
        arquivo = a["files"][0]
        release = a.get("release") or arquivo.get("file_name") or ""
        opcao = nova_opcao(
            "opensubtitles", arquivo["file_id"], release, a.get("language") or "",
            [a.get("release"), arquivo.get("file_name")], video,
            downloads=a.get("download_count") or 0,
            nota=a.get("ratings") or 0,
            automatica=bool(a.get("machine_translated") or a.get("ai_translated")),
            surdos=bool(a.get("hearing_impaired")),
            confiavel=bool(a.get("from_trusted")),
            partes=len(a["files"]),
            data=(a.get("upload_date") or "")[:10],
            enviado_por=(a.get("uploader") or {}).get("name") or "",
        )
        if a.get("moviehash_match"):
            opcao["nivel"] = 0          # legenda feita para este arquivo exato
        return opcao

    @staticmethod
    def _obra(a, info):
        """Pôster, título e identificadores (IMDb/TMDB) da obra do melhor resultado."""
        links = a.get("related_links") or []
        if isinstance(links, dict):
            links = [links]
        det = a.get("feature_details") or {}
        serie = bool(det.get("parent_title"))
        titulo = det.get("parent_title") or det.get("title") or ""
        imdb = det.get("parent_imdb_id") if serie else det.get("imdb_id")
        tmdb = det.get("parent_tmdb_id") if serie else det.get("tmdb_id")
        # Só confia nos identificadores se o título bater com o nome do arquivo.
        a_, b_ = normalizar(titulo), normalizar(info["query"])
        parecido = bool(a_ and b_) and (a_ in b_ or b_ in a_ or
                                        difflib.SequenceMatcher(None, a_, b_).ratio() >= 0.6)
        ano_ok = serie or not info.get("year") or not det.get("year") or \
            abs(int(det["year"]) - info["year"]) <= 1
        return {
            "poster": next((l.get("img_url") for l in links if l.get("img_url")), None),
            "titulo": titulo,
            "imdb_id": f"tt{int(imdb):07d}" if imdb else None,
            "tmdb_id": int(tmdb) if tmdb else None,
            "ids_confiaveis": parecido and ano_ok,
        }

    def obter(self, ref, video, info):
        """Baixa a legenda. Devolve (conteúdo, extensão, extras)."""
        if not self.api_key:
            raise ErroAPI(t("Para baixar do OpenSubtitles é preciso informar a chave de API.",
                              "Downloading from OpenSubtitles requires an API key."))
        aviso = None
        if self.usuario and self.senha and not self.token:
            try:
                self.login()
            except ErroAPI as e:
                aviso = t(f"Não consegui entrar no OpenSubtitles com seu usuário ({e}). Baixando sem login.",
                              f"Could not log in to OpenSubtitles with your user ({e}). Downloading without login.")
                self.senha = ""
        try:
            r = self._req("POST", "/download", corpo={"file_id": int(ref)})
        except ErroAPI as e:
            self._anotar(getattr(e, "resposta", None) or {})
            raise
        self._anotar(r)
        link = r.get("link")
        if not link:
            raise ErroAPI(r.get("message") or t("O OpenSubtitles não retornou o link de download.",
                              "OpenSubtitles did not return the download link."))
        status, _, conteudo = http(link, timeout=60)
        if status >= 400:
            raise ErroAPI(t(f"O link de download falhou (HTTP {status}).", f"The download link failed (HTTP {status})."))
        ext = os.path.splitext(r.get("file_name") or "")[1].lower()
        return conteudo, ext if ext in EXTENSOES_LEGENDA else ".srt", {"aviso": aviso}


# ----------------------------------------------------------------------------
# SubDL.com
# ----------------------------------------------------------------------------

class SubDL:
    id = "subdl"
    nome = "SubDL"
    LIMITE_GRATIS = 50                        # downloads por dia na chave gratuita
    IDIOMAS = {"pt-br": "BR_PT", "pt-pt": "PT", "en": "EN", "es": "ES",
               "fr": "FR", "it": "IT", "de": "DE", "ja": "JA"}
    ROTULOS = {"BR_PT": "pt-BR", "PT": "pt-PT", "EN": "en", "ES": "es",
               "FR": "fr", "IT": "it", "DE": "de", "JA": "ja"}

    def __init__(self, api_key=""):
        self.api_key = (api_key or "").strip()
        self._ritmo = Ritmo(0.5)

    def _req(self, params, tentativas=3):
        params = dict(params, api_key=self.api_key)
        url = "https://api.subdl.com/api/v1/subtitles?" + urllib.parse.urlencode(params)
        for tentativa in range(tentativas):
            self._ritmo.esperar()
            status, _, dados = http(url)
            r = _json(dados)
            erro = str(r.get("error") or r.get("message") or "")
            if status == 429 and "rate" in erro.lower() and tentativa < tentativas - 1:
                time.sleep(4 * (tentativa + 1))
                continue
            if status == 403 or "not_authorized" in erro:
                raise ErroCredencial(t("O SubDL não aceitou a chave de API.", "SubDL did not accept the API key."))
            if status == 429:
                raise ErroAPI(t("Limite de uso do SubDL atingido. Tente mais tarde.",
                              "SubDL usage limit reached. Try again later."))
            if r.get("status") is False or status >= 400:
                if "can't find" in erro.lower() or "not found" in erro.lower():
                    return {"subtitles": []}
                raise ErroAPI(f"SubDL: {erro or 'HTTP ' + str(status)}"[:300])
            return r

    def testar(self):
        if not self.api_key:
            raise ErroAPI(t("Informe a chave de API.", "Enter the API key."))
        self._req({"film_name": "the matrix", "type": "movie", "languages": "EN", "subs_per_page": 1})
        return t("Chave válida.", "Valid key.")

    @property
    def conta(self):
        return _marca(self.api_key)

    # O SubDL só fala da cota quando ela acaba: a recusa (429) traz o limite e a hora da renovação.
    # Enquanto há saldo ele não informa nada, então o programa conta os downloads que fez no dia.
    # A cota vira à meia-noite UTC.

    @staticmethod
    def _dia():
        return time.strftime("%Y-%m-%d", time.gmtime())

    def _contar(self):
        """Mais um download feito hoje."""
        a = anotacao(self.id, self.conta)
        feitos = ((_inteiro(a.get("baixadas")) or 0) if a.get("dia") == self._dia() else 0) + 1
        limite = _inteiro(a.get("limite")) or self.LIMITE_GRATIS
        # passou com folga do limite e o download ainda funciona: esta conta não tem o limite (SubDL Pro)
        anotar_cota(self.id, self.conta, dia=self._dia(), baixadas=feitos, esgotada=False,
                    livre=bool(a.get("livre")) or feitos > limite + 5)

    def _esgotou(self, cab):
        """Guarda o que a recusa por cota esgotada informa. Devolve False se a recusa foi por outro motivo."""
        if _inteiro(cab.get("x-ratelimit-remaining")) != 0:
            return False
        a = anotacao(self.id, self.conta)
        renova = _instante(cab.get("x-ratelimit-reset"))
        if not renova and _inteiro(cab.get("retry-after")):
            renova = int(time.time()) + _inteiro(cab.get("retry-after"))
        anotar_cota(self.id, self.conta, dia=self._dia(), esgotada=True, livre=False, renova=renova,
                    baixadas=(_inteiro(a.get("baixadas")) or 0) if a.get("dia") == self._dia() else 0,
                    limite=_inteiro(cab.get("x-ratelimit-limit")) or _inteiro(a.get("limite")))
        return True

    def cota(self, consultar=True):
        if consultar:
            # Pedido só dos cabeçalhos (HEAD) de um arquivo que não existe: nada é baixado. Com a cota
            # esgotada vem a recusa com o limite e a renovação; com saldo vem só um "não encontrado".
            try:
                url = "https://dl.subdl.com/subtitle/0-0.zip?" + urllib.parse.urlencode({"api_key": self.api_key})
                status, cab, _ = http(url, "HEAD", timeout=15)
                if status == 429:
                    self._esgotou(cab)
                elif status == 404 and anotacao(self.id, self.conta).get("esgotada"):
                    anotar_cota(self.id, self.conta, esgotada=False)       # a cota renovou
            except ErroAPI:
                pass
        a = anotacao(self.id, self.conta)
        if a.get("livre"):
            return nova_cota(self.id, "livre")
        de_hoje = a.get("dia") == self._dia()
        limite = _inteiro(a.get("limite")) or self.LIMITE_GRATIS
        meia_noite = (int(time.time()) // 86400 + 1) * 86400
        if de_hoje and a.get("esgotada"):
            return nova_cota(self.id, limite=limite, restantes=0, renova=_inteiro(a.get("renova")) or meia_noite)
        feitos = (_inteiro(a.get("baixadas")) or 0) if de_hoje else 0
        return nova_cota(self.id, limite=limite, restantes=max(0, limite - feitos), renova=meia_noite, estimada=True)

    def buscar(self, video, info, idiomas, obra=None):
        codigos = [self.IDIOMAS[i] for i in idiomas.split(",") if i in self.IDIOMAS]
        if not codigos:
            return []
        serie = "season_number" in info
        # Atenção: o parâmetro "hi" não é usado de propósito. Ele filtra só as
        # legendas para surdos; o campo "hi" já vem em cada resultado sem ele.
        base = {"languages": ",".join(codigos), "subs_per_page": 30, "releases": 1,
                "comment": 1, "type": "tv" if serie else "movie"}
        if serie:
            base["season_number"] = info["season_number"]
            base["episode_number"] = info["episode_number"]
        # O SubDL rejeita apóstrofos e pontuação no título: viram espaço.
        titulo = re.sub(r"\s+", " ", re.sub(r"[^\w]+", " ", info["query"])).strip()

        tentativas = []
        if obra and obra.get("ids_confiaveis") and obra.get("imdb_id"):
            tentativas.append(dict(base, imdb_id=obra["imdb_id"]))
        if info.get("year"):
            tentativas.append(dict(base, film_name=titulo, year=info["year"]))
        tentativas.append(dict(base, film_name=titulo))

        itens = tentar_buscas(tentativas, lambda params: self._req(params).get("subtitles") or [])
        return [self._montar(item, video) for item in itens if item.get("url")]

    def _montar(self, item, video):
        versoes = [r for r in (item.get("releases") or []) if isinstance(r, str)]
        release = item.get("release_name") or (versoes[0] if versoes else item.get("name")) or ""
        codigo = str(item.get("language") or "").upper()
        # O SubDL devolve o endereço já com "?api_key=...". A chave é retirada
        # daqui (para não circular pela interface) e recolocada em obter().
        return nova_opcao(
            "subdl", item["url"].split("?")[0], release, self.ROTULOS.get(codigo, codigo.lower()),
            [item.get("release_name"), item.get("name"), *versoes], video,
            surdos=bool(item.get("hi")),
            automatica=bool(item.get("ai_translated")),
            pacote=bool(item.get("full_season")),
            enviado_por=item.get("author") or "",
        )

    def obter(self, ref, video, info):
        if not str(ref).startswith("/subtitle/"):
            raise ErroAPI(t("SubDL: endereço de download inválido.", "SubDL: invalid download address."))
        self._ritmo.esperar()
        url = "https://dl.subdl.com" + ref + "?" + urllib.parse.urlencode({"api_key": self.api_key})
        status, cab, conteudo = http(url, timeout=60)
        if status >= 400:
            erro = str(_json(conteudo).get("error") or "")
            if status == 429 and "rate" not in erro:
                self._esgotou(cab)
                limite = cab.get("x-ratelimit-limit")
                espera = cab.get("retry-after")
                horas = max(1, round(int(espera) / 3600)) if str(espera).isdigit() else None
                raise ErroAPI(t("Limite diário de downloads do SubDL atingido", "Daily download limit reached on SubDL")
                              + (t(f" ({limite} por dia)", f" ({limite} per day)") if limite else "")
                              + (t(f". Renova em cerca de {horas} h.", f". It renews in about {horas} h.") if horas else "."))
            if status == 429:
                raise ErroAPI(t("O SubDL pediu para ir mais devagar. Aguarde um instante e tente de novo.",
                              "SubDL asked to slow down. Wait a moment and try again."))
            detalhe = f"HTTP {status}{' ' + erro if erro else ''}"
            raise ErroAPI(t(f"O SubDL recusou o download ({detalhe}).", f"SubDL refused the download ({detalhe})."))
        self._contar()
        dados, ext = desempacotar(conteudo, video, info, "SubDL")
        return dados, ext or ".srt", {}


def desempacotar(conteudo, video, info, origem):
    """Se o download veio compactado (zip ou rar), extrai a legenda que combina
    com o vídeo. Devolve (bytes, extensão); extensão None se não era um pacote."""
    if conteudo[:4] == b"Rar!":
        return _extrair_rar(conteudo, video, info, origem)
    if conteudo[:2] != b"PK" or not zipfile.is_zipfile(io.BytesIO(conteudo)):
        return conteudo, None
    try:
        with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
            membro = escolher_no_zip(z.namelist(), video, info)
            if not membro:
                raise ErroAPI(t(f"O pacote do {origem} não contém legenda para este vídeo.",
                              f"The archive from {origem} has no subtitle for this video."))
            return z.read(membro), os.path.splitext(membro)[1].lower()
    except zipfile.BadZipFile:
        raise ErroAPI(t(f"O arquivo compactado do {origem} veio corrompido.", f"The archive from {origem} is corrupted."))


def _extrair_rar(conteudo, video, info, origem):
    """O Python não abre RAR sozinho; usa o tar.exe que vem no Windows 10/11."""
    tar = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "tar.exe"
    if not tar.exists():
        raise ErroAPI(t("Esta legenda veio compactada em RAR e este Windows não tem como abri-la. Escolha outra opção.",
                              "This subtitle came packed as RAR and this Windows cannot open it. Pick another one."))
    with tempfile.TemporaryDirectory(prefix="subhound_") as tmp:
        arquivo = Path(tmp) / "pacote.rar"
        saida = Path(tmp) / "conteudo"
        saida.mkdir()
        arquivo.write_bytes(conteudo)
        try:
            r = subprocess.run([str(tar), "-xf", str(arquivo), "-C", str(saida)], capture_output=True,
                               timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.TimeoutExpired):
            raise ErroAPI(t(f"Não consegui abrir o pacote RAR do {origem}.", f"Could not open the RAR archive from {origem}."))
        nomes = {str(p.relative_to(saida)).replace("\\", "/"): p for p in saida.rglob("*") if p.is_file()}
        if not nomes:
            raise ErroAPI(t(f"Não consegui abrir o pacote RAR do {origem}", f"Could not open the RAR archive from {origem}")
                          + (t(" (protegido por senha).", " (password protected).")
                             if b"assphrase" in r.stderr or b"ncrypt" in r.stderr else "."))
        membro = escolher_no_zip(list(nomes), video, info)
        if not membro:
            raise ErroAPI(t(f"O pacote do {origem} não contém legenda para este vídeo.",
                              f"The archive from {origem} has no subtitle for this video."))
        return nomes[membro].read_bytes(), os.path.splitext(membro)[1].lower()


def escolher_no_zip(nomes, video, info):
    """Escolhe, dentro de um pacote, o arquivo de legenda que combina com o vídeo."""
    legendas = [n for n in nomes if not n.endswith("/")
                and os.path.splitext(n)[1].lower() in EXTENSOES_LEGENDA]
    if not legendas:
        return None
    if "season_number" in info and len(legendas) > 1:
        t, e = info["season_number"], info["episode_number"]
        padrao = re.compile(rf"s0*{t}\W?e0*{e}(?!\d)|(?<!\d)0*{t}x0*{e}(?!\d)", re.I)
        do_episodio = [n for n in legendas if padrao.search(os.path.basename(n))]
        if do_episodio:
            legendas = do_episodio
        elif any(re.search(r"s\d+\W?e\d+|\d+x\d+", os.path.basename(n), re.I) for n in legendas):
            return None                          # é um pacote de outros episódios
    alvo = normalizar(Path(video).stem)
    return max(legendas, key=lambda n: (
        difflib.SequenceMatcher(None, alvo, normalizar(os.path.basename(n))).ratio(),
        n.lower().endswith(".srt")))


# ----------------------------------------------------------------------------
# Legendas.net
# ----------------------------------------------------------------------------

class LegendasNet:
    id = "legendasnet"
    nome = "Legendas.net"
    BASE = "https://legendas.net"
    LIMITE_GRATIS = 15                        # downloads por dia na conta gratuita

    def __init__(self, email="", senha=""):
        self.email = (email or "").strip()
        self.senha = senha or ""
        self.token = None
        self._token_hora = 0.0
        self.tipo_conta = None
        self._ritmo_busca = Ritmo(2.1)       # limite: 30 buscas por minuto
        self._ritmo_download = Ritmo(5.2)    # limite: 12 downloads por minuto
        self._trava_login = threading.Lock()

    def _login(self, forcar=False):
        with self._trava_login:
            # O token vale 1 hora; renova um pouco antes.
            if self.token and not forcar and time.time() - self._token_hora < 50 * 60:
                return
            if not (self.email and self.senha):
                raise ErroAPI(t("Informe e-mail e senha do Legendas.net.", "Enter your Legendas.net e-mail and password."))
            status, _, dados = http(f"{self.BASE}/api/v1/login", "POST",
                                    corpo={"email": self.email, "password": self.senha})
            r = _json(dados)
            if status == 401:
                msg = str(r.get("message") or "")
                if "activated" in msg:
                    raise ErroCredencial(t("Sua conta do Legendas.net ainda não foi ativada.",
                              "Your Legendas.net account has not been activated yet."))
                raise ErroCredencial(t("O Legendas.net não aceitou o e-mail ou a senha.",
                              "Legendas.net did not accept the e-mail or the password."))
            if status == 429:
                raise ErroAPI(t("Muitas tentativas de login no Legendas.net. Aguarde um minuto.",
                              "Too many login attempts on Legendas.net. Wait a minute."))
            if status >= 400 or not r.get("access_token"):
                raise ErroAPI(t(f"Legendas.net: falha no login (HTTP {status}).", f"Legendas.net: login failed (HTTP {status})."))
            self.token = r["access_token"]
            self._token_hora = time.time()
            self.tipo_conta = str((r.get("user") or {}).get("user_type", ""))

    def _get(self, caminho, params=None):
        """GET autenticado. Devolve (status, cabeçalhos, bytes); refaz o login se o token venceu."""
        url = self.BASE + caminho
        if params:
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
        for tentativa in range(2):
            self._login(forcar=tentativa > 0)
            status, cab, dados = http(url, cabecalhos={"Authorization": f"Bearer {self.token}"}, timeout=60)
            if status != 401:
                break
        if status == 429:
            raise ErroAPI(t("O Legendas.net pediu para ir mais devagar. Aguarde um minuto e tente de novo.",
                              "Legendas.net asked to slow down. Wait a minute and try again."))
        return status, cab, dados

    def testar(self):
        self._login(forcar=True)
        if self.tipo_conta == "0":
            return t("Login feito. Conta gratuita: 15 downloads por dia.",
                              "Logged in. Free account: 15 downloads per day.")
        return t("Login feito.", "Logged in.")

    @property
    def conta(self):
        return _marca(self.email.lower())

    def _contar(self, esgotou=False):
        """O site não informa o saldo: o programa conta os downloads que ele mesmo fez no dia."""
        hoje = time.strftime("%Y-%m-%d")
        a = anotacao(self.id, self.conta)
        de_hoje = a.get("dia") == hoje
        if esgotou:
            anotar_cota(self.id, self.conta, dia=hoje, esgotada=True,
                        baixadas=(_inteiro(a.get("baixadas")) or 0) if de_hoje else 0)
        else:   # um download que deu certo depois do aviso de limite mostra que a cota renovou
            renovou = not de_hoje or a.get("esgotada")
            anotar_cota(self.id, self.conta, dia=hoje, esgotada=False,
                        baixadas=1 if renovou else (_inteiro(a.get("baixadas")) or 0) + 1)

    def cota(self, consultar=True):
        if consultar and self.tipo_conta is None:
            try:
                self._login()                     # o login diz se a conta é a gratuita
            except ErroAPI:
                pass
        if self.tipo_conta not in (None, "0"):
            return nova_cota(self.id, "desconhecido")
        a = anotacao(self.id, self.conta)
        de_hoje = a.get("dia") == time.strftime("%Y-%m-%d")
        feitos = (_inteiro(a.get("baixadas")) or 0) if de_hoje else 0
        restantes = 0 if de_hoje and a.get("esgotada") else max(0, self.LIMITE_GRATIS - feitos)
        return nova_cota(self.id, limite=self.LIMITE_GRATIS, restantes=restantes, estimada=True)

    def buscar(self, video, info, idiomas, obra=None):
        if not any(i.startswith("pt") for i in idiomas.split(",")):
            return []                             # o site só tem legendas em português
        serie = "season_number" in info
        caminho, chave = ("/api/v1/search/tv", "tv_shows") if serie else ("/api/v1/search/movie", "movies")
        extra = {"tv_season": info["season_number"], "tv_episode": info["episode_number"]} if serie else {}

        tentativas = []
        if obra and obra.get("ids_confiaveis") and obra.get("tmdb_id"):
            tentativas.append(dict(extra, tmdb_id=obra["tmdb_id"]))
        tentativas.append(dict(extra, name=info["query"]))

        def buscar(params):
            self._ritmo_busca.esperar()
            status, _, dados = self._get(caminho, params)
            r = _json(dados)
            if status >= 400:
                raise ErroAPI(f"Legendas.net: {r.get('error') or r.get('message') or r.get('msg') or 'HTTP ' + str(status)}"[:300])
            itens = r.get(chave) or []
            if "name" in params:
                # A busca por nome do site é frouxa e traz outras obras: filtra.
                itens = [i for i in itens if self._combina(i, info["query"])]
            return itens

        itens = tentar_buscas(tentativas, buscar)
        return [nova_opcao("legendasnet", item["path"], item.get("release_name") or item.get("name"),
                           "pt-BR", [item.get("release_name")], video,
                           enviado_por=item.get("uploader") or "",
                           # nas séries o site costuma ter o pacote da temporada (S01, sem E01)
                           pacote=serie and bool(re.search(r"\bS\d{1,2}\b", item.get("release_name") or "", re.I)))
                for item in itens if item.get("path")]

    @staticmethod
    def _combina(item, consulta):
        q, nome, release = normalizar(consulta), normalizar(item.get("name")), normalizar(item.get("release_name"))
        if not q:
            return True
        return bool(nome and (q in nome or nome in q or difflib.SequenceMatcher(None, q, nome).ratio() >= 0.6)) \
            or q in release

    def obter(self, ref, video, info):
        if not str(ref).startswith("/api/"):
            raise ErroAPI(t("Legendas.net: endereço de download inválido.", "Legendas.net: invalid download address."))
        self._ritmo_download.esperar()
        status, cab, dados = self._get(ref)
        tipo = (cab.get("Content-Type") or "").lower()
        if status == 200 and not tipo.startswith("application/json"):
            # Pode vir o .srt puro ou um pacote .zip/.rar (comum em temporadas).
            conteudo, ext = desempacotar(dados, video, info, "Legendas.net")
            if ext is None:
                ext = os.path.splitext(urllib.parse.urlparse(ref).path)[1].lower()
            self._contar()
            return conteudo, ext if ext in EXTENSOES_LEGENDA else ".srt", {}
        msg = str(_json(dados).get("message") or _json(dados).get("msg") or f"HTTP {status}")
        if "limit" in msg.lower():
            # O site responde 200 com um JSON quando a cota diária acaba.
            self._contar(esgotou=True)
            raise ErroAPI(t("Limite diário de downloads do Legendas.net atingido (15 por dia na conta gratuita).",
                              "Daily download limit reached on Legendas.net (15 per day on the free account)."))
        raise ErroAPI(t(f"Legendas.net: não foi possível baixar ({msg}).", f"Legendas.net: the download failed ({msg})."))


# ----------------------------------------------------------------------------
# SubSource.net
# ----------------------------------------------------------------------------

class SubSource:
    id = "subsource"
    nome = "SubSource"
    BASE = "https://api.subsource.net/api/v1"
    IDIOMAS = {"pt-br": "brazilian_portuguese", "pt-pt": "portuguese", "en": "english", "es": "spanish",
               "fr": "french", "it": "italian", "de": "german", "ja": "japanese"}
    ROTULOS = {"brazilian_portuguese": "pt-BR", "portuguese": "pt-PT", "english": "en", "spanish": "es",
               "french": "fr", "italian": "it", "german": "de", "japanese": "ja"}

    def __init__(self, api_key=""):
        self.api_key = (api_key or "").strip()
        self._ritmo = Ritmo(1.05)            # chave gratuita: 60 requisições por minuto

    def _get(self, caminho, params=None, bruto=False):
        """GET com a chave no cabeçalho. Devolve o JSON, ou (cabeçalhos, bytes) com bruto=True."""
        url = self.BASE + caminho + ("?" + urllib.parse.urlencode(params) if params else "")
        for tentativa in range(2):
            self._ritmo.esperar()
            status, cab, dados = http(url, cabecalhos={"X-API-Key": self.api_key, "Accept": "application/json"},
                                      timeout=60 if bruto else 30)
            r = {} if (bruto and status < 400) else _json(dados)
            if status == 429:
                espera = r.get("retryAfter") if isinstance(r, dict) else None
                if tentativa == 0 and isinstance(espera, (int, float)) and espera <= 20:
                    time.sleep(espera + 0.5)       # limite por minuto: vale esperar e repetir
                    continue
                raise ErroAPI(t("Limite de uso do SubSource atingido. Tente de novo mais tarde.",
                              "SubSource usage limit reached. Try again later."))
            break
        if status in (401, 403):
            raise ErroCredencial(t("O SubSource não aceitou a chave de API.", "SubSource did not accept the API key."))
        if status == 404:
            return ({}, b"") if bruto else {}
        if status >= 400 or (isinstance(r, dict) and r.get("success") is False):
            msg = (r.get("message") or r.get("error") or f"HTTP {status}") if isinstance(r, dict) else f"HTTP {status}"
            raise ErroAPI(f"SubSource: {msg}"[:300])
        return (cab, dados) if bruto else r

    def testar(self):
        if not self.api_key:
            raise ErroAPI(t("Informe a chave de API.", "Enter the API key."))
        self._get("/movies/search", {"searchType": "imdb", "imdb": "tt0133093"})
        return t("Chave válida.", "Valid key.")

    def cota(self, consultar=True):
        # A documentação fala em requisições (buscas e downloads juntos): 7.200 por dia na
        # chave gratuita. Não há cota própria de downloads, e o saldo não é acompanhado.
        return nova_cota(self.id, "requisicoes", limite=7200)

    def _achar_obra(self, info, obra):
        """Descobre o identificador da obra no SubSource (por IMDb; se não der, pelo título)."""
        serie = "season_number" in info
        extra = {"season": info["season_number"]} if serie else {}
        consulta = normalizar(info["query"])

        def lista(r):
            dados = r.get("data") if isinstance(r, dict) else None
            return [d for d in dados if isinstance(d, dict) and d.get("movieId")] if isinstance(dados, list) else []

        def ano_ok(d):
            try:
                return serie or not info.get("year") or abs(int(d.get("releaseYear")) - info["year"]) <= 1
            except (TypeError, ValueError):
                return True

        def titulo_ok(d):
            for t in (d.get("title"), d.get("alternateTitle")):
                t = normalizar(t)
                if t and (consulta in t or t in consulta or difflib.SequenceMatcher(None, consulta, t).ratio() >= 0.6):
                    return True
            return False

        if obra and obra.get("ids_confiaveis") and obra.get("imdb_id"):
            achados = lista(self._get("/movies/search", dict(extra, searchType="imdb", imdb=obra["imdb_id"])))
            if achados:
                return achados[0]["movieId"]
        achados = lista(self._get("/movies/search", dict(extra, searchType="text", q=info["query"])))
        bons = [d for d in achados if titulo_ok(d) and ano_ok(d)]
        return bons[0]["movieId"] if bons else None

    def buscar(self, video, info, idiomas, obra=None):
        nomes = [self.IDIOMAS[i] for i in idiomas.split(",") if i in self.IDIOMAS]
        if not nomes:
            return []
        obra_id = self._achar_obra(info, obra)
        if not obra_id:
            return []
        serie = "season_number" in info
        opcoes = []
        for idioma in nomes:
            params = {"movieId": obra_id, "language": idioma, "limit": 100}
            if serie:
                params["seasonNumber"] = info["season_number"]
                params["episodeNumber"] = info["episode_number"]
            dados = self._get("/subtitles", params).get("data")
            for item in dados if isinstance(dados, list) else []:
                if isinstance(item, dict) and item.get("subtitleId"):
                    opcoes.append(self._montar(item, video, serie, idioma))
        return opcoes

    def _montar(self, item, video, serie, idioma):
        versoes = item.get("releaseInfo")
        if isinstance(versoes, str):
            versoes = versoes.splitlines()
        versoes = [v.strip() for v in versoes or [] if isinstance(v, str) and v.strip()]
        release = versoes[0] if versoes else str(item.get("subtitleId"))
        autor = next((c.get("displayname") for c in item.get("contributors") or []
                      if isinstance(c, dict) and c.get("id") == item.get("uploaderId")), "")
        codigo = str(item.get("language") or idioma).lower()
        # pacote da temporada: o nome cita a temporada (S01) mas nenhum episódio (S01E01)
        pacote = serie and not any(re.search(r"S\d{1,2}\W?E\d|\d{1,2}x\d{2}", v, re.I) for v in versoes) \
            and any(re.search(r"\bS\d{1,2}\b|season|temporada|complete", v, re.I) for v in versoes)
        return nova_opcao(
            "subsource", str(item["subtitleId"]), release, self.ROTULOS.get(codigo, codigo), versoes, video,
            surdos=bool(item.get("hearingImpaired")),
            pacote=bool(pacote),
            downloads=item.get("downloads") if isinstance(item.get("downloads"), int) else None,
            enviado_por=autor or "",
        )

    def obter(self, ref, video, info):
        if not str(ref).isdigit():
            raise ErroAPI(t("SubSource: identificador de legenda inválido.", "SubSource: invalid subtitle id."))
        cab, conteudo = self._get(f"/subtitles/{ref}/download", bruto=True)
        if not conteudo:
            raise ErroAPI(t("O SubSource não encontrou mais esta legenda. Busque de novo.",
                              "SubSource no longer has this subtitle. Search again."))
        dados, ext = desempacotar(conteudo, video, info, "SubSource")
        return dados, ext or ".srt", {}


# ----------------------------------------------------------------------------
# Gestdown (acervo do Addic7ed; só séries; não exige conta)
# ----------------------------------------------------------------------------

class Gestdown:
    id = "gestdown"
    nome = "Gestdown"
    BASE = "https://api.gestdown.info"
    IDIOMAS = {"pt-br": "pt-br", "pt-pt": "pt", "en": "en", "es": "es",
               "fr": "fr", "it": "it", "de": "de", "ja": "ja"}
    ROTULOS = {"pt-br": "pt-BR", "pt": "pt-PT"}

    def __init__(self):
        self._ritmo = Ritmo(0.5)
        self._series = {}                     # título pesquisado -> identificador da série

    def _get(self, caminho):
        """Devolve (status, bytes). O serviço responde 423 enquanto atualiza os dados de uma série."""
        for tentativa in range(3):
            self._ritmo.esperar()
            status, _, dados = http(self.BASE + caminho)
            if status == 423 and tentativa < 2:
                time.sleep(6)
                continue
            break
        if status == 423:
            raise ErroAPI(t("O Gestdown está atualizando os dados desta série. Tente de novo em um minuto.",
                              "Gestdown is refreshing the data of this series. Try again in a minute."))
        if status == 429:
            raise ErroAPI(t("O Gestdown pediu para ir mais devagar. Aguarde um instante e tente de novo.",
                              "Gestdown asked to slow down. Wait a moment and try again."))
        if status >= 500:
            raise ErroAPI(t(f"O Gestdown está fora do ar (HTTP {status}).", f"Gestdown is down (HTTP {status})."))
        return status, dados

    def testar(self):
        status, dados = self._get("/shows/search/" + urllib.parse.quote("breaking bad"))
        if status != 200 or not _json(dados).get("shows"):
            raise ErroAPI(t(f"O Gestdown respondeu de forma inesperada (HTTP {status}).",
                              f"Gestdown gave an unexpected answer (HTTP {status})."))
        return t("Serviço respondendo. Não precisa de conta.", "The service is up. No account needed.")

    def cota(self, consultar=True):
        return nova_cota(self.id, "livre")

    def _achar_serie(self, info, obra):
        consulta = info["query"]
        if consulta in self._series:
            return self._series[consulta]
        status, dados = self._get("/shows/search/" + urllib.parse.quote(consulta))
        series = _json(dados).get("shows") or [] if status == 200 else []
        escolhida = None
        tmdb = obra.get("tmdb_id") if obra and obra.get("ids_confiaveis") else None
        if tmdb:
            escolhida = next((s for s in series if s.get("tmdbId") == tmdb), None)
        if not escolhida:
            alvo = normalizar(consulta)
            pontuadas = sorted(((difflib.SequenceMatcher(None, alvo, normalizar(s.get("name"))).ratio(), s)
                                for s in series), key=lambda p: -p[0])
            if pontuadas and pontuadas[0][0] >= 0.8:
                escolhida = pontuadas[0][1]
        self._series[consulta] = escolhida
        return escolhida

    def buscar(self, video, info, idiomas, obra=None):
        if "season_number" not in info:
            return []                             # o serviço só tem séries
        codigos = [self.IDIOMAS[i] for i in idiomas.split(",") if i in self.IDIOMAS]
        serie = self._achar_serie(info, obra) if codigos else None
        if not serie:
            return []
        t, e = info["season_number"], info["episode_number"]
        marca = f"S{t:02d}E{e:02d}"
        opcoes = []
        for codigo in codigos:
            status, dados = self._get(f"/subtitles/get/{serie['id']}/{t}/{e}/{codigo}")
            if status != 200:
                continue
            for item in _json(dados).get("matchingSubtitles") or []:
                if not item.get("completed") or not item.get("downloadUri"):
                    continue                      # tradução ainda incompleta
                versoes = [v.strip(" .") for v in str(item.get("version") or "").split(",") if v.strip(" .")]
                opcoes.append(nova_opcao(
                    "gestdown", item["downloadUri"],
                    f"{serie.get('name')} {marca}" + (f" · {', '.join(versoes)}" if versoes else ""),
                    self.ROTULOS.get(codigo, codigo),
                    [f"{serie.get('name')} {marca} {v}" for v in versoes] or [f"{serie.get('name')} {marca}"], video,
                    surdos=bool(item.get("hearingImpaired")),
                    downloads=item.get("downloadCount") if isinstance(item.get("downloadCount"), int) else None,
                    data=str(item.get("discovered") or "")[:10],
                    enviado_por="Addic7ed",
                ))
        return opcoes

    def obter(self, ref, video, info):
        if not str(ref).startswith("/subtitles/download/"):
            raise ErroAPI(t("Gestdown: endereço de download inválido.", "Gestdown: invalid download address."))
        status, dados = self._get(ref)
        if status == 404:
            raise ErroAPI(t("O Gestdown não encontrou mais esta legenda. Busque de novo.",
                              "Gestdown no longer has this subtitle. Search again."))
        if status >= 400 or not dados:
            raise ErroAPI(t(f"O Gestdown recusou o download (HTTP {status}).",
                              f"Gestdown refused the download (HTTP {status})."))
        conteudo, ext = desempacotar(dados, video, info, "Gestdown")
        return conteudo, ext or ".srt", {}


# ----------------------------------------------------------------------------
# Arquivo original (as legendas embutidas no próprio vídeo; não usa internet)
# ----------------------------------------------------------------------------

def combina_idioma(rotulo, idiomas):
    """O idioma de uma faixa ("pt-BR", "en", "pt"…) é um dos idiomas da busca ("pt-br,en")?
    Um rótulo sem região combina com qualquer região do mesmo idioma, e vice-versa."""
    rotulo = (rotulo or "").strip().lower()
    for alvo in (idiomas or "").lower().split(","):
        alvo = alvo.strip()
        if alvo and (rotulo == alvo or (rotulo.split("-")[0] == alvo.split("-")[0]
                                        and ("-" not in rotulo or "-" not in alvo))):
            return True
    return False


class ArquivoOriginal:
    id = "original"

    @property
    def nome(self):
        return t("Arquivo original", "Original file")

    def testar(self):
        return t("Lê as legendas que já estão dentro do vídeo. Não precisa de conta nem de internet.",
                              "Reads the subtitles already inside the video. No account or internet needed.")

    def cota(self, consultar=True):
        return None                               # nada a mostrar entre os limites de download

    @staticmethod
    def _explicar(erro):
        return {
            "faixa": t("Esta legenda não está mais no vídeo. Busque de novo.",
                              "This subtitle is no longer in the video. Search again."),
            "imagem": t("Esta legenda embutida é uma imagem, não um texto: não dá para salvá-la como arquivo de legenda.",
                              "This embedded subtitle is an image, not text: it cannot be saved as a subtitle file."),
            "sem_suporte": t("O Subhound ainda não sabe extrair este formato de legenda embutida.",
                              "Subhound cannot extract this embedded subtitle format yet."),
            "cifrada": t("Esta legenda embutida está protegida e não pode ser extraída.",
                              "This embedded subtitle is protected and cannot be extracted."),
            "vazia": t("Esta legenda embutida não tem nenhuma fala.", "This embedded subtitle has no lines."),
        }.get(erro.codigo, t("Não consegui ler as legendas embutidas neste vídeo (arquivo incompleto ou danificado).",
                              "Could not read the subtitles embedded in this video (incomplete or damaged file)."))

    def buscar(self, video, info, idiomas, obra=None):
        """Todas as faixas de legenda do vídeo, de qualquer idioma. As que estão no idioma da busca
        (e são texto, não forçadas) vêm como nível 0, feitas para este arquivo; as demais, nível 3."""
        try:
            faixas = embutidas.listar_faixas(video)
        except embutidas.ErroEmbutida as e:
            raise ErroAPI(self._explicar(e))
        opcoes = []
        # "padrão" só diz alguma coisa quando distingue uma faixa das outras
        com_padrao = len(faixas) > 1 and not all(f["padrao"] for f in faixas)
        for f in faixas:
            combina = combina_idioma(f["idioma"], idiomas)
            opcoes.append(nova_opcao(
                self.id, str(f["numero"]), f["nome"] or t(f"Faixa {f['numero']}", f"Track {f['numero']}"),
                f["idioma"], [], video,
                nivel=0 if combina and f["texto"] and not f["forcada"] else 3, similaridade=100,
                embutida=True, outro_idioma=not combina, formato=f["formato"], extraivel=f["texto"],
                motivo=f["motivo"], ext_original=f["ext"] if f["srt"] else "", faixa_nome=f["nome"],
                padrao=f["padrao"] and com_padrao, forcada=f["forcada"], surdos=f["surdos"], falas=f["falas"],
            ))
        return opcoes

    def obter(self, ref, video, info, progresso=None):
        """ref é o número da faixa. A legenda sai sempre em .srt, seja qual for o formato dentro do
        vídeo; "número:original" mantém o formato dela (.ass, .ssa ou .vtt)."""
        numero, _, como = str(ref).partition(":")
        try:
            conteudo, ext = embutidas.extrair_faixa(video, int(numero), None if como == "original" else "srt", progresso)
        except ValueError:
            raise ErroAPI(self._explicar(embutidas.ErroEmbutida("faixa")))
        except embutidas.ErroEmbutida as e:
            raise ErroAPI(self._explicar(e))
        return conteudo, ext, {}


# ----------------------------------------------------------------------------
# Busca em todos os provedores
# ----------------------------------------------------------------------------

def criar_provedores(cfg):
    """Monta os provedores ativos e configurados, na ordem de prioridade."""
    c = {**PADROES, **cfg}
    provedores = {}
    if c["embutidas_ativo"]:
        provedores["original"] = ArquivoOriginal()
    if c["os_ativo"]:      # busca funciona sem chave; só o download exige
        provedores["opensubtitles"] = OpenSubtitles(c["api_key"], c["usuario"], c["senha"])
    if c["subdl_ativo"] and c["subdl_api_key"]:
        provedores["subdl"] = SubDL(c["subdl_api_key"])
    if c["subsource_ativo"] and c["subsource_api_key"]:
        provedores["subsource"] = SubSource(c["subsource_api_key"])
    if c["legendasnet_ativo"] and c["legendasnet_email"] and c["legendasnet_senha"]:
        provedores["legendasnet"] = LegendasNet(c["legendasnet_email"], c["legendasnet_senha"])
    if c["gestdown_ativo"]:
        provedores["gestdown"] = Gestdown()
    return provedores


def buscar_em_um(provedor, video, idiomas, obra=None):
    """Busca num único provedor. Devolve (opções, obra); a obra (pôster, título e
    códigos IMDb/TMDB) só vem do OpenSubtitles e serve de pista para os demais."""
    video = Path(video)
    info = interpretar_nome(video.stem)
    if provedor.id == "opensubtitles":
        return provedor.buscar(video, info, idiomas)
    return provedor.buscar(video, info, idiomas, obra), None


def buscar_em_todos(provedores, video, idiomas):
    """Busca nos provedores ativos. Devolve {"opcoes", "obra", "falhas"}.
    O OpenSubtitles vai primeiro porque identifica a obra (IMDb/TMDB), o que
    torna a busca nos outros mais precisa; os demais rodam em paralelo."""
    video = Path(video)
    info = interpretar_nome(video.stem)
    opcoes, obra, falhas = [], {}, []

    primeiro = provedores.get("opensubtitles")
    if primeiro:
        try:
            achadas, obra = primeiro.buscar(video, info, idiomas)
            opcoes += achadas
        except ErroAPI as e:
            falhas.append({"provedor": primeiro.id, "nome": primeiro.nome, "erro": str(e)})

    trava = threading.Lock()

    def rodar(p):
        try:
            achadas = p.buscar(video, info, idiomas, obra)
            with trava:
                opcoes.extend(achadas)
        except ErroAPI as e:
            with trava:
                falhas.append({"provedor": p.id, "nome": p.nome, "erro": str(e)})
        except Exception as e:  # noqa: BLE001 - um provedor com defeito não derruba os outros
            with trava:
                falhas.append({"provedor": p.id, "nome": p.nome, "erro": f"Erro inesperado: {e}"})

    tarefas = [threading.Thread(target=rodar, args=(p,), daemon=True)
               for pid, p in provedores.items() if pid != "opensubtitles"]
    for t in tarefas:
        t.start()
    for t in tarefas:
        t.join()

    ordem = list(provedores)
    opcoes.sort(key=lambda o: (o["nivel"], not o.get("embutida"), o["automatica"], -o["similaridade"],
                               -(o["downloads"] or 0), ordem.index(o["provedor"])))
    return {"opcoes": opcoes, "falhas": falhas,
            "obra": {"poster": obra.get("poster"), "titulo": obra.get("titulo")}}
