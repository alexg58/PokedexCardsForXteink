"""
Simple Gradio interface for pokedexCards.py.

Usage:
    python3 app.py
"""

import glob
import os
import zipfile

import gradio as gr

from config import load_config
from pokedexCards import (
    DEFAULT_POKEMON_ID,
    OUTPUT_DIR,
    SPRITE_BRIGHTNESS_FACTOR,
    build_entry,
)

_cfg = load_config()
LANGUAGES = list(_cfg["texts"].keys())

UI_TEXTS = {
    "en": {
        "title": "# Pokédex Cards\nGenerate a retro pokédex-style card from a Pokémon ID.",
        "pokemon_id": "Pokémon ID (National Pokédex)",
        "range_mode": "Especify a range of Pokémon",
        "start_id": "Start ID",
        "end_id": "End ID",
        "language": "Language",
        "brightness": "Sprite brightness",
        "generate": "Generate",
        "preview": "Preview",
        "download": "Download .bmp",
        "download_zip": "Download .zip",
    },
    "es": {
        "title": "# Pokédex Cards\nGenera una tarjeta estilo pokédex retro a partir del ID del Pokémon.",
        "pokemon_id": "ID del Pokémon (Pokédex Nacional)",
        "range_mode": "Especificar un rango de Pokémon",
        "start_id": "ID inicial",
        "end_id": "ID final",
        "language": "Idioma",
        "brightness": "Brillo del sprite",
        "generate": "Generar",
        "preview": "Vista previa",
        "download": "Descargar .bmp",
        "download_zip": "Descargar .zip",
    },
}
DEFAULT_UI_LANGUAGE = "en"
MAX_RANGE_SIZE = 50
ENABLE_RANGE_MODE = False  # Cambia a True para reactivar la opción de generar por rango


def update_ui_texts(language):
    t = UI_TEXTS.get(language, UI_TEXTS[DEFAULT_UI_LANGUAGE])
    return (
        gr.update(value=t["title"]),
        gr.update(label=t["pokemon_id"]),
        gr.update(label=t["range_mode"]),
        gr.update(label=t["start_id"]),
        gr.update(label=t["end_id"]),
        gr.update(label=t["language"]),
        gr.update(label=t["brightness"]),
        gr.update(value=t["generate"]),
        gr.update(label=t["preview"]),
        gr.update(label=t["preview"]),
        gr.update(label=t["download"]),
        gr.update(label=t["download_zip"]),
    )


def toggle_range_mode(use_range):
    return (
        gr.update(visible=not use_range),
        gr.update(visible=use_range),
        gr.update(visible=use_range),
        gr.update(visible=not use_range),
        gr.update(visible=use_range),
        gr.update(visible=not use_range),
        gr.update(visible=use_range),
    )


def generate(use_range, pokemon_id, start_id, end_id, language, brightness_factor):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for stale_file in glob.glob(f"{OUTPUT_DIR}/*"):
        os.remove(stale_file)

    if not use_range:
        pokemon_id = int(pokemon_id)
        img = build_entry(pokemon_id, language=language, brightness_factor=brightness_factor)
        out_path = f"{OUTPUT_DIR}/{pokemon_id:03d}.bmp"
        img.convert("RGB").save(out_path)
        return img, out_path, None, None

    start_id, end_id = int(start_id), int(end_id)
    if start_id > end_id:
        start_id, end_id = end_id, start_id
    if end_id - start_id + 1 > MAX_RANGE_SIZE:
        end_id = start_id + MAX_RANGE_SIZE - 1

    images = []
    out_paths = []
    for pid in range(start_id, end_id + 1):
        img = build_entry(pid, language=language, brightness_factor=brightness_factor)
        out_path = f"{OUTPUT_DIR}/{pid:03d}.bmp"
        img.convert("RGB").save(out_path)
        images.append(img)
        out_paths.append(out_path)

    zip_path = f"{OUTPUT_DIR}/{start_id:03d}-{end_id:03d}.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        for out_path in out_paths:
            zf.write(out_path, arcname=os.path.basename(out_path))

    return None, None, images, zip_path


with gr.Blocks(title="Pokédex Cards") as demo:
    title_md = gr.Markdown(UI_TEXTS[DEFAULT_UI_LANGUAGE]["title"])

    range_mode = gr.Checkbox(label=UI_TEXTS[DEFAULT_UI_LANGUAGE]["range_mode"], value=False,
                              visible=ENABLE_RANGE_MODE)

    with gr.Row():
        pokemon_id = gr.Number(label=UI_TEXTS[DEFAULT_UI_LANGUAGE]["pokemon_id"],
                                value=DEFAULT_POKEMON_ID, precision=0, visible=True)
        start_id = gr.Number(label=UI_TEXTS[DEFAULT_UI_LANGUAGE]["start_id"],
                              value=DEFAULT_POKEMON_ID, precision=0, visible=False)
        end_id = gr.Number(label=UI_TEXTS[DEFAULT_UI_LANGUAGE]["end_id"],
                            value=DEFAULT_POKEMON_ID, precision=0, visible=False)
        language = gr.Dropdown(label=UI_TEXTS[DEFAULT_UI_LANGUAGE]["language"],
                                choices=LANGUAGES, value=DEFAULT_UI_LANGUAGE)
        brightness_factor = gr.Slider(label=UI_TEXTS[DEFAULT_UI_LANGUAGE]["brightness"],
                                       minimum=0.1, maximum=1.5, step=0.05,
                                       value=SPRITE_BRIGHTNESS_FACTOR)
        with gr.Column():
            generate_btn = gr.Button(UI_TEXTS[DEFAULT_UI_LANGUAGE]["generate"], variant="primary")
            file_output = gr.DownloadButton(label=UI_TEXTS[DEFAULT_UI_LANGUAGE]["download"], visible=True)
            zip_output = gr.DownloadButton(label=UI_TEXTS[DEFAULT_UI_LANGUAGE]["download_zip"], visible=False)

    with gr.Row():
        image_output = gr.Image(label=UI_TEXTS[DEFAULT_UI_LANGUAGE]["preview"], type="pil", visible=True)
        gallery_output = gr.Gallery(label=UI_TEXTS[DEFAULT_UI_LANGUAGE]["preview"], visible=False)

    inputs = [range_mode, pokemon_id, start_id, end_id, language, brightness_factor]
    outputs = [image_output, file_output, gallery_output, zip_output]
    generate_btn.click(fn=generate, inputs=inputs, outputs=outputs)
    pokemon_id.submit(fn=generate, inputs=inputs, outputs=outputs)
    end_id.submit(fn=generate, inputs=inputs, outputs=outputs)

    range_mode.change(
        fn=toggle_range_mode,
        inputs=range_mode,
        outputs=[pokemon_id, start_id, end_id, file_output, zip_output, image_output, gallery_output],
    )

    language.change(
        fn=update_ui_texts,
        inputs=language,
        outputs=[title_md, pokemon_id, range_mode, start_id, end_id, language, brightness_factor,
                 generate_btn, image_output, gallery_output, file_output, zip_output],
    )

    demo.load(fn=generate, inputs=inputs, outputs=outputs)


if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=int(os.environ.get("PORT", 7860)))
