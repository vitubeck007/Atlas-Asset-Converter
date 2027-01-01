"""Receitas para novas imagens nativas do Atlas."""
from pathlib import Path
import re
from unicodedata import normalize

import numpy as np
from PIL import Image, ImageChops, ImageOps

from fa import transform
from .store import key, regular


LABELS = {"tilesets": "Piso simples", "walls": "Parede", "portals": "Porta ou janela",
          "materials": "Material", "caves": "Caverna", "lights": "Luz", "roofs": "Telhado"}
COMPANIONS = {"walls": {"end": "Terminação da parede"},
              "materials": {"border": "Borda do material"},
              "caves": {"wall": "Parede da caverna"},
              "roofs": {"edge": "Beiral", "ridge": "Cumeeira", "hip": "Haste diagonal"}}
UNASSIGNED = set(LABELS)
IMAGE_FORMATS = {".png":"PNG", ".webp":"WEBP", ".jpg":"JPEG", ".jpeg":"JPEG"}


def files(primary, spec):
    paths = [primary]
    for field,label in COMPANIONS.get(spec.get("role"),{}).items():
        path = spec.get(field)
        if not isinstance(path,str) or not path.strip() or Path(path) in map(Path,paths):
            raise ValueError(f"{label} requer uma imagem diferente das demais.")
        paths.append(path)
    return tuple(paths)


def recipe(primary, spec):
    role, name = spec.get("role"), spec.get("name")
    if role not in LABELS or not isinstance(name, str) or not 1 <= len(name.strip()) <= 60:
        raise ValueError("Escolha uma ferramenta nativa e informe um nome de até 60 caracteres.")
    name = name.strip()
    paths = files(primary, spec)
    for path in paths:
        if Path(path).suffix.lower() not in IMAGE_FORMATS:
            raise ValueError(f"Imagem incompatível com {LABELS[role]}: {path}")
    stem = normalize("NFKD", name).encode("ascii","ignore").decode()
    stem = re.sub("[^A-Za-z0-9]+","_",stem).strip("_")[:55] or "Atlas"
    stem = f"{stem}__{key(primary)[:16]}"
    prefix = f"textures/{role}/"
    item = dict(source=primary,category=role,operation="native")
    if role == "tilesets":
        return [dict(item,destination=prefix+"simple/"+stem+".webp",
                     metadata=dict(name=name,type="normal",color="ffffff"))]
    if role == "portals":
        return [dict(item,destination=prefix+stem+".webp")]
    if role == "lights":
        return [dict(item,destination=prefix+stem+".png")]
    # A falta de qualquer parte preserva o estilo anterior inteiro.
    item["components"] = list(paths)
    if role == "roofs":
        return [dict(item,source=source,part=part,destination=f"{prefix}{stem}/{part}.png")
                for source,part in zip(paths,("tiles",*COMPANIONS[role]),strict=True)]
    companion = dict(item,source=paths[1])
    if role == "walls":
        return [dict(item,destination=prefix+stem+".png",metadata=dict(color="ffffff")),
                dict(companion,body=primary,destination=prefix+stem+"_end.png")]
    if role == "materials":
        return [dict(item,part="tile",destination=prefix+stem+"_tile.png"),
                dict(companion,part="border",destination=prefix+stem+"_border.png")]
    return [dict(item,part="floor",destination=prefix+stem+"/floor.png"),
            dict(companion,part="wall",destination=prefix+stem+"/wall.png")]


def read_image(root, path):
    source = transform._within(root, path)
    regular(source)
    with Image.open(source) as img:
        if (img.format != IMAGE_FORMATS[Path(path).suffix.lower()] or img.width*img.height > 64_000_000
                or getattr(img, "is_animated", False)):
            raise ValueError(f"Formato, dimensões ou animação incompatíveis: {path}")
        rgba = ImageOps.exif_transpose(img).convert("RGBA")
    if not rgba.getchannel("A").getbbox():
        raise ValueError(f"Imagem sem pixels visíveis: {path}")
    return rgba


def strip(img):
    x,top,right,bottom = img.getchannel("A").getbbox()
    if x or right!=img.width or img.width<=bottom-top:
        raise ValueError("A faixa deve ser horizontal e alcançar ambas as pontas da imagem.")
    return img.crop((x,top,right,bottom))


def cave_wall(img):
    """Conserva o alfa e leva a cor da faixa opaca até as margens, como na R4."""
    data = np.array(strip(img))
    height,width = data.shape[:2]
    pos = np.arange(height)[:,None]
    for start in range(0,width,128):
        band = data[:,start:start+128]
        solid = band[:,:,3]>=128
        if not solid.any(axis=0).all():
            raise ValueError("A parede da caverna precisa de uma faixa contínua, sem colunas vazias.")
        above = np.maximum.accumulate(np.where(solid,pos,-height),axis=0)
        below = np.minimum.accumulate(np.where(solid,pos,2*height)[::-1],axis=0)[::-1]
        near = np.where((above>=0) & ((below>=height) | (pos-above<=below-pos)),above,below)
        band[:,:,:3] = band[near,np.arange(band.shape[1]),:3]
    return Image.fromarray(data)


def roof_part(img, part):
    """Alinha o beiral pela cobertura de alfa, sem achatar as pontas nem reduzir as hastes."""
    alpha = img.getchannel("A")
    if part == "tiles":
        if img.width!=img.height or alpha.getextrema()!=(255,255):
            raise ValueError("As telhas precisam de uma textura quadrada e opaca.")
        return img
    label = COMPANIONS["roofs"][part]
    w,h = img.size
    if w<=h:
        raise ValueError(f"{label} requer uma faixa horizontal.")
    if part=="edge":
        # A R5 tinha uma telha específica. Aqui a arte já vem pronta e tem escala própria.
        weights = np.asarray(alpha).sum(axis=1,dtype=np.float64)
        offset = (np.arange(h)+.5-h/2) @ weights / weights.sum()
        shift = -round(float(offset))
        _,top,_,bottom = alpha.getbbox()
        if top+shift<1 or bottom+shift>=h:
            raise ValueError("Deixe margens transparentes acima e abaixo do beiral para centralizá-lo sem cortes.")
        if shift:
            centered = Image.new("RGBA",img.size)
            centered.paste(img,(0,shift))
            img = centered
            alpha = img.getchannel("A")
    if alpha.crop((0,(h-1)//2,w,h//2+1)).getextrema()[0]<128:
        raise ValueError(f"{label} requer uma faixa contínua de ponta a ponta no eixo central.")
    return img


def image(root, item):
    role = item["category"]
    img = read_image(root, item["source"])
    if role == "roofs":
        return roof_part(img,item["part"])
    if role == "tilesets":
        if img.width != img.height or img.width < 4 or img.width % 4:
            raise ValueError("O piso simples requer uma imagem quadrada com malha de 4 × 4 peças.")
        return img.resize((1024,1024),Image.Resampling.LANCZOS) if img.width != 1024 else img
    if role == "portals":
        if img.size == (200,200):
            return img.resize((256,256),Image.Resampling.LANCZOS)
        if img.size != (256,256):
            raise ValueError("A abertura de um quadrado requer uma imagem de 200 × 200 ou 256 × 256 px.")
        return img
    if role == "lights":
        red,green,blue,alpha = img.split()
        if (img.width!=img.height or alpha.getextrema()!=(255,255)
                or ImageChops.difference(red,green).getbbox() or ImageChops.difference(red,blue).getbbox()
                or red.getextrema()[0]==red.getextrema()[1]):
            raise ValueError("Use uma máscara quadrada, opaca e em tons de cinza, com áreas claras e escuras.")
        mask = red.resize((1024,1024),Image.Resampling.LANCZOS) if img.width!=1024 else red
        return mask.convert("RGB")
    if role in ("materials","caves"):
        part = item["part"]
        if part in ("tile","floor"):
            if img.width!=img.height or img.getchannel("A").getextrema()!=(255,255):
                raise ValueError("A textura interna deve ser quadrada e sem transparência.")
            return img
        return cave_wall(img) if role=="caves" else strip(img)
    img = img.crop(img.getchannel("A").getbbox())
    if "body" not in item:
        if img.width <= img.height:
            raise ValueError("A faixa visível da parede precisa ser horizontal.")
        return img
    body = read_image(root,item["body"])
    _,top,_,bottom = body.getchannel("A").getbbox()
    height = bottom-top
    width = max(1,round(img.width*height/img.height))
    if width > body.width:
        raise ValueError("A terminação ficou mais comprida que a faixa da parede.")
    if img.size != (width,height):
        img = img.resize((width,height),Image.Resampling.LANCZOS)
    # O eixo no meio da textura deixa a arte no lado da parede, como na receita R2.
    anchored = Image.new("RGBA",(2*width,height))
    anchored.paste(img,(0,0))
    return anchored


def render(root, stage, item, add_metadata=False):
    img = image(root,item)
    target = transform._within(stage,item["destination"])
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("xb") as output:
        if target.suffix == ".webp":
            img.save(output,"WEBP",lossless=True,exact=True)
        else:
            img.save(output,"PNG")
    if add_metadata and "metadata" in item:
        from .store import save
        name,data = transform._metadata(item)
        target = transform._within(stage,name)
        if target.exists():
            raise ValueError(f"Metadados já existem: {name}")
        save(target,data)
