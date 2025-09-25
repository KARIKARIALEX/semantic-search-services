# Muna RAG Services

A comprehensive FastAPI-based Retrieval-Augmented Generation (RAG) system that integrates with MongoDB and OpenAI for building intelligent document processing and question-answering applications.

## Features

- **Document Processing**: Upload and parse PDF, DOCX, PPTX, and text files
- **Vector Storage**: Store document embeddings in MongoDB for efficient similarity search
- **Multiple Similarity Metrics**: Cosine similarity, Euclidean distance, and dot product
- **RAG Implementation**: Retrieve relevant documents and generate responses using OpenAI
- **Index Management**: Create and manage multiple document indexes
- **Real-time Chat**: Interactive question-answering with source attribution
- **File Format Support**: PDF, DOCX, PPTX, TXT, and Markdown files

## Quick Start

### Prerequisites

- Python 3.13+
- MongoDB (local or cloud)
- OpenAI API key

### Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd muna-services
   ```

2. **Install dependencies**:
   ```bash
   uv sync
   ```

3. **Set up environment variables**:
   Create a `.env` file in the project root:
   ```env
   # MongoDB Configuration
   MONGODB_URL=mongodb://localhost:27017
   MONGODB_DATABASE=semantic_layer

   # OpenAI Configuration
   OPENAI_API_KEY=your_openai_api_key_here
   OPENAI_MODEL=gpt-4
   OPENAI_EMBEDDING_MODEL=text-embedding-ada-002

   # Application Configuration
   APP_NAME=Muna RAG Services
   APP_VERSION=0.1.0
   DEBUG=True
   HOST=127.0.0.1
   PORT=8000

   # File Upload Configuration
   MAX_FILE_SIZE=10485760  # 10MB
   ALLOWED_FILE_TYPES=pdf,docx,pptx,txt,md

   # Vector Configuration
   VECTOR_DIMENSION=1536
   CHUNK_SIZE=1000
   CHUNK_OVERLAP=200
   ```

4. **Start MongoDB** (if running locally):
   ```bash
   mongod
   ```

5. **Run the application**:
   ```bash
   python main.py
   ```

The API will be available at `http://127.0.0.1:8000`

## API Documentation

Once the server is running, you can access:
- **Interactive API docs**: `http://127.0.0.1:8000/docs`
- **ReDoc documentation**: `http://127.0.0.1:8000/redoc`

## API Endpoints

### Health Check
- `GET /health` - Check system health and service status

### Index Management
- `POST /indexes` - Create a new index
- `GET /indexes` - List all indexes
- `GET /indexes/{index_name}` - Get index information
- `DELETE /indexes/{index_name}` - Delete an index

### File Upload & Processing
- `POST /upload/{index_name}` - Upload and process a file
- `POST /vectorize/{index_name}` - Vectorize documents in an index

### Similarity Search
- `POST /similarity` - Search for similar documents
- `POST /compare` - Compare similarity between two texts

### RAG & Chat
- `POST /chat` - Generate responses using RAG
- `POST /answer` - Answer questions with source information
- `POST /summarize/{index_name}` - Generate document summaries
- `POST /questions/{index_name}` - Generate sample questions

### Statistics
- `GET /stats/{index_name}` - Get index statistics

## Usage Examples

### 1. Create an Index
```bash
curl -X POST "http://127.0.0.1:8000/indexes" \
     -H "Content-Type: application/json" \
     -d '{
       "index_name": "research_papers",
       "description": "Collection of research papers"
     }'
```

### 2. Upload a Document
```bash
curl -X POST "http://127.0.0.1:8000/upload/research_papers" \
     -F "file=@document.pdf"
```

### 3. Search for Similar Documents
```bash
curl -X POST "http://127.0.0.1:8000/similarity" \
     -H "Content-Type: application/json" \
     -d '{
       "query": "machine learning algorithms",
       "index_name": "research_papers",
       "similarity_metric": "cosine",
       "top_k": 5
     }'
```

### 4. Chat with Documents
```bash
curl -X POST "http://127.0.0.1:8000/chat" \
     -H "Content-Type: application/json" \
     -d '{
       "query": "What are the main findings in the research papers?",
       "index_name": "research_papers",
       "max_tokens": 500,
       "temperature": 0.7
     }'
```

### 5. Generate Summary
```bash
curl -X POST "http://127.0.0.1:8000/summarize/research_papers" \
     -H "Content-Type: application/json" \
     -d '{
       "query": "artificial intelligence trends"
     }'
```

## Architecture

The system is built with a modular architecture:

- **`config.py`**: Configuration management
- **`models.py`**: Pydantic models for request/response validation
- **`database.py`**: MongoDB operations and database management
- **`file_parser.py`**: File parsing utilities for various formats
- **`embeddings.py`**: OpenAI embedding generation and vector operations
- **`similarity.py`**: Similarity search and comparison algorithms
- **`rag.py`**: Retrieval-Augmented Generation implementation
- **`main.py`**: FastAPI application with all endpoints

## Configuration Options

### File Processing
- `MAX_FILE_SIZE`: Maximum file size in bytes (default: 10MB)
- `ALLOWED_FILE_TYPES`: Supported file extensions
- `CHUNK_SIZE`: Text chunk size for processing (default: 1000 tokens)
- `CHUNK_OVERLAP`: Overlap between chunks (default: 200 tokens)

### Vector Configuration
- `VECTOR_DIMENSION`: Embedding dimension (default: 1536 for OpenAI ada-002)
- `OPENAI_EMBEDDING_MODEL`: OpenAI embedding model to use

### Similarity Metrics
- **Cosine Similarity**: Measures the cosine of the angle between vectors
- **Euclidean Distance**: Measures straight-line distance between vectors
- **Dot Product**: Measures the product of vector magnitudes

## Error Handling

The system includes comprehensive error handling:
- File validation (size, type, content)
- Database connection errors
- OpenAI API errors
- Invalid index operations
- Malformed requests

## Performance Considerations

- **Batch Processing**: Embeddings are processed in batches for efficiency
- **Async Operations**: All I/O operations are asynchronous
- **Connection Pooling**: MongoDB connections are pooled
- **Caching**: Collections are cached for faster access

## Security

- File type validation
- File size limits
- Input sanitization
- Error message sanitization

## Development

### Running in Development Mode
```bash
python main.py
```

### Running with Uvicorn
```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

### Testing
```bash
# Run health check
curl http://127.0.0.1:8000/health

# Test file upload
curl -X POST "http://127.0.0.1:8000/upload/test_index" -F "file=@test.txt"
```

## Troubleshooting

### Common Issues

1. **MongoDB Connection Error**
   - Ensure MongoDB is running
   - Check connection string in `.env`

2. **OpenAI API Error**
   - Verify API key is valid
   - Check API quota and billing

3. **File Upload Issues**
   - Check file size limits
   - Verify file format is supported

4. **Memory Issues**
   - Reduce `CHUNK_SIZE` for large documents
   - Process files in smaller batches

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For issues and questions:
- Create an issue in the repository
- Check the API documentation at `/docs`
- Review the logs for error details

