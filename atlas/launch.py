"""Entrada usada pelo executável Windows."""
import argparse
import multiprocessing

from atlas.server import main


if __name__ == "__main__":
    multiprocessing.freeze_support()
    parser = argparse.ArgumentParser(description="Atlas para Dungeondraft")
    parser.add_argument("--sem-navegador", action="store_true",
                        help="Inicia a sessão local sem abrir o navegador.")
    args = parser.parse_args()
    main(open_browser=not args.sem_navegador)
