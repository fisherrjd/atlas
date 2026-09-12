import os
from pathlib import Path

import uvicorn


def run():
    # Tell kanban where the project root lives regardless of where the
    # package ends up installed (e.g. Nix store).
    os.environ.setdefault("KANBAN_BASE", str(Path(__file__).parent))
    uvicorn.run("kanban.main:app", host="0.0.0.0", port=3040, reload=True)


if __name__ == "__main__":
    run()
