from platform import python_version
import typer

app = typer.Typer()

@app.callback()
def root() -> None:
    pass

@app.command()
def doctor() -> None:
    print("ready")
    print(f"Python {python_version()}")