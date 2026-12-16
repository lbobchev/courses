import json
import sys

import anthropic

from messages_basics import (
    Conversation,
    ask,
    build_request,
    cost_usd,
    load_price_table,
    user_message,
)

PROMPT = "Explain in two sentences what a stop reason is in the Messages API."


def main():
    if "--dry-run" in sys.argv:
        request = build_request([user_message(PROMPT)], effort="low")
        print(json.dumps(request, indent=2))
        return

    client = anthropic.Anthropic()
    print(ask(client, PROMPT, effort="low"))

    chat = Conversation(client, system="You answer in one short paragraph.", effort="low")
    print(chat.send("My favorite language is Python."))
    print(chat.send("Which language did I say I like?"))

    prices = load_price_table("prices.json")["claude-opus-5-5"]
    print("cost of the chat: $%s" % cost_usd(chat.total_usage(), prices))


if __name__ == "__main__":
    main()
