"""
Gera dist/Subhound.exe: um arquivo só, portátil, com o Python e a interface dentro.

Uso:
    python -m pip install -r requirements.txt pyinstaller
    python build.py            (ou build.bat, que faz as duas coisas)
    python build.py --testar   também abre o .exe gerado, confere a janela e fecha
    python build.py --so-testar   só confere um .exe já gerado

Saída: dist/Subhound.exe e dist/Subhound.exe.sha256
"""

import hashlib
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import nucleo  # noqa: E402

BUILD, DIST = AQUI / "build", AQUI / "dist"
EXE = DIST / "Subhound.exe"

# Dados que o Windows mostra em Propriedades > Detalhes do executável.
VERSAO_TXT = """VSVersionInfo(
  ffi=FixedFileInfo(filevers=({v}, 0), prodvers=({v}, 0), mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'Gustavo Salzmann'),
      StringStruct('FileDescription', 'Subhound'),
      StringStruct('FileVersion', '{versao}'),
      StringStruct('InternalName', 'Subhound'),
      StringStruct('LegalCopyright', 'MIT License'),
      StringStruct('OriginalFilename', 'Subhound.exe'),
      StringStruct('ProductName', 'Subhound'),
      StringStruct('ProductVersion', '{versao}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""


def gerar():
    BUILD.mkdir(exist_ok=True)
    versao = nucleo.APP_VERSION
    arq_versao = BUILD / "versao.txt"
    arq_versao.write_text(VERSAO_TXT.format(v=", ".join(versao.split(".")), versao=versao), encoding="utf-8")
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed",
        "--name", "Subhound",
        "--icon", str(AQUI / "ui" / "icone.ico"),
        "--add-data", f"{AQUI / 'ui' / 'index.html'};ui",
        "--add-data", f"{AQUI / 'ui' / 'icone.ico'};ui",
        "--version-file", str(arq_versao),
        "--exclude-module", "tkinter",          # só é usado no aviso de "falta o pywebview", que não existe no .exe
        "--distpath", str(DIST), "--workpath", str(BUILD), "--specpath", str(BUILD),
        str(AQUI / "subhound.pyw"),
    ], check=True)
    soma = hashlib.sha256(EXE.read_bytes()).hexdigest().upper()
    (DIST / "Subhound.exe.sha256").write_text(f"{soma}  Subhound.exe\n", encoding="ascii")
    print(f"\n{EXE}\n  versão {versao} | {EXE.stat().st_size / 1048576:.1f} MB | SHA-256 {soma}")


def testar():
    """Abre o .exe em modo portátil numa pasta temporária, em cada idioma, e confere a janela."""
    for lingua, botao in (("pt", "Escolher pasta"), ("en", "Choose folder")):
        with tempfile.TemporaryDirectory(prefix="subhound_teste_") as tmp:
            copia = Path(tmp) / "Subhound.exe"
            copia.write_bytes(EXE.read_bytes())
            (Path(tmp) / "config.json").write_text("", encoding="utf-8")      # liga o modo portátil
            saida = Path(tmp) / "autoteste.json"
            inicio = time.time()
            subprocess.run([str(copia), "--lang", lingua, "--autoteste", str(saida)], timeout=180)
            duracao = time.time() - inicio
            r = json.loads(saida.read_text(encoding="utf-8")) if saida.exists() else {"ok": False, "erro": "sem resposta"}
            # sem nenhuma conta ficam ligados o OpenSubtitles (só busca: "—") e o Gestdown (sem limite: "∞");
            # o Arquivo original (legendas embutidas) também, mas ele não tem limite a mostrar
            certo = (r.get("ok") and r.get("lingua") == lingua and r.get("botao") == botao and r.get("portatil")
                     and r.get("versao") == nucleo.APP_VERSION and "Edg/" in r.get("motor", "")
                     and r.get("limites") == ["—", "∞"] and "original" in (r.get("provedores") or []))
            print(f"teste {lingua}: {'ok' if certo else 'FALHOU'} em {duracao:.1f} s | internet: {r.get('rede')} | {r}")
            log = Path(tmp) / "erro.log"
            if log.exists() and log.read_text(encoding="utf-8", errors="replace").strip():
                print("  erro.log:", log.read_text(encoding="utf-8", errors="replace").strip()[:800])
            if not certo:
                sys.exit(1)


if __name__ == "__main__":
    # o relatório do teste traz "—" e "∞", que o console do Windows (cp1252) não sabe escrever
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--so-testar" not in sys.argv:
        gerar()
    if "--testar" in sys.argv or "--so-testar" in sys.argv:
        testar()
