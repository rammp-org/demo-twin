"""Create compact phone-photo and real-camera comparisons."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


def paired(left, right, labels, output, width=720, height=630):
    banner = 30
    image = Image.new("RGB", (2 * width, height + banner), "#171717")
    font = ImageFont.truetype("DejaVuSans.ttf", 17)
    draw = ImageDraw.Draw(image)
    for index, (path, label) in enumerate(zip((left, right), labels)):
        photo = Image.open(path)
        tile = ImageOps.contain(ImageOps.exif_transpose(photo).convert("RGB"), (width, height), Image.Resampling.LANCZOS)
        image.paste(tile, (index * width + (width - tile.width) // 2, banner + (height - tile.height) // 2))
        draw.text((index * width + 11, 5), label, font=font, fill="#f0f0f0")
    image.save(output, quality=85, optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--photos", type=Path, required=True, help="chair-state-20261130")
    parser.add_argument("--stills", type=Path, required=True, help="output of snapshot.py")
    parser.add_argument("--scene-look", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    paired(args.photos / "fridge-in-cabinet-20261130.jpg", args.stills / "fridge-in-cabinet.jpg",
           ("Fridge cabinet, phone photo", "Fridge cabinet, MuJoCo"), args.out / "fridge.jpg")
    paired(args.photos / "microwave/microwave-3.jpg", args.stills / "microwave-3.jpg",
           ("Microwave, phone photo", "Microwave, MuJoCo"), args.out / "microwave.jpg", height=500)
    paired(args.scene_look, args.stills / "whole.jpg",
           ("Both stations, real scene camera crop", "Whole set, MuJoCo overview with provisional layout"), args.out / "whole.jpg")


if __name__ == "__main__":
    main()
