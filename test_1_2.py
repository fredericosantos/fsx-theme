# stages/cli.py
from typing import Any, Optional
import typer
from joblib import load
from http2vec.tokenizer import Tokenizer
from http2vec.models.fasttext import FastTextVectorizer
import codecs

app = typer.Typer()
DATASET_NAME = "openappsec-waf"
TOKENIZER_PATH = f"data/tokenizers/{DATASET_NAME}"
MODELS_PATH = f"data/models/{DATASET_NAME}"
CLASSIFIERS_PATH = f"data/classifiers/{DATASET_NAME}"



@app.command()
def eval_log(input: str, model: Optional[str] = None):
    # input = "GET /?p=../../Volumes/webBackup/opt/apache2/conf/httpd.conf HTTP/1.1\r\nUser-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:105.0) Gecko/20100101 Firefox/105.0\r\nConnection: close\r\n"
    print(f"Eval log: {input}")
    input_length = 256
    headers_length = 96

    tokenizer = Tokenizer()
    tokenizer.load(TOKENIZER_PATH, input_length)

    ft = FastTextVectorizer(headers_length)
    ft.load(f"{MODELS_PATH}/fasttext-{headers_length}")
    classifier = load(f"{CLASSIFIERS_PATH}/rf-{headers_length}.joblib")

    input_ids = tokenizer._tokenizer.encode(input, padding="max_length")
    log_parsed = " ".join(tokenizer.convert_ids_to_tokens(input_ids))
    embedding = ft.vectorize(log_parsed)

    prediction = classifier.predict_proba([embedding])[0]
    print(f"Prediction: {prediction}")
    return prediction


@app.command()
def eval_txt(txt_file, model: Optional[str] = None):
    input = "GET /?p=../../Volumes/webBackup/opt/apache2/conf/httpd.conf HTTP/1.1\r\nUser-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:105.0) Gecko/20100101 Firefox/105.0\r\nConnection: close\r\n"
    print(input)
    input_length = 256
    headers_length = 96

    tokenizer = Tokenizer()
    tokenizer.load(TOKENIZER_PATH, input_length)

    ft = FastTextVectorizer(headers_length)
    ft.load(f"{MODELS_PATH}/fasttext-{headers_length}")
    classifier = load(f"{CLASSIFIERS_PATH}/rf-{headers_length}.joblib")
    with open(txt_file, "r") as f:
        for line in f:
            print(line)
            line = codecs.decode(line, "unicode_escape")
            input_ids = tokenizer._tokenizer.encode(line, padding="max_length")
            log_parsed = " ".join(tokenizer.convert_ids_to_tokens(input_ids))
            print(log_parsed)
            embedding = ft.vectorize(log_parsed)

            # prediction = classifier.predict([embedding])[0]
            prediction = classifier.predict_proba([embedding])[0]
            print(f"Prediction: {prediction}")


if __name__ == "__main__":
    app()


# second entry point with typer, that will read from file.
