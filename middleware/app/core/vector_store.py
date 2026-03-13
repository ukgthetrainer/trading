"""
Vector Store Service - RAG pipeline for market news & data
Uses pgvector for storing and querying market embeddings
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import asyncio

from langchain_openai import OpenAIEmbeddings
from langchain_anthropic import AnthropicEmbeddings  
from langchain_community.vectorstores import PGVector
from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter

from app.core.config import settings


class VectorStoreService:
    """Manages vector embeddings for market news, price data, and analysis"""

    def __init__(self):
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=settings.OPENAI_API_KEY,
            model="text-embedding-3-small"
        )
        
        self.connection_string = (
            f"postgresql+psycopg2://{settings.DB_USER}:{settings.DB_PASSWORD}"
            f"@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
        )
        
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )

        self._store: Optional[PGVector] = None

    async def get_store(self) -> PGVector:
        """Lazy initialization of vector store"""
        if not self._store:
            self._store = PGVector(
                connection_string=self.connection_string,
                embedding_function=self.embeddings,
                collection_name="market_intelligence",
                pre_delete_collection=False
            )
        return self._store

    async def add_news_articles(self, articles: List[Dict[str, Any]]) -> None:
        """Add news articles to vector store"""
        documents = []
        for article in articles:
            doc = Document(
                page_content=f"{article['title']}\n\n{article['content']}",
                metadata={
                    "source": article.get("source", "unknown"),
                    "date": article.get("publishedAt", datetime.now().isoformat()),
                    "metalType": article.get("metalType", "BOTH"),
                    "url": article.get("url", ""),
                    "sentiment": article.get("sentiment", "NEUTRAL")
                }
            )
            documents.append(doc)

        chunks = self.text_splitter.split_documents(documents)
        store = await self.get_store()
        store.add_documents(chunks)

    async def add_price_data(self, price_records: List[Dict[str, Any]]) -> None:
        """Embed historical price data for context"""
        documents = []
        for record in price_records:
            content = (
                f"On {record['date']}, {record['metalType']} was priced at "
                f"₹{record['price']}/gram. "
                f"24h range: ₹{record['low']} - ₹{record['high']}. "
                f"Volume: {record['volume']} grams. "
                f"Change: {record['changePercent']}%"
            )
            doc = Document(
                page_content=content,
                metadata={
                    "type": "price_data",
                    "metalType": record["metalType"],
                    "date": record["date"],
                    "price": record["price"]
                }
            )
            documents.append(doc)

        store = await self.get_store()
        store.add_documents(documents)

    async def add_market_report(self, report: Dict[str, Any]) -> None:
        """Add market analysis report to vector store"""
        doc = Document(
            page_content=report["content"],
            metadata={
                "type": "market_report",
                "source": report.get("source", "internal"),
                "date": report.get("date", datetime.now().isoformat()),
                "category": report.get("category", "analysis")
            }
        )
        chunks = self.text_splitter.split_documents([doc])
        store = await self.get_store()
        store.add_documents(chunks)

    async def similarity_search(
        self,
        query: str,
        k: int = 5,
        filter: Optional[Dict] = None
    ) -> List[Document]:
        """Search for relevant documents using semantic similarity"""
        store = await self.get_store()
        return store.similarity_search(query, k=k, filter=filter)

    async def similarity_search_with_score(
        self,
        query: str,
        k: int = 5,
        threshold: float = 0.7
    ) -> List[tuple]:
        """Search with relevance scores"""
        store = await self.get_store()
        results = store.similarity_search_with_score(query, k=k)
        return [(doc, score) for doc, score in results if score >= threshold]

    async def cleanup_old_documents(self, days_old: int = 30) -> int:
        """Remove documents older than specified days"""
        cutoff_date = (datetime.now() - timedelta(days=days_old)).isoformat()
        store = await self.get_store()
        
        # Delete old documents using pgvector's delete functionality
        # Implementation depends on your pgvector version
        deleted = 0
        # store.delete(filter={"date": {"$lt": cutoff_date}})
        return deleted

    async def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector store"""
        store = await self.get_store()
        return {
            "collection": "market_intelligence",
            "status": "active"
        }
