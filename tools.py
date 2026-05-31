# pyrefly: ignore [missing-import]
from langchain.tools import tool
import requests
from bs4 import BeautifulSoup
# pyrefly: ignore [missing-import]
from tavily import TavilyClient
import os
from dotenv import load_dotenv
# pyrefly: ignore [import-error]
from rich import print
load_dotenv()

tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
@tool
def web_search(query : str)-> str:
    """Seach the web for the recent and reliable information on a topic.Returns Title , URLs and Snippites.Returns Empty list if nothing found."""
    results=tavily.search(query=query,max_results=5)
    out = []
    for r in results['results']:
        out.append(
            f"Title:{r['title']}\nURL:{r['url']}\nSnippet:{r['content'][:200]}\n"
        )
    return "\n---\n".join(out)

@tool
def scrape_website(url: str) -> str:
    """Scrape the text content of a given URL using BeautifulSoup. Useful for reading articles or full web pages."""
    try:
        # Add headers to mimic a browser, preventing some 403 blocks
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=8)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remove script and style elements
        for script_or_style in soup(["script", "style", "noscript", "header", "footer", "nav"]):
            script_or_style.extract()
            
        # Extract text, separate with spaces, and strip leading/trailing whitespace
        text = soup.get_text(separator=' ', strip=True)
        
        # Return truncated text to avoid huge context window usage
        # 15000 characters is roughly 3000-4000 tokens
        return text[:3000]
    except Exception as e:
        return f"Failed to scrape {url}: {str(e)}"

if __name__ == "__main__":
    print(web_search.invoke({"query":"What is AI"}))
    
