# Muna RAG Services

A comprehensive FastAPI-based Retrieval-Augmented Generation (RAG) system that integrates with MongoDB and OpenAI for building intelligent document processing and question-answering applications.

## Features

- **Document Processing**: Upload and parse PDF, DOCX, PPTX, Excel (XLSX/XLS), CSV, text files, and images
- **Image Processing**: OCR text extraction from images (JPG, PNG, GIF, BMP, TIFF, WebP)
- **Vector Storage**: Store document and image embeddings in MongoDB for efficient similarity search
- **Multiple Similarity Metrics**: Cosine similarity, Euclidean distance, and dot product
- **RAG Implementation**: Retrieve relevant documents and generate responses using OpenAI
- **Index Management**: Create and manage multiple document indexes
- **Real-time Chat**: Interactive question-answering with source attribution and image display
- **File Format Support**: PDF, DOCX, PPTX, Excel (XLSX/XLS), CSV, TXT, Markdown, and image files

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
   ALLOWED_FILE_TYPES=pdf,docx,pptx,xlsx,xls,csv,txt,md,jpg,jpeg,png,gif,bmp,tiff,webp
   
   # Image Processing Configuration
   MAX_IMAGE_SIZE=20971520  # 20MB for images
   IMAGE_STORAGE_PATH=uploaded_images
   ENABLE_OCR=true

   # Vector Configuration
   VECTOR_DIMENSION=1536
   CHUNK_SIZE=1000
   CHUNK_OVERLAP=200
   
   # Authentication Configuration
   BACKEND_URL=https://services-backend-635062712814.europe-west1.run.app
   ```

4. **Install Tesseract OCR** (for image text extraction):
   - **Ubuntu/Debian**: `sudo apt-get install tesseract-ocr`
   - **macOS**: `brew install tesseract`
   - **Windows**: Download from [GitHub](https://github.com/UB-Mannheim/tesseract/wiki)

5. **Start MongoDB** (if running locally):
   ```bash
   mongod
   ```

6. **Run the application**:
   ```bash
   python main.py
   ```

The API will be available at `http://127.0.0.1:8000`

## Image Processing Features

The system now supports image upload and processing with the following capabilities:

### Supported Image Formats
- **JPG/JPEG**: Standard photo format
- **PNG**: Lossless image format with transparency
- **GIF**: Animated and static images
- **BMP**: Bitmap images
- **TIFF**: High-quality images
- **WebP**: Modern web image format

### Image Processing Features
- **OCR Text Extraction**: Automatically extracts text from images using Tesseract OCR
- **Image Metadata**: Extracts EXIF data, dimensions, and file information
- **Image Storage**: Secure storage with user-based access control
- **Image Serving**: Direct access to uploaded images via API endpoints
- **Vector Search**: Images are vectorized and searchable through the same interface as documents

### Image Upload Example
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/documents/upload/my_index" \
     -H "Authorization: Bearer YOUR_TOKEN" \
     -F "file=@/path/to/your/image.jpg"
```

### Image Access
Uploaded images are accessible via:
```
GET /api/v1/images/{user_id}/{index_name}/{filename}
```

## API Documentation

Once the server is running, you can access:
- **Interactive API docs**: `http://127.0.0.1:8000/docs`
- **ReDoc documentation**: `http://127.0.0.1:8000/redoc`

## Authentication

This API uses OAuth2 Bearer token authentication. All endpoints (except health check and authentication endpoints) require a valid Bearer token.

### Getting an Access Token

1. **Register a new user** (if you don't have an account):
   ```bash
   curl -X POST "http://127.0.0.1:8000/api/v1/auth/register" \
        -H "Content-Type: application/x-www-form-urlencoded" \
        -d "username=your_username&email=your_email@example.com&password=your_password"
   ```

2. **Login to get access token**:
   ```bash
   curl -X POST "http://127.0.0.1:8000/api/v1/auth/token" \
        -H "Content-Type: application/x-www-form-urlencoded" \
        -d "username=your_username&password=your_password"
   ```

3. **Use the token in API requests**:
   ```bash
   curl -X GET "http://127.0.0.1:8000/api/v1/indexes" \
        -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
   ```

### Authentication Endpoints
- `POST /api/v1/auth/token` - Login for access token
- `POST /api/v1/auth/register` - Register new user
- `GET /api/v1/auth/verify-token` - Verify token validity
- `GET /api/v1/auth/me` - Get current user information

## API Endpoints

### Health Check
- `GET /api/v1/system/health` - Check system health and service status

### Index Management (Requires Authentication)
- `POST /api/v1/indexes` - Create a new index
- `GET /api/v1/indexes` - List all indexes
- `GET /api/v1/indexes/{index_name}` - Get index information
- `DELETE /api/v1/indexes/{index_name}` - Delete an index

### File Upload & Processing (Requires Authentication)
- `POST /api/v1/documents/upload/{index_name}` - Upload and process a file
- `POST /api/v1/documents/vectorize/{index_name}` - Vectorize documents in an index
- `POST /api/v1/documents/vectorize-text/{index_name}` - Vectorize and store text content

### Similarity Search (Requires Authentication)
- `POST /api/v1/search/similarity` - Search for similar documents
- `POST /api/v1/search/compare` - Compare similarity between two texts

### RAG & Chat (Requires Authentication)
- `POST /api/v1/chat/completion` - Generate responses using RAG
- `POST /api/v1/chat/answer` - Answer questions with source information
- `POST /api/v1/chat/summarize/{index_name}` - Generate document summaries
- `POST /api/v1/chat/questions/{index_name}` - Generate sample questions

### Statistics (Requires Authentication)
- `GET /api/v1/stats/{index_name}` - Get index statistics

## Usage Examples

### 1. Get Access Token
```bash
# First, get an access token
TOKEN=$(curl -X POST "http://127.0.0.1:8000/api/v1/auth/token" \
     -H "Content-Type: application/x-www-form-urlencoded" \
     -d "username=your_username&password=your_password" | jq -r '.access_token')
```

### 2. Create an Index
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/indexes" \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer $TOKEN" \
     -d '{
       "index_name": "research_papers",
       "description": "Collection of research papers"
     }'
```

### 3. Upload a Document
```bash
# Upload a PDF document
curl -X POST "http://127.0.0.1:8000/api/v1/documents/upload/research_papers" \
     -H "Authorization: Bearer $TOKEN" \
     -F "file=@document.pdf"

# Upload an Excel file
curl -X POST "http://127.0.0.1:8000/api/v1/documents/upload/research_papers" \
     -H "Authorization: Bearer $TOKEN" \
     -F "file=@data.xlsx"

# Upload a CSV file
curl -X POST "http://127.0.0.1:8000/api/v1/documents/upload/research_papers" \
     -H "Authorization: Bearer $TOKEN" \
     -F "file=@data.csv"
```

### 4. Search for Similar Documents
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/search/similarity" \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer $TOKEN" \
     -d '{
       "query": "machine learning algorithms",
       "index_name": "research_papers",
       "similarity_metric": "cosine",
       "top_k": 5
     }'
```

### 5. Chat with Documents
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/chat/completion" \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer $TOKEN" \
     -d '{
       "query": "What are the main findings in the research papers?",
       "index_name": "research_papers",
       "max_tokens": 500,
       "temperature": 0.7
     }'
```

### 6. Generate Summary
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/chat/summarize/research_papers" \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer $TOKEN" \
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

- **OAuth2 Bearer Token Authentication**: All endpoints require valid authentication
- **Token Verification**: Tokens are verified against the backend authentication service
- **File type validation**: Only allowed file types can be uploaded
- **File size limits**: Maximum file size restrictions
- **Input sanitization**: All inputs are validated and sanitized
- **Error message sanitization**: Error messages don't expose sensitive information
- **CORS Configuration**: Cross-origin requests are properly configured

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
# Run health check (no auth required)
curl http://127.0.0.1:8000/api/v1/system/health

# Test authentication
curl -X POST "http://127.0.0.1:8000/api/v1/auth/token" \
     -H "Content-Type: application/x-www-form-urlencoded" \
     -d "username=test&password=test"

# Test authenticated endpoint
TOKEN="your_token_here"
curl -X GET "http://127.0.0.1:8000/api/v1/indexes" \
     -H "Authorization: Bearer $TOKEN"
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

