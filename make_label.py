from PIL import Image, ImageDraw, ImageFont

img = Image.new("RGB", (900, 300), "white")
d = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype("arial.ttf", 38)
except Exception:
    font = ImageFont.load_default()
d.text((30, 30), "ZENTROL 250 mg tablets", fill="black", font=font)
d.text((30, 110), "Adults only. Maximum 2 tablets per day.", fill="black", font=font)
d.text((30, 190), "Do not take with Alprazine.", fill="black", font=font)
img.save("label_demo.png")
print("saved label_demo.png")