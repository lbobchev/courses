import json
import os
import sys

import anthropic

from bm25 import BM25
from citations import cite_answer
from prompt import Source, answer_question, build_rag_request

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
QUESTION = "What does error E-4012 mean and what should I do?"


def load_corpus():
    with open(os.path.join(DATA, "corpus.json"), encoding="utf-8") as handle:
        return json.load(handle)


def retrieve(corpus, question, k=3):
    index = BM25([doc["text"] for doc in corpus])
    return [Source(corpus[i]["id"], corpus[i]["text"]) for i, _ in index.search(question, k)]


def main(dry_run):
    sources = retrieve(load_corpus(), QUESTION)
    if dry_run:
        print(json.dumps(build_rag_request(QUESTION, sources), indent=2))
        return
    client = anthropic.Anthropic()
    answer = answer_question(client, QUESTION, sources)
    print(answer.text)
    print("grounded:", answer.is_grounded, answer.report)
    for claim in cite_answer(client, QUESTION, sources):
        print(repr(claim.text), [(c.source_index, c.cited_text) for c in claim.citations])


if __name__ == "__main__":
    main("--dry-run" in sys.argv)
