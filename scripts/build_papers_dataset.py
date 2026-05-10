import json
import time
from pathlib import Path

import arxiv


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)

OUTPUT_PATH = DATA_DIR / "papers.json"


QUERIES = [
    {
        "query": 'all:"image super resolution" AND all:"diffusion"',
        "topic": "diffusion super-resolution",
    },
    {
        "query": 'all:"super resolution" AND all:"transformer"',
        "topic": "transformer super-resolution",
    },
    {
        "query": 'all:"fluorescence microscopy" AND all:"super resolution"',
        "topic": "fluorescence microscopy super-resolution",
    },
    {
        "query": 'all:"image restoration" AND all:"diffusion model"',
        "topic": "diffusion image restoration",
    },
    {
        "query": 'all:"single image super resolution"',
        "topic": "single image super-resolution",
    },
]


def clean_text(text: str) -> str:
    """Normalize whitespace in arXiv metadata."""
    return " ".join(text.replace("\n", " ").split())


def fetch_arxiv_papers(max_results_per_query: int = 12):
    client = arxiv.Client(
        page_size=50,
        delay_seconds=3,
        num_retries=3,
    )

    papers = {}
    paper_id = 1

    for item in QUERIES:
        query = item["query"]
        topic = item["topic"]

        print(f"Fetching query: {query}")

        search = arxiv.Search(
            query=query,
            max_results=max_results_per_query,
            sort_by=arxiv.SortCriterion.Relevance,
        )

        for result in client.results(search):
            arxiv_id = result.get_short_id()

            if arxiv_id in papers:
                if topic not in papers[arxiv_id]["keywords"]:
                    papers[arxiv_id]["keywords"].append(topic)
                continue

            published_year = result.published.year if result.published else None

            paper = {
                "id": f"paper_{paper_id:03d}",
                "arxiv_id": arxiv_id,
                "title": clean_text(result.title),
                "abstract": clean_text(result.summary),
                "authors": [author.name for author in result.authors],
                "year": published_year,
                "venue": "arXiv",
                "url": result.entry_id,
                "keywords": [topic],
                "categories": result.categories,
            }

            papers[arxiv_id] = paper
            paper_id += 1

        time.sleep(1)

    return list(papers.values())


def main():
    papers = fetch_arxiv_papers(max_results_per_query=12)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(papers, f, ensure_ascii=False, indent=2)

    print(f"\nSaved {len(papers)} papers to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()