
"""News summarizer with OpenAI and Cohere fallback support."""


class NewsSummarizer:
    """Summarize news articles and analyze their sentiment."""

    def __init__(self, llm_providers):
        self.llm_providers = llm_providers

    def summarize_article(self, article):
        """
        Summarize one news article and analyze its sentiment.

        Returns a dictionary containing the article details,
        summary, sentiment, and provider used for summarization.
        """

        title = article.get("title") or "Untitled article"
        description = article.get("description") or ""
        content = article.get("content") or ""
        source_data = article.get("source") or {}

        if isinstance(source_data, dict):
            source = source_data.get("name", "Unknown source")
        else:
            source = source_data or "Unknown source"

        article_text = (
            f"Title: {title}\n"
            f"Description: {description}\n"
            f"Content: {content[:500]}"
        )

        summary_prompt = (
            "Summarize the following news article in 2-3 sentences. "
            "Keep the summary factual and objective.\n\n"
            f"{article_text}"
        )

        # Step 1: Generate the summary using OpenAI.
        try:
            summary = self.llm_providers.ask_openai(summary_prompt)
            summary_provider = "openai"

        except Exception as openai_error:
            print(
                f"OpenAI summarization failed: {openai_error}"
            )
            print("Trying Cohere as the fallback provider...")

            # Step 2: If OpenAI fails, use Cohere.
            try:
                summary = self.llm_providers.ask_cohere(
                    summary_prompt
                )
                summary_provider = "cohere"

            except Exception as cohere_error:
                raise RuntimeError(
                    "Both OpenAI and Cohere failed to summarize "
                    "the article. "
                    f"OpenAI error: {openai_error}; "
                    f"Cohere error: {cohere_error}"
                ) from cohere_error

        # Step 3: Analyze sentiment using Cohere.
        sentiment_prompt = (
            "Analyze the sentiment of this news summary:\n\n"
            f"{summary}\n\n"
            "Provide:\n"
            "- Overall sentiment: positive, negative, or neutral\n"
            "- Confidence: percentage from 0 to 100\n"
            "- Key emotional tone\n\n"
            "Be concise and factual."
        )

        try:
            sentiment = self.llm_providers.ask_cohere(
                sentiment_prompt
            )

        except Exception as sentiment_error:
            print(
                f"Cohere sentiment analysis failed: "
                f"{sentiment_error}"
            )
            sentiment = "Unable to analyze sentiment"

        return {
            "title": title,
            "source": source,
            "url": article.get("url", ""),
            "summary": summary,
            "sentiment": sentiment,
            "summary_provider": summary_provider,
            "published_at": article.get(
                "publishedAt",
                article.get("published_at", "Unknown"),
            ),
        }

    def process_articles(self, articles):
        """Process multiple articles and continue after individual failures."""

        results = []

        for article in articles:
            try:
                result = self.summarize_article(article)
                results.append(result)

            except Exception as error:
                print(f"Failed to process article: {error}")

        return results

    def generate_report(self, results):
        """Display article summaries, sentiment and API cost information."""

        print("\n" + "=" * 70)
        print("NEWS SUMMARY REPORT")
        print("=" * 70)

        for index, result in enumerate(results, start=1):
            print(f"\n{index}. {result['title']}")
            print(f"   Source: {result['source']}")
            print(f"   Published: {result['published_at']}")
            print(f"   Summary provider: {result['summary_provider']}")
            print(f"   URL: {result['url']}")
            print(f"\n   SUMMARY:\n   {result['summary']}")
            print(f"\n   SENTIMENT:\n   {result['sentiment']}")

        cost_summary = self.llm_providers.cost_tracker.get_summary()

        total_requests = cost_summary["total_requests"]
        total_cost = cost_summary["total_cost"]
        total_tokens = (
            cost_summary["total_input_tokens"]
            + cost_summary["total_output_tokens"]
        )

        average_cost = (
            total_cost / total_requests
            if total_requests > 0
            else 0.0
        )

        print("\n" + "=" * 70)
        print("COST SUMMARY")
        print("=" * 70)
        print(f"Total requests: {total_requests}")
        print(f"Total estimated cost: ${total_cost:.6f}")
        print(f"Total tokens: {total_tokens:,}")
        print(f"Average cost per request: ${average_cost:.6f}")
        print("=" * 70)
