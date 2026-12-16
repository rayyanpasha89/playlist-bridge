"""Generate a private, read-only graph demonstration from the verified warm scope."""

import json
import os

from deployment.sprint.interim import graph_demo


def notebook():
    commands, _ = graph_demo()
    cells = [
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": "# Playlist Bridge · training graph\nRun one cell at a time in the approved Neptune graph kernel. Select Graph on the first result. The first two queries are bounded. The optional label counts scan this project's scope and can be slow.",
        }
    ]
    for title, source in commands.items():
        cells.append({"cell_type": "markdown", "metadata": {}, "source": "## " + title})
        cells.append(
            {
                "cell_type": "code",
                "metadata": {},
                "source": source,
                "outputs": [],
                "execution_count": None,
            }
        )
    return {"cells": cells, "nbformat": 4, "nbformat_minor": 4, "metadata": {}}


if __name__ == "__main__":
    data = json.dumps(notebook(), indent=2, ensure_ascii=False)
    name = "artifacts/interim-review/Playlist-Bridge-Read-Only.ipynb"
    with os.fdopen(
        os.open(name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w"
    ) as f:
        f.write(data + "\n")
