### API Integration Lab

## Code and workflow

The program fetches headlines, summarizes each article with OpenAI, analyzes sentiment with Cohere, and prints a report.

```python
articles = summarizer.news_api.fetch_top_headlines(
    category=category,
    max_articles=num_articles
)
results = summarizer.process_articles(articles)
summarizer.generate_report(results)
```

Source files: [main.py](news-summarizer/main.py), [news_api.py](news-summarizer/news_api.py), [llm_providers.py](news-summarizer/llm_providers.py), and [summarizer.py](news-summarizer/summarizer.py).

## Run query
Command:

```powershell
.\.venv\Scripts\python.exe main.py
```
Input: 2 articles

Historical output from a run before the Cohere method-name and missing-field fixes (the current code and test use `ask_cohere`):
PS C:\Users\pluen\OneDrive\Desktop\Ironhack\Week 2\Day4\lab-api-integration\news-summarizer> python summarizer.py    
✓ Configuration validated for development environment
Fetching news articles...
✓ Fetched 2 articles from News API

Processing 2 articles...

Processing: I Went To A 'Parents Should Know Before You Buy GTA 6' Talk ...
  → Summarizing with OpenAI...
  ✓ Summary generated
  → Analyzing sentiment with Cohere...
  ✗ Cohere sentiment analysis failed because the earlier version called the method with inconsistent capitalization. This was corrected to `ask_cohere`.

Processing: Critical ASP.NET NemesIIS Flaw Draws Exploitation Attempts J...
✗ Failed to process article: 'NoneType' object is not subscriptable

================================================================================
NEWS SUMMARY REPORT
================================================================================

1. I Went To A 'Parents Should Know Before You Buy GTA 6' Talk This Weekend - Kotaku
   Source: Kotaku | Published: 2026-12-09T13:00:22Z
   URL: https://kotaku.com/i-went-to-a-parents-should-know-before-you-buy-gta-6-talk-2001006171

   SUMMARY:
   The article recounts the author's experience attending a discussion aimed at informing parents about the upcoming release of "GTA 6," emphasizing the ongoing debates about video game content and censorship. It reflects on the cyclical nature of controversies surrounding video games, similar to those the author encountered in school during a project on censorship. The piece highlights parental concerns about the impact of games on youth, echoing familiar arguments from the past.

   SENTIMENT:
   Unable to analyze sentiment

   ----------------------------------------------------------------------------

================================================================================
COST SUMMARY
================================================================================
Total requests: 1
Total cost: $0.0001
Total tokens: 190
  Input: 106
  Output: 84
Average cost per request: $0.000066

## Challenges and Failures
Error when running pytest test_summarizer.py:
====================================================================== short test summary info ======================================================================
FAILED test_summarizer.py::TestNewsSummarizer::test_summarize_article - AttributeError: <class 'llm_providers.LLMProviders'> does not have the attribute 'ask_anthropic'
============================================================== 1 failed, 7 passed, 6 warnings in 3.68s ==============================================================

The test failed because i fotgot to switch Cohere for Anthropic in the test_summarizer file. Once I did it passed all 8 tests, as shown below:

test_summarizer.py ........                                                                                                                                    [100%]

========================================================================= warnings summary ==========================================================================
test_summarizer.py::TestLLMProviders::test_ask_openai
test_summarizer.py::TestNewsSummarizer::test_initialization
test_summarizer.py::TestNewsSummarizer::test_summarize_article
  C:\Users\pluen\anaconda3\Lib\site-packages\cohere\client.py:43: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    if asyncio.iscoroutinefunction(method):

test_summarizer.py::TestLLMProviders::test_ask_openai
test_summarizer.py::TestLLMProviders::test_ask_openai
test_summarizer.py::TestNewsSummarizer::test_initialization
test_summarizer.py::TestNewsSummarizer::test_initialization
test_summarizer.py::TestNewsSummarizer::test_summarize_article
test_summarizer.py::TestNewsSummarizer::test_summarize_article
  C:\Users\pluen\anaconda3\Lib\site-packages\cohere\client.py:114: DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated and slated for removal in Python 3.16; use inspect.iscoroutinefunction() instead
    if asyncio.iscoroutinefunction(func):

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=================================================================== 8 passed, 9 warnings in 3.38s ===================================================================

Error running python main.pyton:

PS C:\Users\pluen\OneDrive\Desktop\Ironhack\Week 2\Day4\lab-api-integration\news-summarizer> PS C:\Users\pluen\OneDrive\Desktop\Ironhack\Week 2\Day4\lab-api-integration\news-summarizer> python main.py
>> ✓ Configuration validated for development environment
>> Traceback (most recent call last):
>>   File "C:\Users\pluen\OneDrive\Desktop\Ironhack\Week 2\Day4\lab-api-integration\news-summarizer\main.py", line 3, in <module>
>>     from summarizer import NewsSummarizer, AsyncNewsSummarizer
>> ImportError: cannot import name 'AsyncNewsSummarizer' from 'summarizer' (C:\Users\pluen\OneDrive\Desktop\Ironhack\Week 2\Day4\lab-api-integration\news-summarizer\summarizer.py). Did you mean: 'NewsSummarizer'

The error ocurred because main.py tried to import AsyncNewsSummarizer, but that class doesn’t exist in summarizer.py. I updated main.py (C:\\Users\\pluen\\OneDrive\\Desktop\\Ironhack\\Week 2\\Day4\\lab-api-integration\\news-summarizer\\main.py) to use the synchronous NewsSummarizer that the project has. Then it was fixed. Final output below.

## Final Output (main app processing 3 articles)
PS C:\Users\pluen\OneDrive\Desktop\Ironhack\Week 2\Day4\lab-api-integration\news-summarizer> python main.py     
✓ Configuration validated for development environment
================================================================================
NEWS SUMMARIZER - Multi-Provider Edition
================================================================================

Enter news category (technology/business/health/general): business
How many articles to process? (1-10): 3

Fetching 3 articles from category: business
✓ Fetched 3 articles from News API

Processing 3 articles...

Processing: Fed rate decision live updates: Interest rates and 2027 outl...
  → Summarizing with OpenAI...
  ✓ Summary generated
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

Processing: CNBC to launch new digital subscriptions and AI-powered inve...
✗ Failed to process article: 'NoneType' object is not subscriptable

Processing: Apollo puts John Zito in pole position to succeed Marc Rowan...
  → Summarizing with OpenAI...
  ✓ Summary generated
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

================================================================================
NEWS SUMMARY REPORT
================================================================================

1. Fed rate decision live updates: Interest rates and 2027 outlook in focus - CNBC
   Source: CNBC | Published: 2026-12-09T14:17:31Z
   URL: https://www.cnbc.com/2026/12/09/fed-rate-decision-december-2026-live-updates.html

   SUMMARY:
   The Federal Reserve's December interest rate decision is under scrutiny, with updates focusing on economic projections and their implications for markets and consumers. An unexpected development arose when an aide to Trump, Natalie Harp, reportedly emailed the Fed's Board of Governors earlier in the week, prompting speculation about potential influences on monetary policy. The live coverage aims to provide insights into how these factors may affect interest rates leading into 2027.

   SENTIMENT:
   Overall sentiment: **Neutral**  
Confidence: **95%**  
Key emotional tone: **Informative**  

The text presents factual information without expressing positive or negative opinions, focusing on reporting developments and their potential implications. The tone is objective and analytical, aiming to inform rather than evoke emotion.

   ----------------------------------------------------------------------------

2. Apollo puts John Zito in pole position to succeed Marc Rowan as CEO - Financial Times
   Source: Financial Times | Published: 2026-12-09T12:37:37Z
   URL: https://www.ft.com/content/eb78c7a1-2c1e-4ca9-9e59-a1c64db8d0a5?syn-25a6b1a6\\u003d1

   SUMMARY:
   Apollo has appointed John Zito as the frontrunner to succeed Marc Rowan as CEO amid a restructuring of its executive pay framework, which will now emphasize all-or-nothing performance milestones. This decision reflects a significant shift in the company's leadership and compensation strategy.

   SENTIMENT:
   Overall sentiment: Neutral (65% confidence). The text reports a factual change in leadership and compensation strategy without expressing approval or disapproval. Key emotional tone: Informative, as it focuses on conveying details of the restructuring and appointment rather than eliciting an emotional response.

   ----------------------------------------------------------------------------

================================================================================
COST SUMMARY
================================================================================
Total requests: 4
Total cost: $0.0024
Total tokens: 758
  Input: 463
  Output: 295
Average cost per request: $0.000604
================================================================================

✓ Processing complete!

## Summary and learnings:

I faced Python environment and integration issues, including a missing async summarizer and Anthropic references; I selected the project’s virtual environment and aligned the code and tests with the OpenAI and Cohere providers. I learned how the app connects to external APIs and combines their responses. To improve it, I’d detect paywalled articles, skip them, and fetch accessible replacement articles.
