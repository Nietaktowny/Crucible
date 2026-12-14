# Crucible

**A local-first workflow engine for data transformation and reporting**, built on [Polars](https://pola.rs).

Describe a data pipeline — read a file, reshape it, join it with something
else, write the result — as a small, declarative YAML document, then run
it from the CLI, an HTTP API, or a visual workflow editor. Everything runs
on your own machine.

📖 **[Full documentation](https://nietaktowny.github.io/Crucible/)** — getting started, the step catalog, deployment, and the API reference.

```yaml
name: sales_by_country
steps:
  - key: read_csv
    parameters:
      path: sales.csv
  - key: group_by
    parameters:
      by: [country]
      aggregations:
        - column: amount
          function: sum
          alias: total_sales
  - key: write_csv
    parameters:
      path: sales_by_country.csv
```

## Screenshots

**Workflow editor** — build a pipeline step by step and preview the data after each step.

![Workflow editor](docs/assets/screenshot-workflow-edit.png)

**Workflows** — browse and manage saved workflows.

![Workflows list](docs/assets/screenshot-workflows.png)

**Runs** — inspect the history and results of previous runs.

![Run history](docs/assets/screenshot-runs.png)

**Home**

![Home page](docs/assets/screenshot-home.png)

## Quick start

The fastest way to try Crucible is with Docker — no local Python or Node
install needed:

```bash
docker compose up --build
```

- Frontend: [http://localhost:8080](http://localhost:8080)
- Backend API: [http://localhost:8000/docs](http://localhost:8000/docs)

Try the [bundled playground](examples/README.md): three tiny CSV datasets
and workflows for café cleanup, sales summaries and stock cleanup. After
starting Docker, load them with:

```bash
docker compose exec backend python /examples/load.py
```

**Docker file access:** workflow paths refer to files inside the backend
container. The default setup persists Crucible's workspace at `/data` and
shares the bundled samples at `/examples`. Before testing with your own CSV/Excel
files, [mount input/output folders and use their container paths](docs/deployment.md#using-local-files-in-the-docker-test-deployment).
Entering a host path in the GUI does not upload the file.

Or run it directly:

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m crucible run --workflow first_workflow.yaml --inspect
```

See [Getting Started](https://nietaktowny.github.io/Crucible/getting-started/)
for the full walkthrough, including running the GUI from source.

## What's in this repo

| Package | Purpose |
| --- | --- |
| [`crucible`](crucible/) | The engine: workflow loading, compilation, execution, and 30+ built-in steps. |
| [`crucible_server`](crucible_server/) | A FastAPI service exposing the engine over HTTP. |
| [`crucible_workspace`](crucible_workspace/) | Local storage for workflow files, run history, and the preview cache. |
| [`crucible_gui`](crucible_gui/) | A React frontend for building and running workflows visually. |
| [`docs`](docs/) | This project's documentation site (MkDocs). |

## Running the tests

```bash
pytest                                  # backend
cd crucible_gui && npm run test         # frontend
```

...or, without installing anything locally:

```bash
docker compose run --rm backend-tests
docker compose run --rm frontend-tests
```

See [Development](https://nietaktowny.github.io/Crucible/development/) and
[Deployment](https://nietaktowny.github.io/Crucible/deployment/) for details.

## License

Apache-2.0 — see [LICENSE.md](LICENSE.md).
