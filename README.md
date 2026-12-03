# UncleTien

![AI systems in Python. A speech waveform, a retrieval network, and an application window illustrate the three areas I work on.](assets/profile-cover.svg)

I build AI tools for Vietnamese speech and documents. I’m interested in what happens after a model returns an answer: how to check it, connect it to a workflow, and make the result easy to review.

[Selected projects](#selected-projects) · [What I work on](#what-i-work-on) · [All repositories](https://github.com/UncleTien?tab=repositories)

## Selected projects

### [RAG-Legal](https://github.com/UncleTien/RAG-Legal)

![RAG-Legal pipeline: Vietnamese documents become indexed passages. A question retrieves context for a local model.](assets/rag-legal.svg)

A local retrieval prototype for Vietnamese legal documents. It ingests PDF, DOCX, and TXT files, indexes their passages, and uses retrieved context to answer questions through Ollama. **Python · RAG · Ollama**

### [AI Travel Assistant](https://github.com/UncleTien/AI-Agent-Travel-Assistant)

![AI Travel Assistant pipeline: A trip brief goes from a React interface to FastAPI, then returns as an itinerary.](assets/travel-assistant.svg)

A trip-planning prototype that turns a short natural-language brief into an itinerary. The React interface talks to a FastAPI backend that supports OpenAI and local Ollama models. **React · FastAPI · Docker Compose**

### [Handover Defect Hub](https://github.com/UncleTien/handover-defect-hub-demo)

![Handover Defect Hub pipeline: A PDF is parsed, its extracted records are reviewed, and approved records are exported to Excel.](assets/handover-hub.svg)

A Streamlit demo for extracting defect records from handover PDFs. It reads digital text or uses OCR, queues the extracted records for review, and exports approved records to Excel. **Streamlit · OCR · PostgreSQL**

## What I work on

- **Vietnamese speech.** I’m exploring how speech models handle Vietnamese with English terms mixed into the same sentence.
- **Document retrieval.** I experiment with turning long documents into passages a model can retrieve and use.
- **Review workflows.** I build interfaces where people can inspect model output before they use it downstream.
