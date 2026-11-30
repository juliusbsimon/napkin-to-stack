"""Draw the two test sketches in samples/ (boxes and arrows, handwritten labels)."""
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf"
INK = (40, 45, 90)
random.seed(7)


def wobbly(draw, a, b, width=4):
    """A line drawn in short, slightly shaky segments."""
    steps = 12
    pts = [
        (a[0] + (b[0] - a[0]) * i / steps + random.uniform(-2.5, 2.5),
         a[1] + (b[1] - a[1]) * i / steps + random.uniform(-2.5, 2.5))
        for i in range(steps + 1)
    ]
    draw.line(pts, fill=INK, width=width, joint="curve")


def box(draw, x, y, w, h, label, font):
    for a, b in [((x, y), (x + w, y)), ((x + w, y), (x + w, y + h)),
                 ((x + w, y + h), (x, y + h)), ((x, y + h), (x, y))]:
        wobbly(draw, a, b)
    lines = label.split("\n")
    top = y + h / 2 - len(lines) * 24
    for i, line in enumerate(lines):
        tw = draw.textlength(line, font=font)
        draw.text((x + (w - tw) / 2, top + i * 46), line, fill=INK, font=font)


def arrow(draw, a, b, label, small):
    wobbly(draw, a, b)
    wobbly(draw, b, (b[0] - 22, b[1] - 14))
    wobbly(draw, b, (b[0] - 22, b[1] + 14))
    if label:
        tw = draw.textlength(label, font=small)
        draw.text(((a[0] + b[0]) / 2 - tw / 2, a[1] - 46), label, fill=INK, font=small)


def sketch(path, title, boxes, arrows):
    w = 110 + len(boxes) * 330
    img = Image.new("RGB", (w, 520), (250, 247, 238))
    draw = ImageDraw.Draw(img)
    font, small = ImageFont.truetype(FONT, 40), ImageFont.truetype(FONT, 28)
    draw.text((60, 40), title, fill=INK, font=font)
    for i, label in enumerate(boxes):
        box(draw, 70 + i * 330, 200 + random.randint(-12, 12), 220, 150, label, font)
    for i, label in enumerate(arrows):
        arrow(draw, (300 + i * 330, 275), (390 + i * 330, 275), label, small)
    img = img.rotate(random.uniform(-1.2, 1.2), fillcolor=(250, 247, 238))
    img.save(path)
    print("wrote", path)


out = Path(__file__).parent / "samples"
out.mkdir(exist_ok=True)
sketch(out / "api-lambda-dynamodb.png", "notes app",
       ["HTTP\nAPI", "Lambda", "Dynamo\nDB"], ["POST /notes", "save"])
sketch(out / "topic-queue-lambda-bucket.png", "order pipeline",
       ["SNS\ntopic", "SQS\nqueue", "Lambda", "S3\nbucket"], ["", "", "write file"])
