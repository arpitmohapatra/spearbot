# LLM Chat Agent

A comprehensive LLM chat agent application with three distinct interaction modes: Ask (direct chat), RAG (document-based Q&A), and Agent (autonomous task execution).

## Features

- **Ask Mode**: Direct chat with any OpenAI-compatible LLM
- **RAG Mode**: Document upload and question answering with vector search
- **Agent Mode**: Autonomous task execution with MCP (Model Context Protocol) integration
- **Professional UI**: Built with React, shadcn/ui, Tailwind CSS, and Lucide icons
- **FastAPI Backend**: Python backend with ChromaDB vector storage

## Project Structure

```
llm-chat-agent/
├── frontend/          # React frontend application
├── backend/           # FastAPI backend application
├── package.json       # Root package.json for monorepo
└── README.md
```

## Development Setup

### Prerequisites

- Node.js 18+ and npm
- Python 3.11+
- Git

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd llm-chat-agent
```

2. Install all dependencies:
```bash
npm run install:all
```

3. Set up environment variables:
```bash
cp backend/.env.example backend/.env
# Edit backend/.env with your configuration
```

### Development

Start both frontend and backend in development mode:
```bash
npm run dev
```

Or start them individually:
```bash
# Frontend (runs on http://localhost:3000)
npm run dev:frontend

# Backend (runs on http://localhost:8000)
npm run dev:backend
```

### Testing

Run all tests:
```bash
npm run test
```

Or run tests individually:
```bash
# Frontend tests
npm run test:frontend

# Backend tests
npm run test:backend
```

### Building

Build the frontend for production:
```bash
npm run build
```

## Configuration

### LLM Configuration

Configure your LLM settings in `backend/.env`:
- `DEFAULT_LLM_PROVIDER`: LLM provider (default: azure_openai)
- `DEFAULT_LLM_ENDPOINT`: API endpoint URL
- `DEFAULT_LLM_API_KEY`: API key for authentication
- `DEFAULT_LLM_MODEL`: Model name to use

### Database Configuration

The application uses SQLite by default. Configure in `backend/.env`:
- `DATABASE_URL`: Database connection string

### Vector Store Configuration

ChromaDB configuration in `backend/.env`:
- `CHROMA_PERSIST_DIRECTORY`: Directory for ChromaDB storage
- `CHROMA_HOST`: ChromaDB host
- `CHROMA_PORT`: ChromaDB port

## API Documentation

Once the backend is running, visit:
- API Documentation: http://localhost:8000/docs
- Alternative Documentation: http://localhost:8000/redoc

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass
6. Submit a pull request

## License

This project is licensed under the MIT License.