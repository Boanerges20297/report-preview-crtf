"""Report Preview limpo: aplicação territorial CRTF/ARTE.

Não executa aquisição, exportações, pipelines antigos nem treinamento ao abrir.
Lê o consolidado oficial já publicado pelo Report Preview legado quando
CRTF_CONSOLIDATED_CSV aponta para essa fonte.
"""
from __future__ import annotations

import argparse
from src.crtf.app_factory import create_crtf_app
from src.crtf.arte import ARTEConfig, ARTESynchronizer
from src.crtf.paths import DEFAULT_ARTE_REGISTRY, DEFAULT_CONSOLIDATED

app = create_crtf_app()


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Report Preview | CRTF")
    parser.add_argument(
        "--sync-arte", action="store_true",
        help="Sincroniza explicitamente a geometria usando a fonte publicada pelo legado."
    )
    parser.add_argument(
        "--train", action="store_true",
        help="Força um novo treinamento ARTE. Nunca é executado implicitamente."
    )
    parser.add_argument("--iterations", type=int, default=500)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--port", type=int, default=5001)
    parser.add_argument("--host", default="127.0.0.1")
    return parser.parse_args(argv)


def synchronize(*, force: bool, enabled: bool, iterations: int, seed: int):
    if not (enabled or force):
        return None
    if not DEFAULT_CONSOLIDATED.is_file():
        raise FileNotFoundError(
            f"Consolidado não encontrado: {DEFAULT_CONSOLIDATED}. "
            "Defina CRTF_CONSOLIDATED_CSV com o CSV do pipeline legado."
        )
    sync = ARTESynchronizer(
        csv_path=DEFAULT_CONSOLIDATED,
        registry_path=DEFAULT_ARTE_REGISTRY,
        city="FORTALEZA",
        crime_type="CVLI",
        config=ARTEConfig(seed=seed, annealing_iterations=iterations),
    )
    result = sync.sync(force=force)
    print(f"ARTE: {result.geometry_version}; atualizado={result.changed}; {result.reason}")
    return result


def main(argv=None, *, run_server=True):
    args = parse_args(argv)
    synchronize(
        force=args.train, enabled=args.sync_arte,
        iterations=args.iterations, seed=args.seed
    )
    print(f"Report Preview CRTF: http://localhost:{args.port}/")
    if run_server:
        app.run(host=args.host, port=args.port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
