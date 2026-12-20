# Documentation

The documentation is a website built with MkDocs Material. Build and open it locally with:

```bash
pip install --no-deps -r requirements/docs.txt
mkdocs serve
```

Then open http://127.0.0.1:8000. The pages follow the Diátaxis structure:

| Folder | What it holds |
|---|---|
| `tutorials/` | Learning by doing, from zero to a first repaired plan |
| `how-to/` | Step-by-step recipes for each pipeline stage |
| `reference/` | Code reference (generated from docstrings), configs and output files |
| `explanation/` | Architecture (C4 diagrams), the controller and the test bench |
| `design/` | The controller design document, its plan, contracts and Goldfish reviews |
| `adr/` | Architecture decision records |
