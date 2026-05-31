from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
import os

load_dotenv()

# We connect to Groq using the OpenAI-compatible ChatOpenAI class
llm = ChatOpenAI(
    model="llama-3.3-70b-versatile",
    temperature=0,
    base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("GROQ_API_KEY")
)

# Writer Chain: Takes a topic and research findings, and drafts a report
writer_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an expert research writer. Write clear, structured and insightful reports."),
    ("human", """Write a detailed research report on the topic below.

Topic: {topic}

Research Gathered:
{research}

Structure the report as:
- Introduction
- Key Findings (minimum 3 well-explained points)
- Conclusion
- Sources (list all URLs found in the research)

Be detailed, factual and professional."""),
])
writer_chain = writer_prompt | llm | StrOutputParser()

# Critic Chain: Reviews the report and outputs a score, strengths, and areas to improve
critic_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a sharp and constructive research critic. Be honest and specific."),
    ("human", """Review the research report below and evaluate it strictly.

Report:
{report}

Respond in this exact format:

Score: X/10

Strengths:
- ...
- ...

Areas to Improve:
- ...
- ...

One line verdict:
..."""),
])
critic_chain = critic_prompt | llm | StrOutputParser()

# Revision Chain: Edits the report to address the critic's recommendations
revision_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an expert research editor. Your job is to revise and improve a research report based on feedback from a critic, incorporating any new research gathered."),
    ("human", """We need to improve the research report about: {topic}

Original Report:
{report}

Critic Feedback:
{feedback}

Additional Research (if any):
{additional_research}

Please revise the report to address all of the Critic's suggestions under 'Areas to Improve'.
Ensure you maintain the required structure:
- Introduction
- Key Findings (minimum 3 well-explained points)
- Conclusion
- Sources (list all URLs found in the research, including new ones)

Be detailed, professional, and ensure all improvements are fully implemented."""),
])
revision_chain = revision_prompt | llm | StrOutputParser()