# Second Brain in an Ugly Sweater 🧠🎄

A personal memory agent living on a [Fly.io Sprite](https://fly.io/hackmas/).
Tell it things; it stores them as vectors in **Pinecone** through a
Sprites connector — the Pinecone key never enters the Sprite — and
recalls them by meaning, not keywords.

The web UI is deliberately, gloriously tacky. Built during
**Fly.io Hack-mas 2026** for the Pinecone partner challenge and the
Ugliest Sweater Award.

## Run it

```sh
python3 second_brain.py remember "The wifi password is on the fridge"
python3 second_brain.py recall "where is the wifi password?"
python3 second_brain.py serve 8080
```

Pure Python standard library. No dependencies, no key in the sandbox.
