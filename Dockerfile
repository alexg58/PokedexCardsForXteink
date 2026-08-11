FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dump de datos de PokeAPI (json de pokemon, especie, generación...). No se
# sube al repo de la app: se clona aquí, en el build de la imagen.
RUN git clone --depth 1 https://github.com/PokeAPI/api-data.git api-data

# Sprites de PokeAPI: pokedexCards.py solo usa el sprite frontal por defecto
# de cada pokémon (sprites/pokemon/<id>.png), así que se hace un
# sparse-checkout que descarta shiny/back/female/versions y demás variantes.
RUN git clone --filter=blob:none --no-checkout --depth 1 \
        https://github.com/PokeAPI/sprites.git sprites \
    && cd sprites \
    && git sparse-checkout init --no-cone \
    && echo '/sprites/pokemon/*.png' > .git/info/sparse-checkout \
    && git checkout

# Fuente Jersey 10 (Google Fonts, licencia OFL), descargada del repo oficial
# google/fonts en vez de subirla al repo de la app.
RUN mkdir -p fonts \
    && curl -fsSL -o fonts/Jersey10-Regular.ttf \
        https://raw.githubusercontent.com/google/fonts/main/ofl/jersey10/Jersey10-Regular.ttf

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py config.py config.toml pokedexCards.py ./

EXPOSE 7860
CMD ["python3", "app.py"]
