# Multi-Agent Research System 🤖🔍

A simple, linear, and easy-to-understand Multi-Agent Research Assistant. This system automatically conducts deep research on any given topic, evaluates the draft report against a target quality score, searches for missing information if necessary, and refines the report iteratively.

Built using **Python**, **LangChain**, **Groq (Llama-3.3-70b)**, **Tavily API** for search, and **BeautifulSoup** for web scraping.

---

## 🛠️ Architecture & Flow

The system runs a sequential, beginner-friendly pipeline:

```mermaid
graph TD
    A([User Input: Topic, Target Score]) --> B[Generate Search Queries via LLM]
    B --> C[Search Web using Tavily]
    C --> D[Scrape Pages using BeautifulSoup]
    D --> E[Generate Initial Draft using Writer Chain]
    E --> F[Evaluate Quality & Score using Critic Chain]
    F --> G{Score >= Target Score?}
    G -- Yes --> H[Save Final Report to reports/]
    G -- No --> I[Generate Follow-up Search & Scrape]
    I --> J[Revise Report using Revision Chain]
    J --> F
```

1. **Input**: User inputs a topic, target score, and maximum iterations.
2. **Querying**: The system generates relevant search queries.
3. **Searching**: Queries are executed using the `Tavily` API.
4. **Scraping**: Top source web pages are scraped for full-text content.
5. **Drafting**: A comprehensive draft report is generated using LangChain's expression language (LCEL).
6. **Critique & Revise Loop**:
   - The **Critic Chain** evaluates the draft and gives a score (e.g., `7/10`).
   - If the score matches or exceeds the target, execution terminates.
   - Otherwise, the system identifies missing details, performs targeted follow-up searches, and uses the **Revision Chain** to refine the report.
7. **Save**: The final report is saved inside the `reports/` folder.

---

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- A Groq API Key (for LLM reasoning)
- A Tavily API Key (for web search)

### Setup

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/RameshwarKatoch/Multi-Agent-Research-Agent.git
   cd Multi-Agent-Research-Agent
   ```

2. **Create a Virtual Environment**:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows, use `.venv\Scripts\activate`
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Variables**:
   Create a `.env` file in the project root:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   TAVILY_API_KEY=your_tavily_api_key_here
   ```

---

## 💻 Usage

To run the agent and start researching, run:
```bash
python main.py
```

### Example Walkthrough

```text
Enter research topic: Impact of quantum computing on cryptography by 2026
Enter target score (1-10) [default 8]: 8
Enter maximum iterations [default 3]: 3

=== Iteration 1 ===
Current Score: 7/10
Critique: Lacked technical depth regarding post-quantum algorithms...
Action: Performing follow-up search for missing details...

=== Iteration 2 ===
Current Score: 8/10
Target score reached! Saving final report...
```

The final report will be saved inside the `reports/` directory as a Markdown file.

---

## 📂 Project Structure

- `main.py`: The orchestrator that coordinates the research, critique, and revision loop.
- `agents.py`: LLM chains (`writer_chain`, `critic_chain`, `revision_chain`) implemented simply with LCEL.
- `tools.py`: Search and scraping utilities using BeautifulSoup and Tavily.
- `requirements.txt`: Python package dependencies.
- `PROJECT_EXPLANATION.txt`: Detailed explanation of the project structure and concepts for presentation/viva.
