import json
from cyclopts import App

app = App()


@app.default()
def sort_json(input_file: str, output_file: str):
    # Load the JSON data from file
    with open(input_file, "r", encoding="UTF-8") as file:
        data = json.load(file)

    # Sort the JSON data alphabetically and write to a new file
    with open(output_file, "w", encoding="UTF-8") as file:
        json.dump(data, file, indent=4, sort_keys=True)


if __name__ == "__main__":
    app()
