"""
Legendas embutidas no próprio vídeo: lista as faixas de legenda de um arquivo
Matroska (.mkv, .webm) ou MP4 (.mp4, .m4v, .mov) e extrai uma delas como texto.

Só usa a biblioteca padrão do Python e não depende do resto do Subhound.

    listar_faixas(caminho)            -> [faixa, ...]
    extrair_faixa(caminho, numero)    -> (bytes do arquivo de legenda, extensão)

Cada faixa é um dicionário:
    numero   número da faixa dentro do arquivo
    formato  "srt", "ass", "ssa", "vtt", "tx3g", "pgs", "vobsub", "dvb"…
    ext      extensão do arquivo extraído (".srt", ".ass"…), "" se não dá para extrair
    texto    True se a legenda é texto e pode ser extraída
    motivo   por que não pode: "imagem", "sem_suporte" ou "cifrada"
    srt      True se também pode ser convertida para .srt (ASS, SSA e WebVTT)
    idioma   rótulo curto ("pt-BR", "en", "es"…; "und" quando o arquivo não informa)
    nome     título da faixa, como está no arquivo
    padrao, forcada, surdos   marcações da faixa
    falas    quantas falas a faixa tem, quando o arquivo informa
"""

import html
import os
import re
import struct
import zlib

LEITOR_CURTO = 16 * 1024        # leituras salteadas (lista de faixas, extração pelo índice)
LEITOR_LONGO = 256 * 1024       # leitura do arquivo inteiro
LIMITE_ELEMENTO = 256 * 1024 * 1024


class ErroEmbutida(Exception):
    """O motivo vem em .codigo: "ilegivel", "faixa", "imagem", "sem_suporte", "cifrada" ou "vazia"."""

    def __init__(self, codigo, detalhe=""):
        super().__init__(f"{codigo}: {detalhe}" if detalhe else codigo)
        self.codigo = codigo


# ----------------------------------------------------------------------------
# Idiomas e marcações
# ----------------------------------------------------------------------------

_ISO = {
    "por": "pt", "eng": "en", "spa": "es", "fre": "fr", "fra": "fr", "ger": "de", "deu": "de", "ita": "it",
    "jpn": "ja", "kor": "ko", "chi": "zh", "zho": "zh", "rus": "ru", "ara": "ar", "dut": "nl", "nld": "nl",
    "swe": "sv", "nor": "no", "nob": "nb", "nno": "nn", "dan": "da", "fin": "fi", "pol": "pl", "tur": "tr",
    "gre": "el", "ell": "el", "heb": "he", "hin": "hi", "hun": "hu", "cze": "cs", "ces": "cs", "rum": "ro",
    "ron": "ro", "tha": "th", "vie": "vi", "ind": "id", "may": "ms", "msa": "ms", "ukr": "uk", "bul": "bg",
    "hrv": "hr", "srp": "sr", "slo": "sk", "slk": "sk", "slv": "sl", "cat": "ca", "baq": "eu", "eus": "eu",
    "glg": "gl", "tam": "ta", "tel": "te", "ben": "bn", "per": "fa", "fas": "fa", "ice": "is", "isl": "is",
    "est": "et", "lav": "lv", "lit": "lt", "mal": "ml", "kan": "kn", "mar": "mr", "urd": "ur", "lat": "la",
    "tgl": "tl", "bos": "bs", "mac": "mk", "mkd": "mk", "alb": "sq", "sqi": "sq", "geo": "ka", "kat": "ka",
    "arm": "hy", "hye": "hy", "wel": "cy", "cym": "cy", "gle": "ga", "afr": "af", "swa": "sw", "pan": "pa",
    "guj": "gu", "bur": "my", "mya": "my", "khm": "km", "mon": "mn", "nep": "ne", "sin": "si",
}
_RE_BRASIL = re.compile(r"bra[sz]il|\bpt[-_ ]?br\b|\(br\)", re.I)
_RE_PORTUGAL = re.compile(r"portugal|\bpt[-_ ]?pt\b|europe|ib[eé]ri", re.I)
_RE_FORCADA = re.compile(r"forced|for[cç]ad|\bsigns?\b|\bsongs?\b", re.I)
_RE_SURDOS = re.compile(r"\bSDH\b|\bCC\b|hearing|surdos|closed.?caption", re.I)


def _rotulo(lingua, bcp47, nome):
    """O idioma da faixa como rótulo curto: "pt-BR", "en", "es-419", "zh-Hans", "und"…"""
    base, regiao = "", ""
    partes = [p for p in re.split(r"[-_]", (bcp47 or "").strip()) if p]
    if partes:
        base = partes[0].lower()
        for p in partes[1:]:
            if len(p) == 4 and p.isalpha():
                regiao = regiao or p.title()                    # escrita: zh-Hans, sr-Latn
            elif (len(p) == 2 and p.isalpha()) or (len(p) == 3 and p.isdigit()):
                regiao = p.upper()                              # país ou região: pt-BR, es-419
                break
    else:
        base = (lingua or "").strip().lower()
    base = _ISO.get(base, base)
    if not base or base in ("und", "unk", "xx"):
        return "und"
    if base == "pt" and not regiao:
        if _RE_BRASIL.search(nome or ""):
            regiao = "BR"
        elif _RE_PORTUGAL.search(nome or ""):
            regiao = "PT"
    return f"{base}-{regiao}" if regiao else base


def _desambiguar(faixas):
    """Num arquivo com uma faixa "pt-BR" e outra só "pt", a segunda é o português de Portugal (e vice-versa)."""
    rotulos = {f["idioma"] for f in faixas}
    for de, para in (("pt-BR", "pt-PT"), ("pt-PT", "pt-BR")):
        if de in rotulos and para not in rotulos:
            for f in faixas:
                if f["idioma"] == "pt":
                    f["idioma"] = para
    return faixas


# ----------------------------------------------------------------------------
# Textos de saída
# ----------------------------------------------------------------------------

def _hora(ms, separador=","):
    h, resto = divmod(max(0, ms), 3600000)
    m, resto = divmod(resto, 60000)
    s, ms = divmod(resto, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{separador}{ms:03d}"


def _hora_ass(ms):
    """O ASS conta em centésimos de segundo (arredondados, como fazem o ffmpeg e o mkvextract)."""
    h, resto = divmod((max(0, ms) + 5) // 10, 360000)
    m, resto = divmod(resto, 6000)
    s, cs = divmod(resto, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _dec(dados):
    dados = bytes(dados)
    if dados[:2] in (b"\xfe\xff", b"\xff\xfe"):
        return dados.decode("utf-16", "replace")
    return dados.decode("utf-8-sig", "replace").replace("\0", "")


def _linhas(texto):
    """As linhas de uma fala, sem linhas em branco (que partiriam a fala em duas num .srt)."""
    return [l.rstrip() for l in texto.replace("\r\n", "\n").replace("\r", "\n").split("\n") if l.strip()]


def _srt(falas):
    """falas: [(início em ms, fim em ms, texto)]. UTF-8 com BOM, para TVs e players antigos acertarem os acentos."""
    blocos, vistas = [], set()
    for ini, fim, texto in sorted(falas, key=lambda f: (f[0], f[1])):
        linhas = _linhas(texto)
        chave = (ini, fim, tuple(linhas))
        if not linhas or chave in vistas:
            continue
        vistas.add(chave)
        blocos.append(f"{len(blocos) + 1}\r\n{_hora(ini)} --> {_hora(max(fim, ini + 1))}\r\n" + "\r\n".join(linhas) + "\r\n")
    if not blocos:
        raise ErroEmbutida("vazia")
    return "\r\n".join(blocos).encode("utf-8-sig")


_RE_BLOCO_ASS = re.compile(r"\{([^}]*)\}")
_RE_ITALICO = re.compile(r"\\i([01]?)(?![A-Za-z0-9])")


def _texto_ass(texto):
    """O texto de uma fala ASS sem as marcações de estilo (só o itálico é mantido)."""
    if re.search(r"\\p[1-9]", texto):
        return ""                                   # desenho vetorial, não é fala
    texto = _RE_BLOCO_ASS.sub(lambda m: "".join("<i>" if v == "1" else "</i>" for v in _RE_ITALICO.findall(m.group(1))), texto)
    texto = texto.replace("\\N", "\n").replace("\\n", "\n").replace("\\h", " ")
    texto = re.sub(r"^((?:\s*</i>)+)", "", texto).replace("<i></i>", "")
    if texto.count("<i>") > texto.count("</i>"):
        texto += "</i>"
    return texto


def _campos_ass(dados):
    """ReadOrder, Layer, Style, Name, MarginL, MarginR, MarginV, Effect, Text."""
    campos = _dec(dados).split(",", 8)
    return campos if len(campos) == 9 else None


def _ass(privado, eventos, ssa):
    cabecalho = _dec(privado).replace("\r\n", "\n").strip("\n ")
    if "[events]" not in cabecalho.lower():
        formato = ("Format: Marked, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text" if ssa else
                   "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text")
        cabecalho += "\n\n[Events]\n" + formato
    falas = []
    for n, (ini, fim, dados, _) in enumerate(eventos):
        campos = _campos_ass(dados)
        if not campos:
            continue
        ordem = int(campos[0]) if campos[0].strip().lstrip("-").isdigit() else n
        camada = "Marked=0" if ssa else campos[1]
        falas.append((ordem, n, f"Dialogue: {camada},{_hora_ass(ini)},{_hora_ass(fim)}," + ",".join(campos[2:]).replace("\r", "").replace("\n", "\\N")))
    if not falas:
        raise ErroEmbutida("vazia")
    falas.sort()
    return ("\r\n".join(cabecalho.split("\n") + [f[2] for f in falas]) + "\r\n").encode("utf-8-sig")


def _ass_em_falas(eventos):
    falas = []
    for ini, fim, dados, _ in eventos:
        campos = _campos_ass(dados)
        if campos:
            falas.append((ini, fim, _texto_ass(campos[8])))
    return falas


def _vtt_partes(dados, adicional, antigo):
    """(identificador, ajustes, texto) de uma fala WebVTT guardada num Matroska."""
    if antigo:                                      # D_WEBVTT/*: identificador, ajustes e texto no mesmo bloco
        partes = _dec(dados).replace("\r\n", "\n").split("\n", 2) + ["", ""]
        return partes[0], partes[1], partes[2]
    extras = _dec(adicional or b"").replace("\r\n", "\n").split("\n") + ["", ""]
    return extras[1], extras[0], _dec(dados)


def _vtt(privado, eventos, antigo):
    cabecalho = _dec(privado).replace("\r\n", "\n").strip()
    if not cabecalho.startswith("WEBVTT"):
        cabecalho = "WEBVTT" + ("\n\n" + cabecalho if cabecalho else "")
    blocos = [cabecalho]
    for ini, fim, dados, adicional in eventos:
        ident, ajustes, texto = _vtt_partes(dados, adicional, antigo)
        linhas = _linhas(texto)
        if not linhas:
            continue
        tempo = f"{_hora(ini, '.')} --> {_hora(max(fim, ini + 1), '.')}" + (f" {ajustes.strip()}" if ajustes.strip() else "")
        blocos.append("\n".join(([ident.strip()] if ident.strip() else []) + [tempo] + linhas))
    if len(blocos) < 2:
        raise ErroEmbutida("vazia")
    return ("\n\n".join(blocos) + "\n").encode("utf-8")


def _texto_vtt(texto):
    """Texto de uma fala WebVTT para .srt: ficam só itálico, negrito e sublinhado."""
    return html.unescape(re.sub(r"<(?!/?[ibu]>)[^>]*>", "", texto))


# ----------------------------------------------------------------------------
# Matroska (.mkv, .webm)
# ----------------------------------------------------------------------------

_EBML, _SEGMENTO = 0x1A45DFA3, 0x18538067
_SEEKHEAD, _SEEK, _SEEK_ID, _SEEK_POS = 0x114D9B74, 0x4DBB, 0x53AB, 0x53AC
_INFO, _ESCALA = 0x1549A966, 0x2AD7B1
_TRACKS, _ENTRADA = 0x1654AE6B, 0xAE
_CLUSTER, _TS, _SIMPLES, _GRUPO, _BLOCO, _DURACAO = 0x1F43B675, 0xE7, 0xA3, 0xA0, 0xA1, 0x9B
_ADICOES, _MAIS, _ADICIONAL = 0x75A1, 0xA6, 0xA5
_CUES, _PONTO, _CUE_POS, _CUE_FAIXA, _CUE_CLUSTER, _CUE_REL = 0x1C53BB6B, 0xBB, 0xB7, 0xF7, 0xF1, 0xF0
_TAGS, _TAG, _ALVOS, _ALVO_UID, _TAG_SIMPLES, _TAG_NOME, _TAG_TEXTO = 0x1254C367, 0x7373, 0x63C0, 0x63C5, 0x67C8, 0x45A3, 0x4487
_TOPO = {_SEEKHEAD, _INFO, _TRACKS, _CLUSTER, _CUES, _TAGS, 0x1941A469, 0x1043A770}   # + anexos e capítulos

# codec -> (formato, extensão, é texto?)
_CODECS = {
    "S_TEXT/UTF8": ("srt", ".srt", True), "S_TEXT/ASCII": ("srt", ".srt", True),
    "S_TEXT/ASS": ("ass", ".ass", True), "S_ASS": ("ass", ".ass", True),
    "S_TEXT/SSA": ("ssa", ".ssa", True), "S_SSA": ("ssa", ".ssa", True),
    "S_TEXT/WEBVTT": ("vtt", ".vtt", True), "D_WEBVTT/SUBTITLES": ("vtt", ".vtt", True),
    "D_WEBVTT/CAPTIONS": ("vtt", ".vtt", True),
    "S_HDMV/PGS": ("pgs", "", False), "S_VOBSUB": ("vobsub", "", False), "S_DVBSUB": ("dvb", "", False),
    "S_IMAGE/BMP": ("bmp", "", False),
}
_IMAGENS = {"pgs", "vobsub", "dvb", "bmp"}


def _vint(d, p):
    """Inteiro de tamanho variável em d[p:], sem o bit de marca: (valor, posição seguinte)."""
    b = d[p]
    n = 9 - b.bit_length()
    if n > 8 or p + n > len(d):
        raise IndexError
    return int.from_bytes(d[p:p + n], "big") & ((1 << (7 * n)) - 1), p + n


def _cab(d, p=0):
    """Cabeçalho de um elemento EBML em d[p:]: (id, tamanho, onde começam os dados).
    O tamanho é None quando o elemento não diz quanto mede. IndexError se d acabar antes."""
    b = d[p]
    n = 9 - b.bit_length()
    if n > 4:
        raise ErroEmbutida("ilegivel", "identificador de elemento inválido")
    if p + n >= len(d):
        raise IndexError
    ident = int.from_bytes(d[p:p + n], "big")
    p += n
    m = 9 - d[p].bit_length()
    if m > 8:
        raise ErroEmbutida("ilegivel", "tamanho de elemento inválido")
    if p + m > len(d):
        raise IndexError
    cheio = (1 << (7 * m)) - 1
    tam = int.from_bytes(d[p:p + m], "big") & cheio
    return ident, (None if tam == cheio else tam), p + m


def _filhos(d, p=0, fim=None):
    """Os elementos dentro de d[p:fim]: (id, início dos dados, fim dos dados)."""
    fim = len(d) if fim is None else fim
    while p < fim:
        try:
            ident, tam, ini = _cab(d, p)
        except IndexError:
            return
        f = fim if tam is None else min(ini + tam, fim)
        yield ident, ini, f
        p = f


def _num(d, a, b):
    return int.from_bytes(d[a:b], "big")


def _txt(d, a, b):
    return bytes(d[a:b]).split(b"\0")[0].decode("utf-8", "replace").strip()


_INDICES = {}       # (caminho, tamanho, data) -> índice das legendas do último arquivo aberto


class _Matroska:
    def __init__(self, f, tamanho, caminho):
        self.f, self.tamanho, self.caminho = f, tamanho, caminho
        self.escala = 1000000               # nanossegundos por unidade de tempo
        self.onde = {}                      # id de um elemento de topo -> posição no arquivo
        self.cluster = None                 # posição do primeiro cluster
        ident, tam, ini = self._cab_em(0)
        if ident != _EBML or tam is None:
            raise ErroEmbutida("ilegivel", "não é Matroska")
        p = ini + tam
        for _ in range(64):                 # pode haver um Void antes do segmento
            ident, tam, ini = self._cab_em(p)
            if ident == _SEGMENTO or ident is None or tam is None:
                break
            p = ini + tam
        if ident != _SEGMENTO:
            raise ErroEmbutida("ilegivel", "segmento não encontrado")
        self.ini = ini
        self.fim = tamanho if tam is None else min(ini + tam, tamanho)
        self._mapear()
        info = self._dados(self.onde.get(_INFO), _INFO)
        for ident, a, b in _filhos(info or b""):
            if ident == _ESCALA:
                self.escala = _num(info, a, b) or 1000000
        faixas = self._dados(self.onde.get(_TRACKS), _TRACKS)
        if faixas is None:
            raise ErroEmbutida("ilegivel", "lista de faixas não encontrada")
        self.faixas = [c for c in (self._entrada(faixas, a, b) for ident, a, b in _filhos(faixas) if ident == _ENTRADA)
                       if c["tipo"] == 0x11 and c["numero"] is not None]
        self._falas()

    # ---------- leitura ----------

    def _cab_em(self, pos):
        """Cabeçalho do elemento na posição pos do arquivo; (None, None, pos) se o arquivo acabou."""
        self.f.seek(pos)
        try:
            ident, tam, ini = _cab(self.f.read(16))
        except IndexError:
            return None, None, pos
        return ident, tam, pos + ini

    def _ler(self, pos, tam):
        self.f.seek(pos)
        return self.f.read(tam)

    def _dados(self, pos, esperado):
        """O conteúdo do elemento de topo em pos, ou None se ali não está o que se esperava."""
        if pos is None or not 0 <= pos < self.tamanho:
            return None
        ident, tam, ini = self._cab_em(pos)
        if ident != esperado or tam is None or tam > LIMITE_ELEMENTO:
            return None
        return self._ler(ini, tam)

    def _mapear(self):
        """Acha os elementos de topo (informações, faixas, índice, marcações) e o primeiro cluster."""
        p = self.ini
        while p < self.fim:
            ident, tam, ini = self._cab_em(p)
            if ident is None:
                break
            if ident == _CLUSTER:
                self.cluster = p
                break
            self.onde.setdefault(ident, p)
            if ident == _SEEKHEAD:
                self._seekhead(p)
            if tam is None:
                break
            p = ini + tam
        if _TRACKS not in self.onde and self.cluster is not None:
            p = self.cluster                # sem sumário e com as faixas depois dos clusters: pula um a um
            while p < self.fim:
                ident, tam, ini = self._cab_em(p)
                if ident is None or tam is None:
                    break
                if ident != _CLUSTER:
                    self.onde.setdefault(ident, p)
                p = ini + tam

    def _seekhead(self, pos, nivel=0):
        d = self._dados(pos, _SEEKHEAD)
        for ident, a, b in _filhos(d or b""):
            if ident != _SEEK:
                continue
            qual = onde = None
            for ident2, a2, b2 in _filhos(d, a, b):
                if ident2 == _SEEK_ID:
                    qual = _num(d, a2, b2)
                elif ident2 == _SEEK_POS:
                    onde = self.ini + _num(d, a2, b2)
            if qual is None or onde is None or qual == _CLUSTER:
                continue
            if qual == _SEEKHEAD:
                if nivel < 2 and onde != pos:
                    self._seekhead(onde, nivel + 1)
            else:
                self.onde.setdefault(qual, onde)

    def _entrada(self, d, a, b):
        c = {"numero": None, "uid": None, "tipo": None, "codec": "", "privado": b"", "lingua": "eng", "bcp47": "",
             "nome": "", "padrao": True, "forcada": False, "surdos": False, "compressao": None, "escopo": 1,
             "cifrada": False, "falas": None}
        for ident, i, f in _filhos(d, a, b):
            if ident == 0xD7:
                c["numero"] = _num(d, i, f)
            elif ident == 0x73C5:
                c["uid"] = _num(d, i, f)
            elif ident == 0x83:
                c["tipo"] = _num(d, i, f)
            elif ident == 0x86:
                c["codec"] = _txt(d, i, f)
            elif ident == 0x63A2:
                c["privado"] = bytes(d[i:f])
            elif ident == 0x22B59C:
                c["lingua"] = _txt(d, i, f)
            elif ident == 0x22B59D:
                c["bcp47"] = _txt(d, i, f)
            elif ident == 0x536E:
                c["nome"] = _txt(d, i, f)
            elif ident == 0x88:
                c["padrao"] = bool(_num(d, i, f))
            elif ident == 0x55AA:
                c["forcada"] = bool(_num(d, i, f))
            elif ident == 0x55AB:
                c["surdos"] = bool(_num(d, i, f))
            elif ident == 0x6D80:
                self._codificacoes(d, i, f, c)
        return c

    @staticmethod
    def _codificacoes(d, a, b, c):
        """ContentEncodings: compressão (zlib ou cabeçalho removido) ou criptografia da faixa."""
        for ident, i, f in _filhos(d, a, b):
            if ident != 0x6240:
                continue
            escopo, tipo, algoritmo, ajuste = 1, 0, 0, b""
            for ident2, i2, f2 in _filhos(d, i, f):
                if ident2 == 0x5032:
                    escopo = _num(d, i2, f2)
                elif ident2 == 0x5033:
                    tipo = _num(d, i2, f2)
                elif ident2 == 0x5035:
                    tipo = 1
                elif ident2 == 0x5034:
                    for ident3, i3, f3 in _filhos(d, i2, f2):
                        if ident3 == 0x4254:
                            algoritmo = _num(d, i3, f3)
                        elif ident3 == 0x4255:
                            ajuste = bytes(d[i3:f3])
            if tipo == 1 or c["compressao"] is not None:
                c["cifrada"] = True                 # criptografada, ou com duas codificações encadeadas
            else:
                c["compressao"], c["escopo"] = (algoritmo, ajuste), escopo

    @staticmethod
    def _desfazer(c, dados):
        if c["compressao"] is None:
            return dados
        algoritmo, ajuste = c["compressao"]
        if algoritmo == 0:
            return zlib.decompress(dados)
        if algoritmo == 3:
            return ajuste + bytes(dados)
        raise ErroEmbutida("sem_suporte", "compressão não suportada")

    def _falas(self):
        """Quantas falas tem cada faixa, pelas estatísticas que o mkvmerge grava no arquivo."""
        d = self._dados(self.onde.get(_TAGS), _TAGS)
        por_uid = {}
        for ident, a, b in _filhos(d or b""):
            if ident != _TAG:
                continue
            uids, total = [], None
            for ident2, a2, b2 in _filhos(d, a, b):
                if ident2 == _ALVOS:
                    uids += [_num(d, a3, b3) for ident3, a3, b3 in _filhos(d, a2, b2) if ident3 == _ALVO_UID]
                elif ident2 == _TAG_SIMPLES:
                    nome = texto = ""
                    for ident3, a3, b3 in _filhos(d, a2, b2):
                        if ident3 == _TAG_NOME:
                            nome = _txt(d, a3, b3)
                        elif ident3 == _TAG_TEXTO:
                            texto = _txt(d, a3, b3)
                    if nome.upper().startswith("NUMBER_OF_FRAMES") and texto.isdigit():
                        total = int(texto)
            for uid in uids:
                por_uid[uid] = total
        for c in self.faixas:
            c["falas"] = por_uid.get(c["uid"]) or None

    def publicas(self):
        saida = []
        for c in self.faixas:
            formato, ext, texto = _CODECS.get(c["codec"], (c["codec"].split("/")[-1].lower() or "?", "", False))
            motivo = ""
            if c["cifrada"]:
                texto, motivo = False, "cifrada"
            elif not texto:
                motivo = "imagem" if formato in _IMAGENS else "sem_suporte"
            saida.append({
                "numero": c["numero"], "formato": formato, "ext": ext if texto else "", "texto": texto, "motivo": motivo,
                "srt": texto and formato in ("ass", "ssa", "vtt"), "codec": c["codec"],
                "idioma": _rotulo(c["lingua"], c["bcp47"], c["nome"]), "nome": c["nome"], "padrao": c["padrao"],
                "forcada": c["forcada"] or bool(_RE_FORCADA.search(c["nome"])),
                "surdos": c["surdos"] or bool(_RE_SURDOS.search(c["nome"])), "falas": c["falas"],
            })
        return _desambiguar(saida)

    # ---------- blocos ----------

    @staticmethod
    def _grupo(d, numero, ts):
        """Um BlockGroup já lido: (tempo, duração, dados, adicional), ou None se é de outra faixa."""
        dados = duracao = adicional = None
        tempo = 0
        for ident, a, b in _filhos(d):
            if ident == _BLOCO:
                faixa, q = _vint(d, a)
                if faixa != numero or q + 3 > b:
                    return None
                tempo = ts + struct.unpack(">h", d[q:q + 2])[0]
                dados = d[q + 3:b]
            elif ident == _DURACAO:
                duracao = _num(d, a, b)
            elif ident == _ADICOES and adicional is None:
                for ident2, a2, b2 in _filhos(d, a, b):
                    if ident2 == _MAIS:
                        for ident3, a3, b3 in _filhos(d, a2, b2):
                            if ident3 == _ADICIONAL and adicional is None:
                                adicional = d[a3:b3]
        return None if dados is None else (tempo, duracao, dados, adicional)

    def _elemento(self, p, numero, ts, eventos, vistos):
        """Lê o elemento de cluster que começa em p e guarda em `eventos` se for uma fala da faixa.
        Devolve (posição do próximo elemento, o que era, valor): "nosso", "alheio" (bloco de outra
        faixa), "ts" (o tempo do cluster, em valor), "outro", "topo" (acabou o cluster) ou "fim"."""
        f = self.f
        f.seek(p)
        cab = f.read(16)
        try:
            ident, tam, i = _cab(cab)
        except IndexError:
            return None, "fim", None
        if tam is None or ident in _TOPO:
            return p, "topo", None
        ini = p + i
        prox = ini + tam
        if ident == _TS:
            return prox, "ts", int.from_bytes(cab[i:i + tam] if i + tam <= len(cab) else self._ler(ini, tam), "big")
        if ident == _SIMPLES:
            try:
                faixa, q = _vint(cab, i)
            except IndexError:
                return prox, "outro", None
            if faixa != numero:
                return prox, "alheio", None
            if p not in vistos:
                vistos.add(p)
                d = self._ler(ini, tam)
                q -= i
                if len(d) >= q + 3:
                    eventos.append((ts + struct.unpack(">h", d[q:q + 2])[0], None, d[q + 3:], None, p))
            return prox, "nosso", None
        if ident == _GRUPO:
            try:                # o Block costuma ser o primeiro filho: dá para saber a faixa sem ler o grupo
                ident2, _, i2 = _cab(cab, i)
                if ident2 == _BLOCO and _vint(cab, i2)[0] != numero:
                    return prox, "alheio", None
            except IndexError:
                pass
            evento = self._grupo(self._ler(ini, tam), numero, ts)
            if evento is None:
                return prox, "alheio", None
            if p not in vistos:
                vistos.add(p)
                eventos.append(evento + (p,))
            return prox, "nosso", None
        return prox, "outro", None

    def _ler_cluster(self, ini, fim, numero, eventos, vistos):
        """Todas as falas da faixa dentro de um cluster. Devolve onde o cluster acabou."""
        p, ts = ini, 0
        while p < fim:
            prox, tipo, valor = self._elemento(p, numero, ts, eventos, vistos)
            if tipo == "fim":
                return fim
            if tipo == "topo":
                return p
            if tipo == "ts":
                ts = valor
            p = prox
        return p

    def _tempo_do_cluster(self, ini, fim):
        p = ini
        while p < fim:
            prox, tipo, valor = self._elemento(p, -1, 0, [], set())
            if tipo == "ts":
                return valor
            if tipo != "outro":
                break
            p = prox
        return 0

    # ---------- extração pelo índice (Cues) ----------

    def _indice(self):
        """{faixa: [(posição do cluster, posição relativa do bloco ou None)]} das faixas de legenda."""
        chave = (os.path.abspath(self.caminho), self.tamanho, os.path.getmtime(self.caminho))
        if chave in _INDICES:
            return _INDICES[chave]
        d = self._dados(self.onde.get(_CUES), _CUES)
        quais = {c["numero"] for c in self.faixas}
        tabela = {}
        for ident, a, b in _filhos(d or b""):
            if ident != _PONTO:
                continue
            for ident2, a2, b2 in _filhos(d, a, b):
                if ident2 != _CUE_POS:
                    continue
                faixa = cluster = rel = None
                for ident3, a3, b3 in _filhos(d, a2, b2):
                    if ident3 == _CUE_FAIXA:
                        faixa = _num(d, a3, b3)
                    elif ident3 == _CUE_CLUSTER:
                        cluster = _num(d, a3, b3)
                    elif ident3 == _CUE_REL:
                        rel = _num(d, a3, b3)
                if faixa in quais and cluster is not None:
                    tabela.setdefault(faixa, []).append((self.ini + cluster, rel))
        _INDICES.clear()
        _INDICES[chave] = tabela
        return tabela

    def _pelo_indice(self, numero):
        """As falas da faixa, indo direto aos blocos apontados pelo índice. None se o índice não serve."""
        entradas = self._indice().get(numero)
        if not entradas:
            return None
        por_cluster = {}
        for cluster, rel in entradas:
            por_cluster.setdefault(cluster, set()).add(rel)
        eventos, vistos = [], set()
        for cluster in sorted(por_cluster):
            ident, tam, ini = self._cab_em(cluster)
            if ident != _CLUSTER:
                return None                         # o índice não confere com o arquivo
            fim = self.fim if tam is None else min(ini + tam, self.fim)
            rels = por_cluster[cluster]
            inteiro = None in rels
            if not inteiro:
                ts = self._tempo_do_cluster(ini, fim)
                for rel in sorted(rels):
                    # falas com o mesmo tempo vêm em blocos seguidos e podem ter uma só entrada no índice
                    p, achou = ini + rel, False
                    try:
                        while p < fim:
                            p, tipo, _ = self._elemento(p, numero, ts, eventos, vistos)
                            if tipo != "nosso":
                                break
                            achou = True
                    except ErroEmbutida:
                        achou = False
                    if not achou:                   # a posição relativa não aponta para um bloco da faixa
                        inteiro = True
                        break
            if inteiro:
                self._ler_cluster(ini, fim, numero, eventos, vistos)
        return eventos

    # ---------- extração lendo o arquivo inteiro ----------

    def _varrer(self, numero, progresso):
        eventos, vistos = [], set()
        curto = self.f
        with open(self.caminho, "rb", buffering=LEITOR_LONGO) as longo:
            self.f = longo
            try:
                p = self.cluster
                while p is not None and p < self.fim:
                    ident, tam, ini = self._cab_em(p)
                    if ident is None:
                        break
                    if ident == _CLUSTER:
                        p = self._ler_cluster(ini, self.fim if tam is None else min(ini + tam, self.fim),
                                              numero, eventos, vistos)
                        if progresso:
                            progresso(min(1.0, p / max(1, self.tamanho)))
                    elif tam is None:
                        break
                    else:
                        p = ini + tam
            finally:
                self.f = curto
        return eventos

    # ---------- extração ----------

    def eventos(self, c, progresso=None, completa=False):
        """As falas da faixa, em ordem: [(início em ms, fim em ms, dados, adicional)]."""
        brutos = None if completa else self._pelo_indice(c["numero"])
        if not brutos or (c["falas"] and len(brutos) < c["falas"]):
            brutos = self._varrer(c["numero"], progresso)       # sem índice, ou o índice não cobre a faixa toda
        brutos.sort(key=lambda e: (e[0], e[4]))
        saida = []
        for tempo, duracao, dados, adicional, _ in brutos:
            if c["escopo"] & 1:
                dados = self._desfazer(c, dados)
            ini = max(0, tempo) * self.escala // 1000000
            fim = None if duracao is None else max(0, tempo + duracao) * self.escala // 1000000
            saida.append([ini, fim, dados, adicional])
        for i, e in enumerate(saida):               # fala sem duração: vai até a próxima, no máximo 5 segundos
            if e[1] is None:
                depois = next((o[0] for o in saida[i + 1:] if o[0] > e[0]), e[0] + 5000)
                e[1] = min(depois, e[0] + 5000)
        return saida

    def extrair(self, numero, como=None, progresso=None, completa=False):
        c = next((c for c in self.faixas if c["numero"] == numero), None)
        if c is None:
            raise ErroEmbutida("faixa")
        formato, ext, texto = _CODECS.get(c["codec"], ("", "", False))
        if c["cifrada"]:
            raise ErroEmbutida("cifrada")
        if not texto:
            raise ErroEmbutida("imagem" if formato in _IMAGENS else "sem_suporte", c["codec"])
        eventos = self.eventos(c, progresso, completa)
        if not eventos:
            raise ErroEmbutida("vazia")
        privado = self._desfazer(c, c["privado"]) if c["escopo"] & 2 else c["privado"]
        if formato == "srt":
            return _srt([(ini, fim, _dec(dados)) for ini, fim, dados, _ in eventos]), ".srt"
        if formato in ("ass", "ssa"):
            if como == "srt":
                return _srt(_ass_em_falas(eventos)), ".srt"
            return _ass(privado, eventos, formato == "ssa"), ext
        antigo = c["codec"].startswith("D_")
        if como == "srt":
            return _srt([(ini, fim, _texto_vtt(_vtt_partes(dados, adicional, antigo)[2]))
                         for ini, fim, dados, adicional in eventos]), ".srt"
        return _vtt(privado, eventos, antigo), ext


# ----------------------------------------------------------------------------
# MP4 (.mp4, .m4v, .mov)
# ----------------------------------------------------------------------------

_MANIPULADORES = {b"sbtl", b"subt", b"text", b"subp"}
# formato da amostra -> (formato, é texto?)
_AMOSTRAS = {b"tx3g": ("tx3g", True), b"text": ("tx3g", True), b"wvtt": ("vtt", True),
             b"stpp": ("ttml", False), b"mp4s": ("vobsub", False)}
_NOMES_GENERICOS = re.compile(r"^(subtitle|text|sbtl|gpac|apple|core media|mainconcept|quicktime|isomedia|l-smash)", re.I)


def _caixas(d, a, b):
    """As caixas (átomos) dentro de d[a:b]: (tipo, início do conteúdo, fim)."""
    while a + 8 <= b:
        tam, tipo = struct.unpack_from(">I4s", d, a)
        cab = 8
        if tam == 1:
            if a + 16 > b:
                return
            tam, cab = struct.unpack_from(">Q", d, a + 8)[0], 16
        elif tam == 0:
            tam = b - a
        if tam < cab or a + tam > b:
            return
        yield tipo, a + cab, a + tam
        a += tam


def _u32(d, p):
    return struct.unpack_from(">I", d, p)[0]


class _Mp4:
    def __init__(self, f, tamanho, caminho):
        self.f, self.tamanho, self.caminho = f, tamanho, caminho
        self.faixas = []
        self.escala_filme = 1000
        moov = None
        p = 0
        while p + 8 <= tamanho:                     # as caixas de topo; o conteúdo (mdat) é pulado
            f.seek(p)
            cab = f.read(16)
            if len(cab) < 8:
                break
            tam, tipo = struct.unpack_from(">I4s", cab, 0)
            n = 8
            if tam == 1 and len(cab) == 16:
                tam, n = struct.unpack_from(">Q", cab, 8)[0], 16
            elif tam == 0:
                tam = tamanho - p
            if tam < n:
                break
            if tipo == b"moov":
                if tam > LIMITE_ELEMENTO:
                    raise ErroEmbutida("ilegivel", "moov grande demais")
                f.seek(p + n)
                moov = f.read(tam - n)
                break
            p += tam
        if moov is None:
            raise ErroEmbutida("ilegivel", "moov não encontrado")
        topo = list(_caixas(moov, 0, len(moov)))
        for tipo, a, b in topo:
            if tipo == b"mvhd":
                self.escala_filme = _u32(moov, a + (20 if moov[a] == 1 else 12)) or 1000
        self.fragmentado = any(tipo == b"mvex" for tipo, _, _ in topo)
        for tipo, a, b in topo:
            if tipo == b"trak":
                c = self._trak(moov, a, b)
                if c["manipulador"] in _MANIPULADORES and c["numero"] is not None:
                    self.faixas.append(c)

    def _trak(self, d, a, b):
        c = {"numero": None, "codec": "", "lingua": "und", "nome": "", "padrao": False, "forcada": False,
             "manipulador": b"", "escala": 1000, "atraso": 0, "inicio": 0,
             "stts": [], "stsc": [], "stsz": [], "stco": []}
        for tipo, i, f in _caixas(d, a, b):
            if tipo == b"tkhd":
                c["numero"] = _u32(d, i + (20 if d[i] == 1 else 12))
                c["padrao"] = bool(d[i + 3] & 1)
            elif tipo == b"edts":
                for tipo2, i2, f2 in _caixas(d, i, f):
                    if tipo2 == b"elst":
                        self._elst(d, i2, f2, c)
            elif tipo == b"udta":
                for tipo2, i2, f2 in _caixas(d, i, f):
                    if tipo2 == b"name" and not c["nome"]:
                        c["nome"] = _dec(d[i2:f2]).strip()
            elif tipo == b"mdia":
                self._mdia(d, i, f, c)
        return c

    def _elst(self, d, a, b, c):
        """Lista de edição: um trecho vazio no começo atrasa a faixa; o resto diz onde a mídia começa."""
        versao, total, p = d[a], _u32(d, a + 4), a + 8
        for _ in range(total):
            if versao == 1:
                if p + 20 > b:
                    return
                duracao, midia = struct.unpack_from(">Qq", d, p)
                p += 20
            else:
                if p + 12 > b:
                    return
                duracao, midia = struct.unpack_from(">Ii", d, p)
                p += 12
            if midia == -1:
                c["atraso"] += duracao * 1000 // self.escala_filme
            else:
                c["inicio"] = midia
                return

    def _mdia(self, d, a, b, c):
        for tipo, i, f in _caixas(d, a, b):
            if tipo == b"mdhd":
                v1 = d[i] == 1
                c["escala"] = _u32(d, i + (20 if v1 else 12)) or 1000
                codigo = struct.unpack_from(">H", d, i + (32 if v1 else 20))[0]
                if codigo >= 0x400:             # três letras de 5 bits; abaixo disso é um código antigo do QuickTime
                    c["lingua"] = "".join(chr(((codigo >> s) & 31) + 0x60) for s in (10, 5, 0))
            elif tipo == b"hdlr":
                c["manipulador"] = bytes(d[i + 8:i + 12])
                nome = bytes(d[i + 24:f])
                if nome[:1] and nome[0] == len(nome) - 1:
                    nome = nome[1:]             # QuickTime: o primeiro byte é o tamanho do texto
                nome = _dec(nome).strip()
                if nome and not c["nome"] and not _NOMES_GENERICOS.match(nome):
                    c["nome"] = nome
            elif tipo == b"minf":
                for tipo2, i2, f2 in _caixas(d, i, f):
                    if tipo2 == b"stbl":
                        self._stbl(d, i2, f2, c)

    @staticmethod
    def _stbl(d, a, b, c):
        for tipo, i, f in _caixas(d, a, b):
            if tipo in (b"stts", b"stsc", b"stco", b"co64", b"stsd"):
                total = _u32(d, i + 4)
            if tipo == b"stsd" and total and i + 16 <= f:
                c["codec"] = bytes(d[i + 12:i + 16]).decode("latin-1")
                if c["codec"] in ("tx3g", "text") and i + 28 <= f:
                    c["forcada"] = bool(_u32(d, i + 24) & 0x80000000)       # displayFlags: todas as amostras forçadas
            elif tipo == b"stts":
                c["stts"] = list(struct.iter_unpack(">II", d[i + 8:i + 8 + 8 * total]))
            elif tipo == b"stsc":
                c["stsc"] = [(e[0], e[1]) for e in struct.iter_unpack(">III", d[i + 8:i + 8 + 12 * total])]
            elif tipo == b"stco":
                c["stco"] = [e[0] for e in struct.iter_unpack(">I", d[i + 8:i + 8 + 4 * total])]
            elif tipo == b"co64":
                c["stco"] = [e[0] for e in struct.iter_unpack(">Q", d[i + 8:i + 8 + 8 * total])]
            elif tipo == b"stsz":
                fixo, total = _u32(d, i + 4), _u32(d, i + 8)
                c["stsz"] = [fixo] * total if fixo else [e[0] for e in struct.iter_unpack(">I", d[i + 12:i + 12 + 4 * total])]

    def publicas(self):
        saida = []
        for c in self.faixas:
            formato, texto = _AMOSTRAS.get(c["codec"].encode("latin-1", "replace"), (c["codec"].strip() or "?", False))
            motivo = ""
            if texto and not c["stsz"]:
                texto, motivo = False, "sem_suporte"        # MP4 fragmentado (as amostras ficam fora do moov)
            elif not texto:
                motivo = "imagem" if formato in _IMAGENS else "sem_suporte"
            saida.append({
                "numero": c["numero"], "formato": formato, "ext": ".srt" if texto else "", "texto": texto,
                "motivo": motivo, "srt": False, "codec": c["codec"],
                "idioma": _rotulo(c["lingua"], "", c["nome"]), "nome": c["nome"], "padrao": c["padrao"],
                "forcada": c["forcada"] or bool(_RE_FORCADA.search(c["nome"])),
                "surdos": bool(_RE_SURDOS.search(c["nome"])), "falas": None,
            })
        return _desambiguar(saida)

    @staticmethod
    def _amostras(c):
        """(posição no arquivo, tamanho, início, duração) de cada amostra, nas unidades de tempo da faixa."""
        tempos = [(n, delta) for n, delta in c["stts"]]
        posicoes, k, i = [], 0, 0
        for chunk, pos in enumerate(c["stco"], 1):
            while k + 1 < len(c["stsc"]) and c["stsc"][k + 1][0] <= chunk:
                k += 1
            for _ in range(c["stsc"][k][1] if c["stsc"] else 1):
                if i >= len(c["stsz"]):
                    break
                posicoes.append((pos, c["stsz"][i]))
                pos += c["stsz"][i]
                i += 1
        amostras, t, i = [], 0, 0
        for n, delta in tempos:
            for _ in range(n):
                if i >= len(posicoes):
                    return amostras
                amostras.append(posicoes[i] + (t, delta))
                t += delta
                i += 1
        return amostras

    @staticmethod
    def _texto_wvtt(dados):
        partes = []
        for tipo, a, b in _caixas(dados, 0, len(dados)):
            if tipo == b"vttc":
                partes += [_texto_vtt(_dec(dados[a2:b2])) for tipo2, a2, b2 in _caixas(dados, a, b) if tipo2 == b"payl"]
        return "\n".join(partes)

    @staticmethod
    def _texto_tx3g(dados):
        """Amostra tx3g: dois bytes com o tamanho do texto, o texto e, depois, caixas de estilo.
        Da caixa "styl" saem o itálico, o negrito e o sublinhado (posições contadas em caracteres)."""
        n = struct.unpack_from(">H", dados, 0)[0]
        texto = _dec(dados[2:2 + n])
        abre, fecha = {}, {}
        for tipo, a, b in _caixas(dados, 2 + n, len(dados)):
            if tipo != b"styl" or a + 2 > b:
                continue
            for k in range(struct.unpack_from(">H", dados, a)[0]):
                p = a + 2 + 12 * k
                if p + 12 > b:
                    break
                ini, fim, _, estilo = struct.unpack_from(">HHHB", dados, p)
                marcas = [m for bit, m in ((2, "i"), (1, "b"), (4, "u")) if estilo & bit]
                if marcas and ini < fim:
                    abre[ini] = abre.get(ini, "") + "".join(f"<{m}>" for m in marcas)
                    fecha[fim] = "".join(f"</{m}>" for m in reversed(marcas)) + fecha.get(fim, "")
        if not abre:
            return texto
        return "".join(fecha.get(i, "") + abre.get(i, "") + (texto[i] if i < len(texto) else "")
                       for i in range(max(len(texto), max(fecha)) + 1))

    def extrair(self, numero, como=None, progresso=None, completa=False):
        c = next((c for c in self.faixas if c["numero"] == numero), None)
        if c is None:
            raise ErroEmbutida("faixa")
        formato, texto = _AMOSTRAS.get(c["codec"].encode("latin-1", "replace"), ("", False))
        if not texto or not c["stsz"]:
            raise ErroEmbutida("imagem" if formato in _IMAGENS else "sem_suporte", c["codec"])
        falas = []
        for pos, tam, t, delta in self._amostras(c):
            if tam < 2:
                continue
            self.f.seek(pos)
            dados = self.f.read(tam)
            if formato == "vtt":
                fala = self._texto_wvtt(dados)
            else:
                fala = self._texto_tx3g(dados)
            if fala.strip():
                ini = (t - c["inicio"]) * 1000 // c["escala"] + c["atraso"]
                falas.append((max(0, ini), max(0, ini) + delta * 1000 // c["escala"], fala))
        return _srt(falas), ".srt"


# ----------------------------------------------------------------------------
# Entrada
# ----------------------------------------------------------------------------

def _abrir(f, tamanho, caminho):
    inicio = f.read(12)
    if inicio[:4] == b"\x1a\x45\xdf\xa3":
        return _Matroska(f, tamanho, caminho)
    if inicio[4:8] in (b"ftyp", b"moov", b"mdat", b"free", b"skip", b"wide", b"pnot"):
        return _Mp4(f, tamanho, caminho)
    return None


def _com(caminho, acao):
    caminho = os.fspath(caminho)
    try:
        tamanho = os.path.getsize(caminho)
        with open(caminho, "rb", buffering=LEITOR_CURTO) as f:
            return acao(_abrir(f, tamanho, caminho))
    except ErroEmbutida:
        raise
    except (OSError, struct.error, IndexError, ValueError, OverflowError, MemoryError, zlib.error) as e:
        raise ErroEmbutida("ilegivel", f"{type(e).__name__}: {e}") from e


def listar_faixas(caminho):
    """As faixas de legenda embutidas no vídeo. Lista vazia se o formato do arquivo não é Matroska nem MP4."""
    return _com(caminho, lambda arquivo: [] if arquivo is None else arquivo.publicas())


def extrair_faixa(caminho, numero, como=None, progresso=None, completa=False):
    """Extrai uma faixa: (bytes do arquivo de legenda, extensão).
    como="srt" converte ASS, SSA e WebVTT para .srt; progresso(fração) é chamado quando é preciso
    ler o arquivo inteiro; completa=True dispensa o índice do arquivo (mais lento, usado em testes)."""
    def acao(arquivo):
        if arquivo is None:
            raise ErroEmbutida("ilegivel", "formato não reconhecido")
        return arquivo.extrair(int(numero), como, progresso, completa)
    return _com(caminho, acao)
