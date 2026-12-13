import chromadb


# Store JARVIS memory inside the project's memory folder
client = chromadb.PersistentClient(
    path="memory"
)

collection = client.get_or_create_collection(
    name="jarvis_memory"
)


def save_memory(user_text, assistant_text):
    try:
        memory_id = str(collection.count() + 1)

        collection.add(
            ids=[memory_id],
            documents=[
                "User: " + user_text +
                "\nJARVIS: " + assistant_text
            ]
        )

        print("Memory saved.")

    except Exception as e:
        print("MEMORY SAVE ERROR:", e)


def search_memory(query, limit=3):
    try:
        if collection.count() == 0:
            return []

        results = collection.query(
            query_texts=[query],
            n_results=min(limit, collection.count())
        )

        documents = results.get("documents", [[]])[0]

        return documents

    except Exception as e:
        print("MEMORY SEARCH ERROR:", e)
        return []


def clear_memory():
    try:
        global collection

        client.delete_collection(
            name="jarvis_memory"
        )

        collection = client.get_or_create_collection(
            name="jarvis_memory"
        )

        print("JARVIS memory cleared.")

    except Exception as e:
        print("MEMORY CLEAR ERROR:", e)


if __name__ == "__main__":
    print("JARVIS memory system is working.")
    print("Stored memories:", collection.count())