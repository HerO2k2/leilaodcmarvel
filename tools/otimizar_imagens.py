"""Arruma as imagens do jogo sozinho (o GitHub roda isso a cada envio para img/).
- aceita jpg, png, webp, avif... e grava tudo como JPEG de verdade, com o nome certo (.jpg)
- diminui só o que é grande demais (nunca corta nem estica)
- imagem solta em img/ vai para a pasta do personagem: dc, marvel, variantes ou outros (as do MCU vão direto em img/mcu)
Imagem que já está certa não é tocada."""
import re, unicodedata
from pathlib import Path
from PIL import Image, ImageOps

RAIZ = Path(__file__).resolve().parent.parent
IMG = RAIZ / "img"
UNIVERSOS = ("marvel", "dc", "variantes", "outros", "mcu")
FORMATOS = {".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif", ".bmp"}


def slug(nome):
    s = unicodedata.normalize("NFD", nome)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def personagens():
    """Lê a lista de PERSONAGENS do index.html: nome do arquivo -> pasta."""
    texto = (RAIZ / "index.html").read_text(encoding="utf-8")
    bloco = texto[texto.index("const PERSONAGENS = {"):]
    bloco = bloco[:bloco.index("]};")]
    pastas, universo = {}, None
    for linha in bloco.splitlines():
        m = re.match(r"\s*(\w+):\s*\[", linha)
        if m:
            universo = m.group(1)
        m = re.match(r'\s*"(.*)",?\s*$', linha)
        if m and universo:
            for item in filter(None, m.group(1).split(",")):
                arq = item.split("=")[0] if "=" in item else slug(item)
                pastas.setdefault(arq, universo)
    return pastas


def escala(largura, altura, pasta):
    if pasta == "maps":
        return 1672 / largura
    return max(480 / largura, 600 / altura)  # sobra resolução para a carta de 220x280


def tratar(origem, destino, pasta):
    """Devolve True se precisou mexer."""
    with Image.open(origem) as im:
        k = escala(*im.size, pasta)
        if origem == destino and im.format == "JPEG" and im.mode == "RGB" and k > 0.98:
            return False
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):  # fundo transparente vira fundo escuro
            im = im.convert("RGBA")
            fundo = Image.new("RGBA", im.size, (20, 10, 30, 255))
            im = Image.alpha_composite(fundo, im)
        im = im.convert("RGB")
        k = escala(*im.size, pasta)
        if k < 0.98:
            im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    destino.parent.mkdir(parents=True, exist_ok=True)
    im.save(destino, "JPEG", quality=86, optimize=True, progressive=True)
    if origem != destino:
        origem.unlink()
    return True


def main():
    onde = personagens()
    mudou = 0
    # primeiro os .jpg, depois o resto: se existir nome.jpg e um nome.png novo, o novo vale
    for pasta in ("", *UNIVERSOS, "maps"):
        base = IMG / pasta
        if not base.is_dir():
            continue
        arquivos = [f for f in base.iterdir() if f.is_file() and f.suffix.lower() in FORMATOS]
        for f in sorted(arquivos, key=lambda f: (f.suffix != ".jpg", f.name)):
            nome = slug(f.stem)
            alvo = pasta or onde.get(nome, "")
            destino = IMG / alvo / (nome + ".jpg")
            try:
                if tratar(f, destino, alvo):
                    mudou += 1
            except Exception as erro:  # arquivo estragado não trava os outros
                print("Não consegui abrir", f.relative_to(RAIZ), "-", erro)
    print(mudou, "imagens ajustadas")


if __name__ == "__main__":
    main()
