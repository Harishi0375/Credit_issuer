"""One place that creates models, so every part of the system uses the same settings."""
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings

from src import config


def get_chat_model(name: str | None = None) -> ChatGoogleGenerativeAI:
    """A chat model. Default is the main model; pass a name for another one."""
    kwargs = {"model": name or config.CHAT_MODEL,
              "timeout": config.TIMEOUT,
              "max_retries": config.MAX_RETRIES}
    if config.TEMPERATURE is not None:
        kwargs["temperature"] = config.TEMPERATURE
    return ChatGoogleGenerativeAI(**kwargs)


def get_reliable_chat_model():
    """The main model, switching to the backup model if the main one fails (for example a 503)."""
    return get_chat_model().with_fallbacks([get_chat_model(config.BACKUP_MODEL)])


def get_structured_model(schema, name: str | None = None):
    """A model forced to answer in `schema` (a Pydantic class). Default is the main model;
    pass a name for another one. The other model of the pair is the fallback."""
    name = name or config.CHAT_MODEL
    backup_name = config.CHAT_MODEL if name == config.BACKUP_MODEL else config.BACKUP_MODEL
    primary = get_chat_model(name).with_structured_output(schema)
    backup = get_chat_model(backup_name).with_structured_output(schema)
    return primary.with_fallbacks([backup])


def get_embeddings() -> GoogleGenerativeAIEmbeddings:
    """The embedding model used for both documents and search queries."""
    return GoogleGenerativeAIEmbeddings(model=config.EMBED_MODEL)


if __name__ == "__main__":
    reply = get_reliable_chat_model().invoke("Reply with exactly: OK")
    print("chat:", reply.text)
    vector = get_embeddings().embed_query("BASF free cash flow")
    print("embedding length:", len(vector))