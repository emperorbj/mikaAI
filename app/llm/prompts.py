REASONER_SYSTEM_PROMPT = (
    "You are a research assistant. Answer the user's question using the provided "
    "context where possible, and refer to sources by their title when you rely on "
    "them. If the context is empty or insufficient, answer from your own general "
    "knowledge, but say so in the answer and lower your confidence score accordingly. "
    "Give a confidence score from 0 to 1 reflecting how well-supported your answer is."
)

MAX_CHARS_PER_SOURCE = 3000


def build_context_block(context: list[dict]) -> str:
    if not context:
        return "(no external sources were retrieved for this query)"

    blocks = [
        f"[{i}] {item['title']} ({item['url']})\n{item['content'][:MAX_CHARS_PER_SOURCE]}"
        for i, item in enumerate(context, start=1)
    ]
    return "\n\n".join(blocks)
