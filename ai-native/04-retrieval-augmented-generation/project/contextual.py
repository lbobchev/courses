from xml.sax.saxutils import escape

from prompt import MODEL, RefusalError, TruncatedError

INSTRUCTION = (
    "Write one or two sentences that place the chunk below in the whole document, "
    "so that a search for the chunk works better. Reply with the context only.\n"
    "<chunk>\n{chunk}\n</chunk>"
)


def build_context_request(document, chunk_text, effort="low", max_tokens=4000):
    # TODO(10): two text blocks in one user message: the escaped <document> with cache_control ephemeral, then INSTRUCTION with the chunk.
    raise NotImplementedError("TODO(10)")


def contextualize_chunks(client, document, chunks):
    # TODO(10): one request for each chunk. Return "context\n\nchunk text" for each. Raise for refusal, max_tokens, and an empty context.
    raise NotImplementedError("TODO(10)")
