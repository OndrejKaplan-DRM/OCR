"""Vstupní bod sestavené aplikace i vývoje: OCRboy.exe = okno, OCRboy-cli.exe (nebo --cli) = příkazová řádka."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))


def main() -> int:
    exe = os.path.basename(sys.executable if getattr(sys, "frozen", False) else sys.argv[0]).lower()
    args = sys.argv[1:]
    if "-cli" in exe or (args and args[0] == "--cli"):
        from ocrboy import cli
        return cli.main(args[1:] if args and args[0] == "--cli" else args)
    if args and args[0] == "--selftest":
        from ocrboy import selftest
        return selftest.main(args[1] if len(args) > 1 else "selftest")
    from ocrboy import app
    return app.main(args)


if __name__ == "__main__":
    sys.exit(main())
