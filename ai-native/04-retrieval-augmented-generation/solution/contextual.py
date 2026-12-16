from xml.sax.saxutils import escape

from prompt import MODEL, RefusalError, TruncatedError

INSTRUCTION = (
    "Write one or two sentences that place the chunk below in the whole document, "
    "so that a search for the chunk works better. Reply with the context only.\n"
    "<chunk>\n{chunk}\n</chunk>"
)


def build_context_request(document, chunk_text, effort="low", max_tokens=4000):
    return {
        "model": MODEL,
        "max_tokens": max_tokens,
        "output_config": {"effort": effort},
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": f"<document>\n{escape(document)}\n</document>",
                        "cache_control": {"type": "ephemeral"},
                    },
                    {"type": "text", "text": INSTRUCTION.format(chunk=escape(chunk_text))},
                ],
            }
        ],
    }


def contextualize_chunks(client, document, chunks):
    results = []
    for chunk in chunks:
        response = client.messages.create(**build_context_request(document, chunk.text))
        if response.stop_reason == "refusal":
            raise RefusalError("the model refused the request")
        if response.stop_reason == "max_tokens":
            raise TruncatedError("the output reached max_tokens")
        context = "".join(block.text for block in response.content if block.type == "text").strip()
        if not context:
            raise ValueError(f"the model returned no context for chunk {chunk.index}")
        results.append(f"{context}\n\n{chunk.text}")
    return results
