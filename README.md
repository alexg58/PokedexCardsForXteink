🇪🇸 Español | [🇬🇧 English](README.en.md)

# Pokédex Cards para Xteink

Generador de tarjetas estilo pokédex retro en formato .bmp, pensadas para
usarse como fondo de pantalla en los lectores **Xteink**.

La aplicación está disponible en [https://pokedexcardsforxteink.onrender.com/](https://pokedexcardsforxteink.onrender.com/).

> Para generar varias tarjetas a la vez es necesario descargar y ejecutar la aplicación en local: el plan gratuito de Render es bastante limitado y esa función resultaba extremadamente lenta, por lo que está desactivada en la versión web.

## Ejemplos de salida

| Charizard | Grovyle | Morpeko |
|---|---|---|
| ![Charizard](examples/charizard_es.bmp) | ![Grovyle](examples/grovyle_es.bmp) | ![Morpeko](examples/morpeko_es.bmp) |

## Requisitos

- Python 3.11 o superior
- Las librerías [Pillow](https://pypi.org/project/pillow/) y [NumPy](https://pypi.org/project/numpy/):

  ```bash
  pip install pillow numpy
  ```

- Los datos de [PokeAPI](https://pokeapi.co/) y los sprites, clonados en local (ver más abajo).
- La fuente **Jersey 10**.

## Datos: clonar los repositorios de PokeAPI

El script no llama a la API de pokeapi.co, sino que lee los datos de dos
repositorios oficiales de PokeAPI clonados:

```bash
# Dump completo de la API (json de cada pokémon, especie, generación...)
# Ojo: es un repo grande, con --depth 1 basta y sobra para este uso.
git clone --depth 1 https://github.com/PokeAPI/api-data.git api-data-master

# Sprites pixel-art de cada Pokémon
git clone --depth 1 https://github.com/PokeAPI/sprites.git sprites
```

> Ambos repos pesan bastante, por lo que la descarga tardará un rato. Se recomienda clonarlos directamente dentro del directorio de `pokedexCards.py`, aunque se puede especificar en el fichero `config.toml` cualquier otra ruta.

## Fuente: Jersey 10

Las tarjetas están pensadas para usar la tipografía [Jersey 10](https://fonts.google.com/specimen/Jersey+10). Hay que descargarla y colocar el `.ttf` en:

```
fonts/jersey/Jersey10-Regular.ttf
```

(Se puede especificar cualquier otro directorio en `config.toml`).

## Estructura de carpetas esperada

Una vez clonados los repos y colocada la fuente, la estructura debe quedar así:

```
PokedexCards/
├── pokedexCards.py
├── api-data/
│   └── data/api/v2/
│       ├── pokemon/
│       ├── pokemon-species/
│       └── generation/
├── sprites/
│   └── sprites/pokemon/
│       ├── 1.png
│       ├── 2.png
│       └── ...
├── fonts/
│   └── Jersey10-Regular.ttf
└── outputs/              # se crea automáticamente si no existe
```

## Uso

```bash
python3 pokedexCards.py <id_pokemon>
```

Por ejemplo, para generar la tarjeta de Charizard (id 6):

```bash
python3 pokedexCards.py 6
```

Esto genera `outputs/006.bmp`, ya listo para copiar a la carpeta sleep del xteink.

### Generar tarjetas especificando un rango

El script solo acepta un id por ejecución, así que para generar un rango hay
que llamarlo una vez por cada id, con un bucle. La opción más sencilla, válida para cualquier shell (Linux, Windows, macOS), es:

```bash
python -c "import subprocess; [subprocess.run(['python', 'pokedexCards.py', str(i)]) for i in range(1, 51)]"
```

(en Linux/macOS puede que el comando de Python sea `python3` en vez de `python`, según la instalación).

Alternativas nativas, por shell, para generar del 1 al 50:

- **bash / zsh** (Linux, macOS):

  ```bash
  for i in $(seq 1 50); do python3 pokedexCards.py $i; done
  ```

- **fish**:

  ```fish
  for i in (seq 1 50); python3 pokedexCards.py $i; end
  ```

- **CMD** (Windows):

  ```bat
  for /l %i in (1,1,50) do python pokedexCards.py %i
  ```

- **PowerShell** (Windows):

  ```powershell
  1..50 | ForEach-Object { python pokedexCards.py $_ }
  ```

## Notas

- El id del Pokémon es el id numérico de la Pokédex Nacional (1 = Bulbasaur, 25 = Pikachu, 150 = Mewtwo, etc.).
- En el repo de PokeAPI, faltan los datos en español de algunos pokémon de octava gen y de todos los de novena gen, por lo que se generan las tarjetas sin esa información.
- Estas tarjetas sólo han sido probadas en un Xteink X4. Los parámetros por defecto están pensados para este dispositivo, pero adaptando el `config.toml` debería de poder usarse sin problema también para el X3.
