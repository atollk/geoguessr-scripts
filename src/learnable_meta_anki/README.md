# learnable-meta Anki generator

Generate [Anki](https://apps.ankiweb.net/) decks from [Learnable Meta](https://learnablemeta.com/) maps.

At the moment, the distribution license of Learnable Meta does not allow its content to be shared, so there is no Anki
deck you can just download and use.
You can, however, run this script yourself to generate the deck on your computer.

Example Anki card:

![example_note.png](example_note.png)

## Running the script

As a requirement, you need to have uv (https://docs.astral.sh/uv/) installed on your system. 
If you don't have uv and want to install it, you can also install Python and manually install the dependencies.
There is no easy-to-follow tutorial in this file though.

You need to download this git repository (either via `git clone` or the download button on the GitHub website).
Then, run the following code in your command line (from the geoguessr-scripts folder) to build the Anki deck.
This is written for Linux (bash); it should work on macOS, but if you are on Windows, you probably need to make some
adaptions to get it working with cmd.

```bash
cd src
uv run playwright install firefox
uv run python3 -m main learnable_meta_anki
```

The `playwright install` command downloads the browser used for scraping.
You only need to run it once, and again after Playwright has been updated.

The last command opens a small graphical interface where you can pick your options and start the script.
The deck is written to `learnable_meta.apkg` in the `src` folder.

If you are comfortable with the terminal, you can skip the graphical interface by adding `--ignore-gooey` and pass the
options as command line flags instead.
For example, to only include some maps, use `--include_maps` (wildcards are supported):

```bash
uv run python3 -m main --ignore-gooey learnable_meta_anki --include_maps "*Brazil*"
```

## Bad cards / Contribution

The script works by creating one or multiple Anki cards for each meta in a map.
For each image detected in the meta's explanation, one card is created with that image on the front and the entire
explanation on the back.

This works for most metas on the website, but for some the images contain hints to the answers, which defeats the
purpose of that card.
The file `config.json` contains a list of manual fixes.
That list is created and maintained entirely by hand, so if you encounter a card with a bad front image, create a GitHub
issue for this project, or, even better, a pull request to fix it.
