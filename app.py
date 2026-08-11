"""
Simple Gradio interface for pokedexCards.py.

Usage:
    python3 app.py
"""

import os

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
        "pokemon_id": "Pokémon ID (National pokédex)",
        "language": "Language",
        "brightness": "Sprite brightness",
        "generate": "Generate",
        "preview": "Preview",
        "download": "Download .bmp",
    },
    "es": {
        "title": "# Pokédex Cards\nGenera una tarjeta estilo pokédex retro a partir del ID del Pokémon.",
        "pokemon_id": "ID del Pokémon (Pokédex nacional)",
        "language": "Idioma",
        "brightness": "Brillo del sprite",
        "generate": "Generar",
        "preview": "Vista previa",
        "download": "Descargar .bmp",
    },
}
DEFAULT_UI_LANGUAGE = "en"


def update_ui_texts(language):
    t = UI_TEXTS.get(language, UI_TEXTS[DEFAULT_UI_LANGUAGE])
    return (
        gr.update(value=t["title"]),
        gr.update(label=t["pokemon_id"]),
        gr.update(label=t["language"]),
        gr.update(label=t["brightness"]),
        gr.update(value=t["generate"]),
        gr.update(label=t["preview"]),
        gr.update(label=t["download"]),
    )


def generate(pokemon_id, language, brightness_factor):
    pokemon_id = int(pokemon_id)
    img = build_entry(pokemon_id, language=language, brightness_factor=brightness_factor)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out_path = f"{OUTPUT_DIR}/{pokemon_id:03d}.bmp"
    img.convert("RGB").save(out_path)

    return img, out_path


with gr.Blocks(title="Pokédex Cards") as demo:
    title_md = gr.Markdown(UI_TEXTS[DEFAULT_UI_LANGUAGE]["title"])

    with gr.Row():
        pokemon_id = gr.Number(label=UI_TEXTS[DEFAULT_UI_LANGUAGE]["pokemon_id"],
                                value=DEFAULT_POKEMON_ID, precision=0)
        language = gr.Dropdown(label=UI_TEXTS[DEFAULT_UI_LANGUAGE]["language"],
                                choices=LANGUAGES, value=DEFAULT_UI_LANGUAGE)
        brightness_factor = gr.Slider(label=UI_TEXTS[DEFAULT_UI_LANGUAGE]["brightness"],
                                       minimum=0.1, maximum=1.5, step=0.05,
                                       value=SPRITE_BRIGHTNESS_FACTOR)
        with gr.Column():
            generate_btn = gr.Button(UI_TEXTS[DEFAULT_UI_LANGUAGE]["generate"], variant="primary")
            file_output = gr.DownloadButton(label=UI_TEXTS[DEFAULT_UI_LANGUAGE]["download"])

    with gr.Row():
        image_output = gr.Image(label=UI_TEXTS[DEFAULT_UI_LANGUAGE]["preview"], type="pil")

    inputs = [pokemon_id, language, brightness_factor]
    generate_btn.click(fn=generate, inputs=inputs, outputs=[image_output, file_output])
    pokemon_id.submit(fn=generate, inputs=inputs, outputs=[image_output, file_output])

    language.change(
        fn=update_ui_texts,
        inputs=language,
        outputs=[title_md, pokemon_id, language, brightness_factor,
                 generate_btn, image_output, file_output],
    )

    demo.load(fn=generate, inputs=inputs, outputs=[image_output, file_output])


if __name__ == "__main__":
    demo.launch()
