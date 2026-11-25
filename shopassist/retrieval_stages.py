import json
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from anthropic import Anthropic
from search import BM25

load_dotenv()
client = Anthropic()

RERANKER = "claude-haiku-5-5"
MODEL = "claude-sonnet-5-5"
ARTICLES = json.load(open("help_center.json"))
QUESTIONS = json.load(open("questions.json"))


def make_chunks():
    chunks = []
    for article in ARTICLES:
        for section in article["sections"]:
            for text in section["paragraphs"]:
                head = (article["title"] + ", "
                        + section["heading"])
                chunks.append({"source": article["id"],
                               "text": head + ". " + text})
    return chunks


def found(chunks, question):
    for chunk in chunks:
        if question["answer_has"] in chunk["text"]:
            return True
    return False


def numbered(chunks):
    lines = []
    for n, chunk in enumerate(chunks, start=1):
        lines.append(f"[{n}] {chunk['text']}")
    return "\n".join(lines)


def rerank(question, chunks):
    response = client.messages.create(
        model=RERANKER,
        max_tokens=1000,
        output_config={"effort": "low"},
        messages=[{"role": "user", "content":
                   "Which three passages answer this question"
                   " best? Reply with their numbers only, best"
                   " first, like: 4, 11, 2\n\nQuestion: "
                   + question + "\n\n" + numbered(chunks)}],
    )
    best = []
    for part in response.content[-1].text.split(","):
        n = int(part.strip(" []"))
        best.append(chunks[n - 1])
    return best[:3]


def grounded(question, top):
    response = client.messages.create(
        model=MODEL,
        max_tokens=1000,
        output_config={"effort": "low"},
        system="Answer only from the passages. Put the number"
               " of the passage you used on the last line,"
               " like: Source: 2. If none answers, say so and"
               " write: Source: none",
        messages=[{"role": "user", "content":
                   question["question"] + "\n\n"
                   + numbered(top)}],
    )
    last = response.content[-1].text.strip().split("\n")[-1]
    source = last.replace("Source:", "").strip()
    if source not in ["1", "2", "3"]:
        return False
    return question["answer_has"] in top[int(source) - 1]["text"]


index = BM25(make_chunks())
NAMES = ["in top 20", "top 3", "after rerank", "grounded"]


def check(question):
    wide = index.search(question["question"], 20)
    result = [found(wide, question), found(wide[:3], question)]
    top = rerank(question["question"], wide)
    result.append(found(top, question))
    result.append(grounded(question, top))
    return result


for run in [1, 2, 3]:
    with ThreadPoolExecutor(10) as pool:
        results = list(pool.map(check, QUESTIONS))
    line = f"run {run}:"
    for i in range(len(results[0])):
        total = sum(r[i] for r in results)
        line += f"  {NAMES[i]}: {total}"
    print(line + "  (of 20)")

for question, result in zip(QUESTIONS, results):
    if not result[0]:
        print("  lost in retrieval:", question["question"])
