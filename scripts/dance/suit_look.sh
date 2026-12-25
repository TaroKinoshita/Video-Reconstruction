.venv/Scripts/python.exe -X utf8 scripts/dance/suit_look.py 2>&1 | grep -E "Error|line "; ../Film_rebuild/.venv/Scripts/python.exe -B -c "
from PIL import Image
S=Image.new('RGB',(2100,900))
for i in range(3): S.paste(Image.open(f'runs/dance/pv_suit/look{i}.jpg'),(i*700,0))
S.save('runs/dance/suit_look.jpg',quality=88)"
