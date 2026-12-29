
import argparse
import asyncio
import os
import subprocess
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 720, 1280
FPS = 24
OUT = Path("renders")
OUT.mkdir(exist_ok=True)

def font(size):
    return ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size
    )

def make_scene(title, subtitle, filename):
    img = Image.new("RGB", (WIDTH, HEIGHT))
    pixels = img.load()

    for y in range(HEIGHT):
        for x in range(WIDTH):
            glow = max(0, 1 - (((x-550)/650)**2 + ((y-350)/750)**2)**0.5)
            pixels[x, y] = (
                int(8 + glow * 65),
                int(12 + glow * 42),
                int(27 + glow * 20)
            )

    draw = ImageDraw.Draw(img)
    draw.ellipse((500, 180, 560, 240), outline=(190, 150, 80), width=2)
    draw.line((80, 850, 640, 850), fill=(180, 145, 85), width=2)

    def wrap(text, fnt, max_width):
        words = text.split()
        lines, line = [], ""
        for word in words:
            test = (line + " " + word).strip()
            if draw.textbbox((0, 0), test, font=fnt)[2] <= max_width:
                line = test
            else:
                if line:
                    lines.append(line)
                line = word
        if line:
            lines.append(line)
        return lines

    y = 430
    for line in wrap(title, font(43), 590):
        box = draw.textbbox((0, 0), line, font=font(43))
        draw.text(((WIDTH-(box[2]-box[0]))/2, y),
                  line, font=font(43), fill=(239, 205, 137))
        y += 65

    y += 35
    for line in wrap(subtitle, font(27), 570):
        box = draw.textbbox((0, 0), line, font=font(27))
        draw.text(((WIDTH-(box[2]-box[0]))/2, y),
                  line, font=font(27), fill=(235, 235, 235))
        y += 43

    img.save(filename)

async def make_voice(text, voice, path):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(str(path))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--verse_ref", default="94:6")
    parser.add_argument("--tts_voice", default="en-US-AriaNeural")
    parser.add_argument("--ambient_mode", default="pad")
    parser.add_argument("--ambient_volume", default="0.22")
    args = parser.parse_args()

    if args.verse_ref != "94:6":
        raise ValueError("This starter version supports Quran 94:6 only.")

    narration = (
        "When life becomes difficult, do not lose hope. "
        "Allah reminds us in the Quran: Indeed, with hardship comes ease. "
        "Keep praying. Keep trusting Allah. "
        "Your difficult chapter is not the end of your story."
    )

    scenes = [
        ("WHEN LIFE FEELS HEAVY",
         "Do not lose hope."),
        ("QURAN 94:6",
         "Indeed, with hardship comes ease."),
        ("KEEP TRUSTING ALLAH",
         "Your difficult chapter is not the end.")
    ]

    images = []
    for i, (title, subtitle) in enumerate(scenes):
        path = OUT / f"scene_{i+1}.png"
        make_scene(title, subtitle, path)
        images.append(path)

    voice_path = OUT / "narration.mp3"
    asyncio.run(make_voice(narration, args.tts_voice, voice_path))

    command = ["ffmpeg", "-y"]
    for img in images:
        command += ["-loop", "1", "-t", "10", "-i", str(img)]

    command += ["-i", str(voice_path)]

    filters = []
    for i in range(3):
        filters.append(
            f"[{i}:v]scale=720:1280,"
            f"zoompan=z='min(zoom+0.0005,1.05)':"
            f"d=240:s=720x1280:fps=24,"
            f"setsar=1[v{i}]"
        )

    filters.append("[v0][v1][v2]concat=n=3:v=1:a=0[v]")
    filters.append("[3:a]apad=pad_dur=30,atrim=0:30[a]")

    command += [
        "-filter_complex", ";".join(filters),
        "-map", "[v]", "-map", "[a]",
        "-t", "30", "-r", "24",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        str(OUT / "reel_final.mp4")
    ]

    subprocess.run(command, check=True)
    print("SUCCESS: renders/reel_final.mp4")

if __name__ == "__main__":
    main()
