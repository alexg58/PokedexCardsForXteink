[🇪🇸 Español](README.md) | 🇬🇧 English

# Pokédex Cards for Xteink

Retro Pokédex-style card generator in .bmp format, designed to be used as
wallpaper on **Xteink** e-readers.

The app is available at [https://pokedexcardsforxteink.onrender.com/](https://pokedexcardsforxteink.onrender.com/).

> To generate several cards at once you need to download and run the app locally: Render's free plan is quite limited and that feature turned out to be extremely slow, so it's disabled in the web version.

## Sample output

| Charizard | Grovyle | Morpeko |
|---|---|---|
| ![Charizard](examples/charizard_en.bmp) | ![Grovyle](examples/grovyle_en.bmp) | ![Morpeko](examples/morpeko_en.bmp) |

## Requirements

- Python 3.11 or higher
- The [Pillow](https://pypi.org/project/pillow/) and [NumPy](https://pypi.org/project/numpy/) libraries:

  ```bash
  pip install pillow numpy
  ```

- [PokeAPI](https://pokeapi.co/) data and sprites, cloned locally (see below).
- The **Jersey 10** font.

## Data: cloning the PokeAPI repositories

The script doesn't call the pokeapi.co API; instead it reads data from two
official PokeAPI repositories cloned locally:

```bash
# Full API dump (json for each pokemon, species, generation...)
# Note: this is a large repo, --depth 1 is more than enough for this use case.
git clone --depth 1 https://github.com/PokeAPI/api-data.git api-data-master

# Pixel-art sprites for each Pokémon
git clone --depth 1 https://github.com/PokeAPI/sprites.git sprites
```

> Both repos are fairly large, so the download will take a while. It's recommended to clone them directly inside the `pokedexCards.py` directory, although any other path can be set in `config.toml`.

## Font: Jersey 10

The cards are designed to use the [Jersey 10](https://fonts.google.com/specimen/Jersey+10) typeface. You need to download it and place the `.ttf` file at:

```
fonts/jersey/Jersey10-Regular.ttf
```

(Any other directory can be set in `config.toml`).

## Expected folder structure

Once the repos are cloned and the font is in place, the structure should look like this:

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
└── outputs/              # created automatically if it doesn't exist
```

## Usage

```bash
python3 pokedexCards.py <pokemon_id>
```

For example, to generate Charizard's card (id 6):

```bash
python3 pokedexCards.py 6
```

This generates `outputs/006.bmp`, ready to copy over to the Xteink's sleep folder.

### Generating cards for a range of ids

The script only accepts one id per run, so generating a range means calling
it once per id, in a loop. The simplest option, valid for any shell (Linux,
Windows, macOS), is:

```bash
python -c "import subprocess; [subprocess.run(['python', 'pokedexCards.py', str(i)]) for i in range(1, 51)]"
```

(on Linux/macOS the Python command might be `python3` instead of `python`, depending on your install).

Native alternatives, by shell, to generate ids 1 through 50:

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

## Notes

- The Pokémon id is the numeric id from the National Pokédex (1 = Bulbasaur, 25 = Pikachu, 150 = Mewtwo, etc.).
- In the PokeAPI repo, Spanish data is missing for some 8th-gen Pokémon and for all 9th-gen ones, so cards are generated without that information in that case.
- These cards have only been tested on a Xteink X4. The default values are meant for this device, but by tweaking the `config.toml`, it should also work for the X3.
