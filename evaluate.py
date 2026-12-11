"""Run 15 frozen questions and score answers and citations against reference spans."""
import argparse
import json
import sys

from rag import Index, ollama_selector, pdf_pages
from samples import SAMPLES, sample_pages, sample_pdf


CLICK, MIT = SAMPLES
CASES = [
    (CLICK, "Who holds the Pallets copyright?", 1, "copyright 2014 pallets"),
    (CLICK, "What must source code redistributions retain?", 1, "retain the above copyright notice"),
    (CLICK, "Where must binary form redistributions reproduce the notice?", 1, "documentation and/or other materials"),
    (CLICK, "What specific permission is required to endorse or promote products?", 1, "specific prior written permission"),
    (CLICK, "Which implied warranties of merchantability and fitness are disclaimed?", 2, "merchantability and fitness for a particular purpose are disclaimed"),
    (MIT, "Who is the named copyright holder TAHRI Ahmed?", 1, "2025 tahri ahmed r."),
    (MIT, "May recipients copy, modify, merge, publish and distribute?", 1, "copy, modify, merge, publish, distribute"),
    (MIT, "Where must the permission notice be included?", 1, "all copies or substantial portions"),
    (MIT, "Does the warranty exclude merchantability and noninfringement?", 2, "merchantability, fitness for a particular purpose and noninfringement"),
    (MIT, "Are the authors liable for claims, damages or other liability?", 2, "be liable for any claim, damages or other liability"),
    (CLICK, "What is the annual licensing fee in dollars?", None, ""),
    (CLICK, "Which court has exclusive jurisdiction over source code disputes?", None, ""),
    (CLICK, "What date does permission expire?", None, ""),
    (MIT, "How many paid vacation days do employees get?", None, ""),
    (MIT, "Which email address handles requests to remove personal data?", None, ""),
]


def evaluate(use_text=False, model=None):
    pages = {
        name: sample_pages(name) if use_text else pdf_pages(sample_pdf(name))
        for name in SAMPLES
    }
    indexes = {name: Index(text) for name, text in pages.items()}
    selector = ollama_selector(model) if model else None
    rows = []
    for name, question, page, expected in CASES:
        answer = indexes[name].ask(question, selector)
        evidence = answer.evidence
        if evidence:
            valid_quote = evidence.text in " ".join(pages[name][evidence.page - 1].split())
            correct = valid_quote and page == evidence.page and expected in evidence.text.lower()
            outcome = "supported" if correct else "unsupported"
        else:
            outcome = "correct abstention" if page is None else "missed answer"
        rows.append(dict(document=name, question=question, outcome=outcome,
                         answer=answer.text, page=evidence.page if evidence else None))
    summary = dict(
        input="license text" if use_text else "PDF",
        generator=model or "extractive",
        questions=len(rows),
        answered=sum(row["page"] is not None for row in rows),
        supported=sum(row["outcome"] == "supported" for row in rows),
        unsupported=sum(row["outcome"] == "unsupported" for row in rows),
        correct_abstentions=sum(row["outcome"] == "correct abstention" for row in rows),
        unanswerable=sum(page is None for _, _, page, _ in CASES),
    )
    summary["hallucination_rate_per_question"] = summary["unsupported"] / len(rows)
    summary["hallucination_rate_per_answer"] = (
        summary["unsupported"] / summary["answered"] if summary["answered"] else None
    )
    return dict(summary=summary, results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--text-only", action="store_true", help="Skip PDF extraction for diagnostics.")
    parser.add_argument("--model", help="Exercise the locally configured Ollama generator.")
    parser.add_argument("--require-pass", action="store_true")
    arguments = parser.parse_args()
    report = evaluate(arguments.text_only, arguments.model)
    print(json.dumps(report, indent=2, ensure_ascii=True))
    summary = report["summary"]
    if arguments.require_pass:
        sys.exit(int(summary["supported"] != 10 or summary["correct_abstentions"] != 5))
