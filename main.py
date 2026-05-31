import os
import re
import sys
from dotenv import load_dotenv

# Import tools directly
from tools import web_search, scrape_website

# Import chains directly from agents.py
try:
    from agents import (
        writer_chain,
        critic_chain,
        revision_chain,
        llm
    )
except ImportError as e:
    print(f"Error importing agents: {e}")
    sys.exit(1)

# Ensure the environment is loaded
load_dotenv()

# Verify that the necessary API keys are set
if not os.getenv("GROQ_API_KEY"):
    print("Error: GROQ_API_KEY is not set in your .env file.")
    sys.exit(1)

def extract_urls(text: str) -> list[str]:
    """Simple helper to extract and clean URLs from a block of text."""
    raw_urls = re.findall(r'https?://\S+', text)
    cleaned_urls = []
    for url in raw_urls:
        # Strip trailing punctuation commonly appended in text
        url = url.strip(".,;:?!'\")[]{}*` \t")
        if url.startswith("http://") or url.startswith("https://"):
            cleaned_urls.append(url)
    
    # Deduplicate while keeping order
    seen = set()
    deduped = []
    for url in cleaned_urls:
        if url not in seen:
            seen.add(url)
            deduped.append(url)
    return deduped

def sanitize_filename(topic: str) -> str:
    """Sanitize the topic string to make a safe markdown filename."""
    name = topic.lower().strip()
    name = re.sub(r'\s+', '_', name)
    name = re.sub(r'[^\w\-]', '', name)
    return name[:50]

def parse_score(critic_output: str) -> int:
    """Extract score from critic feedback text (e.g. Score: 8/10)."""
    match = re.search(r"Score:\s*(\d+)/10", critic_output, re.IGNORECASE)
    if match:
        return int(match.group(1))
    match = re.search(r"Score:\s*(\d+)", critic_output, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return 5  # default/neutral score

def main():
    print("====================================================")
    print("   Welcome to the Multi-Agent Research System!      ")
    print("====================================================")

    # Get inputs from user
    topic = input("Enter the research topic: ")
    if not topic.strip():
        print("Topic cannot be empty.")
        return

    target_score_str = input("Enter target score (1-10) [default: 8]: ")
    target_score = int(target_score_str) if target_score_str.strip() else 8

    max_iterations_str = input("Enter maximum revision iterations [default: 3]: ")
    max_iterations = int(max_iterations_str) if max_iterations_str.strip() else 3

    # Step 1: Generate Google search queries using LLM
    print(f"\n[Step 1] Generating search queries for: '{topic}'...")
    search_prompt = (
        f"Given the research topic: '{topic}', generate 3 different search queries "
        f"to find the most relevant information. "
        f"Format output as a plain list, one query per line, without numbers or bullet points."
    )
    try:
        queries_response = llm.invoke(search_prompt).content.strip()
        queries = [q.strip() for q in queries_response.split("\n") if q.strip()]
        if not queries:
            queries = [topic]
    except Exception as e:
        print(f"Error generating search queries: {e}. Using the topic directly.")
        queries = [topic]

    print("Generated queries:")
    for idx, q in enumerate(queries[:3], 1):
        print(f"  {idx}. {q}")

    # Step 2: Run web search queries using the Tavily search tool
    print("\n[Step 2] Searching the web...")
    search_results = []
    for q in queries[:3]:
        print(f" -> Searching for: '{q}'...")
        try:
            res = web_search.invoke({"query": q})
            search_results.append(res)
        except Exception as e:
            print(f"    Failed search: {e}")

    combined_search = "\n---\n".join(search_results)

    # Step 3: Extract and Scrape web pages
    print("\n[Step 3] Extracting URLs and scraping top pages...")
    urls = extract_urls(combined_search)
    scraped_notes = []

    if urls:
        print(f"Found {len(urls)} URLs. Scraping top 2 sources to gather deeper text...")
        for url in urls[:2]:
            print(f" -> Scraping: {url}")
            try:
                content = scrape_website.invoke({"url": url})
                # Add to scraped notes
                scraped_notes.append(f"Source URL: {url}\nContent Snippet:\n{content}\n")
            except Exception as e:
                print(f"    Failed to scrape {url}: {e}")
    else:
        print("No URLs extracted. Bypassing scraping phase.")

    # Combine all gathered research details
    all_research = combined_search + "\n\n" + "\n---\n".join(scraped_notes)

    # Step 4: Write initial draft
    print("\n[Step 4] Drafting initial research report...")
    try:
        report = writer_chain.invoke({"topic": topic, "research": all_research})
        print("Initial draft report created successfully.")
    except Exception as e:
        print(f"Error drafting report: {e}")
        sys.exit(1)

    # Step 5: Critique and Revision Loop
    history = []
    
    for iteration in range(1, max_iterations + 1):
        print(f"\n--- Loop Iteration {iteration} / {max_iterations} ---")
        
        # Critique Phase
        print("Sending draft to critic...")
        try:
            feedback = critic_chain.invoke({"report": report})
            score = parse_score(feedback)
        except Exception as e:
            print(f"Critic evaluation failed: {e}")
            feedback = "Score: 5/10\n\nCould not evaluate. Proceeding."
            score = 5

        print(f"\n[Critic Feedback - Score: {score}/10]")
        print(feedback)
        print("---------------------------------------------")

        history.append({
            "iteration": iteration,
            "score": score,
            "feedback": feedback,
            "report_draft": report
        })

        # Check termination condition
        if score >= target_score:
            print(f"\nTarget score of {target_score}/10 reached! Completing task.")
            break
        if iteration == max_iterations:
            print("\nMax iterations reached. Completing task.")
            break

        # Check if we should search for additional info to resolve critiques
        print("Determining if additional web searches are needed...")
        decision_prompt = (
            f"Review the critic's feedback. Do we need to query Google to find more details to fix the critique?\n"
            f"Topic: {topic}\n"
            f"Feedback:\n{feedback}\n\n"
            f"If search is needed, respond with only the optimal google search query text.\n"
            f"If not, respond with 'NO_SEARCH'.\n"
            f"Output only the search query or 'NO_SEARCH'."
        )
        try:
            decision = llm.invoke(decision_prompt).content.strip().strip("'\"")
        except Exception:
            decision = "NO_SEARCH"

        additional_research = ""
        if decision != "NO_SEARCH" and decision:
            print(f" -> Performing follow-up search for: '{decision}'")
            try:
                new_search = web_search.invoke({"query": decision})
                new_urls = extract_urls(new_search)
                if new_urls:
                    print(f" -> Scraping new source: {new_urls[0]}")
                    new_scrape = scrape_website.invoke({"url": new_urls[0]})
                    additional_research = new_search + "\n" + new_scrape
                else:
                    additional_research = new_search
            except Exception as e:
                print(f"    Follow-up search failed: {e}")

        # Revision Phase
        print("Revising report with feedback...")
        try:
            report = revision_chain.invoke({
                "topic": topic,
                "report": report,
                "feedback": feedback,
                "additional_research": additional_research
            })
            print("Revision complete.")
        except Exception as e:
            print(f"Revision failed: {e}. Keeping previous draft.")

    # Step 6: Compile and save final report
    print("\n[Step 6] Compiling final report and revision history...")
    os.makedirs("reports", exist_ok=True)
    slug = sanitize_filename(topic)
    report_filename = f"reports/{slug}.md"

    # Append revision history as an appendix
    appendix = "\n\n---\n## Appendix: Research and Critique History\n"
    for hist in history:
        appendix += f"\n### Iteration {hist['iteration']} (Score: {hist['score']}/10)\n"
        appendix += f"#### Critic Feedback:\n```\n{hist['feedback']}\n```\n"

    final_content = report + appendix

    try:
        with open(report_filename, "w", encoding="utf-8") as f:
            f.write(final_content)
        
        print("\n==============================================")
        print(f"Success! Report saved to: {os.path.abspath(report_filename)}")
        print(f"Total Iterations: {len(history)}")
        print(f"Final Score: {history[-1]['score']}/10")
        print("==============================================")
    except Exception as e:
        print(f"Error saving report file: {e}")

if __name__ == "__main__":
    main()
