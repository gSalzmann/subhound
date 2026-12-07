"""
Ajustes no texto das legendas, sem internet e só com a biblioteca padrão:

- codificação: lê a legenda em UTF-8, UTF-16, Windows-1252 (as antigas em português) ou Shift-JIS
  (japonês) e regrava em UTF-8 com BOM, que TVs e players reconhecem sem trocar os acentos;
- sincronia: adianta ou atrasa todas as falas e converte entre taxas de quadros (23,976 ↔ 25 fps),
  em legendas SRT, WebVTT e ASS/SSA.
"""

import re

BOM = b"\xef\xbb\xbf"
# Legendas de texto que podem ter a codificação convertida (o .sub pode ser MicroDVD, que é texto,
# ou VobSub, que é imagem: o binário é reconhecido pelos bytes nulos e fica como está).
EXT_TEXTO = {".srt", ".ass", ".ssa", ".vtt", ".sub"}
# Legendas em que a sincronia pode ser ajustada (o MicroDVD conta quadros, não tempo).
EXT_SINCRONIA = {".srt", ".vtt", ".ass", ".ssa"}
TAMANHO_MAXIMO = 8 * 1024 * 1024


class ErroAjuste(Exception):
    pass


# ----------------------------------------------------------------------------
# Codificação
# ----------------------------------------------------------------------------

def _candidatas(idioma):
    """Codificações antigas a tentar quando o arquivo não é UTF-8, conforme o idioma da legenda."""
    if (idioma or "").lower().startswith("ja"):
        return ("cp932", "euc_jp")
    # Windows-1252 cobre o português, o inglês e as demais línguas da Europa ocidental;
    # o Latin-1 lê qualquer byte e fica como último recurso.
    return ("cp1252", "latin-1")


def decodificar(dados, idioma=""):
    """Devolve (texto, codificação) ou None quando o conteúdo não parece texto."""
    if dados.startswith(BOM):
        return dados[3:].decode("utf-8", "replace"), "utf-8-sig"
    if dados.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return dados.decode("utf-16"), "utf-16"
        except UnicodeDecodeError:
            return None
    if b"\x00" in dados[:4096]:
        return None
    try:
        return dados.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        pass
    for codificacao in _candidatas(idioma):
        try:
            return dados.decode(codificacao), codificacao
        except UnicodeDecodeError:
            continue
    return None


def para_utf8(dados, ext, idioma=""):
    """Regrava uma legenda de texto em UTF-8 com BOM. Devolve (bytes, codificação de origem ou "")
    — a codificação vem vazia quando nada mudou (já era UTF-8 com BOM, ou não é legenda de texto)."""
    if str(ext).lower() not in EXT_TEXTO or not dados:
        return dados, ""
    lido = decodificar(dados, idioma)
    if lido is None:
        return dados, ""
    texto, origem = lido
    novo = BOM + texto.encode("utf-8")
    return (novo, origem) if novo != dados else (dados, "")


def codificar(texto, codificacao, utf8):
    """Grava o texto de volta: em UTF-8 com BOM, ou na codificação em que veio."""
    if utf8 or codificacao == "utf-8-sig":
        return BOM + texto.encode("utf-8")
    try:
        return texto.encode(codificacao)          # o "utf-16" já escreve o próprio BOM
    except UnicodeEncodeError:
        return BOM + texto.encode("utf-8")


# ----------------------------------------------------------------------------
# Sincronia
# ----------------------------------------------------------------------------

_TEMPO_SRT = r"\d{1,3}:\d{1,2}:\d{1,2}[,.]\d{1,3}"
_LINHA_SRT = re.compile(rf"^([ \t]*)({_TEMPO_SRT})([ \t]*-->[ \t]*)({_TEMPO_SRT})", re.M)
_TEMPO_VTT = r"(?:\d{1,3}:)?\d{1,2}:\d{1,2}\.\d{1,3}"
_LINHA_VTT = re.compile(rf"^([ \t]*)({_TEMPO_VTT})([ \t]+-->[ \t]+)({_TEMPO_VTT})", re.M)
# Dialogue: Layer(ou Marked),Start,End,...  — o início e o fim são o 2º e o 3º campos no ASS e no SSA
_LINHA_ASS = re.compile(r"^((?:Dialogue|Comment):[^,\n]*,)(\d{1,2}:\d{1,2}:\d{1,2}\.\d{1,3}),(\d{1,2}:\d{1,2}:\d{1,2}\.\d{1,3})",
                        re.M | re.I)


def _ler_tempo(texto):
    """'01:02:03,456', '02:03.456' ou '1:02:03.45' -> milissegundos."""
    h, m, s, fracao = re.fullmatch(r"(?:(\d+):)?(\d+):(\d+)[,.](\d+)", texto.strip()).groups()
    return ((int(h or 0) * 60 + int(m)) * 60 + int(s)) * 1000 + int(fracao.ljust(3, "0")[:3])


def _hms(ms):
    ms = max(0, int(round(ms)))
    h, resto = divmod(ms, 3600000)
    m, resto = divmod(resto, 60000)
    s, mil = divmod(resto, 1000)
    return h, m, s, mil


def _tempo_srt(ms):
    h, m, s, mil = _hms(ms)
    return f"{h:02d}:{m:02d}:{s:02d},{mil:03d}"


def _tempo_vtt(ms):
    h, m, s, mil = _hms(ms)
    return f"{h:02d}:{m:02d}:{s:02d}.{mil:03d}"


def _tempo_ass(ms):
    h, m, s, mil = _hms(round(max(0, ms) / 10) * 10)     # o ASS guarda centésimos
    return f"{h:d}:{m:02d}:{s:02d}.{mil // 10:02d}"


def _formato(ext):
    ext = str(ext).lower()
    if ext not in EXT_SINCRONIA:
        raise ErroAjuste("formato")
    if ext == ".vtt":
        return _LINHA_VTT, _tempo_vtt
    if ext in (".ass", ".ssa"):
        return _LINHA_ASS, _tempo_ass
    return _LINHA_SRT, _tempo_srt


def resumo(texto, ext):
    """Quantas falas a legenda tem e quando começa a primeira (ms), para mostrar antes de ajustar."""
    padrao, _ = _formato(ext)
    inicios = [_ler_tempo(m.group(2)) for m in padrao.finditer(texto)]
    return {"falas": len(inicios), "primeira": min(inicios) if inicios else None}


def ajustar(texto, ext, deslocamento_ms=0, fator=1.0):
    """Aplica novo = tempo × fator + deslocamento a todas as falas. Nenhum tempo fica negativo.
    Devolve (texto ajustado, quantas falas mudaram)."""
    padrao, escrever = _formato(ext)
    contagem = [0]

    def trocar(m):
        contagem[0] += 1
        inicio = _ler_tempo(m.group(2)) * fator + deslocamento_ms
        if padrao is _LINHA_ASS:
            fim = _ler_tempo(m.group(3)) * fator + deslocamento_ms
            return f"{m.group(1)}{escrever(inicio)},{escrever(fim)}"
        fim = _ler_tempo(m.group(4)) * fator + deslocamento_ms
        return f"{m.group(1)}{escrever(inicio)}{m.group(3)}{escrever(fim)}"

    novo = padrao.sub(trocar, texto)
    if not contagem[0]:
        raise ErroAjuste("sem_tempos")
    return novo, contagem[0]
