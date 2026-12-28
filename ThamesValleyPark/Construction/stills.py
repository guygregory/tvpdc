"""Prepare responsive title images, bookmarks and thumbnails for Pages."""
from pathlib import Path
from PIL import Image, ImageOps
import sys

def tile(image,path):
    preview=ImageOps.fit(image,(320,180),method=Image.Resampling.LANCZOS)
    preview.save(path,method=6,quality=87)

def web_previews(output):
    for name,source in [('campus','film/2.webp'),('fountain','film/6.webp'),('barriers','view-barriers.webp')]:
        with Image.open(output/source) as frame:
            tile(frame.convert('RGB'),output/f'thumb-{name}.webp')

def thumbnails(directory,views=range(1,7)):
    output=Path(__file__).resolve().parents[2]/'docs'/'assets'
    for i in views:
        with Image.open(directory/f'view{i}.png') as frame:
            im=frame.convert('RGB')
            im.save(output/f'view{i}.webp',method=6,quality=90 if i<3 else 86)
            tile(im,output/f'thumb{i}.webp')
            if i==2:
                card=ImageOps.fit(im,(1200,630),method=Image.Resampling.LANCZOS)
                card.save(output/'reading.jpg',quality=91,progressive=True,optimize=True)
                for name in ('view2-tall','view2-wide'):
                    with Image.open(directory/(name+'.png')) as variant:
                        variant.convert('RGB').save(output/(name+'.webp'),method=6,quality=90)
                        print(name,variant.size,flush=True)
            print(i,im.size,flush=True)
    if (directory/'view7.png').is_file():
        with Image.open(directory/'view7.png') as overview:
            im=overview.convert('RGB')
            im.thumbnail((1560,925),Image.Resampling.LANCZOS)
            im.save(output/'overview.webp',method=6,quality=87)
    web_previews(output)

if __name__=='__main__':
    thumbnails(Path(sys.argv[1] if len(sys.argv)>1 else '../Renders/Bookmarks'))
