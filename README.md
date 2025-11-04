# 🤖 CNC System Assistant

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg?logo=python)
![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-blue?logo=postgresql)
![AGNO](https://img.shields.io/badge/Framework-AGNO-orange)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

---

### 🧩 Overview

**CNC System Assistant** is an intelligent multi-agent system designed to assist CNC operators and quality engineers.  
The project combines **AI agents**, **knowledge bases**, and **context-driven routing** to handle queries related to:
- CNC machine operation  
- Six Sigma quality principles  
- General manufacturing actions and tasks  

The system follows an **MCP (Multi-Agent Control Protocol)** architecture, where a **central controller** routes user queries to the right agent based on context and intent.

---
### 🚀 Features

✅ Multi-Agent Architecture (MCP + Sub-Agents)  
✅ Context-Based Query Routing  
✅ Embedding Storage via **PGVector**  
✅ Integration with **AGNO** (Agent-Oriented Framework)  
✅ Scalable knowledge bases for Manufacturing & Quality  
✅ Modular, extensible backend for industrial intelligence  

---

### 🧰 Tech Stack

| Category | Technology |
|-----------|-------------|
| Language | Python |
| Framework | AGNO |
| Database | PostgreSQL + PGVector |
| Knowledge Management | Custom vector retrieval |
| AI/ML | Semantic Search, Context Routing |
| Version Control | Git + GitHub |

---

### 🧠 Knowledge Bases

1. **Six Sigma** – Concepts, tools, and process optimization principles  
2. **Quality** – Quality control standards and best practices  
3. **CNC Operation Manual** – CNC setup, operation, and troubleshooting guides  

These bases empower agents with domain-specific intelligence, improving accuracy in query responses.

---

### ⚡ Installation

1. **Clone the repository:**  
   ```bash
   git clone https://github.com/Anupamatilak21/CNC-system-Assistant.git
   cd CNC-system-Assistant
   
2. **Install Dependencies**
    pip install -r requirements.txt

3. **Configure Environment Variables**
    Create a .env file in the project root with:
   
        DATABASE_URL=postgresql://user:password@localhost:5432/cnc_system
        PGVECTOR_ENABLED=true

**Run the Application (in three different terminals, in the same order):**
     
      # Terminal 1
      python orchestrator/server.py
      
      # Terminal 2
      python orchestrator/playground.py
      
      # Terminal 3
      cd orchestrator
      cd agent-ui
      npm run dev

---

### 💡 Usage

Once running, the **MCP Controller** receives user input, analyzes intent, and routes it to the appropriate sub-agent:

- **General QA Agent** → for conceptual or general manufacturing questions  
- **Action Agent** → for procedural or corrective actions  
- **Task Agent** → for specific CNC-related operations  

Each agent retrieves relevant context from PGVector embeddings and provides a precise response.

---

### 🔮 Future Scope

- 🧾 Add GUI interface for operators  
- 🗂️ Expand knowledge bases with real-time CNC data  
- 🌐 Integrate with IIoT dashboards  
- 🧩 Fine-tune agents with reinforcement learning
  
---
