# 🤖 My AI Assistant

An AI-powered chatbot application built using Python, Streamlit, and Google Gemini. It helps users interact with AI, search for real-time information, summarize PDF documents, and manage chat history through a user-friendly interface.

## 🚀 Project Overview

My AI Assistant is a web-based AI chatbot designed to provide smart and interactive conversations. Users can ask questions, get AI-generated responses, search for current information, and upload PDF files to generate summaries.

The application also includes secure user authentication and an admin panel for user management.

## ✨ Features

- **AI Chatbot:** Ask questions and receive AI-powered responses using Google Gemini.
- **Web Search:** Search for the latest information from the web.
- **PDF Summarization:** Upload PDF documents and generate summaries.
- **Chat History:** Save and access previous conversations.
- **User Authentication:** Secure login and signup functionality.
- **Admin Panel:** Manage users and monitor application data.
- **Responsive UI:** Clean and user-friendly interface.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Streamlit | Web application interface |
| Google Gemini API | AI-powered responses |
| PostgreSQL | Database management |
| Psycopg | PostgreSQL connectivity |
| DDGS | Web search |
| PyPDF | PDF text extraction |
| Git & GitHub | Version control |

## ⚙️ Installation Steps

### 1. Clone the Repository

```bash
git clone https://github.com/PJDesale/My-AI-Assistant.git
```

### 2. Open Project Folder

```bash
cd My-AI-Assistant
```

### 3. Create Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate Virtual Environment

Windows:

```bash
.venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure Secrets

Create `.streamlit/secrets.toml` and configure your PostgreSQL and Gemini credentials:

```toml
[postgresql]
host = "YOUR_HOST"
port = YOUR_PORT
dbname = "defaultdb"
user = "avnadmin"
password = "YOUR_PASSWORD"
sslmode = "require"

[gemini]
api_key = "YOUR_GEMINI_API_KEY"
```

**Note:** Never share or commit your API keys and database passwords to GitHub.

### 7. Run the Application

```bash
streamlit run app.py
```

## 📸 Screenshots

Screenshots of the application will be added here.

- Login & Signup Page
- AI Chatbot Interface
- Web Search Results
- PDF Summarization
- Admin Dashboard

## 🌐 Live Demo

**Live Application:** (https://my-ai-assistant-a7ocpdbs5bctchynxpwful.streamlit.app/)]

## 👩‍💻 Developer

**Purva Desale**

GitHub: [PJDesale](https://github.com/PJDesale)

---

⭐ If you find this project interesting, feel free to explore the repository!
